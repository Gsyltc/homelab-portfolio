"""Motifs d'identifiants en clair, partagés par les sensors. La valeur n'est jamais restituée."""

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
def _assign(name: str) -> str:
    return (r"(?i)(?<![a-z])" + name + r"s?(?![a-z0-9_-]{0,210}_file\b)(?:[_-]?key)?(?:[_-][a-z0-9_-]{0,200})?[\"'`]?\s*[:=]\s*" + _REF)


_ASSIGN = _assign(_NAME)
# Noms propres aux ADR : français, et noms collés à un préfixe (`dbpassword`, `DBPassword`, `clientSecret`).
_GLUED = (r"[a-z]{0,40}(?:secret|password|passwd|pwd|passphrase|token|credential|api[ _-]?key|private[ _-]?key|"
          r"access[ _-]?key|auth[ _-]?key)")
_FRENCH = r"mdp|jeton|cl[ée]f? (?:d['’])?api|cl[ée]f? (?:secr[èe]te|priv[ée]e)"
# Qualificatif admis après `mot de passe` / `secret` (« Secret client OIDC : … »).
_ADR_NAME = (r"(?:(?:mot de passe|mdp|secret)s?(?:[ \t]+[\w'’-]{1,40}){1,3}|" + _FRENCH + r"|" + _GLUED + r"|"
             + _NAME + r")")
# Paramètre au nom de secret, dans un tableau d'ADR (hors convention `_FILE`).
SECRET_NAME = re.compile(
    r"(?i)(?<![a-z])(?:" + _GLUED + r"|pass|mots? de passe|" + _FRENCH + r")s?(?![a-z])"
    r"(?![a-z0-9_-]{0,210}_file\b)")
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
# Textes des JSON du Cadrage : hors guillemets, la valeur porte un chiffre ou un symbole (`token : lecture` n'en est
# pas une) ; durées et versions sont ignorées.
DURATION = re.compile(r"\d+(?:ms|s|m|h|d)")
_NOT_SECRET = r"(?!(?:\d+(?:ms|s|m|h|d)|v?\d+(?:\.\d+)+(?:-[a-z]+\d*)?)(?![^\s,;)]))"
_STRONG_VALUE = _QUOTED + r"|" + _NOT_SECRET + r"(?=[^\s\"'`]{0,256}[0-9!@#$%^&*+=])[^\s\"'`]{6,})"
VALUE_PATTERNS = [(_LABEL, re.compile(_ASSIGN + _STRONG_VALUE))] + _FORMS
# ADR de service (sensor `plaintext-secret`) : les JSON du Cadrage gardent `VALUE_PATTERNS`.
ADR_PATTERNS = [(_LABEL, re.compile(_assign(_ADR_NAME) + _STRONG_VALUE))] + _FORMS
MAX_CHARS = 200_000  # au-delà : écart, texte non analysé (échec fermé)
TOO_LONG = "texte trop long, non analysé"
_SAFE_KEY = re.compile(r"^[A-Za-z_]{1,40}$")


def normalize(text: str) -> str:
    """Forme comparable : NFKC, sans caractère invisible (catégorie Cf)."""
    return "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")


def secret_gaps(node, path: str = "") -> list[str]:
    """Emplacement et type de chaque identifiant reconnu (clés et valeurs d'un JSON), jamais la valeur."""
    if isinstance(node, dict):
        gaps: list[str] = []
        for k, v in node.items():
            if len(k) > MAX_CHARS:
                gaps.append(f"{path or '<racine>'} : nom de clé, {TOO_LONG}")
                continue
            leaked = [label for label, rx in _FORMS if rx.search(normalize(k))]
            name = k if _SAFE_KEY.fullmatch(k) and not leaked else "<clé>"
            sub = f"{path}.{name}" if path else name
            gaps += [f"{sub} : identifiant en clair dans un nom de clé ({label})" for label in leaked]
            gaps += secret_gaps(v, sub)
        return gaps
    if isinstance(node, list):
        return [g for i, v in enumerate(node) for g in secret_gaps(v, f"{path}[{i}]")]
    if not isinstance(node, str):
        return []
    if len(node) > MAX_CHARS:
        return [f"{path} : {TOO_LONG}"]
    text = normalize(node)
    return [f"{path} : identifiant en clair ({label}, valeur non affichée)"
            for label, rx in VALUE_PATTERNS if rx.search(text)]
