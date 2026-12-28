#!/usr/bin/env python3
"""Sensor `plaintext-secret` — applique `homelab/sensors/sensors/plaintext-secret.md`.

Détecte des **motifs de secret en clair** (mot de passe / token / clé API / clé privée)
dans un livrable compose ou Terraform, et dans une ADR de service (Markdown, blocs de code et tableaux
compris). **Ne lit, ne recopie ni n'affiche JAMAIS la valeur** :
le signal porte l'emplacement (fichier:ligne + clé) et le type de motif, jamais le contenu.

Exceptions tolérées : convention `*_FILE`, référence `${...}`, `vault:*`, `/run/secrets/*`.
Parsing **statique** par motif (SG-4), jamais de résolution de secret.

Exécution seule : `python3 homelab/scripts/sensors/plaintext_secret.py --root <projet> [--path <fichier>...]`
(advisory par défaut ; bloquant sur `security-patch` / `new-stack` — résolu par le dispatcher).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import Result  # noqa: E402
from sensorlib.context import Ctx, no_scope, res  # noqa: E402
from sensorlib.secrets import ADR_PATTERNS, DURATION, MAX_CHARS, SECRET_NAME, TOO_LONG, normalize  # noqa: E402

ID = "plaintext-secret"

# Motifs de secret en clair : capturent la CLÉ, jamais la valeur (le groupe de valeur n'est pas restitué).
# Le préfixe optionnel `\w*[_.-]?` capte les clés composées (DB_PASSWORD, MYSQL_TOKEN, …).
_PATTERNS = [
    re.compile(r"(?i)(?:^|[^\w])(\w*(?:password|passwd|pwd))\s*[:=]\s*['\"]?[^\s'\"$]{6,}"),
    re.compile(r"(?i)(?:^|[^\w])(\w*(?:token|api[_-]?key|secret|access[_-]?key))\s*[:=]\s*['\"]?[A-Za-z0-9/_+.-]{12,}"),
    re.compile(r"(-----BEGIN [A-Z ]*PRIVATE KEY-----)"),
]
# Exceptions : la ligne porte une référence indirecte (jamais une valeur en clair).
_EXCEPT = re.compile(r"(_FILE\b|\$\{[^}]+\}|\bvault:|/run/secrets/)")
_KEY = re.compile(r"(?i)(\w*(?:password|passwd|pwd|token|api[_-]?key|secret|access[_-]?key))\b")


# Tableaux d'une ADR. Valeurs admises pour un paramètre au nom de secret, en plus d'une clé de coffre déclarée,
# d'une référence et d'une durée.
_WORDS = {"oidc", "local", "forwardauth", "none", "aucun", "oui", "non", "généré", "refusés", "à renseigner", "true", "false"}
_REFERENCE = re.compile(r"\$\{[A-Za-z_]\w*\}|\$[A-Z_][A-Z0-9_]*|<[^<>]*>|vault:\S+|/run/secrets/\S+")
_SEPARATOR = re.compile(r"\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*")
_CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])")
_STRICT = "valeur non admise pour un paramètre au nom de secret"


def _vault_names(root: Path) -> set[str]:
    """Noms de clés de la liste `vault` des `parametres.json` en cours. Illisible : aucun nom, donc aucune exemption."""
    names: set[str] = set()
    for path in root.glob(".a-valider/*/*/parametres.json"):
        try:
            vault = json.loads(path.read_text(encoding="utf-8"))["vault"]
            names |= {e["nom"] for group in ("secrets", "variables") for e in vault.get(group, [])}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return names


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _plain(text: str) -> str:
    return text.replace("*", "").replace("`", "").strip()


def _tables(lines: list[str]) -> dict[int, list[str] | None]:
    """Rang de chaque ligne de tableau → en-tête (None : ligne commençant par `|`, sans en-tête)."""
    rows: dict[int, list[str] | None] = {i: None for i, line in enumerate(lines) if line.lstrip().startswith("|")}
    for i in range(1, len(lines)):
        if "|" not in lines[i - 1] or "|" not in lines[i] or not _SEPARATOR.fullmatch(lines[i]):
            continue
        header = [_plain(c).lower() for c in _cells(lines[i - 1])]
        rows.pop(i - 1, None)  # l'en-tête n'est pas une ligne « paramètre : valeur »
        rows.pop(i, None)
        j = i + 1
        while j < len(lines) and "|" in lines[j]:
            rows[j] = header
            j += 1
    return rows


def _admitted(cell: str, names: set[str]) -> bool:
    """Chaque élément (liste séparée par des virgules) est vide, une clé déclarée, une référence, une durée ou un mot admis."""
    for item in (_plain(i) for i in cell.split(",")):
        if not any(c.isalnum() for c in item) or item in names or item.lower() in _WORDS:
            continue
        if not (_REFERENCE.fullmatch(item) or DURATION.fullmatch(item)):
            return False
    return True


def _match(candidates: list[str]) -> str | None:
    return next((label for c in candidates for label, rx in ADR_PATTERNS if rx.search(c)), None)


def _markdown_gap(line: str, header: list[str] | None, in_table: bool, names: set[str]) -> str | None:
    """Type du secret reconnu sur une ligne d'ADR, sinon None. Une ligne de tableau se lit « paramètre : valeur »."""
    if len(line) > MAX_CHARS:
        return TOO_LONG
    text = normalize(line)
    candidates = [text, text.replace("*", "").replace("`", "")]
    cells = _cells(text) if in_table else []
    if len(cells) < 2:
        return _match(candidates)
    key = _plain(cells[0])
    columns = [i for i, h in enumerate(header or []) if i and ("valeur" in h or "value" in h)]
    for i, cell in enumerate(cells[1:], 1):
        if _plain(cell) not in names:
            candidates += [f"{key}: {cell}", f"{key}: {_plain(cell)}"]
    if label := _match(candidates):
        return label
    # Seul un tableau comparatif ou un catalogue (1re colonne « Critère » ou « ID », aucune colonne de valeur) échappe à la liste fermée.
    if not columns and header and header[0] in ("critère", "critères", "id"):
        return None
    # Nom lu tel quel (préfixe collé) puis découpé (`secretKey` → `secret_Key`, `dbPasswordFile` → convention `_FILE`).
    words = _CAMEL.sub("_", key)
    secret = SECRET_NAME.search(words) or (SECRET_NAME.search(key) and not words.lower().endswith("_file"))
    if secret and any(i < len(cells) and not _admitted(cells[i], names) for i in columns or [1]):
        return _STRICT
    return None


def run(ctx: Ctx) -> list[Result]:
    sid, results = ID, []
    names = _vault_names(Path(ctx.root)) if any(t.endswith(".md") for t in ctx.targets) else set()
    for rel in ctx.targets:
        lines = ctx.text(rel).splitlines()
        gaps: list[str] = []
        tables = _tables(lines) if rel.endswith(".md") else {}
        for i, line in enumerate(lines, 1):
            if rel.endswith(".md"):
                if label := _markdown_gap(line, tables.get(i - 1), i - 1 in tables, names):
                    gaps.append(f"{rel}:{i} {label} (valeur masquée)")
                continue
            if _EXCEPT.search(line):
                continue  # référence indirecte tolérée (fichier / Vault / env / secret Docker)
            for pat in _PATTERNS:
                if pat.search(line):
                    key_m = _KEY.search(line)
                    key = key_m.group(1) if key_m else "clé privée PEM"
                    # emplacement + type de motif UNIQUEMENT — jamais la valeur (invariant Homelab)
                    gaps.append(f"{rel}:{i} clé « {key} » — motif de secret en clair (valeur masquée)")
                    break
        results.append(res(sid, rel, gaps, "aucun secret en clair détecté", "motif(s) suspect(s)"))
    return results or no_scope(sid, "aucun fichier compose/.tf/.tfvars ni ADR de service dans le périmètre")


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
