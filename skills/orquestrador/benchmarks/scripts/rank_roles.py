#!/usr/bin/env python3
"""Seleção web por papel no universo opencode-go (skill orquestrador).

Uso:
  python3 rank_roles.py <candidates.json> [--role <papel>|all] [--top 10]
                         [--out-md arquivo] [--out-json arquivo]

Pesos por papel conforme PESQUISA-BENCHMARKS.md. Componentes sem fonte
coletada (ex.: GAIA, DeepResearch Bench, RefactorBench, SecCodePLT,
WebGen-Bench, A11yDetectBench) entram como n/d de coorte: aparecem na
cobertura e não penalizam diferencialmente. Gates idênticos aos do
ranking-planejador: alucinação relativa p75/p50, IFBench (se cobertura
do coorte >= 50%), penalidades 10%/15% por dado ausente.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

# metric -> peso (pesos da pesquisa; componentes externos n/d listados à parte)
ROLE_WEIGHTS: dict[str, dict[str, float]] = {
    "orquestrador": {
        "tau2_bench": 25, "automationbench": 20, "bfcl": 20,
        "ifbench": 15, "gdpval": 10, "aa_lcr": 10,
    },
    "pesquisador": {
        "browsecomp": 30, "simpleqa_verified": 15, "aa_lcr": 15,
        "hle_diamond": 15, "gpqa_diamond": 10, "aa_briefcase": 15,
    },
    "exec-1": {
        "frontiercode": 30, "terminalbench": 25, "swe_bench_pro": 20,
        "swe_bench_verified": 10, "aa_lcr": 15,
    },
    "exec-2": {
        "swe_bench_pro": 25, "frontiercode": 20, "terminalbench": 20,
        "aa_lcr": 10, "hle_diamond": 15, "ifbench": 10,
    },
    "exec-3": {
        "webdev_arena": 25, "artifacts_bench": 25, "osworld": 7.5,
        "screenspot_pro": 7.5, "ifbench": 10, "frontiercode": 10,
        "aa_briefcase": 15,
    },
    "qa": {
        "swt_bench": 30, "osworld": 25, "screenspot_pro": 10,
        "artifacts_bench": 10, "ifbench": 10, "terminalbench": 10,
        "aa_lcr": 5,
    },
}
# Mínimo de componentes ponderados presentes para entrar no ranking.
# exec-3/qa: primários externos têm cobertura quase zero no fleet atual,
# então 2 (os proxies AA) com marcação provisória ampla — ver relatório.
ROLE_MIN_PRESENT = {
    "orquestrador": 3, "pesquisador": 3, "exec-1": 3,
    "exec-2": 3, "exec-3": 2, "qa": 2,
}
# Componentes da pesquisa sem fonte coletada nesta execução (n/d de coorte).
ROLE_ND: dict[str, list[str]] = {
    "orquestrador": [],
    "pesquisador": ["DeepResearch Bench (RACE/FACT)", "GAIA"],
    "exec-1": [],
    "exec-2": ["RefactorBench", "SecCodePLT"],
    "exec-3": ["WebGen-Bench", "a11y-llm-eval (axe)"],
    "qa": ["A11yDetectBench", "WebArena"],
}
# Nota de mapeamento: pesos AA adicionados como proxy explícito onde o
# benchmark primário não tem fonte (ver PESQUISA-BENCHMARKS.md).

DEFAULTS: dict[str, Any] = {
    "min_context": 200_000,
    "min_ifbench": 50.0,
    "penalty_ifbench": 60.0,
    "penalty_factor": 0.9,
    "hallucination_percentile": 75.0,
    "hallucination_soft_percentile": 50.0,
    "penalty_missing_metric": 0.10,
    "penalty_missing_gate": 0.15,
    "ifbench_min_cohort_share": 0.5,
}

AGENT_FILES = {
    # canônico do repo de skills (os demais são symlinks para cá a partir de
    # ~/.config/opencode/agents/; o pesquisador vive na config isolada da sandbox)
    "orquestrador": "~/projects/opencode-skills/skills/orquestrador/agents/orquestrador.md",
    "pesquisador": "~/projects/opencode-skills/skills/orquestrador/agents/pesquisador.md",
    "exec-1": "~/projects/opencode-skills/skills/orquestrador/agents/exec-1.md",
    "exec-2": "~/projects/opencode-skills/skills/orquestrador/agents/exec-2.md",
    "exec-3": "~/projects/opencode-skills/skills/orquestrador/agents/exec-3.md",
    "qa": "~/projects/opencode-skills/skills/orquestrador/agents/qa.md",
}
# exec-2 hoje é openrouter; alias para o mesmo modelo base no opencode-go.
DEFAULT_ALIASES = {
    "exec-2": "opencode-go/deepseek-v4.1-flash",
}

LABELS = {
    "aa_lcr": "AA-LCR", "frontiercode": "Frontier", "terminalbench": "TermBench",
    "aa_briefcase": "Briefcase", "gdpval": "GDPval", "hle_diamond": "HLE-D",
    "gpqa_diamond": "GPQA-D", "tau2_bench": "Tau2", "automationbench": "AutomB",
    "livecodebench": "LiveCode", "browsecomp": "BrowseC", "simpleqa_verified": "SimpleQA-V",
    "swe_bench_pro": "SWE-Pro", "swe_bench_verified": "SWE-Ver",
    "webdev_arena": "WebDevAr", "bfcl": "BFCL", "artifacts_bench": "Artifacts",
    "osworld": "OSWorld", "screenspot_pro": "ScreenSpotP", "swt_bench": "SWT",
    "ifbench": "IFBench", "omniscience_hallucination": "aluc %",
}


def num(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fmt(v: Any) -> str:
    x = num(v)
    if x is None:
        return "n/d"
    return str(int(x)) if x == int(x) else f"{x:.1f}"


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    vals = sorted(values)
    if len(vals) == 1:
        return vals[0]
    k = (len(vals) - 1) * (p / 100.0)
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return vals[int(k)]
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


def blended(c: dict[str, Any]) -> float:
    pi, po = num(c.get("price_in")), num(c.get("price_out"))
    if pi is None or po is None:
        return math.inf
    return (3 * pi + po) / 4


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def parse_default(role: str) -> str | None:
    path = Path(AGENT_FILES[role]).expanduser()
    if not path.exists():
        return None
    m = re.search(r"^\s*model:\s*(.+?)\s*$", path.read_text(encoding="utf-8"), re.M)
    return m.group(1).strip().strip("\"'") if m else None


def compute(data: dict[str, Any], role: str, top: int) -> dict[str, Any]:
    weights = ROLE_WEIGHTS[role]
    cfg = dict(DEFAULTS)
    gated = ("omniscience_hallucination", "ifbench")
    cands: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    insufficient: list[dict[str, Any]] = []

    pre: list[dict[str, Any]] = []
    for raw in data.get("candidates") or []:
        c = dict(raw)
        scores = c.get("scores") or {}
        c["_w"] = {k: num(scores.get(k)) for k in weights}
        c["_g"] = {k: num(scores.get(k)) for k in gated}
        c["_reasons"] = []
        ctx = num(c.get("context"))
        if ctx is not None and ctx < cfg["min_context"]:
            c["_reasons"].append(f"contexto {ctx:g} < {cfg['min_context']:g}")
        if c["_reasons"]:
            excluded.append(c)
            continue
        present = sum(v is not None for v in c["_w"].values())
        if present < ROLE_MIN_PRESENT.get(role, math.ceil(len(weights) / 2)):
            c["_reasons"].append(f"dados insuficientes ({present}/{len(weights)} ponderados)")
            insufficient.append(c)
            continue
        pre.append(c)

    # IFBench gate só com cobertura de coorte relevante.
    ifb_present = sum(1 for c in pre if c["_g"]["ifbench"] is not None)
    ifb_active = bool(pre) and ifb_present >= max(1, math.ceil(cfg["ifbench_min_cohort_share"] * len(pre)))
    active_gates = gated if ifb_active else ("omniscience_hallucination",)
    if ifb_active:
        kept = []
        for c in pre:
            v = c["_g"]["ifbench"]
            if v is not None and v < cfg["min_ifbench"]:
                c["_reasons"].append(f"IFBench {v:g} < {cfg['min_ifbench']:g}")
                excluded.append(c)
            else:
                kept.append(c)
        pre = kept

    hall = [c["_g"]["omniscience_hallucination"] for c in pre if c["_g"]["omniscience_hallucination"] is not None]
    p75 = percentile(hall, cfg["hallucination_percentile"]) if len(hall) >= 4 else None
    p50 = percentile(hall, cfg["hallucination_soft_percentile"]) if len(hall) >= 4 else None

    eligible: list[dict[str, Any]] = []
    for c in pre:
        soft = False
        h = c["_g"]["omniscience_hallucination"]
        if h is not None and p75 is not None:
            if h > p75:
                c["_reasons"].append(f"alucinação {h:.1f}% > p75 ({p75:.1f}%)")
                excluded.append(c)
                continue
            if p50 is not None and h > p50:
                soft = True
        v = c["_g"]["ifbench"]
        if ifb_active and v is not None and v < cfg["penalty_ifbench"]:
            soft = True
        c["_soft"] = soft
        eligible.append(c)

    ranges: dict[str, tuple[float, float]] = {}
    for metric in weights:
        vals = [c["_w"][metric] for c in eligible if c["_w"][metric] is not None]
        if vals:
            ranges[metric] = (min(vals), max(vals))

    total_metrics = len(weights) + len(active_gates)
    for c in eligible:
        wsum = wpres = 0.0
        for metric, w in weights.items():
            v = c["_w"][metric]
            if v is None:
                continue
            lo, hi = ranges[metric]
            wsum += (100.0 if hi == lo else (v - lo) / (hi - lo) * 100.0) * w
            wpres += w
        base = wsum / wpres if wpres else 0.0
        missing_w = [m for m in weights if c["_w"][m] is None]
        missing_g = [m for m in active_gates if c["_g"][m] is None]
        factor = 1.0
        factor *= (1 - cfg["penalty_missing_metric"]) ** len(missing_w)
        factor *= (1 - cfg["penalty_missing_gate"]) ** len(missing_g)
        if c["_soft"]:
            factor *= cfg["penalty_factor"]
        c["_missing_w"], c["_missing_g"] = missing_w, missing_g
        c["_coverage"] = total_metrics - len(missing_w) - len(missing_g)
        c["_score"] = round(base * factor, 1)

    # Ordenação: score; faixa de 2 pontos desempatada por contexto/custo.
    by_score = sorted(eligible, key=lambda c: (-c["_score"], str(c.get("id", ""))))
    ordered_groups: list[list[dict[str, Any]]] = []
    group: list[dict[str, Any]] = []
    anchor: float | None = None
    for c in by_score:
        if group and anchor is not None and anchor - c["_score"] > 2.0:
            ordered_groups.append(group)
            group = []
        if not group:
            anchor = c["_score"]
        group.append(c)
    if group:
        ordered_groups.append(group)
    ordered: list[dict[str, Any]] = []
    for g in ordered_groups:
        ordered.extend(sorted(g, key=lambda c: (-(num(c.get("context")) or -1), blended(c), -c["_score"], str(c.get("id", "")))))

    # Ordem final = score (com bandas de empate acima). Cobertura abaixo do
    # mínimo só marca provisório — não promove score baixo ao Top 3.
    min_cov = total_metrics - 1
    final = ordered
    for i, c in enumerate(final, 1):
        c["_rank"] = i
        c["_provisional"] = c["_coverage"] < min_cov

    default_raw = parse_default(role)
    default_base = (default_raw or "").split("#")[0]
    alias_base = DEFAULT_ALIASES.get(role)
    default_info: dict[str, Any] = {"default": default_raw}
    match = None
    for c in final:
        base = c.get("base_id") or str(c.get("id", "")).split("#")[0]
        if base == default_base or (alias_base and base == alias_base):
            match = c
            break
    if match is None and default_base:
        # fallback: nome normalizado do default (sem provider/esforço)
        slug = default_base.split("/", 1)[-1]
        slug = re.sub(r"-\d{3,4}$", "", slug)
        target = norm(slug.replace("-", " "))
        for c in final:
            if norm(str(c.get("name", ""))) == target or norm(str(c.get("base_id", "")).split("/", 1)[-1].replace("-", " ")) == target:
                match = c
                break
    if match is not None:
        default_info.update({
            "candidate_id": match.get("id"), "rank": match.get("_rank"),
            "score": match.get("_score"), "eligible": True,
            "variant_diff": match.get("id") != default_raw,
            "via_alias": bool(alias_base and (match.get("base_id") == alias_base != default_base)),
        })
    else:
        hit = next((c for c in excluded + insufficient
                    if (c.get("base_id") or "") == default_base or (alias_base and c.get("base_id") == alias_base)), None)
        default_info.update({"eligible": False, "candidate_id": hit.get("id") if hit else None,
                             "reasons": hit.get("_reasons", []) if hit else ["default sem correspondência no universo opencode-go elegível"]})

    return {
        "role": role, "weights": weights, "nd_components": ROLE_ND.get(role, []),
        "eligible_total": len(eligible), "ranked": final[:top], "all_ranked": final,
        "excluded": excluded, "insufficient": insufficient,
        "default_comparison": default_info, "total_metrics": total_metrics,
        "min_coverage_top3": min_cov, "ifbench_active": ifb_active,
        "p75": p75, "p50": p50,
        "as_of": data.get("as_of"), "collected_at": data.get("collected_at"),
    }


def clean(c: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in c.items() if not k.startswith("_")} | {
        "_score": c.get("_score"), "_rank": c.get("_rank"),
        "_coverage": c.get("_coverage"), "_provisional": c.get("_provisional"),
        "_missing_w": c.get("_missing_w"), "_missing_g": c.get("_missing_g"), "_soft": c.get("_soft"),
    }


def render(result: dict[str, Any], data: dict[str, Any]) -> str:
    role = result["role"]
    weights = result["weights"]
    total = result["total_metrics"]
    lines = [f"## {role}", ""]
    lines.append(f"- as_of: {result.get('as_of')} | coletado: {result.get('collected_at')} | elegíveis: {result['eligible_total']} | cobertura: {total} componentes (provisório se < {result['min_coverage_top3']}/{total})")
    lines.append(f"- pesos: " + ", ".join(f"{LABELS.get(m, m)}={w:g}" for m, w in weights.items()))
    if result["nd_components"]:
        lines.append(f"- componentes sem fonte nesta execução (n/d de coorte): {', '.join(result['nd_components'])}")
    lines.append(f"- gate alucinação: " + (f"relativo p75={result['p75']:.1f}% / p50={result['p50']:.1f}%" if result["p75"] is not None else "desativado (<4 notas)") + f" | IFBench ativo: {result['ifbench_active']}")
    d = result["default_comparison"]
    if d.get("eligible"):
        extra = " (via alias de base: mesmo modelo, provider atual difere)" if d.get("via_alias") else (" (variante do candidato difere do default)" if d.get("variant_diff") else "")
        lines.append(f"- default atual: `{d['default']}` -> candidato `{d['candidate_id']}` rank #{d['rank']} score {d['score']:.1f}{extra}")
    else:
        lines.append(f"- default atual: `{d.get('default')}` -> fora/fora do elegível" + (f" ({'; '.join(d.get('reasons') or [])})" if d.get("reasons") else ""))
    lines.append("")
    head = "| # | Modelo | Score | " + " | ".join(LABELS.get(m, m) for m in weights) + " | Aluc% | Cob | Ctx | US$ in/out | Obs |"
    lines.append(head)
    lines.append("|---:|---|---:|" + "---:|" * len(weights) + "---:|---:|---:|---:|---|")
    for c in result["ranked"]:
        scores = c.get("scores") or {}
        obs: list[str] = []
        if c.get("notes"):
            obs.append(str(c["notes"]))
        missing = (c.get("_missing_w") or []) + (c.get("_missing_g") or [])
        if missing:
            obs.append("sem dado: " + ", ".join(LABELS.get(m, m) for m in missing))
        if c.get("_provisional"):
            obs.append(f"provisório (<{result['min_coverage_top3']}/{total})")
        if c.get("_soft"):
            obs.append("penalidade suave (aluc/IFBench)")
        price = f"{fmt(c.get('price_in'))}/{fmt(c.get('price_out'))}"
        ctx = int(num(c.get("context")) or 0) or "n/d"
        cells = " | ".join(fmt(scores.get(m)) for m in weights)
        lines.append(
            f"| {c['_rank']} | `{c.get('id')}` | {c['_score']:.1f} | {cells} | "
            f"{fmt(scores.get('omniscience_hallucination'))} | {c['_coverage']}/{total} | {ctx} | {price} | {'; '.join(obs) or '—'} |"
        )
    flagged = result["excluded"] + result["insufficient"]
    if flagged:
        lines.append("")
        lines.append(f"### {role} — eliminados/insuficientes ({len(flagged)})")
        lines.append("| Modelo | Motivo |")
        lines.append("|---|---|")
        for c in flagged:
            lines.append(f"| `{c.get('id')}` | {'; '.join(c.get('_reasons', []))} |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    ap.add_argument("--role", default="all", help="papel ou 'all'")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--out-md")
    ap.add_argument("--out-json")
    args = ap.parse_args(argv)

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    roles = list(ROLE_WEIGHTS) if args.role == "all" else [args.role]
    results = [compute(data, r, max(1, args.top)) for r in roles]

    header = [
        "# Seleção web de modelos por papel — universo opencode-go",
        "",
        f"- as_of: {data.get('as_of')} | coletado (UTC): {data.get('collected_at')}",
        f"- universo: opencode-go (catálogo: {(data.get('sources') or {}).get('catalog', {}).get('models', 'n/d')} modelos) | candidatos: {len(data.get('candidates') or [])}",
        "- fontes AA com falha: " + ("; ".join(f"{s['metric']} ({s.get('error')})" for s in ((data.get("sources") or {}).get("aa") or []) if not s.get("ok")) or "nenhuma"),
        "- fontes llm-stats com falha: " + ("; ".join(f"{s['metric']} ({s.get('error') or '0 linhas'})" for s in ((data.get("sources") or {}).get("llm_stats") or []) if not s.get("ok")) or "nenhuma"),
        "- sem fonte coletada nesta execução (n/d de coorte por papel na seção): GAIA, DeepResearch Bench, RefactorBench, SecCodePLT, WebGen-Bench, A11yDetectBench, WebArena.",
        "- proxies AA explícitos onde o primário não tem fonte: pesquisador +HLE/GPQA/Briefcase; exec-3 +FrontierCode/Briefcase; qa +TerminalBench/AA-LCR; exec-2 +HLE/IFBench. LiveCodeBench-AA não tem os releases atuais do fleet (n/d de coorte) e saiu dos pesos.",
        "- nenhum default alterado; promoção exige mini-benchmark (MINI-BENCHMARK.md).",
        "",
    ]
    md = "\n".join(header) + "\n" + "\n".join(render(r, data) for r in results)
    print(md)
    if args.out_md:
        Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_md).write_text(md, encoding="utf-8")
    if args.out_json:
        payload = {
            "as_of": data.get("as_of"), "collected_at": data.get("collected_at"),
            "roles": {
                r["role"]: {
                    "weights": r["weights"], "nd_components": r["nd_components"],
                    "eligible_total": r["eligible_total"],
                    "default_comparison": r["default_comparison"],
                    "ranked": [clean(c) for c in r["all_ranked"]],
                    "excluded": [{"id": c.get("id"), "base_id": c.get("base_id"), "reasons": c.get("_reasons")} for c in r["excluded"] + r["insufficient"]],
                } for r in results
            },
        }
        Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_json).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
