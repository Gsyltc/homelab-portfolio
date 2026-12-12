"""Valeurs d'environnement du workflow : source unique `common/protocols/environnement-homelab.md`.

Lecture statique. `None` = source illisible ou valeur absente : les sensors en font un `⛔`, jamais un vert (SG-2).
"""

from __future__ import annotations

import re
from pathlib import Path

ENV_SRC = Path(__file__).resolve().parents[2] / "common" / "protocols" / "environnement-homelab.md"
ENV_NAME = ENV_SRC.name


def _text() -> str | None:
    try:
        return ENV_SRC.read_text(encoding="utf-8")
    except OSError:
        return None


def _value(key: str) -> str | None:
    text = _text()
    m = re.search(rf"\|\s*`{key}`\s*\|\s*`([^`]+)`", text) if text else None
    return m.group(1).strip() if m else None


def homelab_domain() -> str | None:
    value = _value("homelab_domain")
    return value.lower() if value else None


def nfs_server() -> str | None:
    return _value("nfs_server")


def traefik_networks() -> set[str] | None:
    """Réseaux de la section « Réseaux Traefik » (première colonne du tableau)."""
    text = _text()
    if not text or "## Réseaux Traefik" not in text:
        return None
    section = text.split("## Réseaux Traefik", 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"^\|\s*`([a-z0-9_]+)`\s*\|", section, re.M)) or None
