#!/usr/bin/env python3
"""Sensor `adr-service-sections` : applique `homelab/sensors/sensors/adr-service-sections.md`.

Contrôle la forme d'une ADR de service du répertoire d'architecture du Homelab : front matter normalisé,
statut unique en anglais, sections obligatoires non vides, numéro unique dans le dossier du service,
réciprocité `supersedes` / `superseded_by`. Parsing **statique** (SG-4), aucune valeur secrète lue.

Au balayage de gate, seules les ADR qui portent un front matter (modèle standard) sont contrôlées : les ADR
antérieures au modèle sont ignorées. Un fichier désigné (`--path`, hook) est toujours contrôlé.

Exécution seule : `python3 homelab/scripts/sensors/adr_service_sections.py --root <projet> [--path <fichier>...] [--format json]`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import Result  # noqa: E402
from sensorlib.context import Ctx, no_scope, res  # noqa: E402

ID = "adr-service-sections"
KEYS = ["auteurs", "parties_prenantes", "accepte_par", "accepte_le", "supersedes", "superseded_by"]
STATUSES = {"Proposed", "Accepted", "Rejected", "Superseded", "Deprecated"}
SECTIONS = ["Status", "Date de création", "Contexte", "Critères de décision", "Décision", "Conséquences",
            "Alternatives étudiées", "Notes d'implémentation", "Références"]
NAME_RE = re.compile(r"^(\d{4})-[a-z0-9][a-z0-9-]*\.md$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_RE = re.compile(r"^[a-z0-9-]+$")
SECRET_PATTERNS = [
    ("mot de passe, jeton ou clé affecté", re.compile(r"(?i)(?:\b[a-z0-9_]*(?:secret|password|passwd|token)|\bapi[_-]?key|\bmot de passe)\b[\"'`]?\s*[:=]\s*[\"'`]?(?!\s|<|\$|\{|_FILE|vault:)[^\s\"'`]{6,}")),
    ("identifiants dans une URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/@]{3,}@")),
    ("jeton GitHub", re.compile(r"\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}")),
    ("clé privée", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("identifiant AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
]


def split_front(text: str) -> tuple[dict[str, str] | None, str]:
    """Front matter `clé: valeur` (texte brut) et corps ; `None` si le fichier ne commence pas par `---`."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            fm: dict[str, str] = {}
            for ln in lines[1:i]:
                key, sep, val = ln.partition(":")
                if sep:
                    fm[key.strip()] = val.strip().strip('"').strip("'")
            return fm, "\n".join(lines[i + 1:])
    return None, text


def sections(body: str) -> dict[str, str]:
    out: dict[str, list[str]] = {}
    cur = None
    for ln in body.split("\n"):
        m = re.match(r"^## (.+?)\s*$", ln)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def refs(value: str) -> list[str]:
    return [r.strip() for r in value.split(",") if r.strip()]


def decisions_root(path: Path) -> Path | None:
    """Racine `.../architecture/decisions` du fichier, ou None s'il n'est pas dans ce répertoire."""
    parts = path.resolve().parts
    for i in range(len(parts) - 2):
        if parts[i] == "architecture" and parts[i + 1] == "decisions":
            return Path(*parts[: i + 2])
    return None


def check_location(path: Path) -> list[str]:
    base = decisions_root(path)
    if base is None:
        return ["emplacement : fichier hors de `architecture/decisions/`"]
    rest = path.resolve().relative_to(base).parts
    if len(rest) != 3:
        return ["emplacement : attendu `architecture/decisions/<domaine>/<service>/NNNN-slug.md`"]
    return [f"emplacement : `{name}` hors de `[a-z0-9-]+`" for name in rest[:2] if not SLUG_RE.match(name.lower()) or name != name.lower()]


def check_secrets(text: str) -> list[str]:
    """Emplacement et type seulement, jamais la valeur détectée."""
    gaps = []
    for n, line in enumerate(text.split("\n"), 1):
        for label, rx in SECRET_PATTERNS:
            if rx.search(line):
                gaps.append(f"secret possible ligne {n} : {label} (valeur non affichée)")
    return gaps


def check_one(root: Path, rel: str, text: str) -> list[str]:
    gaps: list[str] = check_location(root / rel) + check_secrets(text)
    path = (root / rel)
    fm, body = split_front(text)
    if fm is None:
        return gaps + ["front matter absent en tête de fichier"]
    for key in KEYS:
        if key not in fm:
            gaps.append(f"front matter : clé `{key}` absente")
    sec = sections(body)
    for name in SECTIONS:
        if name not in sec:
            gaps.append(f"section `## {name}` absente")
        elif not sec[name]:
            gaps.append(f"section `## {name}` vide")
    status = sec.get("Status", "")
    if status and status not in STATUSES:
        gaps.append(f"Status : `{status}` invalide (une valeur parmi {', '.join(sorted(STATUSES))})")
    date = sec.get("Date de création", "")
    if date and not DATE_RE.match(date):
        gaps.append(f"Date de création : `{date}` hors format YYYY-MM-DD")
    m = NAME_RE.match(path.name)
    if not m:
        gaps.append("nom de fichier : attendu NNNN-slug.md (slug en minuscules, sans accent)")
    else:
        twins = [p.name for p in path.parent.glob(f"{m.group(1)}-*.md") if p.name != path.name]
        if twins:
            gaps.append(f"numéro {m.group(1)} déjà porté dans ce dossier de service : {', '.join(sorted(twins))}")
    gaps += check_links(path, fm, status)
    return gaps


def check_links(path: Path, fm: dict[str, str], status: str) -> list[str]:
    gaps: list[str] = []
    for key, back in (("supersedes", "superseded_by"), ("superseded_by", "supersedes")):
        for ref in refs(fm.get(key, "")):
            target = (path.parent / ref).resolve()
            base = decisions_root(path)
            if base is None or base not in target.parents:
                gaps.append(f"{key} : cible hors de `architecture/decisions/` ({ref}), non lue")
                continue
            if not target.is_file():
                gaps.append(f"{key} : cible introuvable ({ref})")
                continue
            tfm, _ = split_front(target.read_text(encoding="utf-8"))
            if tfm is None:
                continue  # ADR antérieure au modèle : réciprocité non contrôlée
            back_refs = [(target.parent / r).resolve() for r in refs(tfm.get(back, ""))]
            if path.resolve() not in back_refs:
                gaps.append(f"{key} : {ref} ne cite pas cette ADR dans `{back}`")
    if fm.get("superseded_by") and status and status != "Superseded":
        gaps.append("superseded_by renseigné : Status `Superseded` attendu")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    results: list[Result] = []
    for rel in ctx.targets:
        text = ctx.text(rel)
        if not ctx.explicit and not text.startswith("---"):
            continue
        results.append(res(ID, rel, check_one(ctx.root, rel, text), "ADR de service conforme",
                           "ADR de service non conforme"))
    return results or no_scope(ID, "aucune ADR de service au modèle dans le périmètre")


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
