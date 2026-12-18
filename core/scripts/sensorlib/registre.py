"""Registre des besoins et exigences d'un projet : lecture, couverture, preuve de chargement.

Partagé par le chargeur (`core/scripts/registre_charger.py`) et les sensors `traceability` et
`contexte-solution`, pour qu'ils calculent les mêmes empreintes et les mêmes décomptes.
Source : `documentation/03-besoins_affaires_exigences.md` (un tableau, une ligne par entrée, puis la
matrice de traçabilité, une ligne par exigence). Parsing statique seul : aucun réseau, aucune
exécution, le contenu lu est une donnée non fiable (SG-4). Bibliothèque standard uniquement.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from . import ea
from .common import code_mask, norm, sections, strip_comments, strip_front_matter

REGISTRE_REL = "documentation/03-besoins_affaires_exigences.md"
CHARGE_NAME = "contexte-registre.yaml"
COUVERTURE_NAME = "couverture-solution.yaml"
MAX_BYTES = 2_097_152

DOMAINES = ("affaires", "solution", "technologique", "securite")
STATUTS = ("actif", "modifié", "retiré")
ISSUES = ("couverte", "partielle", "non_couverte", "sans_objet")
VERDICTS = ("conforme", "non_conforme", "derogation")
REUTILISATION = ("reutilise", "etend", "cree_justifie")
ENFERMEMENT = ("faible", "moyen", "eleve")

ID_RE = re.compile(r"^(?:BA|EX)-\d{3,}$")
FIND_RE = re.compile(r"\b(?:BA|EX)-\d{3,}\b")
EA_RE = re.compile(r"\bEA-[VHPCSKTRGD]-\d{3}\b")
ADR_RE = re.compile(r"\bADR-(\d{4})\b|decisions/(\d{4})-")

_MOSCOW = {"must": "must", "should": "should", "could": "could", "won't": "won't", "wont": "won't", "won’t": "won't"}
_DOMAINE = {"affaires": "affaires", "solution": "solution", "technologique": "technologique",
            "securite": "securite", "sécurité": "securite"}
_STATUT = {"actif": "actif", "modifié": "modifié", "modifie": "modifié", "retiré": "retiré", "retire": "retiré"}
_SAFE_VALUE = re.compile(r"^[^,{}\[\]#\n]+$")


class RegistreError(Exception):
    """Lecture ou écriture refusée : le verdict est `indisponible` (SG-2), jamais conforme."""


# --------------------------------------------------------------------------- #
# Modèle
# --------------------------------------------------------------------------- #


@dataclass
class Entry:
    id: str
    cells: dict[str, str]
    line: int
    type: str = ""
    title: str = ""
    statement: str = ""
    parents: list[str] = field(default_factory=list)
    moscow: str = ""
    domaine: str = ""
    statut: str = ""
    origine: str = ""

    @property
    def kind(self) -> str:
        return self.id[:2]

    @property
    def active(self) -> bool:
        return self.statut in ("actif", "modifié")

    @property
    def counted(self) -> bool:
        """Entrée comptée au dénominateur : active, et jamais `Won't`."""
        return self.active and self.moscow != "won't"

    @property
    def fingerprint(self) -> str:
        return ea.sha("\x1f".join([self.id, *self.cells.values()]))


@dataclass
class MatrixRow:
    ids: list[str]
    cells: dict[str, str]
    line: int

    def get(self, prefix: str) -> str:
        key = norm(prefix)
        for name, value in self.cells.items():
            if name.startswith(key):
                return value
        return ""


@dataclass
class Registre:
    path: Path
    text: str
    entries: dict[str, Entry] = field(default_factory=dict)
    duplicates: list[str] = field(default_factory=list)
    matrix: list[MatrixRow] = field(default_factory=list)
    has_matrix_section: bool = False

    def children(self, ba: str) -> list[Entry]:
        return [e for e in self.entries.values() if e.kind == "EX" and ba in e.parents]

    def rows_for(self, ex: str) -> list[MatrixRow]:
        return [r for r in self.matrix if ex in r.ids]

    def neighbors(self, ident: str) -> set[str]:
        """Voisines à un saut : parents, enfants, entrées citées sur la même ligne de matrice."""
        out: set[str] = set()
        e = self.entries.get(ident)
        if e is not None:
            out.update(p for p in e.parents if p in self.entries)
            if e.kind == "BA":
                out.update(c.id for c in self.children(ident))
        for r in self.rows_for(ident):
            out.update(i for i in r.ids if i in self.entries)
        out.discard(ident)
        return out

    def index_fingerprint(self) -> str:
        return ea.sha("\n".join("\x1f".join((e.id, e.type, e.title, e.moscow, e.domaine, e.statut))
                                for e in self.entries.values()))


# --------------------------------------------------------------------------- #
# Lecture
# --------------------------------------------------------------------------- #


def _tables(text: str) -> list[tuple[list[str], list[tuple[int, list[str]]]]]:
    lines = strip_comments(strip_front_matter(text)).splitlines()
    mask = code_mask(lines)
    out = []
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
            header = [norm(h) for h in ea.split_row(block[0])]
            rows = []
            for off, line in enumerate(block[2:], start=i + 3):
                cells = ea.split_row(line)
                cells += [""] * (len(header) - len(cells))
                rows.append((off, cells))
            out.append((header, rows))
        i = j
    return out


def _cell(cells: dict[str, str], name: str) -> str:
    return cells.get(norm(name), "")


def _entry(rid: str, header: list[str], cells: list[str], line: int) -> Entry:
    d = dict(zip(header, cells))
    e = Entry(rid, d, line)
    e.type = _cell(d, "Type").upper()
    e.title = _cell(d, "Intitulé")
    e.statement = _cell(d, "Énoncé")
    e.parents = FIND_RE.findall(_cell(d, "Parent"))
    e.moscow = _MOSCOW.get(norm(_cell(d, "MoSCoW")), "")
    e.domaine = _DOMAINE.get(norm(_cell(d, "Domaine")), "")
    e.statut = _STATUT.get(norm(_cell(d, "Statut")), "")
    e.origine = _cell(d, "Issue d'origine")
    return e


def parse_registre(path: Path, text: str) -> Registre:
    reg = Registre(path, text)
    for header, rows in _tables(text):
        if header and header[0] == "id" and "moscow" in header and "domaine" in header and "statut" in header:
            for line, cells in rows:
                rid = cells[0].strip("` ")
                if not ID_RE.match(rid):
                    continue
                if rid in reg.entries:
                    reg.duplicates.append(rid)
                    continue
                reg.entries[rid] = _entry(rid, header, cells, line)
        elif header and header[0].startswith("besoin / exigence"):
            reg.has_matrix_section = True
            for line, cells in rows:
                ids = FIND_RE.findall(cells[0])
                if ids:
                    reg.matrix.append(MatrixRow(ids, dict(zip(header[1:], cells[1:])), line))
    if any(s.level == 2 and norm(s.title).startswith("matrice de traçabilité") for s in sections(text)):
        reg.has_matrix_section = True
    return reg


def read_registre(root: Path) -> Registre:
    """Lit `documentation/03-…` : confiné au projet, taille bornée, sans lien symbolique."""
    base = root.resolve()
    target = base / REGISTRE_REL
    if target.is_symlink():
        raise RegistreError(f"{REGISTRE_REL} est un lien symbolique : lecture refusée")
    if not target.is_file():
        raise RegistreError(f"{REGISTRE_REL} absent du projet")
    try:
        target.resolve().relative_to(base)
    except ValueError:
        raise RegistreError(f"{REGISTRE_REL} résolu hors du projet : lecture refusée") from None
    if target.stat().st_size > MAX_BYTES:
        raise RegistreError(f"{REGISTRE_REL} dépasse {MAX_BYTES} octets : lecture refusée")
    return parse_registre(target, target.read_text(encoding="utf-8", errors="replace"))


# --------------------------------------------------------------------------- #
# Résolution des renvois d'une ligne de matrice
# --------------------------------------------------------------------------- #

_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_PATH = re.compile(r"(?:documentation|decisions|architecture-detaillee)/[^\s`)\]|,;]+")
_SPEC = re.compile(r"openspec/[^\s`)\]|,;]+")


def slug(title: str) -> str:
    t = unicodedata.normalize("NFKD", title.casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[`'’\"*_]", "", t)
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", t)).strip("-")


def adr_status(root: Path, number: str) -> str | None:
    """Statut (`Accepted`…) de l'ADR `decisions/<number>-*.md` ; None si introuvable."""
    for p in sorted((root / "decisions").glob(f"{number}-*.md")):
        if p.is_symlink() or not p.is_file():
            continue
        m = re.search(r"^##\s+Status\s*\n+\s*([A-Za-z]+)", p.read_text(encoding="utf-8", errors="replace"), re.M)
        return m.group(1) if m else ""
    return None


def _resolve_doc(root: Path, path: str) -> Path | None:
    clean = path[2:] if path.startswith("./") else path
    for cand in (clean, f"documentation/{clean}"):
        f = ea.confined(root.resolve(), cand)
        if f is not None and f.is_file():
            return f
    return None


def link_findings(root: Path, cell: str) -> tuple[int, list[str], int]:
    """(liens résolus, motifs d'échec, liens Structurizr non vérifiables) des `Chapitres et paragraphes`."""
    targets = _LINK.findall(cell) or _PATH.findall(cell)
    ok, bad, opaque = 0, [], 0
    for t in targets:
        path, _, anchor = t.partition("#")
        if t.startswith(("http://", "https://")):
            bad.append(f"lien externe non admis : {t}")
        elif path.endswith(".md"):
            f = _resolve_doc(root, path)
            if f is None:
                bad.append(f"fichier introuvable : {path}")
            elif anchor and anchor not in {slug(s.title) for s in sections(f.read_text(encoding="utf-8", errors="replace"))}:
                bad.append(f"ancre introuvable : {t}")
            else:
                ok += 1
        elif path.startswith("documentation/") and anchor:
            opaque += 1  # ancre Structurizr : rendu hors dépôt, non vérifiable ici
        else:
            bad.append(f"renvoi illisible : {t}")
    return ok, bad, opaque


def row_gaps(root: Path, reg: Registre, ex: Entry, row: MatrixRow, ae_ids: set[str] | None) -> tuple[list[str], int]:
    """Écarts de complétude de la ligne de matrice d'une exigence, et nombre de liens non vérifiables."""
    gaps: list[str] = []
    for p in ex.parents:
        if p not in reg.entries or not reg.entries[p].active:
            gaps.append(f"besoin amont {p} absent ou retiré")
    if not ex.parents:
        gaps.append("aucun besoin amont (colonne Parent)")
    solution = row.get("Solution")
    chapters = row.get("Chapitres")
    specs = row.get("Spécifications")
    accepted = False
    for m in ADR_RE.finditer(solution):
        number = m.group(1) or m.group(2)
        status = adr_status(root, number)
        if status is None:
            gaps.append(f"ADR-{number} introuvable")
        elif status != "Accepted":
            gaps.append(f"ADR-{number} non `Accepted` ({status or 'statut illisible'})")
        else:
            accepted = True
    linked, bad, opaque = link_findings(root, chapters)
    gaps += bad
    if not solution:
        gaps.append("solution absente")
    if not accepted and linked == 0 and opaque == 0:
        gaps.append("solution reliée ni à un ADR `Accepted` ni à une section de la documentation")
    if not specs:
        gaps.append("spécification absente (« Sans objet » si OpenSpec est désactivé)")
    elif not norm(specs).startswith("sans objet"):
        paths = _SPEC.findall(specs)
        if not paths:
            gaps.append("spécification sans chemin `openspec/…`")
        for sp in paths:
            f = ea.confined(root.resolve(), sp.rstrip("/"))
            if f is None or not f.exists():
                gaps.append(f"spécification introuvable : {sp}")
    for r in EA_RE.findall(row.get("Architecture d'entreprise")):
        if ae_ids is None:
            gaps.append(f"{r} non vérifiable : architecture d'entreprise illisible")
        elif r not in ae_ids:
            gaps.append(f"{r} absent de l'architecture d'entreprise")
    return gaps, opaque


def load_ae_ids(root: Path) -> set[str] | None:
    try:
        return ea.read_ae(root.resolve().parent).ids()
    except ea.EaError:
        return None


@dataclass
class Coverage:
    covered: set[str] = field(default_factory=set)
    uncovered: dict[str, list[str]] = field(default_factory=dict)  # id -> motifs
    counts: dict[str, tuple[int, int]] = field(default_factory=dict)  # domaine -> (couverts, total)
    declared_mismatch: list[str] = field(default_factory=list)
    opaque_links: int = 0


def coverage(root: Path, reg: Registre) -> Coverage:
    cov = Coverage()
    ae_ids = load_ae_ids(root)
    for e in reg.entries.values():
        if e.kind != "EX" or not e.counted:
            continue
        rows = reg.rows_for(e.id)
        if not rows:
            cov.uncovered[e.id] = ["aucune ligne de matrice"]
            continue
        gaps, opaque = row_gaps(root, reg, e, rows[0], ae_ids)
        cov.opaque_links += opaque
        declared = norm(rows[0].get("Couvert")) in ("oui", "yes", "✅")
        if gaps:
            cov.uncovered[e.id] = gaps
            if declared:
                cov.declared_mismatch.append(f"{e.id} : « Couvert : oui » alors que la ligne est incomplète")
        else:
            cov.covered.add(e.id)
            if not declared:
                cov.declared_mismatch.append(f"{e.id} : ligne complète mais « Couvert » ≠ oui")
    for e in reg.entries.values():
        if e.kind != "BA" or not e.counted:
            continue
        kids = [c for c in reg.children(e.id) if c.counted]
        if kids and all(c.id in cov.covered for c in kids):
            cov.covered.add(e.id)
        elif not kids:
            cov.uncovered[e.id] = ["aucune exigence active"]
        else:
            cov.uncovered[e.id] = ["exigence(s) non couverte(s) : " + ", ".join(c.id for c in kids if c.id not in cov.covered)]
    for e in reg.entries.values():
        if e.counted and e.domaine in DOMAINES:
            c, t = cov.counts.get(e.domaine, (0, 0))
            cov.counts[e.domaine] = (c + (e.id in cov.covered), t + 1)
    return cov


def counts_text(cov: Coverage) -> str:
    if not cov.counts:
        return "aucune entrée comptée"
    return ", ".join(f"{d} {c}/{t}" for d, (c, t) in sorted(cov.counts.items()))


# --------------------------------------------------------------------------- #
# Fichiers YAML compacts (preuve de chargement, couverture de la solution)
# --------------------------------------------------------------------------- #


def _check(value: str) -> str:
    if not _SAFE_VALUE.match(str(value)):
        raise RegistreError(f"valeur non écrivable : {value!r}")
    return str(value).strip()


def dump_charge(d: dict) -> str:
    out = ["type: contexte-registre"]
    for k in ("fichier", "issue", "charge_le", "empreinte_fichier", "empreinte_index"):
        out.append(f"{k}: {_check(d[k])}")
    out.append(f"touchees: [{', '.join(_check(x) for x in d['touchees'])}]")
    out.append("elements:")
    out += [f"  - {{ref: {_check(e['ref'])}, empreinte: {_check(e['empreinte'])}}}" for e in d["elements"]]
    return "\n".join(out) + "\n"


_ITEM = re.compile(r"^\s+-\s+\{(.*)\}\s*$")
_PAIR = re.compile(r"\s*([A-Za-z_]\w*)\s*:\s*([^,{}]*?)\s*(?:,|$)")


def parse_flow(text: str, expected_type: str) -> dict:
    """Lecteur borné du YAML compact : scalaires, listes `[a, b]`, blocs d'éléments `- {k: v, …}` et sous-blocs."""
    if not text.lstrip().startswith(f"type: {expected_type}"):
        raise RegistreError(f"en-tête `type: {expected_type}` absent")
    d: dict = {}
    block = ""
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _ITEM.match(line)
        if m and block:
            pairs = dict(_PAIR.findall(m.group(1) + ","))
            if not pairs:
                raise RegistreError(f"élément illisible « {line.strip()[:60]} »")
            if not isinstance(d.get(block), list):
                raise RegistreError(f"bloc `{block}` mêlant éléments et valeurs")
            d[block].append(pairs)
            continue
        k = re.match(r"^(\s*)(\w+):\s*(.*)$", line)
        if not k:
            raise RegistreError(f"ligne illisible « {line.strip()[:60]} »")
        indent, key, val = k.group(1), k.group(2), k.group(3).strip()
        if indent and block:
            if d[block] == []:
                d[block] = {}
            if not isinstance(d[block], dict):
                raise RegistreError(f"bloc `{block}` mêlant éléments et valeurs")
            d[block][key] = val
        elif val == "":
            block = key
            d[key] = []
        elif val.startswith("[") and val.endswith("]"):
            d[key] = [x.strip() for x in val[1:-1].split(",") if x.strip()]
            block = ""
        else:
            d[key] = val
            block = ""
    return d
