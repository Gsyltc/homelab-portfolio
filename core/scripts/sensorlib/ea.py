"""Lecture déterministe de l'architecture d'entreprise (AE) d'un client.

Partagé par le chargeur (`core/scripts/ea_charger.py`) et le sensor `ea-sujets-relus`, pour que les
deux calculent les mêmes empreintes. Parsing statique seul : aucun réseau, aucune exécution, le
contenu lu est une donnée non fiable (SG-4). Bibliothèque standard uniquement.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from .common import code_mask, norm, sections, strip_comments, strip_front_matter

AE_NAME = "architecture-entreprise.md"
CHARGE_NAME = "contexte-charge.yaml"
DIAGRAM_DIR = "architecture-entreprise/diagrammes"
MAX_AE_BYTES = 1_048_576
MAX_DIAGRAM_BYTES = 5_242_880

ALWAYS = ("EA-V", "EA-P", "EA-C", "EA-S", "EA-G")  # rubriques relues pour tout projet
ON_DEMAND = ("EA-H", "EA-K", "EA-T", "EA-R")  # rubriques chargées par sujet ou couche
RUBRICS = ALWAYS + ON_DEMAND
LAYERS = ("business", "data", "application", "technology")

_FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)
_ID = re.compile(r"^(?:EA-[VHPCSKTRGD]-\d{3}|DER-\d{3})$")
_RUBRIC_TITLE = re.compile(r"\((EA-[VHPCSKTRG])\)")
_REF = re.compile(r"EA-[VHPCSKTRGD]-\d{3}")
_PLACEHOLDER = re.compile(r"^(?:<[^>]*>|…|\.\.\.)$")
_SAFE_VALUE = re.compile(r"^[^,{}\[\]#\n]+$")


class EaError(Exception):
    """Lecture impossible ou refusée : le verdict est `indisponible` (SG-2), jamais conforme."""


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def clean(cell: str) -> str:
    c = re.sub(r"\s+", " ", cell).strip()
    return "" if _PLACEHOLDER.match(c) else c


def split_row(line: str) -> list[str]:
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return [clean(c.replace("\\|", "|")) for c in re.split(r"(?<!\\)\|", body)]


@dataclass
class Row:
    id: str
    cells: dict[str, str]  # clé = en-tête normalisé (norm)
    kind: str  # EA-V … ou DER
    line: int

    def get(self, name: str) -> str:
        return self.cells.get(norm(name), "")

    @property
    def fingerprint(self) -> str:
        return sha("\x1f".join([self.id, *self.cells.values()]))


@dataclass
class Ae:
    path: Path
    text: str
    front: dict[str, str]
    rubrics: dict[str, str]  # EA-X -> empreinte de la section
    rubric_empty_ok: dict[str, bool]  # rubrique renseignée : entrée présente ou « sans objet »
    rows: list[Row] = field(default_factory=list)
    has_history: bool = False

    def by_kind(self, kind: str) -> list[Row]:
        return [r for r in self.rows if r.kind == kind]

    def ids(self) -> set[str]:
        return {r.id for r in self.rows}


def front_matter(text: str) -> dict[str, str]:
    m = _FRONT.match(text)
    out: dict[str, str] = {}
    if m:
        for line in m.group(1).splitlines():
            k = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
            if k:
                v = k.group(2).strip()
                out[k.group(1)] = v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else v
    return out


def parse_tables(text: str) -> list[Row]:
    """Lignes de tous les tableaux dont la première colonne est un identifiant `EA-X-nnn` / `DER-nnn`."""
    lines = strip_comments(strip_front_matter(text)).splitlines()
    mask = code_mask(lines)
    rows: list[Row] = []
    i = 0
    while i < len(lines):
        if mask[i] or not lines[i].lstrip().startswith("|"):
            i += 1
            continue
        j = i
        while j < len(lines) and not mask[j] and lines[j].lstrip().startswith("|"):
            j += 1
        block = lines[i:j]
        if len(block) >= 2 and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", block[1]):
            header = [norm(h) for h in split_row(block[0])]
            for off, line in enumerate(block[2:], start=i + 2):
                cells = split_row(line)
                if not cells or not cells[0]:
                    continue
                cells += [""] * (len(header) - len(cells))
                rid = cells[0]
                if not rid.startswith(("EA-", "DER-")):
                    continue
                kind = rid[:4] if rid.startswith("EA-") else rid.split("-")[0]
                rows.append(Row(rid, dict(zip(header, cells)), kind, off + 1))
        i = j
    return rows


def _norm_lines(lines: list[str]) -> str:
    return "\n".join(re.sub(r"\s+", " ", ln).strip() for ln in lines if ln.strip())


def parse_ae(path: Path, text: str) -> Ae:
    secs = sections(text)
    rubrics: dict[str, str] = {}
    ok: dict[str, bool] = {}
    for s in secs:
        if s.level != 2:
            continue
        m = _RUBRIC_TITLE.search(s.title)
        if m:
            body = _norm_lines(s.body)
            rubrics[m.group(1)] = sha(s.title + "\n" + body)
            ok[m.group(1)] = "sans objet" in norm(body)
    rows = parse_tables(text)
    for r in rows:
        if r.kind in rubrics:
            ok[r.kind] = True
    history = any(s.level == 2 and norm(s.title).startswith("historique") for s in secs)
    return Ae(path, text, front_matter(text), rubrics, ok, rows, history)


def confined(base: Path, rel: str) -> Path | None:
    """Chemin relatif résolu sous `base` ; None si absolu, remontant (`..`) ou passant par un lien symbolique."""
    if not rel or rel.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", rel) or ".." in Path(rel).parts:
        return None
    cur = base
    for part in Path(rel).parts:
        cur = cur / part
        if cur.is_symlink():
            return None
    try:
        resolved = cur.resolve()
        resolved.relative_to(base.resolve())
    except (ValueError, OSError):
        return None
    return resolved


def read_ae(client_dir: Path) -> Ae:
    """Lit `<client>/architecture-entreprise.md` : confiné au répertoire du client, taille bornée, sans lien symbolique."""
    base = client_dir.resolve()
    target = base / AE_NAME
    if target.is_symlink():
        raise EaError(f"{AE_NAME} est un lien symbolique : lecture refusée")
    if not target.is_file():
        raise EaError(f"{AE_NAME} absent de {base.name}")
    try:
        target.resolve().relative_to(base)
    except ValueError:
        raise EaError(f"{AE_NAME} résolu hors du répertoire du client : lecture refusée") from None
    if target.stat().st_size > MAX_AE_BYTES:
        raise EaError(f"{AE_NAME} dépasse {MAX_AE_BYTES} octets : lecture refusée")
    text = target.read_text(encoding="utf-8", errors="replace")
    ae = parse_ae(target, text)
    declared = ae.front.get("client", "")
    if not declared or norm(declared) != norm(base.name):
        raise EaError(f"champ `client` ({declared or 'absent'}) différent du client du projet ({base.name})")
    return ae


# --------------------------------------------------------------------------- #
# Diagrammes (HTML autoportants) — contrôle statique
# --------------------------------------------------------------------------- #

_XMLNS = re.compile(r"""\bxmlns(?::[\w-]+)?\s*=\s*(?:"[^"]*"|'[^']*')""", re.I)
_DIAGRAM_PATTERNS = (
    ("URL distante (http/https)", re.compile(r"https?://", re.I)),
    ("inclusion distante (//hôte)", re.compile(r"""(?:src|href|action|formaction|poster|srcset|data)\s*=\s*["']?\s*//""", re.I)),
    ("url() distante", re.compile(r"""url\(\s*["']?\s*//""", re.I)),
    ("@import", re.compile(r"@import", re.I)),
    ("script externe", re.compile(r"<script\b[^>]*\bsrc\s*=", re.I)),
    ("fetch()", re.compile(r"\bfetch\s*\(", re.I)),
    ("XMLHttpRequest", re.compile(r"XMLHttpRequest", re.I)),
    ("WebSocket", re.compile(r"WebSocket", re.I)),
    ("EventSource", re.compile(r"EventSource", re.I)),
    ("sendBeacon", re.compile(r"sendBeacon", re.I)),
    ("import()", re.compile(r"\bimport\s*\(")),
    ("<iframe>", re.compile(r"<iframe\b", re.I)),
    ("<form>", re.compile(r"<form\b", re.I)),
    ("<base>", re.compile(r"<base\b", re.I)),
    ("<object>", re.compile(r"<object\b", re.I)),
    ("<embed>", re.compile(r"<embed\b", re.I)),
    ("meta refresh", re.compile(r"http-equiv\s*=\s*[\"']?refresh", re.I)),
)


def diagram_findings(html: str) -> list[str]:
    """Motifs interdits dans un diagramme HTML autoportant (hors déclarations d'espace de noms `xmlns`)."""
    body = _XMLNS.sub("", html)
    return [name for name, rx in _DIAGRAM_PATTERNS if rx.search(body)]


# --------------------------------------------------------------------------- #
# contexte-charge.yaml (YAML compact, notation flux)
# --------------------------------------------------------------------------- #


def _check(value: str) -> str:
    if not _SAFE_VALUE.match(value):
        raise EaError(f"valeur non écrivable dans contexte-charge.yaml : {value!r}")
    return value.strip()


def dump_charge(d: dict) -> str:
    out = ["type: contexte-charge"]
    for k in ("fichier", "client", "charge_le", "empreinte_fichier"):
        out.append(f"{k}: {_check(str(d[k]))}")
    for k in ("couches", "rubriques"):
        out.append(f"{k}: [{', '.join(_check(x) for x in d[k])}]")
    out.append("elements:")
    out += [f"  - {{ref: {_check(e['ref'])}, empreinte: {_check(e['empreinte'])}}}" for e in d["elements"]]
    out.append("diagrammes:")
    out += [f"  - {{fichier: {_check(e['fichier'])}, empreinte: {_check(e['empreinte'])}}}" for e in d["diagrammes"]]
    return "\n".join(out) + "\n"


_ITEM = re.compile(r"^\s+-\s+\{(\w+):\s*([^,{}]+),\s*(\w+):\s*([^,{}]+)\}\s*$")


def parse_charge(text: str) -> dict:
    d: dict = {"elements": [], "diagrammes": [], "couches": [], "rubriques": []}
    section = ""
    if not text.lstrip().startswith("type: contexte-charge"):
        raise EaError("contexte-charge.yaml : en-tête `type: contexte-charge` absent")
    for line in text.splitlines():
        if not line.strip():
            continue
        m = _ITEM.match(line)
        if m and section in ("elements", "diagrammes"):
            d[section].append({m.group(1): m.group(2).strip(), m.group(3): m.group(4).strip()})
            continue
        k = re.match(r"^(\w+):\s*(.*)$", line)
        if not k or line.startswith(" "):
            raise EaError(f"contexte-charge.yaml : ligne illisible « {line.strip()[:60]} »")
        key, val = k.group(1), k.group(2).strip()
        if key in ("elements", "diagrammes"):
            section = key
        elif val.startswith("[") and val.endswith("]"):
            d[key] = [x.strip() for x in val[1:-1].split(",") if x.strip()]
            section = ""
        else:
            d[key] = val
            section = ""
    return d


def refs_in(cell: str) -> list[str]:
    return _REF.findall(cell)
