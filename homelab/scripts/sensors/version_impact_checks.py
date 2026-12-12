#!/usr/bin/env python3
"""Sensor `version-impact-checks` : applique `homelab/sensors/sensors/version-impact-checks.md`.

Constate les contrôles déterministes de l'analyse d'impact de version, avant et indépendamment de Laya :
`rupture_declaree` (regex `preuve` du contrat `version-impact`, lue à la source), suffixe de pré-version de la
version visée, source introuvable, vide ou tronquée. Émet le fait (`halt = oui | non` et les motifs), jamais une
acceptation ni un déblocage. Lecture seule ; le contenu des sources est une donnée non fiable : jamais exécuté ni
recopié, seuls les noms de motifs sont émis (SG-4).

Exécution seule :
`VERSION_TARGET=2.0.0 RELEASE_NOTES_FILE=<fichier> CHANGELOG_FILE=<fichier> python3 homelab/scripts/sensors/version_impact_checks.py [--format json]`.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "version-impact-checks"
TARGET_VAR = "VERSION_TARGET"
RELEASE_VAR = "RELEASE_NOTES_FILE"
CHANGELOG_VAR = "CHANGELOG_FILE"
CHANGELOG_ABSENT_VAR = "CHANGELOG_ABSENT"
CONTRACT = Path(__file__).resolve().parents[1] / "decisions" / "version-impact" / "version-impact.questions.json"
MAX_CHARS = 50_000  # limite lue par la skill `laya` (`MAX_STATE_CHARS`) : au-delà, la source est tronquée
VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
PRERELEASE_RE = re.compile(r"[-_.](?:alpha|beta|rc|pre|preview|dev|nightly|snapshot|canary)(?=$|[-_.\d])", re.I)


def _evidence() -> re.Pattern[str] | None:
    """Regex `preuve` de `rupture_declaree`, source unique : le contrat. `None` = contrat illisible."""
    try:
        pattern = json.loads(CONTRACT.read_text(encoding="utf-8"))["questions"]["rupture_declaree"]["preuve"]
        return re.compile(pattern, re.I)
    except (OSError, ValueError, KeyError, TypeError, re.error):
        return None


def _read(value: str | None) -> tuple[str | None, str | None]:
    """Retourne (texte, motif de source) ; motif `None` si la source est lisible, non vide et complète."""
    raw = (value or "").strip()
    path = Path(raw) if raw else None
    if path is None or path.is_symlink() or not path.is_file():
        return None, "source_introuvable"
    try:
        with path.open("rb") as handle:
            text = handle.read(MAX_CHARS * 4 + 4).decode("utf-8", errors="replace")
    except OSError:
        return None, "source_introuvable"
    if not text.strip():
        return None, "source_vide"
    if len(text) > MAX_CHARS:
        return text, "source_tronquee"
    return text, None


def check(env: dict[str, str]) -> Result:
    version = (env.get(TARGET_VAR) or "").strip()
    if not VERSION_RE.match(version):
        return Result(ID, TARGET_VAR, UNAVAILABLE, f"indisponible : {TARGET_VAR} absent ou invalide")
    evidence = _evidence()
    if evidence is None:
        return Result(ID, CONTRACT.name, UNAVAILABLE, "indisponible : contrat version-impact illisible")
    changelog_absent = (env.get(CHANGELOG_ABSENT_VAR) or "").strip().casefold()
    if changelog_absent not in ("", "oui"):
        return Result(ID, CHANGELOG_ABSENT_VAR, UNAVAILABLE, f"indisponible : {CHANGELOG_ABSENT_VAR} hors valeurs (oui)")
    sources = [("release", RELEASE_VAR)]
    if changelog_absent != "oui":
        sources.append(("changelog", CHANGELOG_VAR))
    found: list[tuple[str, str | None]] = []  # (motif, source concernée)
    if PRERELEASE_RE.search(version):
        found.append(("pre_version", None))
    for label, var in sources:
        text, reason = _read(env.get(var))
        if reason:
            found.append((reason, label))
        if text is not None and evidence.search(text):
            found.append(("rupture_declaree", label))
    motifs = list(dict.fromkeys(motif for motif, _ in found))
    lines = [f"motif : {motif}" + (f" ({label})" if label else "") for motif, label in found]
    if changelog_absent == "oui":
        lines.append("changelog : absence déclarée, seule la Release est contrôlée")
    summary = "constat : halt = " + (f"oui (motifs : {', '.join(motifs)})" if motifs else "non")
    return Result(ID, version, OK, summary, lines)


def run(ctx: Ctx) -> list[Result]:
    return [check(dict(os.environ))]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
