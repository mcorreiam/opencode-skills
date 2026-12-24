#!/usr/bin/env python3
"""Checks determinísticos do output do Planejador (spec + tickets).

Uso:
  python3 check_planner_output.py --repo <repo> --feature-dir <dir> [--json]

O diretório <dir> deve conter `spec.md` e `issues/NN-<slug>.md` (ou `--issues-dir`).
Serve como primeira camada do mini-benchmark interno antes de executor dry-run e
rubric LLM/humana; não substitui a avaliação de conteúdo.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REQUIRED_SECTIONS = (
    "Problem Statement",
    "Solution",
    "User Stories",
    "Implementation Decisions",
    "Testing Decisions",
    "Out of Scope",
)

REQUIRED_TICKET_FIELDS = (
    "Parent",
    "What to build",
    "Demo path",
    "Blocked by",
    "Seams",
    "TDD plan",
    "Scope out",
    "Budget",
    "Status",
)

TICKET_NAME_RE = re.compile(r"^(\d{2})-[^/]+\.md$")
FIELD_RE = re.compile(
    r"^\*\*("
    + "|".join(re.escape(f) for f in REQUIRED_TICKET_FIELDS)
    + r"):\*\*\s*(.*?)\s*$",
    re.MULTILINE,
)
CHECKBOX_RE = re.compile(r"^\s*-\s*\[\s\]\s+(.+?)\s*$", re.MULTILINE)
OPEN_MARKER_RE = re.compile(r"\b(TBD|TODO)\b")


def check_result(checks: list[dict[str, Any]], check_id: str, ok: bool, detail: str) -> None:
    checks.append({"id": check_id, "ok": bool(ok), "detail": detail})


def parse_ticket(path: Path, text: str, checks: list[dict[str, Any]]) -> dict[str, Any]:
    name = path.name
    match = TICKET_NAME_RE.match(name)
    if not match:
        check_result(
            checks,
            f"ticket:{name}:name",
            False,
            "nome deve seguir NN-<slug>.md",
        )
        number = None
    else:
        number = int(match.group(1))
    fields: dict[str, str] = {}
    for field, value in FIELD_RE.findall(text):
        fields[field] = value.strip()
    missing = [field for field in REQUIRED_TICKET_FIELDS if not fields.get(field)]
    check_result(
        checks,
        f"ticket:{name}:fields",
        not missing,
        "campos presentes" if not missing else "faltando/vazio: " + ", ".join(missing),
    )
    check_result(
        checks,
        f"ticket:{name}:status",
        fields.get("Status", "").lower() == "ready-for-agent",
        f"Status={fields.get('Status') or 'n/d'}",
    )
    criteria = [item.strip() for item in CHECKBOX_RE.findall(text)]
    check_result(
        checks,
        f"ticket:{name}:acceptance",
        bool(criteria),
        f"{len(criteria)} critério(s) de aceite",
    )
    short = [item for item in criteria if len(item) < 20]
    if short:
        check_result(
            checks,
            f"ticket:{name}:acceptance_len",
            True,
            "aviso: critério curto (revisar falsificabilidade): " + " | ".join(short),
        )

    blocked_raw = fields.get("Blocked by", "")
    blocked: list[int] = []
    if blocked_raw:
        low = blocked_raw.lower()
        if low in ("none", "nenhum") or "none" in low or "nenhum" in low:
            blocked = []
        else:
            blocked = [int(n) for n in re.findall(r"\b(\d{2})\b", blocked_raw)]
    return {
        "path": path,
        "name": name,
        "number": number,
        "fields": fields,
        "blocked": blocked,
        "blocked_raw": blocked_raw,
    }


def check_blockers(
    tickets: list[dict[str, Any]], checks: list[dict[str, Any]]
) -> list[int]:
    numbers = {t["number"] for t in tickets if t["number"] is not None}
    problems: list[str] = []
    graph: dict[int, list[int]] = {t["number"]: [] for t in tickets if t["number"] is not None}
    for t in tickets:
        num = t["number"]
        if num is None:
            continue
        for blocker in t["blocked"]:
            if blocker not in numbers:
                problems.append(f"{t['name']} bloqueado por {blocker:02d} inexistente")
            elif blocker == num:
                problems.append(f"{t['name']} bloqueado por si mesmo")
            elif blocker > num:
                problems.append(
                    f"{t['name']} bloqueado por {blocker:02d} com número maior (blockers primeiro)"
                )
            else:
                graph.setdefault(num, []).append(blocker)
    # Ciclo defensivo (mesmo com a checagem de numeração acima).
    state: dict[int, int] = {}

    def visit(node: int) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        for nxt in graph.get(node, []):
            if visit(nxt):
                return True
        state[node] = 2
        return False

    if any(visit(n) for n in graph):
        problems.append("ciclo em Blocked by")
    check_result(
        checks,
        "tickets:blockers",
        not problems,
        "grafo ok" if not problems else "; ".join(problems),
    )
    frontier = []
    for t in tickets:
        if t["number"] is None:
            continue
        if not t["blocked"] or all(b not in numbers for b in t["blocked"]):
            if not t["blocked"]:
                frontier.append(t["number"])
    check_result(
        checks,
        "tickets:frontier",
        bool(frontier),
        "frontier: " + (", ".join(f"{n:02d}" for n in sorted(frontier)) or "vazia"),
    )
    return frontier


def check_output(
    repo: Path,
    feature_dir: Path,
    *,
    spec_path: Path | None = None,
    issues_dir: Path | None = None,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    spec_file = spec_path or (feature_dir / "spec.md")
    issues_path = issues_dir or (feature_dir / "issues")
    repo = repo.resolve()

    if not repo.is_dir():
        raise ValueError(f"repo não existe: {repo}")
    if not spec_file.is_file():
        check_result(checks, "spec:file", False, f"não encontrado: {spec_file}")
        spec_text = ""
    else:
        check_result(checks, "spec:file", True, str(spec_file))
        spec_text = spec_file.read_text(encoding="utf-8")

    if spec_text:
        headings = [m.strip() for m in re.findall(r"^##\s+(.+?)\s*$", spec_text, re.M)]
        lower_headings = {h.lower() for h in headings}
        missing = [
            s for s in REQUIRED_SECTIONS if s.lower() not in lower_headings
        ]
        check_result(
            checks,
            "spec:sections",
            not missing,
            "seções presentes" if not missing else "faltando: " + ", ".join(missing),
        )
        status_ok = bool(re.search(r"\*\*Status:\*\*\s*ready-for-agent", spec_text, re.I))
        check_result(checks, "spec:status", status_ok, "ready-for-agent" if status_ok else "status ausente/divergente")

    ticket_files = sorted(issues_path.glob("*.md")) if issues_path.is_dir() else []
    if not issues_path.is_dir():
        check_result(checks, "tickets:dir", False, f"diretório não encontrado: {issues_path}")
    elif not ticket_files:
        check_result(checks, "tickets:dir", False, f"nenhum ticket .md em {issues_path}")
    else:
        check_result(checks, "tickets:dir", True, f"{len(ticket_files)} ticket(s)")

    tickets: list[dict[str, Any]] = []
    for path in ticket_files:
        tickets.append(parse_ticket(path, path.read_text(encoding="utf-8"), checks))

    dup = [n for n in sorted({t["number"] for t in tickets if t["number"] is not None})
           if sum(1 for t in tickets if t["number"] == n) > 1]
    check_result(
        checks,
        "tickets:unique_numbers",
        not dup,
        "numeração única" if not dup else "duplicados: " + ", ".join(f"{n:02d}" for n in dup),
    )
    frontier = check_blockers(tickets, checks)

    all_text = spec_text + "\n" + "\n".join(
        t["path"].read_text(encoding="utf-8") for t in tickets
    )
    markers = sorted(set(m.upper() for m in OPEN_MARKER_RE.findall(all_text)))
    check_result(
        checks,
        "content:no_open_markers",
        not markers,
        "sem TBD/TODO" if not markers else "marcadores abertos: " + ", ".join(markers),
    )

    failed = [c for c in checks if not c["ok"]]
    return {
        "ok": not failed,
        "repo": str(repo),
        "feature_dir": str(feature_dir),
        "checks": checks,
        "failed": len(failed),
        "passed": len(checks) - len(failed),
        "tickets": len(tickets),
        "frontier": sorted(frontier),
    }


def render(result: dict[str, Any]) -> str:
    lines = [
        f"Output: {'PASS' if result['ok'] else 'FAIL'} | "
        f"checks {result['passed']}/{result['passed'] + result['failed']} | "
        f"tickets {result['tickets']} | frontier {', '.join(f'{n:02d}' for n in result['frontier']) or '—'}"
    ]
    for item in result["checks"]:
        mark = "ok" if item["ok"] else "FALHA"
        lines.append(f"[{mark}] {item['id']}: {item['detail']}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="raiz do repositório avaliado")
    parser.add_argument("--feature-dir", required=True, help="diretório com spec.md e issues/")
    parser.add_argument("--spec", default=None, help="caminho explícito da spec (default <feature-dir>/spec.md)")
    parser.add_argument("--issues-dir", default=None, help="diretório explícito dos tickets (default <feature-dir>/issues)")
    parser.add_argument("--json", action="store_true", help="saída JSON")
    args = parser.parse_args(argv)
    try:
        result = check_output(
            Path(args.repo),
            Path(args.feature_dir),
            spec_path=Path(args.spec) if args.spec else None,
            issues_dir=Path(args.issues_dir) if args.issues_dir else None,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else render(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
