"""Motifs d'identifiants en clair dans une ADR. La valeur n'est jamais restituée."""

from __future__ import annotations

import re
import unicodedata

_NAME = (r"(?:secret|password|passwd|pwd|passphrase|pass|token|credential|api[_-]?key|private[_-]?key|secret[_-]?key|"
         r"mot de passe)")
# Exemptions : référence qui forme toute la valeur (`${NOM}`, `$NOM`, `<...>`), ou chemin `vault:`.
_END = r"(?=[,;.)\]}|*]*(?:[\s\"'`]|$))"  # ponctuation fermante admise, rien d'autre
_REF = (r"(?!(?:\$\{[A-Za-z_]\w*\}|(?-i:\$[A-Z_][A-Z0-9_]*(?![A-Za-z0-9_]))|<[^<>\n]*>)" + _END + r"|vault:)")
# Mot-clé, suffixe de nom admis (`SECRET_KEY`, `DB_PASSWORD_PROD`) sauf la convention `_FILE`.
# Répétitions bornées : sans borne, le temps croît avec le carré de la longueur de ligne.
_ASSIGN = (r"(?i)(?<![a-z])" + _NAME + r"s?(?![a-z0-9_-]{0,210}_file\b)(?:[_-]?key)?(?:[_-][a-z0-9_-]{0,200})?[\"'`]?\s*[:=]\s*" + _REF)
_FORMS = [
    ("identifiants dans une URL", re.compile(r"\b[a-z][a-z0-9+.-]{0,31}://[^\s/:@]*:[^\s/@]{3,}@")),
    ("jeton GitHub", re.compile(r"\b(?:gh[pousr]|github_pat)_[A-Za-z0-9_]{20,}")),
    ("jeton GitLab", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("jeton JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,2048}\.[A-Za-z0-9_-]{10,2048}\.[A-Za-z0-9_-]{5,}")),
    ("jeton Vault", re.compile(r"\bhvs\.[A-Za-z0-9_-]{20,}")),
    ("jeton Proxmox", re.compile(r"PVEAPIToken=\S{1,200}=[0-9a-fA-F-]{36}")),
    ("jeton Bearer", re.compile(r"\bBearer\s+(?=[A-Za-z._~+/=-]*[0-9])[A-Za-z0-9._~+/=-]{16,}")),
    ("jeton Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("clé Stripe", re.compile(r"\bsk_live_[A-Za-z0-9]{16,}")),
    ("clé privée", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----")),
    ("identifiant AWS", re.compile(r"\bA(?:KIA|SIA)[0-9A-Z]{16}\b")),
]
_LABEL = "mot de passe, jeton ou clé affecté"
_QUOTED = r"(?:\"[^\"\n]{6,}\"|'[^'\n]{6,}'"
# Documents Markdown : toute valeur de 6 caractères ou plus.
SECRET_PATTERNS = [(_LABEL, re.compile(_ASSIGN + _QUOTED + r"|[^\s\"'`]{6,})"))] + _FORMS

def normalize(text: str) -> str:
    """Forme comparable : NFKC, sans caractère invisible (catégorie Cf)."""
    return "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
