#!/usr/bin/env python3
"""stitch_mockup.py — helper local para mockups via Google Stitch sem base64 no contexto.

Fala JSON-RPC HTTP direto com https://stitch.googleapis.com/mcp usando API_KEY_STITCH
(do ambiente ou de ~/.config/segredos/pessoais.env) e grava PNG/HTML em disco.

Saída: sempre JSON em stdout, sem base64 e sem segredos.
Exit codes:
  0 = ok
  2 = erro geral (uso inválido, HTTP 5xx persistente, timeout incerto em geração etc.)
  3 = erro de cota/auth/chave do Stitch (fallback_recommended=true: usar fallback local)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

MCP_URL = "https://stitch.googleapis.com/mcp"
DEFAULT_ENV_FILE = "~/.config/segredos/pessoais.env"
STITCH_WEB = "https://stitch.withgoogle.com/projects"

FALLBACK_RE = re.compile(
    r"(quota|credit|resource_exhausted|rate.?limit|\b429\b|permission_denied|unauthenticated|\b40[13]\b|api key|invalid.*key|billing)",
    re.IGNORECASE,
)

IDEMPOTENT_TOOLS = {
    "initialize",
    "get_screen",
    "get_project",
    "list_projects",
    "list_screens",
    "list_design_systems",
    "download_file",
}

ASPECT_CHOICES = [
    "LAYOUT",
    "COLOR_SCHEME",
    "IMAGES",
    "TEXT_FONT",
    "TEXT_CONTENT",
]


class StitchError(Exception):
    def __init__(self, message: str, *, fallback: bool = False, code: int = 2) -> None:
        super().__init__(message)
        self.message = message
        self.fallback = fallback
        self.code = 3 if fallback else code


def sanitize(text: str, secret: str = "") -> str:
    out = text
    if secret:
        out = out.replace(secret, "***")
    # Evita vazar query strings assinadas muito longas em URLs de erro
    out = re.sub(r"([?&](?:signature|token|expires|key)=)[^&\s]+", r"\1***", out, flags=re.I)
    return out[:800]


def load_api_key(env_file: str) -> str:
    for var in ("API_KEY_STITCH", "STITCH_API_KEY"):
        val = os.environ.get(var)
        if val and val.strip():
            return val.strip()
    path = Path(env_file).expanduser()
    if not path.is_file():
        raise StitchError(
            f"Arquivo de cofre não encontrado: {path} e API_KEY_STITCH ausente no ambiente.",
            fallback=True,
        )
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        key, val = line.split("=", 1)
        key = key.strip()
        if key not in ("API_KEY_STITCH", "STITCH_API_KEY"):
            continue
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if val:
            return val
    raise StitchError(
        f"API_KEY_STITCH não encontrada em {path}.",
        fallback=True,
    )


class StitchClient:
    def __init__(self, api_key: str, timeout: int = 300, retries: int = 2) -> None:
        self.api_key = api_key
        self.timeout = timeout
        self.retries = retries
        self._next_id = 0

    def _rpc(self, method: str, params: dict[str, Any], *, timeout: int | None = None) -> dict[str, Any]:
        self._next_id += 1
        req_id = self._next_id
        payload = {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "X-Goog-Api-Key": self.api_key,
        }
        tool_name = params.get("name", "") if isinstance(params, dict) else ""
        can_retry = method != "tools/call" or tool_name in IDEMPOTENT_TOOLS
        max_attempts = (self.retries + 1) if can_retry else 1

        last_err = ""
        for attempt in range(max_attempts):
            body_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(MCP_URL, data=body_bytes, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    ctype = resp.headers.get("Content-Type", "")
                    msg = self._parse_body(raw, ctype, req_id)
                    return msg
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", errors="replace")[:600]
                except Exception:
                    pass
                last_err = f"HTTP {exc.code} {exc.reason}: {detail}"
                fallback = exc.code in (401, 403, 429) or bool(FALLBACK_RE.search(detail))
                if exc.code in (401, 403) or (exc.code == 429 and "quota" in detail.lower()):
                    raise StitchError(sanitize(last_err, self.api_key), fallback=True)
                if not can_retry or exc.code not in (408, 429, 500, 502, 503, 504):
                    raise StitchError(
                        sanitize(last_err, self.api_key),
                        fallback=fallback,
                    )
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = f"Rede/timeout: {type(exc).__name__}: {exc}"
                if not can_retry:
                    raise StitchError(
                        f"{last_err}. Chamada de geração NÃO repetida automaticamente para não gastar cota duplicada; "
                        "verifique com `list-screens` se a tela já foi criada no projeto antes de tentar de novo.",
                        fallback=False,
                    )

            if attempt < max_attempts - 1:
                time.sleep(4 * (attempt + 1))

        is_timeout = "timeout" in last_err.lower() or "timed out" in last_err.lower()
        raise StitchError(
            sanitize(last_err, self.api_key),
            fallback=False if is_timeout else True,
        )

    @staticmethod
    def _parse_body(raw: str, ctype: str, req_id: int) -> dict[str, Any]:
        if not raw.strip():
            raise StitchError("Resposta vazia do Stitch MCP.")
        if "text/event-stream" in ctype or raw.lstrip().startswith("event:") or "\ndata:" in raw:
            candidates: list[dict[str, Any]] = []
            data_lines: list[str] = []
            for line in raw.splitlines() + [""]:
                if line.startswith("data:"):
                    data_lines.append(line[5:].lstrip())
                elif not line.strip() and data_lines:
                    joined = "\n".join(data_lines)
                    data_lines = []
                    try:
                        obj = json.loads(joined)
                        if isinstance(obj, dict):
                            candidates.append(obj)
                    except json.JSONDecodeError:
                        continue
            for c in candidates:
                if c.get("id") == req_id:
                    return c
            if candidates:
                return candidates[-1]
            raise StitchError("SSE do Stitch sem mensagem JSON-RPC válida.")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StitchError(f"Resposta não-JSON do Stitch: {raw[:200]}") from exc

    def call(self, tool: str, arguments: dict[str, Any]) -> Any:
        msg = self._rpc("tools/call", {"name": tool, "arguments": arguments})
        if "error" in msg:
            err = msg["error"]
            text = err.get("message", json.dumps(err)) if isinstance(err, dict) else str(err)
            code = err.get("code") if isinstance(err, dict) else None
            fallback = code in (-32001, 401, 403, 429) or bool(FALLBACK_RE.search(text))
            raise StitchError(sanitize(text, self.api_key), fallback=fallback)

        result = msg.get("result")
        if not isinstance(result, dict):
            raise StitchError("Resposta sem `result` do Stitch.")

        content = result.get("content") or []
        texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
        parsed: Any = None
        if result.get("structuredContent") is not None:
            parsed = result["structuredContent"]
        elif texts:
            joined = "\n".join(t for t in texts if t.strip())
            try:
                parsed = json.loads(joined)
            except json.JSONDecodeError:
                parsed = {"text": joined[:2000]}

        if result.get("isError"):
            err_text = texts[0] if texts else json.dumps(parsed)[:600]
            fallback = bool(FALLBACK_RE.search(err_text))
            raise StitchError(sanitize(err_text, self.api_key), fallback=fallback)

        return parsed


def project_id_of(project_name_or_id: str) -> str:
    s = project_name_or_id.strip()
    return s.split("/")[-1] if "/" in s else s


def screen_id_of(screen_name_or_id: str) -> str:
    return screen_name_or_id.strip().rstrip("/").split("/")[-1]


def project_url(project_id: str) -> str:
    return f"{STITCH_WEB}/{project_id}"


def read_prompt(args: argparse.Namespace) -> str:
    if getattr(args, "prompt_file", None):
        text = Path(args.prompt_file).read_text(encoding="utf-8")
    else:
        text = getattr(args, "prompt", None) or ""
    if not text.strip():
        raise StitchError("Prompt vazio: passe --prompt ou --prompt-file com conteúdo.")
    return text


def decode_html_value(value: str) -> str:
    s = value.strip()
    if s.startswith("<"):
        return value
    try:
        decoded = base64.b64decode(s, validate=True).decode("utf-8")
        if "<" in decoded:
            return decoded
    except Exception:
        pass
    return value


def http_get_bytes(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"Accept": "*/*"}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def extract_screens(data: Any) -> tuple[list[dict[str, Any]], list[str]]:
    screens: list[dict[str, Any]] = []
    ds_assets: list[str] = []

    def collect_from_container(container: dict[str, Any]) -> None:
        design = container.get("design")
        if isinstance(design, dict):
            for s in design.get("screens") or []:
                if isinstance(s, dict):
                    screens.append(s)
                    ds = (s.get("designSystem") or {}).get("name")
                    if isinstance(ds, str) and ds.startswith("assets/") and ds not in ds_assets:
                        ds_assets.append(ds)
            ds_top = (design.get("designSystem") or {}).get("name")
            if isinstance(ds_top, str) and ds_top.startswith("assets/") and ds_top not in ds_assets:
                ds_assets.append(ds_top)
        for s in container.get("screens") or []:
            if isinstance(s, dict):
                screens.append(s)

    if isinstance(data, dict):
        collect_from_container(data)
        for comp in data.get("outputComponents") or []:
            if isinstance(comp, dict):
                collect_from_container(comp)
        ds = data.get("designSystem") or {}
        if isinstance(ds, dict) and isinstance(ds.get("name"), str) and ds["name"].startswith("assets/"):
            if ds["name"] not in ds_assets:
                ds_assets.append(ds["name"])

    # Deduplica por `name` preservando ordem
    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for s in screens:
        key = str(s.get("name") or id(s))
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    return uniq, ds_assets


def download_screen(
    client: StitchClient,
    screen: dict[str, Any],
    png_path: Path,
    html_path: Path | None,
) -> dict[str, Any]:
    sname = screen.get("name")
    if not sname or not isinstance(sname, str):
        raise StitchError("Tela retornada pelo Stitch sem campo `name`.")

    full = client.call("get_screen", {"name": sname})
    if not isinstance(full, dict) or not full:
        full = screen

    shot = full.get("screenshot") or {}
    png_bytes: bytes | None = None
    if isinstance(shot, dict) and shot.get("name"):
        d = client.call("download_file", {"name": shot["name"]})
        b64 = d.get("image") if isinstance(d, dict) else None
        if isinstance(b64, str) and b64:
            png_bytes = base64.b64decode(b64)
    if png_bytes is None and isinstance(shot, dict) and shot.get("downloadUrl"):
        png_bytes = http_get_bytes(shot["downloadUrl"])
    if not png_bytes:
        raise StitchError(f"Sem screenshot disponível para {sname} (tela pode ainda estar processando).")

    png_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.write_bytes(png_bytes)

    saved_html: str | None = None
    html_info = full.get("htmlCode") or full.get("html_code") or {}
    html_text: str | None = None
    if isinstance(html_info, dict) and html_info.get("name"):
        d = client.call("download_file", {"name": html_info["name"]})
        val = d.get("html") if isinstance(d, dict) else None
        if isinstance(val, str) and val.strip():
            html_text = decode_html_value(val)
    if html_text is None and isinstance(html_info, dict) and html_info.get("downloadUrl"):
        try:
            html_text = http_get_bytes(html_info["downloadUrl"]).decode("utf-8", errors="replace")
        except Exception:
            html_text = None
    if html_text and html_text.strip():
        target = html_path or png_path.with_suffix(".html")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html_text, encoding="utf-8")
        saved_html = str(target.resolve())

    meta = full.get("screenMetadata") or {}
    summary = meta.get("summary") if isinstance(meta, dict) else None
    pid = sname.split("/")[1] if sname.count("/") >= 2 else ""

    return {
        "screen_name": sname,
        "screen_id": screen_id_of(sname),
        "title": full.get("title") or screen.get("title"),
        "width": full.get("width"),
        "height": full.get("height"),
        "png_path": str(png_path.resolve()),
        "html_path": saved_html,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
        "bytes": len(png_bytes),
        "summary": summary[:400] if isinstance(summary, str) else None,
        "project_url": project_url(pid) if pid else None,
    }


def download_many(
    client: StitchClient,
    screens: list[dict[str, Any]],
    out_dir: str,
    name: str,
) -> list[dict[str, Any]]:
    out = Path(out_dir).expanduser()
    results = []
    for idx, s in enumerate(screens):
        base = name if len(screens) == 1 else f"{name}-{idx + 1}"
        results.append(download_screen(client, s, out / f"{base}.png", out / f"{base}.html"))
    return results


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--env-file", default=os.environ.get("STITCH_ENV_FILE", DEFAULT_ENV_FILE))
    p.add_argument("--timeout", type=int, default=360, help="Timeout HTTP em segundos (default 360)")
    p.add_argument("--retries", type=int, default=2, help="Retries em chamadas idempotentes (default 2)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_prompt(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--prompt", default=None)
        sp.add_argument("--prompt-file", default=None)

    sp = sub.add_parser("create-project", help="Cria projeto Stitch (privado)")
    sp.add_argument("--title", required=True)
    sp.add_argument("--device", default=None, help="Ignorado no projeto; defina --device por tela em generate/edit")

    sp = sub.add_parser("list-projects", help="Lista projetos Stitch")
    sp.add_argument("--page-size", type=int, default=50)

    sp = sub.add_parser("list-screens", help="Lista telas de um projeto")
    sp.add_argument("--project-id", required=True)

    sp = sub.add_parser("list-design-systems", help="Lista design systems de um projeto")
    sp.add_argument("--project-id", required=True)

    sp = sub.add_parser("upload-design-md", help="Envia DESIGN.md ao projeto")
    sp.add_argument("--project-id", required=True)
    sp.add_argument("--file", required=True)

    sp = sub.add_parser("generate", help="Gera tela do texto (generate_screen_from_text)")
    sp.add_argument("--project-id", required=True)
    add_prompt(sp)
    sp.add_argument("--device", default="DESKTOP", choices=["DESKTOP", "MOBILE", "TABLET", "AGNOSTIC"])
    sp.add_argument("--design-system", default=None, help="Ex.: assets/123... para reutilizar DS do projeto")
    sp.add_argument("--model-id", default=None)
    sp.add_argument("--out-dir", default=None)
    sp.add_argument("--name", default=None, help="Base do arquivo de saída (ex.: opcao-a)")
    sp.add_argument("--no-download", action="store_true")

    sp = sub.add_parser("edit", help="Edita telas existentes (edit_screens)")
    sp.add_argument("--project-id", required=True)
    sp.add_argument("--screen-ids", required=True, help="IDs separados por vírgula (com ou sem prefixo)")
    add_prompt(sp)
    sp.add_argument("--device", default=None, choices=["DESKTOP", "MOBILE", "TABLET", "AGNOSTIC"])
    sp.add_argument("--model-id", default=None)
    sp.add_argument("--out-dir", required=True)
    sp.add_argument("--name", required=True)

    sp = sub.add_parser("variants", help="Gera variantes (generate_variants)")
    sp.add_argument("--project-id", required=True)
    sp.add_argument("--screen-ids", required=True)
    add_prompt(sp)
    sp.add_argument("--count", type=int, default=1)
    sp.add_argument("--creative-range", default="REIMAGINE", choices=["REFINE", "EXPLORE", "REIMAGINE"])
    sp.add_argument("--aspects", default="LAYOUT", help="Separado por vírgula (ex.: LAYOUT)")
    sp.add_argument("--device", default=None, choices=["DESKTOP", "MOBILE", "TABLET", "AGNOSTIC"])
    sp.add_argument("--model-id", default=None)
    sp.add_argument("--out-dir", required=True)
    sp.add_argument("--name", required=True)

    sp = sub.add_parser("pull", help="Baixa screenshot + HTML de uma tela existente")
    sp.add_argument("--project-id", required=True)
    sp.add_argument("--screen-id", default=None)
    sp.add_argument("--screen-name", default=None)
    sp.add_argument("--out", required=True, help="Caminho do PNG de saída")
    sp.add_argument("--html-out", default=None, help="Caminho do HTML de saída (default: mesmo stem .html)")

    return p


def run(args: argparse.Namespace) -> dict[str, Any]:
    key = load_api_key(args.env_file)
    client = StitchClient(key, timeout=args.timeout, retries=args.retries)
    # Handshake stateless (servidor aceita initialize sem sessão obrigatória)
    try:
        client._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "stitch-mockup-helper", "version": "1.0"},
            },
            timeout=60,
        )
    except StitchError:
        # Nem todo endpoint stateless exige initialize bem-sucedido; segue para tools/call
        pass

    cmd = args.cmd
    if cmd == "create-project":
        # deviceType no create_project gera INVALID_ARGUMENT em projetos PROJECT_DESIGN;
        # o device é definido por tela em generate/edit/variants.
        payload: dict[str, Any] = {"title": args.title}
        d = client.call("create_project", payload)
        name = d.get("name", "") if isinstance(d, dict) else ""
        pid = project_id_of(name) if name else ""
        return {
            "ok": True,
            "project_id": pid,
            "name": name,
            "title": d.get("title") if isinstance(d, dict) else args.title,
            "project_url": project_url(pid) if pid else None,
        }

    if cmd == "list-projects":
        d = client.call("list_projects", {"pageSize": args.page_size})
        projects = []
        for pr in (d.get("projects") or []) if isinstance(d, dict) else []:
            if not isinstance(pr, dict) or not pr.get("name"):
                continue
            pid = project_id_of(pr["name"])
            projects.append(
                {"project_id": pid, "title": pr.get("title"), "updateTime": pr.get("updateTime"), "project_url": project_url(pid)}
            )
        return {"ok": True, "count": len(projects), "projects": projects}

    if cmd == "list-screens":
        pid = project_id_of(args.project_id)
        d = client.call("list_screens", {"projectId": pid})
        by_name: dict[str, dict[str, Any]] = {}
        for s in (d.get("screens") or []) if isinstance(d, dict) else []:
            if isinstance(s, dict) and s.get("name"):
                by_name[s["name"]] = {
                    "screen_id": screen_id_of(s["name"]),
                    "name": s["name"],
                    "title": s.get("title"),
                    "width": s.get("width"),
                    "height": s.get("height"),
                }
        # Projetos novos (PROJECT_DESIGN) podem devolver {} em list_screens;
        # tenta também screenInstances do get_project (sourceScreen).
        try:
            pr = client.call("get_project", {"name": f"projects/{pid}"})
            for inst in (pr.get("screenInstances") or []) if isinstance(pr, dict) else []:
                if not isinstance(inst, dict):
                    continue
                src = inst.get("sourceScreen")
                if isinstance(src, str) and src.startswith("projects/") and src not in by_name:
                    by_name[src] = {
                        "screen_id": screen_id_of(src),
                        "name": src,
                        "title": inst.get("label"),
                        "width": inst.get("width"),
                        "height": inst.get("height"),
                    }
        except StitchError:
            pass
        screens = list(by_name.values())
        note = None
        if not screens:
            note = (
                "list_screens retornou vazio (comum em projetos criados via API). "
                "Use os screen_id/screen_name já registrados no contrato.md ou no retorno de generate/edit/variants."
            )
        return {
            "ok": True,
            "project_id": pid,
            "count": len(screens),
            "screens": screens,
            "note": note,
        }

    if cmd == "list-design-systems":
        d = client.call("list_design_systems", {"projectId": project_id_of(args.project_id)})
        items = []
        for entry in (d.get("designSystems") or []) if isinstance(d, dict) else []:
            if not isinstance(entry, dict):
                continue
            ds = entry.get("designSystem") or entry.get("design_system") or {}
            name = entry.get("name") or ds.get("name")
            asset_id = name.split("/")[-1] if isinstance(name, str) else None
            items.append({"asset_id": asset_id, "ref": f"assets/{asset_id}" if asset_id else None, "name": name})
        return {"ok": True, "count": len(items), "design_systems": items}

    if cmd == "upload-design-md":
        raw = Path(args.file).read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        d = client.call("upload_design_md", {"projectId": project_id_of(args.project_id), "designMdBase64": b64})
        return {"ok": True, "result": d if isinstance(d, dict) else {"raw": str(d)[:300]}}

    if cmd == "generate":
        payload = {
            "projectId": project_id_of(args.project_id),
            "prompt": read_prompt(args),
            "deviceType": args.device,
        }
        if args.design_system:
            ds = args.design_system.strip()
            payload["designSystem"] = ds if ds.startswith("assets/") else f"assets/{ds}"
        if args.model_id:
            payload["modelId"] = args.model_id
        d = client.call("generate_screen_from_text", payload)
        screens, ds_assets = extract_screens(d)
        out: dict[str, Any] = {
            "ok": True,
            "count": len(screens),
            "design_system_refs": ds_assets,
            "project_url": project_url(project_id_of(args.project_id)),
        }
        if args.no_download:
            out["screens"] = [{"screen_name": s.get("name"), "screen_id": screen_id_of(str(s.get("name", "")))} for s in screens]
            return out
        if not args.out_dir or not args.name:
            raise StitchError("Informe --out-dir e --name (ou --no-download).")
        if not screens:
            raise StitchError(
                "Geração retornou sem telas prontas. Verifique com `list-screens` antes de reenviar para não duplicar cota."
            )
        out["screens"] = download_many(client, screens, args.out_dir, args.name)
        return out

    if cmd == "edit":
        ids = [screen_id_of(x) for x in args.screen_ids.split(",") if x.strip()]
        payload = {
            "projectId": project_id_of(args.project_id),
            "selectedScreenIds": ids,
            "prompt": read_prompt(args),
        }
        if args.device:
            payload["deviceType"] = args.device
        if args.model_id:
            payload["modelId"] = args.model_id
        d = client.call("edit_screens", payload)
        screens, ds_assets = extract_screens(d)
        if not screens:
            raise StitchError(
                "Edição retornou sem telas prontas. Verifique com `list-screens` antes de reenviar para não duplicar cota."
            )
        return {
            "ok": True,
            "count": len(screens),
            "design_system_refs": ds_assets,
            "screens": download_many(client, screens, args.out_dir, args.name),
        }

    if cmd == "variants":
        ids = [screen_id_of(x) for x in args.screen_ids.split(",") if x.strip()]
        aspects = [a.strip().upper() for a in args.aspects.split(",") if a.strip() in ASPECT_CHOICES]
        variant_opts: dict[str, Any] = {
            "variantCount": max(1, min(5, args.count)),
            "creativeRange": args.creative_range,
        }
        if aspects:
            variant_opts["aspects"] = aspects
        payload = {
            "projectId": project_id_of(args.project_id),
            "selectedScreenIds": ids,
            "prompt": read_prompt(args),
            "variantOptions": variant_opts,
        }
        if args.device:
            payload["deviceType"] = args.device
        if args.model_id:
            payload["modelId"] = args.model_id
        d = client.call("generate_variants", payload)
        screens, ds_assets = extract_screens(d)
        if not screens:
            raise StitchError(
                "Geração de variantes retornou sem telas prontas. Verifique com `list-screens` antes de reenviar."
            )
        return {
            "ok": True,
            "count": len(screens),
            "design_system_refs": ds_assets,
            "screens": download_many(client, screens, args.out_dir, args.name),
        }

    if cmd == "pull":
        if args.screen_name:
            sname = args.screen_name
        elif args.screen_id:
            sid = args.screen_id.strip()
            sname = sid if sid.startswith("projects/") else f"projects/{project_id_of(args.project_id)}/screens/{sid}"
        else:
            raise StitchError("Informe --screen-id ou --screen-name.")
        html_out = Path(args.html_out).expanduser() if args.html_out else None
        info = download_screen(client, {"name": sname}, Path(args.out).expanduser(), html_out)
        info["ok"] = True
        return info

    raise StitchError(f"Subcomando desconhecido: {cmd}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = run(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except StitchError as exc:
        err = {
            "ok": False,
            "error": sanitize(exc.message),
            "fallback_recommended": exc.fallback,
            "hint": (
                "Cair automaticamente para fallback local HTML single-file + Playwright e avisar o humano."
                if exc.fallback
                else "Verificar mensagem; em geração sem telas, rodar `list-screens` antes de qualquer nova tentativa."
            ),
        }
        print(json.dumps(err, ensure_ascii=False, indent=2))
        return exc.code
    except Exception as exc:  # noqa: BLE001
        err = {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}"[:600],
            "fallback_recommended": False,
            "hint": "Erro inesperado no helper; inspecione localmente antes de repetir geração.",
        }
        print(json.dumps(err, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
