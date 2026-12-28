#!/usr/bin/env python3
"""Monta o JSON de candidatos do ranking-planejador (universo opencode-go).

Fontes ao vivo:
- catálogo OpenCode: `opencode api get /api/model`
- Artificial Analysis: `https://artificialanalysis.ai/api/evaluations/<slug>/models`

Uso:
  python3 build_candidates.py --out /tmp/opencode/ranking-planejador-candidates.json
Depois:
  python3 rank.py /tmp/opencode/ranking-planejador-candidates.json --top 10
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

PROVIDER = "opencode-go"
AA_BASE = "https://artificialanalysis.ai/api/evaluations"
EVALUATIONS = {
    "aa_lcr": "artificial-analysis-long-context-reasoning",
    "frontiercode": "frontiercode-2-0",
    "terminalbench": "terminalbench-4-1",
    "aa_briefcase": "aa-briefcase",
    "gdpval": "gdpval-aa",
    "hle_diamond": "hle-diamond",
    "omniscience": "omniscience",
    "ifbench": "ifbench",
    "tau2_bench": "tau2-bench",
    "automationbench": "automationbench-aa",
    "livecodebench": "livecodebench",
    "gpqa_diamond": "gpqa-diamond",
}

# Componentes externos (sem endpoint AA) via tabelas públicas do llm-stats,
# coletadas ao vivo como snapshot datado. Slug da página -> métrica no JSON.
EXTERNAL_PAGES = {
    "browsecomp": "browsecomp",
    "simpleqa_verified": "simpleqa-verified",
    "swe_bench_pro": "swe-bench-pro",
    "swe_bench_verified": "swe-bench-verified",
    "webdev_arena": "webdev-arena",
    "bfcl": "bfcl",
    "artifacts_bench": "artifacts-bench",
    "osworld": "osworld",
    "screenspot_pro": "screenspot-pro",
    "swt_bench": "swt-bench",
}
METRIC_LABELS = {
    "aa_lcr": "AA-LCR",
    "frontiercode": "FrontierCode",
    "terminalbench": "Terminal-Bench",
    "aa_briefcase": "Briefcase",
    "gdpval": "GDPval",
    "hle_diamond": "HLE-D",
    "omniscience_hallucination": "alucinação",
    "ifbench": "IFBench",
    "tau2_bench": "Tau2",
    "automationbench": "AutomBench",
    "livecodebench": "LiveCode",
    "gpqa_diamond": "GPQA-D",
    "browsecomp": "BrowseComp",
    "simpleqa_verified": "SimpleQA-V",
    "swe_bench_pro": "SWE-Pro",
    "swe_bench_verified": "SWE-Ver",
    "webdev_arena": "WebDevArena",
    "bfcl": "BFCL",
    "artifacts_bench": "Artifacts",
    "osworld": "OSWorld",
    "screenspot_pro": "ScreenSpotPro",
    "swt_bench": "SWT-Bench",
}

# Nomes em que o opencode-go não bate exatamente com o release do AA.
ALIASES = {
    "deepseek v4 pro": "DeepSeek V4 Pro 0813",
    "hy4": "Tencent Hy4",
    "hy4 flash": "Tencent Hy4 Flash",
    "qwen3 8 flash": "Qwen3.8-Flash-Next",
}
UNCERTAIN_ALIASES = {"qwen3 8 flash"}

# Defaults de política gravados no JSON (rank.py aplica).
DEFAULT_CONFIG = {
    "min_context": 200000,
    "hallucination_percentile": 75,
    "hallucination_soft_percentile": 50,
    "min_ifbench": 50,
    "penalty_ifbench": 60,
    "penalty_factor": 0.9,
    "penalty_missing_metric": 0.10,
    "penalty_missing_gate": 0.15,
    "min_coverage_top3": 7,
}

AGENT_FILE_DEFAULT = Path.home() / ".config/opencode/agents/planejador.md"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def effort_variant(value: str | None) -> str | None:
    if not value:
        return None
    low = value.lower()
    if low in ("max", "xhigh", "high", "medium", "low", "minimal", "none"):
        return low
    return None


def aa_variant(short: str, effort: str | None = None) -> str | None:
    low = short.lower()
    if "non-reasoning" in low:
        return "none"
    for variant in ("max", "xhigh", "high", "medium", "low", "minimal"):
        if f"({variant})" in low:
            return variant
    return effort_variant(effort)


def eff_rank(short: str, effort: str | None = None) -> int:
    variant = aa_variant(short, effort)
    ranks = {"none": 0, "minimal": 1, "low": 2, "medium": 3, "high": 4, "xhigh": 5, "max": 6}
    if variant is not None:
        return ranks.get(variant, 4)
    if "non-reasoning" in short.lower():
        return 0
    return 4


def http_get_json(url: str, timeout: int = 45, attempts: int = 2) -> Any:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "opencode-ranking-planejador/2.0",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001 - retry curto para falha transitória
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(1)
    raise RuntimeError(f"GET {url} falhou após {attempts} tentativas: {last_error}") from last_error


def fetch_catalog(path: str | None = None) -> list[dict[str, Any]]:
    if path:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload.get("data", payload) if isinstance(payload, dict) else payload
    proc = subprocess.run(
        ["opencode", "api", "get", "/api/model"],
        capture_output=True,
        text=True,
        timeout=90,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"opencode api get /api/model falhou: {proc.stderr.strip()}")
    payload = json.loads(proc.stdout)
    return payload.get("data", [])


def fetch_aa(
    aa_dir: str | None = None, raw_dir: str | None = None
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    datasets: dict[str, Any] = {}
    sources: list[dict[str, Any]] = []
    if raw_dir:
        Path(raw_dir).mkdir(parents=True, exist_ok=True)
    for metric, slug in EVALUATIONS.items():
        url = f"{AA_BASE}/{slug}/models"
        meta: dict[str, Any] = {
            "metric": metric,
            "slug": slug,
            "url": url,
            "ok": False,
            "source": "file" if aa_dir else "live",
            "raw_file": None,
            "error": None,
        }
        try:
            if aa_dir:
                raw_path = Path(aa_dir) / f"{slug}.json"
                with open(raw_path, encoding="utf-8") as handle:
                    data = json.load(handle)
                meta["raw_file"] = str(raw_path)
            else:
                data = http_get_json(url)
                if raw_dir:
                    raw_path = Path(raw_dir) / f"{slug}.json"
                    raw_path.write_text(
                        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8",
                    )
                    meta["raw_file"] = str(raw_path)
            if not isinstance(data, list):
                raise ValueError("resposta AA não é uma lista")
            datasets[metric] = data
            meta["ok"] = True
        except Exception as exc:  # noqa: BLE001 - endpoint ausente vira lacuna explícita
            datasets[metric] = []
            meta["error"] = f"{type(exc).__name__}: {exc}"
        sources.append(meta)
    return datasets, sources


ROW_RE = re.compile(
    r'href="/models/([^"]+)">([^<]+)</a>.{0,1200}?'
    r'<button[^>]*>([0-9][0-9.,%]*)\s*</button>',
    re.DOTALL,
)
EFFORT_WORDS = ("max", "xhigh", "high", "medium", "low", "minimal", "none")


def base_norm(s: str) -> str:
    words = norm(s).split()
    while words and words[-1] in EFFORT_WORDS:
        words.pop()
    return " ".join(words)


def fetch_external(raw_dir: str | None = None) -> tuple[dict[str, dict[str, float]], list[dict[str, Any]]]:
    """Baixa tabelas do llm-stats e indexa por nome/slug normalizados.

    Retorna (índice, fontes) onde índice[chave] = {métrica: score bruto}.
    Chaves exatas usam norm(nome/slug); chaves base removem effort final.
    """
    index: dict[str, dict[str, float]] = {}
    base_index: dict[str, dict[str, float]] = {}
    sources: list[dict[str, Any]] = []
    for metric, slug in EXTERNAL_PAGES.items():
        url = f"https://llm-stats.com/benchmarks/{slug}"
        meta: dict[str, Any] = {"metric": metric, "slug": slug, "url": url, "ok": False, "rows": 0, "error": None}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (orquestrador-selecao/1.0)"})
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = resp.read().decode("utf-8", "ignore")
            rows = 0
            for mslug, name, raw_score in (m.groups() for m in ROW_RE.finditer(body)):
                try:
                    score = float(raw_score.replace(",", "").replace("%", ""))
                except ValueError:
                    continue
                rows += 1
                for key in {norm(name), norm(mslug.replace("-", " "))}:
                    index.setdefault(key, {}).setdefault(metric, score)
                for key in {base_norm(name), base_norm(mslug.replace("-", " "))}:
                    base_index.setdefault(key, {}).setdefault(metric, score)
            meta["rows"] = rows
            meta["ok"] = rows > 0
            if raw_dir:
                Path(raw_dir).mkdir(parents=True, exist_ok=True)
                parsed = {k: v[metric] for k, v in index.items() if metric in v}
                Path(raw_dir, f"llmstats-{slug}.json").write_text(
                    json.dumps(parsed, ensure_ascii=False, separators=(",", ":"), sort_keys=True),
                    encoding="utf-8",
                )
        except Exception as exc:  # noqa: BLE001 - fonte externa ausente vira n/d explícito
            meta["error"] = f"{type(exc).__name__}: {exc}"
        sources.append(meta)
    merged: dict[str, dict[str, float]] = dict(index)
    for key, vals in base_index.items():
        target = merged.setdefault(key, {})
        for metric, score in vals.items():
            target.setdefault(metric, score)
    return merged, sources


def build_aa_index(datasets: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for metric, data in datasets.items():
        for item in data:
            key = (item["release"]["name"], item.get("shortName", ""))
            effort = (item.get("effort") or {}).get("slug")
            row = rows.setdefault(
                key,
                {
                    "release": item["release"]["name"],
                    "short": item.get("shortName", ""),
                    "effort": effort,
                    "scores": {},
                },
            )
            if row.get("effort") is None and effort:
                row["effort"] = effort
            if metric == "hle_diamond":
                val = (item.get("scoreByPartition") or {}).get("reasoning")
            elif metric == "omniscience":
                val = item.get("hallucinationRate")
            else:
                val = item.get("score")
            row["scores"][metric] = val
    best: dict[str, dict[str, Any]] = {}
    for row in rows.values():
        row["present"] = sum(v is not None for v in row["scores"].values())
        cur = best.get(row["release"])
        row_rank = eff_rank(row["short"], row.get("effort"))
        cur_rank = eff_rank(cur["short"], cur.get("effort")) if cur else -1
        if cur is None or (row["present"], row_rank) > (cur["present"], cur_rank):
            best[row["release"]] = row
    return best


def choose_variant(available: list[str], aa_var: str | None) -> str | None:
    if not available or aa_var is None:
        return None
    if aa_var in available:
        return aa_var
    if aa_var == "none":
        for pref in ("none", "minimal"):
            if pref in available:
                return pref
    for pref in (aa_var, "max", "xhigh", "high", "medium", "low", "minimal", "none"):
        if pref in available:
            return pref
    return None


def parse_current_default(path: str | Path | None) -> str | None:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8")
    match = re.search(r"^\s*model:\s*(.+?)\s*$", text, re.M)
    if not match:
        return None
    value = match.group(1).strip().strip("\"'")
    return value or None


def build_candidates(
    catalog: list[dict[str, Any]],
    aa_by_rel: dict[str, dict[str, Any]],
    *,
    min_context: int | None = None,
    exclude: list[str] | None = None,
    max_price_in: float | None = None,
    max_price_out: float | None = None,
    external_index: dict[str, dict[str, float]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[dict[str, str]]]:
    min_context = int(
        DEFAULT_CONFIG["min_context"] if min_context is None else min_context
    )
    exclude_list = list(exclude or [])
    exclude_set = set(exclude_list)
    exclude_bases = {item.split("#")[0] for item in exclude_list}
    aa_by_norm = {norm(release): release for release in aa_by_rel}
    candidates: list[dict[str, Any]] = []
    unmatched: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []

    for model in catalog:
        if model.get("providerID") != PROVIDER:
            continue
        model_id = model.get("id", "")
        full_base = f"{PROVIDER}/{model_id}"
        if model.get("type") != "chat" or not model.get("enabled", False):
            continue
        if model.get("status") == "deprecated":
            continue
        if not (model.get("capabilities") or {}).get("tools"):
            continue
        if model_id in exclude_set or full_base in exclude_set or full_base in exclude_bases:
            skipped.append({"id": full_base, "reason": "excluído por argumento (--exclude)"})
            continue
        context = (model.get("limit") or {}).get("context") or 0
        if context < min_context:
            skipped.append({
                "id": full_base,
                "reason": f"contexto {context:g} < mínimo {min_context:g}",
            })
            continue
        if (
            model_id.startswith("~")
            or ":tee" in model_id
            or model_id.endswith("-fast")
            or model_id.endswith("-free")
            or model_id.endswith("-ultra-fast")
        ):
            skipped.append({"id": full_base, "reason": "variante duplicada/free/fast"})
            continue
        cost = (model.get("cost") or [{}])[0]
        price_in = cost.get("input")
        price_out = cost.get("output")
        if max_price_in is not None and price_in is not None and price_in > max_price_in:
            skipped.append({
                "id": full_base,
                "reason": f"preço input {price_in:g} > máximo {max_price_in:g}",
            })
            continue
        if max_price_out is not None and price_out is not None and price_out > max_price_out:
            skipped.append({
                "id": full_base,
                "reason": f"preço output {price_out:g} > máximo {max_price_out:g}",
            })
            continue

        name = model.get("name", "")
        n = norm(name)
        release = ALIASES.get(n) or aa_by_norm.get(n)
        row = aa_by_rel.get(release) if release else None
        if row is None:
            unmatched.append({
                "id": full_base,
                "name": name,
                "reason": "sem release correspondente no Artificial Analysis",
            })
            continue

        scores_raw = row["scores"]
        available_variants = [v.get("id") for v in (model.get("variants") or [])]
        aa_var = aa_variant(row["short"], row.get("effort"))
        variant = choose_variant(available_variants, aa_var)
        full_id = (
            f"{PROVIDER}/{model_id}#{variant}"
            if variant
            else f"{PROVIDER}/{model_id}"
        )
        notes = [f"AA: {row['short']}"]
        if n in UNCERTAIN_ALIASES:
            notes.append("match incerto")
        if aa_var is None and available_variants:
            notes.append("AA sem variante explícita")
        if aa_var and variant and aa_var != variant:
            notes.append(f"AA {aa_var} -> OpenCode #{variant}")
        status = model.get("status")
        if status and status != "active":
            notes.append(f"status {status}")

        scores: dict[str, float] = {}

        def put(key: str, value: Any, mult: float = 1.0) -> None:
            if value is not None:
                scores[key] = round(float(value) * mult, 4)

        put("aa_lcr", scores_raw.get("aa_lcr"), 100)
        put("frontiercode", scores_raw.get("frontiercode"), 100)
        put("terminalbench", scores_raw.get("terminalbench"), 100)
        put("aa_briefcase", scores_raw.get("aa_briefcase"))
        put("gdpval", scores_raw.get("gdpval"))
        put("hle_diamond", scores_raw.get("hle_diamond"), 100)
        put("omniscience_hallucination", scores_raw.get("omniscience"), 100)
        put("ifbench", scores_raw.get("ifbench"), 100)
        put("tau2_bench", scores_raw.get("tau2_bench"), 100)
        put("automationbench", scores_raw.get("automationbench"), 100)
        put("livecodebench", scores_raw.get("livecodebench"), 100)
        put("gpqa_diamond", scores_raw.get("gpqa_diamond"), 100)

        if external_index:
            ext_hits: list[str] = []
            for key in (n, norm(model_id.replace("-", " ")), base_norm(name), base_norm(model_id)):
                ext = external_index.get(key)
                if not ext:
                    continue
                for metric, score in ext.items():
                    if metric not in scores:
                        scores[metric] = round(float(score), 4)
                        ext_hits.append(metric)
                if ext_hits:
                    break
            if ext_hits:
                notes.append("ext llm-stats: " + ",".join(sorted(set(ext_hits))))

        candidates.append({
            "id": full_id,
            "base_id": f"{PROVIDER}/{model_id}",
            "name": name,
            "provider": PROVIDER,
            "context": context,
            "price_in": cost.get("input"),
            "price_out": cost.get("output"),
            "available": True,
            "status": status,
            "scores": scores,
            "notes": "; ".join(notes),
        })

    candidates.sort(key=lambda c: c["id"])
    return candidates, unmatched, skipped


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default="/tmp/opencode/ranking-planejador-candidates.json",
        help="arquivo JSON de saída",
    )
    parser.add_argument("--as-of", default=dt.date.today().isoformat())
    parser.add_argument("--catalog-file", help="JSON do /api/model (offline/teste)")
    parser.add_argument("--aa-dir", help="diretório com <slug>.json (offline/teste)")
    parser.add_argument("--raw-dir", help="salva os JSONs brutos do AA neste diretório")
    parser.add_argument(
        "--min-context",
        type=int,
        default=None,
        help="contexto mínimo em tokens (default 200000)",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="ID/base opencode-go a excluir (repetível)",
    )
    parser.add_argument("--max-price-in", type=float, default=None, help="preço input máximo US$/1M")
    parser.add_argument("--max-price-out", type=float, default=None, help="preço output máximo US$/1M")
    parser.add_argument(
        "--agent-file",
        default=str(AGENT_FILE_DEFAULT),
        help="perfil para ler o model default atual (default ~/.config/opencode/agents/planejador.md)",
    )
    args = parser.parse_args(argv)

    out_path = Path(args.out)
    collected_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    raw_dir = args.raw_dir
    if raw_dir is None and not args.aa_dir:
        safe_as_of = re.sub(r"[^A-Za-z0-9._-]+", "-", args.as_of)
        raw_dir = str(out_path.parent / "ranking-planejador-raw" / safe_as_of)

    catalog = fetch_catalog(args.catalog_file)
    datasets, aa_sources = fetch_aa(args.aa_dir, raw_dir)
    aa_by_rel = build_aa_index(datasets)
    external_index, ext_sources = fetch_external(None if args.aa_dir else raw_dir)
    candidates, unmatched, skipped = build_candidates(
        catalog,
        aa_by_rel,
        min_context=args.min_context,
        exclude=args.exclude,
        max_price_in=args.max_price_in,
        max_price_out=args.max_price_out,
        external_index=external_index,
    )
    current_default = parse_current_default(args.agent_file)
    config = dict(DEFAULT_CONFIG)
    if args.min_context is not None:
        config["min_context"] = args.min_context

    payload = {
        "as_of": args.as_of,
        "collected_at": collected_at,
        "universe": PROVIDER,
        **config,
        "current_default": current_default,
        "sources": {
            "catalog": {
                "source": args.catalog_file or "opencode api get /api/model",
                "models": len(catalog),
            },
            "aa": aa_sources,
            "llm_stats": ext_sources,
        },
        "candidates": candidates,
        "unmatched": unmatched,
        "skipped": skipped,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Universo: {PROVIDER} | catálogo: {len(catalog)} modelos | as_of: {args.as_of}")
    print(f"Candidatos com dados AA: {len(candidates)} | JSON: {out_path}")
    failed_sources = [src for src in aa_sources if not src.get("ok")]
    if failed_sources:
        print("Endpoints AA com falha (seguindo com dados parciais):")
        for src in failed_sources:
            print(f"  - {src['metric']} ({src['slug']}): {src['error']}")
    failed_ext = [s for s in ext_sources if not s.get("ok")]
    if failed_ext:
        print("Fontes llm-stats com falha (componente vira n/d):")
        for src in failed_ext:
            print(f"  - {src['metric']} ({src['slug']}): {src.get('error') or '0 linhas'}")
    if current_default:
        print(f"Default atual (planejador.md): {current_default}")
    if unmatched:
        print("Sem correspondência AA:")
        for item in unmatched:
            print(f"  - {item['id']} ({item['name']})")
    if skipped:
        print("Ignorados por filtro:")
        for item in skipped:
            print(f"  - {item['id']}: {item['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
