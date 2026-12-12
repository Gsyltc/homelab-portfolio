"""Configuration de l'évaluation : chemins, bornes, décisions, preuves, témoin neutre."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DECISIONS_DIR = REPO / "homelab" / "scripts" / "decisions"
SKILL_SCRIPTS = REPO / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"
sys.path.insert(0, str(DECISIONS_DIR))  # laya_private
sys.path.insert(0, str(SKILL_SCRIPTS))  # laya_extract, laya_measure, laya_rules
from laya_private import private_file  # noqa: E402
ENSURE = SKILL_SCRIPTS / "laya_ensure.py"


def corpus_path() -> Path:
    """Corpus privé (stacks et URL : jamais dans git), par défaut sous le répertoire de données Laya."""
    return Path(os.environ["LAYA_CORPUS"]) if os.environ.get("LAYA_CORPUS") else private_file("evaluation", "corpus.json")


def load_corpus() -> dict[str, Any]:
    """Charge le corpus privé ; message explicite s'il manque (modèle : `corpus.example.json`)."""
    import json  # noqa: PLC0415

    path = corpus_path()
    if not path.exists():
        raise SystemExit(f"corpus introuvable : {path}\nCopier `corpus.example.json` à cet emplacement (hors git) et l'adapter.")
    return json.loads(path.read_text(encoding="utf-8"))


def private_default(*parts: str) -> Path:
    """Emplacement privé par défaut d'un fichier d'évaluation (étiquettes, rapports)."""
    return private_file("evaluation", *parts)


DEFAULT_CACHE = Path.home() / ".cache" / "laya-eval"
AMBIGUOUS_MIN = 200  # extrait plus court : documentation sans information
NOT_IMPLEMENTED = ("saml", "ldap")  # renvoyés à l'humain par le stage (ADR-0024)

DECISIONS: dict[str, dict[str, Any]] = {
    "auth": {
        "source": DECISIONS_DIR / "auth-preselection" / "auth-preselection.questions.json",
        "key": "auth_type",
        "keywords": r"oidc|openid|oauth|\bsso\b|single sign|saml|ldap|forward.?auth|authenticat|local login",
    },
    "database": {
        "source": DECISIONS_DIR / "database-preselection" / "database-preselection.questions.json",
        "key": "database_type",
        "keywords": r"postgres|mysql|mariadb|mongo|sqlite|database|\bdb_|embedded|local storage",
    },
}
# Questions sans champ `preuve` : motif lexical servant seulement à proposer une étiquette (à valider).
LABEL_PATTERNS = {"auth_locale_disponible": r"password|login|username|mot de passe|sign.?in"}
NEUTRAL_CONTROL = (
    "Ce guide décrit la procédure d'installation d'un lecteur de musique portable : "
    "charger la batterie pendant deux heures, appuyer sur le bouton central pour allumer "
    "l'appareil, choisir la langue puis la luminosité de l'écran. Pour nettoyer le boîtier, "
    "utiliser un chiffon doux légèrement humide et éviter tout solvant."
)
