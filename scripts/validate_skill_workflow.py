#!/usr/bin/env python3
"""Contrôle : chaque SKILL.md contient une section `## Workflow` avec une checklist.

Règle (skill `skill-authoring`, HOM-512) :
  - un titre de niveau 2 exactement `## Workflow`, hors bloc de code ;
  - dans cette section (jusqu'au prochain titre `## `), au moins une ligne
    `- Step N: <action>` (sans case à cocher : les cases `- [ ]` sont réservées à `## Critères de complétion`) (N entier, suffixe lettre autorisé : `Step 6b`).

Usage : validate_skill_workflow.py [--strict] [SKILL.md | dossier-de-skill ...]
  Sans argument : toutes les skills de plugins/*/skills/*.
  Par défaut (mode informatif) : liste les écarts, code de sortie 0.
  --strict : code de sortie 1 si une skill est non conforme.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADING = re.compile(r"^##\s+Workflow\s*$")
ANY_H2 = re.compile(r"^##\s+\S")
STEP = re.compile(r"^\s*- Step \d+[a-z]?: \S")
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})")


def check(text: str) -> str | None:
    """Retourne None si la skill est conforme, sinon la cause de l'écart."""
    fence: str | None = None  # marqueur du bloc de code ouvert (caractère * longueur)
    in_section = False
    found_heading = False
    steps = 0
    for line in text.splitlines():
        m = FENCE.match(line)
        if m:
            marker = m.group(2)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and line.strip() == marker:
                fence = None
            continue
        if fence is None:
            if HEADING.match(line):
                found_heading = in_section = True
                continue
            if in_section and ANY_H2.match(line):
                in_section = False
        if in_section and STEP.match(line):
            steps += 1
    if not found_heading:
        return "section `## Workflow` absente"
    if steps == 0:
        return "section `## Workflow` sans étape `- Step N: …`"
    return None


def skill_files(args: list[str]) -> list[Path]:
    if not args:
        return sorted((ROOT / "plugins").glob("*/skills/*/SKILL.md"))
    files = []
    for a in args:
        p = Path(a)
        files.append(p / "SKILL.md" if p.is_dir() else p)
    return files


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    files = skill_files([a for a in argv if a != "--strict"])
    bad = []
    for f in files:
        cause = check(f.read_text(encoding="utf-8"))
        if cause:
            bad.append((f, cause))
    for f, cause in bad:
        try:
            shown = f.resolve().relative_to(ROOT)
        except ValueError:
            shown = f
        print(f"{'FAIL' if strict else 'WARN'}  {shown} : {cause}")
    print("-" * 40)
    print(f"Skill workflow : {len(files) - len(bad)} conformes, {len(bad)} à corriger ({len(files)} skills).")
    if bad and strict:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
