#!/usr/bin/env python3
"""Sensor `openspec-valide` — applique le bloc `checks` de `core/sensors/sensors/openspec-valide.md`.

Valide, par parsing statique, chaque change OpenSpec actif (`openspec/changes/<change>/`, hors `archive/`) :
fichiers du change, tâches, structure des deltas, `SHALL` / `MUST`, `#### Scenario:`, renvoi `BA-…`, et
cohérence des requirements `ADDED` / `MODIFIED` / `REMOVED` / `RENAMED` avec les specs vivantes.
Exécution seule : `python3 core/scripts/sensors/openspec_valide.py --root <projet> [--path <fichier>...] [--format json]`
(advisory : code retour 0 ; `--strict` renvoie 1 en cas d'écart ou de ⛔, usage CI).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import Result, code_mask, strip_comments, strip_front_matter  # noqa: E402
from sensorlib.context import Ctx, BA_RE, no_scope, res  # noqa: E402

ID = "openspec-valide"

CHANGES = "openspec/changes"
LIVING = "openspec/specs"
REQUIRED_FILES = ("proposal.md", "design.md", "tasks.md")

_OP = re.compile(r"^##\s+(ADDED|MODIFIED|REMOVED|RENAMED)\s+Requirements\s*$")
_REQ = re.compile(r"^###\s+Requirement:\s*(.+?)\s*$")
_SCENARIO = re.compile(r"^####\s+Scenario:\s*\S")
_SHALL = re.compile(r"\b(?:SHALL|MUST)\b")
_TASK = re.compile(r"^\s*[-*]\s+\[[ xX]\]\s+\S")
_RENAME = re.compile(r"\b(FROM|TO)\s*:\s*`?\s*###\s*Requirement:\s*(.+?)\s*`?\s*$")
_H2 = re.compile(r"^##\s+\S")


def _key(name: str) -> str:
    return " ".join(name.split()).casefold()


class Block:
    """Requirement d'un delta : opération, nom, ligne de titre, lignes du corps (hors code)."""

    def __init__(self, op: str, name: str, line: int) -> None:
        self.op, self.name, self.line = op, name, line
        self.lines: list[str] = []


class Delta:
    """Sections d'opérations, requirements et renommages d'un delta de spec."""

    def __init__(self) -> None:
        self.ops: set[str] = set()
        self.blocks: list[Block] = []
        self.renames: list[tuple[str, str, int]] = []  # (FROM|TO, nom, ligne)


def _clean(text: str) -> tuple[list[str], list[bool]]:
    lines = strip_comments(strip_front_matter(text)).splitlines()
    return lines, code_mask(lines)


def parse_delta(text: str) -> Delta:
    """Sections d'opérations et blocs `### Requirement:` d'un delta de spec (code et commentaires ignorés)."""
    lines, mask = _clean(text)
    delta, op, cur = Delta(), None, None
    for i, line in enumerate(lines, 1):
        if mask[i - 1]:
            continue  # bloc de code clôturé : ni structure ni mots-clés
        m = _OP.match(line)
        if m:
            op, cur = m.group(1), None
            delta.ops.add(op)
            continue
        if _H2.match(line):
            op, cur = None, None
            continue
        r = _REQ.match(line)
        if r and op in ("ADDED", "MODIFIED", "REMOVED"):
            cur = Block(op, r.group(1), i)
            delta.blocks.append(cur)
            continue
        if op == "RENAMED":
            rn = _RENAME.search(line)
            if rn:
                delta.renames.append((rn.group(1), rn.group(2), i))
        if cur is not None:
            cur.lines.append(line)
    return delta


def living_names(text: str) -> set[str]:
    lines, mask = _clean(text)
    out = set()
    for i, line in enumerate(lines):
        if not mask[i]:
            m = _REQ.match(line)
            if m:
                out.add(_key(m.group(1)))
    return out


def change_ids(targets: list[str]) -> list[str]:
    """Identifiants des changes actifs désignés par les fichiers du périmètre (hors `archive/`)."""
    ids = set()
    for rel in targets:
        parts = rel.split("/")
        if len(parts) >= 4 and "/".join(parts[:2]) == CHANGES and parts[2] != "archive":
            ids.add(parts[2])
    return sorted(ids)


def check_change(ctx: Ctx, change: str) -> list[str]:
    gaps: list[str] = []
    base = f"{CHANGES}/{change}"
    for name in REQUIRED_FILES:
        rel = f"{base}/{name}"
        if not ctx.exists(rel):
            gaps.append(f"{rel} : fichier absent")
        elif not ctx.text(rel).strip():
            gaps.append(f"{rel} : fichier vide")
    tasks = f"{base}/tasks.md"
    if ctx.exists(tasks):
        lines, mask = _clean(ctx.text(tasks))
        if not any(_TASK.match(ln) for ln, m in zip(lines, mask) if not m):
            gaps.append(f"{tasks} : aucune tâche (`- [ ] …`)")
    specs_dir = ctx.root / base / "specs"
    specs = sorted(p for p in specs_dir.glob("*/spec.md") if p.is_file()) if specs_dir.is_dir() else []
    if not specs:
        gaps.append(f"{base}/specs/<capacité>/spec.md : aucun delta de spec")
    for path in specs:
        rel = path.relative_to(ctx.root).as_posix()
        capacity = path.parent.name
        gaps += check_delta(ctx, rel, capacity)
    return gaps


def check_delta(ctx: Ctx, rel: str, capacity: str) -> list[str]:
    gaps: list[str] = []
    delta = parse_delta(ctx.text(rel))
    if not delta.ops:
        gaps.append(f"{rel} : aucune section ADDED / MODIFIED / REMOVED / RENAMED Requirements")
    seen: set[tuple[str, str]] = set()
    for b in delta.blocks:
        ident = (b.op, _key(b.name))
        if ident in seen:
            gaps.append(f"{rel}:{b.line} : requirement « {b.name} » en double dans {b.op}")
        seen.add(ident)
        if b.op == "REMOVED":
            continue
        body = [ln for ln in b.lines]
        text = "\n".join(body)
        where = f"{rel}:{b.line} : requirement « {b.name} »"
        if not _SHALL.search(text):
            gaps.append(f"{where} : ni SHALL ni MUST")
        if not any(_SCENARIO.match(ln) for ln in body):
            gaps.append(f"{where} : aucun `#### Scenario:`")
        if not BA_RE.search(text):
            gaps.append(f"{where} : aucun renvoi `BA-…`")
    gaps += check_living(ctx, rel, capacity, delta)
    return gaps


def check_living(ctx: Ctx, rel: str, capacity: str, delta: Delta) -> list[str]:
    gaps: list[str] = []
    living_rel = f"{LIVING}/{capacity}/spec.md"
    living = living_names(ctx.text(living_rel)) if ctx.exists(living_rel) else None

    def absent(op: str, name: str, line: int) -> None:
        if living is None:
            gaps.append(f"{rel}:{line} : {op} « {name} » mais la spec vivante {living_rel} n'existe pas")
        elif _key(name) not in living:
            gaps.append(f"{rel}:{line} : {op} « {name} » absent de {living_rel}")

    for b in delta.blocks:
        if b.op in ("MODIFIED", "REMOVED"):
            absent(b.op, b.name, b.line)
        elif b.op == "ADDED" and living is not None and _key(b.name) in living:
            gaps.append(f"{rel}:{b.line} : ADDED « {b.name} » existe déjà dans {living_rel}")
    for kind, name, line in delta.renames:
        if kind == "FROM":
            absent("RENAMED FROM", name, line)
        elif living is not None and _key(name) in living:
            gaps.append(f"{rel}:{line} : RENAMED TO « {name} » existe déjà dans {living_rel}")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    changes = change_ids(ctx.targets)
    if not changes:
        return no_scope(ID, f"{CHANGES}/<change>/**/*.md hors archive/")
    return [
        res(ID, f"{CHANGES}/{c}", check_change(ctx, c), "change conforme", "écart de structure ou de cohérence")
        for c in changes
    ]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
