"""Vérité terrain des stacks existantes : authentification et base de données.

Lit les composes (`docker/stacks`) et les `config.tfvars` (`terraform/swarm`) de
`${WORK_DIRECTORY}`. Lecture seule, bibliothèque standard, aucune valeur secrète
extraite (seuls des noms de moteurs, de middlewares et de variables sont repérés).

Une stack dont la vérité n'est pas déterminable est exclue de la mesure avec son
motif : jamais de valeur devinée.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

INDETERMINE = "indetermine"

# Middleware Traefik du compose -> type d'authentification.
MIDDLEWARES = {
    "securedWithOIDC": "oidc",
    "securedWithForwardAuth": "forwardauth",
    "securedLocalAuth": "local",
}
# Sans authentification déclarée côté Traefik : aucune vérité exploitable.
MIDDLEWARES_SANS_VERITE = ("securedNoAuth", "securedNoSSO")

# Clés `config.tfvars` qui provisionnent l'authentification (Authentik).
TFVARS_KEYS = {"oauth": "oidc", "forwardauth": "forwardauth", "saml": "saml"}

# Moteur -> (motifs d'image, autres signaux). L'ordre suit la priorité du contrat D6.
_TYPE_KEY = r"(?:DB_CONNECTION|DB_TYPE|DB_ENGINE|DATABASE_TYPE|TYPEORM_TYPE)\W+[\"']?"
ENGINES = (
    ("postgres", r"image:\s*\S*(?:postgres|pgvector|vectorchord)",
     _TYPE_KEY + r"(?:postgres|postgresql|pgsql)\b|use@postgres\b|postgres(?:ql)?://|_POSTGRES(?:QL)?_|POSTGRES_(?:HOST|USER|PASS)"),
    ("mysql", r"image:\s*\S*mysql", _TYPE_KEY + r"mysql\b|mysql://|_MYSQL_|MYSQL_(?:HOST|USER|PASS|DATABASE)"),
    ("mariadb", r"image:\s*\S*mariadb", _TYPE_KEY + r"mariadb\b|mariadb://|MARIADB_(?:HOST|USER|PASS|DATABASE|ROOT)"),
    ("mongodb", r"image:\s*\S*mongo", r"mongodb://"),
)
# Les outils dont le sujet est une base (sondes, sauvegardes, administration) sont listés dans le corpus privé.

_LABEL = re.compile(r"middlewares=([A-Za-z]+)@")
_KEY = re.compile(r"^\s*([a-z_]+)\s*=", re.MULTILINE)
_NAME = re.compile(r'^\s*name\s*=\s*"([^"]+)"', re.MULTILINE)


def _strip_comments(text: str) -> str:
    """Retire les lignes entièrement commentées (YAML et HCL)."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(("#", "//")))


def compose_files(work_dir: Path) -> dict[str, Path]:
    """`{nom de stack: chemin}` : tous les `*.yml` / `*.yaml` de `docker/stacks`."""
    root = work_dir / "docker" / "stacks"
    files = sorted([*root.rglob("*.yml"), *root.rglob("*.yaml")])
    return {path.stem: path for path in files}


def tfvars_files(work_dir: Path) -> dict[str, Path]:
    """`{nom de stack: chemin}` : les `config.tfvars` de `terraform/swarm`."""
    result: dict[str, Path] = {}
    for path in sorted((work_dir / "terraform" / "swarm").glob("*/config.tfvars")):
        match = _NAME.search(path.read_text(encoding="utf-8", errors="replace"))
        result[match.group(1) if match else path.parent.name] = path
    return result


def auth_truth(compose: str, tfvars: str | None) -> dict[str, Any]:
    """Type d'authentification déployé : `tfvars` d'abord, label Traefik ensuite.

    `config.tfvars` provisionne l'authentification Authentik (y compris l'OIDC
    natif de l'application) ; le middleware du compose couvre les stacks sans
    section Authentik. Une clé unique est requise : plusieurs clés ou aucune
    source exploitable donnent `indetermine` avec le motif.
    """
    labels = {name for name in _LABEL.findall(_strip_comments(compose))}
    compose_family = sorted({MIDDLEWARES[m] for m in labels if m in MIDDLEWARES})
    tf_family: list[str] = []
    if tfvars is not None:
        keys = set(_KEY.findall(_strip_comments(tfvars)))
        tf_family = sorted({family for key, family in TFVARS_KEYS.items() if key in keys})

    if len(tf_family) == 1:
        value, source = tf_family[0], "tfvars"
    elif len(tf_family) > 1:
        return {"valeur": INDETERMINE, "motif": "tfvars_plusieurs_modes:" + ",".join(tf_family)}
    elif len(compose_family) == 1:
        value, source = compose_family[0], "compose"
    elif len(compose_family) > 1:
        return {"valeur": INDETERMINE, "motif": "compose_plusieurs_middlewares:" + ",".join(compose_family)}
    else:
        reason = "sans_authentification_traefik" if labels.intersection(MIDDLEWARES_SANS_VERITE) else "non_expose"
        return {"valeur": INDETERMINE, "motif": reason}

    result: dict[str, Any] = {"valeur": value, "source": source}
    if source == "tfvars" and compose_family and compose_family != [value]:
        result["divergence_compose"] = compose_family[0]
    return result


def database_truth(stack: str, compose: str, tools: tuple[str, ...] | list[str] = ()) -> dict[str, Any]:
    """Moteur de base de données déployé, d'après les signaux du compose.

    Plusieurs moteurs détectés : `indetermine`. Aucun signal : `none` (stockage
    embarqué ou fichiers dans un volume). Les outils dont le sujet est une base
    (`tools`, liste privée du corpus) sont exclus : la base mentionnée n'est pas la leur.
    """
    if stack in tools:
        return {"valeur": INDETERMINE, "motif": "outil_de_bases"}
    text = _strip_comments(compose)
    by_image = [name for name, image, _ in ENGINES if re.search(image, text, re.IGNORECASE)]
    by_signal = [name for name, _, other in ENGINES if re.search(other, text, re.IGNORECASE)]
    # Un moteur déployé dans le compose (image) l'emporte sur les simples mentions.
    found = by_image or by_signal
    if len(found) > 1:
        return {"valeur": INDETERMINE, "motif": "plusieurs_moteurs:" + ",".join(found)}
    return {"valeur": found[0] if found else "none", "source": "compose"}


def load_truth(work_dir: Path, tools: tuple[str, ...] | list[str] = ()) -> dict[str, dict[str, Any]]:
    """Vérité terrain de toutes les stacks : `{stack: {"auth": {...}, "database": {...}}}`."""
    tfvars = tfvars_files(work_dir)
    truth: dict[str, dict[str, Any]] = {}
    for stack, path in compose_files(work_dir).items():
        compose = path.read_text(encoding="utf-8", errors="replace")
        tf_path = tfvars.get(stack)
        tf_text = tf_path.read_text(encoding="utf-8", errors="replace") if tf_path else None
        truth[stack] = {
            "auth": auth_truth(compose, tf_text),
            "database": database_truth(stack, compose, tools),
            "tfvars": tf_path is not None,
        }
    return truth
