#!/usr/bin/env python3
"""Smoke tests do check determinístico do output do Planejador."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = load_module("planner_output_checker", "check_planner_output.py")

VALID_SPEC = """# Feature Demo

**Status:** ready-for-agent

## Problem Statement
Problema real.

## Solution
Solução decidida.

## User Stories
1. Como usuário, quero demo.

## Implementation Decisions
Decisão de arquitetura.

## Testing Decisions
Teste observa a seam `POST /demo`.

## Out of Scope
Nada além do demo.
"""

VALID_TICKET = """# {num}: Demo {num}

**Parent:** .scratch/demo/spec.md
**What to build:** Comportamento observável do demo.
**Demo path:** Chamar a seam e ver resposta.
**Blocked by:** {blocked}
**Seams:** `POST /demo`
**TDD plan:** Teste vermelho na seam, implementação mínima.
**Scope out:** Nada fora da seam.
**Budget:** Se bloquear, devolver pergunta objetiva.
**Status:** ready-for-agent

- [ ] POST /demo retorna 200 com payload esperado no commit base
"""


def make_fixture(root: Path) -> Path:
    feature = root / ".scratch" / "demo"
    issues = feature / "issues"
    issues.mkdir(parents=True)
    (feature / "spec.md").write_text(VALID_SPEC, encoding="utf-8")
    (issues / "01-demo.md").write_text(
        VALID_TICKET.format(num="01", blocked="None (can start immediately)"),
        encoding="utf-8",
    )
    (issues / "02-demo-next.md").write_text(
        VALID_TICKET.format(num="02", blocked="01"),
        encoding="utf-8",
    )
    return feature


class PlannerOutputCheckerTests(unittest.TestCase):
    def test_valid_output_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature = make_fixture(root)
            result = checker.check_output(root, feature)
            self.assertTrue(result["ok"], checker.render(result))
            self.assertEqual(result["tickets"], 2)
            self.assertEqual(result["frontier"], [1])

    def test_invalid_output_reports_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature = root / ".scratch" / "demo"
            issues = feature / "issues"
            issues.mkdir(parents=True)
            (feature / "spec.md").write_text(
                VALID_SPEC.replace("## Testing Decisions", "## Outra Coisa"),
                encoding="utf-8",
            )
            (issues / "03-bad.md").write_text(
                """# 03: Bad

**Parent:** .scratch/demo/spec.md
**What to build:** algo
**Blocked by:** 04
**Seams:** `POST /demo`
**TDD plan:** teste
**Scope out:** nada
**Budget:** nada
**Status:** ready-for-agent
""",
                encoding="utf-8",
            )
            result = checker.check_output(root, feature)
            self.assertFalse(result["ok"])
            failed_ids = {c["id"] for c in result["checks"] if not c["ok"]}
            self.assertIn("spec:sections", failed_ids)
            self.assertIn("ticket:03-bad.md:fields", failed_ids)
            self.assertIn("ticket:03-bad.md:acceptance", failed_ids)
            self.assertIn("tickets:blockers", failed_ids)
            output = checker.render(result)
            self.assertIn("Output: FAIL", output)
            self.assertIn("Demo path", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
