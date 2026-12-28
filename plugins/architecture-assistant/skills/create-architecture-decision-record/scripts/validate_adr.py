#!/usr/bin/env python3
"""Contrôle de forme des ADR (lecture seule, bibliothèque standard, aucun réseau).

  validate_adr.py --root <projet> --path decisions/NNNN-titre.md [--path ...]

Mêmes règles pour toute ADR. Seule différence selon l'emplacement : sous `architecture/decisions/`, le fichier est
dans `<domaine>/<service>/` et un remplacement ne sort pas de ce répertoire.

Verdict par fichier : ✅ conforme, ⚠️ écart, ⛔ indisponible (fichier absent, non régulier, illisible ou trop
volumineux : jamais lu comme conforme). Contrôle bloquant : code retour 0 si tout est conforme, 1 si écart,
2 si indisponible sans écart.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from adr_secrets import SECRET_PATTERNS, normalize

MAX_BYTES = 200_000
ADR_META = ["auteurs", "parties_prenantes", "accepte_par", "accepte_le", "supersedes", "superseded_by"]
# Une ADR `Rejected` peut porter ces clés à la place de celles d'acceptation.
ADR_META_REFUS = {"accepte_par": "rejete_par", "accepte_le": "rejete_le"}
ADR_STATUS = {"proposed", "accepted", "rejected", "superseded", "deprecated"}
ADR_SECTIONS = ["Status", "Date de création", "Contexte", "Critères de décision", "Décision", "Conséquences",
                "Alternatives étudiées", "Notes d'implémentation", "Références"]

_STATUS_LINE = re.compile(r"(?:Proposed|Accepted|Rejected|Superseded|Deprecated|Superseded par \[[^\]\n]{1,200}\]\([^)\s]{1,300}\)\.?)")
_STATUS_LINK = re.compile(r"\]\(([^)\s]{1,300})\)")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_NAME_RE = re.compile(r"(\d{4})-[a-z0-9][a-z0-9-]*\.md")
_SLUG = re.compile(r"[a-z0-9-]+")
_SANS_OBJET = re.compile(r"[ \t]*(?:[-*+][ \t]+)?sans obje(?:ct|t)\.?[ \t]*", re.I)
_FENCE = re.compile(r"^\s*(```|~~~)")
_PLACEHOLDER = re.compile(
    r"^(?:<[^>]*>|\[[^\]]*\]|\{[^}]*\}|\.{2,}|…|x{2,}|tbd|todo|à compléter|a completer|n/a|-+|:?-{2,}:?)$",
    re.I,
)


def strip_comments(text: str) -> str:
    """Retire les commentaires HTML fermés en gardant les retours à la ligne ; temps linéaire."""
    out, start = [], 0
    while True:
        opening = text.find("<!--", start)
        closing = text.find("-->", opening + 4) if opening >= 0 else -1
        if closing < 0:
            return "".join(out) + text[start:]
        out.append(text[start:opening] + "\n" * text.count("\n", opening, closing + 3))
        start = closing + 3


_FM_OPEN = re.compile(r"---[^\S\n]*\n")
_FM_CLOSE = re.compile(r"\n---[^\S\n]*(?:\n|\Z)")


def front_matter(text: str):
    """(contenu, fin) du front matter en tête de fichier, sinon None ; temps linéaire."""
    opening = _FM_OPEN.match(text)
    closing = _FM_CLOSE.search(text, opening.end()) if opening else None
    return (text[opening.end():closing.start()], closing.end()) if closing else None


def strip_front_matter(text: str) -> str:
    found = front_matter(text)
    return "\n" * text.count("\n", 0, found[1]) + text[found[1]:] if found else text


def heading(line: str):
    """(niveau, titre) d'un titre Markdown, sinon None ; temps linéaire."""
    level = len(line) - len(line.lstrip("#"))
    if not 1 <= level <= 6 or not line[level:level + 1].isspace():
        return None
    title = line[level:].strip()
    return level, title.rstrip("#").rstrip()


def norm(s: str) -> str:
    """Titre sans emphase, apostrophe droite, espaces réduits, numérotation et casse ignorées."""
    s = " ".join(re.sub(r"[*_`]", "", s).replace("’", "'").split())
    return re.sub(r"^\d+(?:\.\d+)*[.)]? ", "", s).casefold()


def code_mask(lines: list) -> list:
    """True pour chaque ligne située dans un bloc de code clôturé (délimiteurs inclus)."""
    mask, fence = [], None
    for line in lines:
        m = _FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)
            mask.append(True)
        elif fence is not None:
            mask.append(True)
            if m and m.group(1) == fence:
                fence = None
        else:
            mask.append(False)
    return mask


def sections(text: str) -> list:
    """[(niveau, titre, ligne, corps)] hors blocs de code, commentaires et front matter."""
    lines = strip_comments(strip_front_matter(text)).splitlines()
    heads = [(i, *h) for i, (line, masked) in enumerate(zip(lines, code_mask(lines)))
             if not masked and (h := heading(line))]
    out, open_heads = [None] * len(heads), []
    for index, (i, level, _) in enumerate(heads):  # pile des sections ouvertes : une passe
        while open_heads and heads[open_heads[-1]][1] >= level:
            done = open_heads.pop()
            out[done] = i
        open_heads.append(index)
    return [(level, title, i + 1, lines[i + 1:out[n] if out[n] is not None else len(lines)])
            for n, (i, level, title) in enumerate(heads)]


def find_section(secs: list, expected: str):
    want = norm(expected)
    for section in secs:
        title = norm(section[1])
        if title == want or title.startswith((want + " ", want + "(")):
            return section
    return None


def has_content(lines: list) -> bool:
    """Contenu propre : hors titres, séparateurs, en-têtes de tableau et gabarit vide."""
    for index, raw in enumerate(lines):
        line = raw.strip()
        if not line or heading(line) or re.fullmatch(r"[-*_=\s|:]+", line):
            continue
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        if "|" in line and re.fullmatch(r"[|\s:-]+", following) and "-" in following:
            continue  # ligne d'en-tête d'un tableau
        line = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line)
        cells = [c.strip() for c in line.strip("|").split("|")] if "|" in line else [line]
        if any(c and not _PLACEHOLDER.match(c) for c in cells):
            return True
    return False


def section_gaps(secs: list, expected: list) -> list:
    gaps = []
    for name in expected:
        section = find_section(secs, name)
        if section is None:
            gaps.append(f"rubrique manquante : « {name} »")
        elif not has_content(section[3]):
            gaps.append(f"rubrique vide : « {name} » (ligne {section[2]})")
    return gaps


def field(meta: str, key: str) -> list:
    """Valeurs d'une clé du front matter, séparées par des virgules."""
    for line in meta.splitlines():
        name, separator, value = line.partition(":")
        if separator and name.strip() == key:
            return [v.strip() for v in value.strip().strip("\"'[]").split(",") if v.strip().strip("\"'")]
    return []


def filled(body: list) -> list:
    return [line.strip() for line in body if line.strip()]


def part_gaps(secs: list, section: tuple, title: str, code: str) -> list:
    """Une partie porte une puce codée ou la mention « Sans Object »."""
    level, _, line, body = section
    titles = [t for _, t, at, _ in secs if line < at <= line + len(body)]
    if re.search(rf"\b{code}-\d{{3}}\b", "\n".join(body + titles)) or any(_SANS_OBJET.fullmatch(x) for x in body):
        return []
    return [f"« {title} » : aucune puce codée {code}-NNN ni mention « Sans Object »"]


def secret_gaps(text: str) -> list:
    """Emplacement et type seulement, jamais la valeur détectée."""
    return [f"secret possible ligne {number} : {label} (valeur non affichée)"
            for number, line in enumerate(text.split("\n"), 1)
            for label, pattern in SECRET_PATTERNS if pattern.search(normalize(line))]


def service_base(path: Path):
    """Répertoire `.../architecture/decisions` qui contient le fichier, sinon None."""
    parts = path.parts
    for index in range(len(parts) - 2):
        if parts[index:index + 2] == ("architecture", "decisions"):
            return Path(*parts[:index + 2])
    return None


def location_gaps(path: Path) -> list:
    gaps, name = [], _NAME_RE.fullmatch(path.name)
    if not name:
        gaps.append("nom de fichier : attendu NNNN-slug.md (slug en minuscules, sans accent ni point)")
    else:
        twins = sorted(p.name for p in path.parent.glob(f"{name[1]}-*.md") if p.name != path.name)
        if twins:
            gaps.append(f"numéro {name[1]} déjà porté dans ce dossier : {', '.join(twins)}")
    base = service_base(path)
    if base is not None:
        rest = path.relative_to(base).parts
        if len(rest) != 3:
            gaps.append("emplacement : attendu `architecture/decisions/<domaine>/<service>/NNNN-slug.md`")
        else:
            gaps += [f"emplacement : `{p}` hors de `[a-z0-9-]+`" for p in rest[:2] if not _SLUG.fullmatch(p)]
    return gaps


def header(text: str) -> tuple:
    """(remplacées, remplaçantes, statut, a un front matter) d'une ADR."""
    found = front_matter(text)
    meta = found[0] if found else ""
    status = find_section(sections(text), "Status")
    value = (filled(status[3]) or [""])[0] if status else ""
    return field(meta, "supersedes"), field(meta, "superseded_by") + _STATUS_LINK.findall(value), value, bool(found)


MAX_LINKS = 20  # au-delà : écart, remplacements non vérifiés
_SAFE_TOKEN = re.compile(r"(?:(?:\.\.|[a-z0-9-]{1,60})/){0,6}\d{4}(?:-[a-z0-9.-]{1,80})?")


def shown(token: str) -> str:
    """Valeur affichable d'un remplacement : rien d'autre qu'un numéro ou un chemin d'ADR n'est recopié."""
    return token if _SAFE_TOKEN.fullmatch(token) else "valeur non affichée"


def resolve(token: str, folder: Path, bound: Path):
    """Fichiers désignés par `token` (numéro ou chemin relatif au dossier), None s'il sort de `bound`."""
    if re.fullmatch(r"\d{4}", token):
        targets = sorted(folder.glob(f"{token}-*.md"))
    else:
        targets = [folder / (token if token.endswith(".md") else token + ".md")]
    try:
        resolved = [t.resolve() for t in targets]
    except (OSError, RuntimeError, ValueError):
        return None
    if any(not t.is_relative_to(bound) for t in resolved):
        return None
    return [t for t in resolved if t.is_file() and re.fullmatch(r"\d{4}-.+\.md", t.name)]


def link_gaps(text: str, path: Path, root: Path) -> list:
    """L'ADR citée existe ; la réciprocité est exigée dès que l'ancienne est `Superseded`."""
    supersedes, superseded_by, status, _ = header(text)
    decisions = root / "decisions"
    bound = service_base(path) or (decisions if path.is_relative_to(decisions) else root)
    gaps = []
    if superseded_by and not status.startswith("Superseded"):
        gaps.append("superseded_by renseigné : Status `Superseded` attendu")
    if status.startswith("Superseded") and not superseded_by:
        gaps.append("Status `Superseded` : `superseded_by` attendu")
    for key, tokens in (("supersedes", supersedes), ("superseded_by", superseded_by)):
        tokens = list(dict.fromkeys(tokens))
        if len(tokens) > MAX_LINKS:
            gaps.append(f"{key} : plus de {MAX_LINKS} ADR citées, non vérifiées")
            continue
        for token in tokens:
            targets = resolve(token, path.parent, bound)
            if targets is None:
                gaps.append(f"{key} : cible hors du périmètre ({shown(token)}), non lue")
                continue
            if not targets:
                gaps.append(f"{key} : ADR introuvable ({shown(token)})")
                continue
            reciprocal = []
            for target in targets:
                other, why = read_adr(target, root)
                if other is None:
                    gaps.append(f"{key} : {shown(token)} non lisible ({why})")
                    continue
                old, new, other_status, has_header = header(other)
                if not has_header:
                    continue  # ADR antérieure au modèle : réciprocité non contrôlée
                if key == "supersedes" and not other_status.startswith("Superseded"):
                    continue
                back = new if key == "supersedes" else old
                reciprocal.append(any(path in (resolve(b, target.parent, bound) or []) for b in back))
            if reciprocal and not any(reciprocal):
                back_key = "superseded_by" if key == "supersedes" else "supersedes"
                gaps.append(f"{key} : {shown(token)} ne cite pas cette ADR dans `{back_key}`")
    return gaps


def template_placeholders() -> list:
    """Marqueurs `[…]` du gabarit de la skill (hors liens), source unique ; vide si le gabarit est illisible."""
    try:
        skill = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    block = re.search(r"```md\n(.*?)\n```", skill, re.S)
    found = re.findall(r"\[[^\[\]\n]{2,600}\](?!\()", block.group(1)) if block else []
    return sorted({re.sub(r"`[^`\n]*`", "", item) for item in found})


def placeholder_gaps(text: str) -> list:
    """Marqueurs du gabarit restés dans l'ADR, hors code et commentaires."""
    expected = template_placeholders()
    if not expected:
        return ["gabarit de la skill illisible : marqueurs non vérifiables"]
    lines = strip_comments(text).splitlines()
    prose = "\n".join(re.sub(r"`[^`\n]*`", "", line) for line, masked in zip(lines, code_mask(lines)) if not masked)
    return [f"gabarit non rempli : {item[:60]}" for item in expected if item in prose]


def adr_gaps(text: str, path: Path | None = None, root: Path | None = None) -> list:
    """Écarts de forme d'une ADR. Avec `path` et `root` (résolus) : nom, emplacement, numéro et remplacements."""
    gaps = location_gaps(path) if path is not None else []
    gaps += secret_gaps(text)
    gaps += placeholder_gaps(text)
    found = front_matter(text)
    if not found:
        gaps.append("en-tête : front matter absent en tête de fichier (avant le titre H1)")
    meta = found[0] if found else ""
    lines = text.splitlines()
    prose = "\n".join(ln for ln, masked in zip(lines, code_mask(lines)) if not masked)
    if "<!--" in strip_comments(re.sub(r"`[^`\n]*`", "", prose)):
        gaps.append("commentaire HTML non refermé : la suite du document est masquée au rendu")
    secs = sections(text)
    gaps += section_gaps(secs, ADR_SECTIONS)
    status = find_section(secs, "Status")
    values = filled(status[3]) if status else []
    for key in ADR_META:
        keys = [key] + ([ADR_META_REFUS[key]] if values == ["Rejected"] and key in ADR_META_REFUS else [])
        if not any(re.search(rf"^{k}\s*:", meta, re.M) for k in keys):
            gaps.append(f"en-tête : clé « {key} » absente")
    if values == ["Rejected"] and re.search(r"^rejete_(?:par|le)\s*:", meta, re.M):
        for accepted, rejected in ADR_META_REFUS.items():
            if not field(meta, rejected):
                gaps.append(f"en-tête : « {rejected} » absent ou vide")
            if re.search(rf"^{accepted}\s*:", meta, re.M):
                gaps.append(f"en-tête : « {accepted} » interdit avec « {rejected} »")
    if values and (len(values) != 1 or not _STATUS_LINE.fullmatch(values[0])):
        gaps.append("« Status » : une seule ligne attendue, Proposed, Accepted, Rejected, Superseded, Deprecated "
                    "ou « Superseded par [ADR](lien) »")
    date = find_section(secs, "Date de création")
    dates = filled(date[3]) if date else []
    if dates and (len(dates) != 1 or not _DATE.fullmatch(dates[0])):
        gaps.append("« Date de création » : la date YYYY-MM-DD seule est attendue")
    consequences = find_section(secs, "Conséquences")
    if consequences:
        level, _, line, body = consequences
        for name, code in (("Positives", "POS"), ("Négatives", "NEG")):
            part = next((s for s in secs if s[0] > level and line < s[2] <= line + len(body)
                         and norm(s[1]).startswith(norm(name))), None)
            if part is None:
                gaps.append(f"« Conséquences » : sous-rubrique « {name} » absente")
            else:
                gaps += part_gaps(secs, part, name, code)
    alternatives = find_section(secs, "Alternatives étudiées")
    if alternatives:
        gaps += part_gaps(secs, alternatives, "Alternatives étudiées", "ALT")
    if path is not None and root is not None:
        gaps += link_gaps(text, path, root)
    return gaps


def read_adr(path: Path, root: Path | None = None):
    """(texte, "") ou (None, motif d'indisponibilité)."""
    try:
        if root is not None and not path.resolve().is_relative_to(root.resolve()):
            return None, "chemin hors du projet"
        if path.is_symlink() or not path.is_file():
            return None, "fichier absent ou non régulier"
        with path.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    except (OSError, RuntimeError, ValueError):
        return None, "fichier illisible"
    if len(raw) > MAX_BYTES:
        return None, f"plus de {MAX_BYTES} octets"
    return raw.decode("utf-8", errors="replace").replace("\r\n", "\n"), ""


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="Contrôle de forme des ADR")
    parser.add_argument("--root", type=Path, default=Path("."), help="racine du projet")
    parser.add_argument("--path", action="append", required=True, help="ADR relative à la racine (répétable)")
    args = parser.parse_args(argv)
    gap = unavailable = False
    for relative in args.path:
        text, why = read_adr(args.root / relative, args.root)
        print(f"validate_adr — {relative}")
        if text is None:
            unavailable = True
            print(f"- verdict : ⛔ indisponible : {why}")
            continue
        gaps = adr_gaps(text, (args.root / relative).resolve(), args.root.resolve())
        gap = gap or bool(gaps)
        print("- verdict : " + ("⚠️ écart" if gaps else "✅ conforme"))
        for item in gaps:
            print(f"  - {item}")
    return 1 if gap else 2 if unavailable else 0


if __name__ == "__main__":
    sys.exit(main())
