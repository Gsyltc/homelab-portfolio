#!/usr/bin/env python3
"""Index des ADR de `decisions/` : présélection ciblée, extraits, maintenance et contrôle.

  adr_index.py [--portee P[,P]] [--composant GLOB]... [--mots a,b] [--actives] [--max N] [--elargir]
  adr_index.py --voisins N
  adr_index.py show N [--sections decision,impl]
  adr_index.py add N
  adr_index.py reconstituer
  adr_index.py valider N
  adr_index.py check [--staged] [--portee P]

Options communes : `--root R` (racine du dépôt, défaut : répertoire courant).

Un fichier d'index par ADR : `decisions/index/NNNN.json` (`NNNN-<slug>.json` quand le numéro est
porté par plusieurs ADR). Champs rédigés : `portee` (core | homelab | matching-cv-ao | hors-workflow),
`composants` (chemins ou globs), `mots_cles`, `resume`, `empreinte`. Titre, statut, `supersedes` /
`superseded_by` et date sont lus dans l'ADR à chaque requête, jamais stockés. Les ADR ne sont jamais
modifiées. Une ADR est un fichier `decisions/NNNN-*.md` qui porte une section `## Status`.

Requête : classe les ADR par correspondance de composant (poids fort), puis `mots_cles`, puis texte du
`resume` et du titre. `--portee` filtre (liste séparée par des virgules). `--actives` écarte les ADR
`Rejected` et les ADR remplacées ; le score d'une ADR remplacée est reporté sur la tête de sa chaîne
`superseded_by`. Sortie : `--max` lignes (5, ou 15 avec `--elargir`) puis le nombre d'ADR liées non
affichées. Sans `--composant`, le classement repose sur les mots-clés seuls.

`show` : `--sections` parmi decision, impl, contexte, consequences, alternatives, criteres,
historique, references (le statut est toujours affiché). Sans `--sections` : ADR complète.
`--voisins` : ADR citées par N et ADR qui citent N (aucun suivi automatique).
`add` : crée l'entrée (portée et composants déduits des chemins cités, reste = `A_COMPLETER`), puis
liste les ADR actives à qualifier : citées par la nouvelle ADR ou partageant un composant. Chaque lien
reçoit un verdict validé : remplace, amende, complète ou dépend de.
`reconstituer` : sur un clone sans `decisions/index/`, crée toutes les entrées sans saisie (portée déduite du
titre, puis des chemins cités, puis des mentions ; `resume` = titre ; `mots_cles` = mots du titre). Refusé si
l'index existe.
`valider` : recalcule `empreinte` après relecture de l'entrée.
`check` : contrôle de complétude et de cohérence (code 1 en cas d'écart). `--staged` lit l'état indexé
par git (hook pre-commit) au lieu de l'arbre de travail. Erreurs de remplacement : ADR `Superseded` sans
`superseded_by` ni remplaçante ; `superseded_by` dont la cible ne cite pas l'ADR dans `supersedes`.
Erreur aussi quand une ADR créée à partir de `RELATIONS_TYPEES_DEPUIS` cite, dans ses `Références`,
une ADR active sans type de relation (remplace, complète, dépend de) ; les ADR de `supersedes` sont typées.

`empreinte` : hachage des sections Contexte, Décision, Notes d'implémentation et Historique des
amendements. Le statut est exclu : un changement de statut ne demande aucune mise à jour.

Bibliothèque standard seule, Python >= 3.9.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

PORTEES = ("core", "homelab", "matching-cv-ao", "hors-workflow")
PLACEHOLDER = "A_COMPLETER"
WORKFLOWS = ("core", "homelab", "matching-cv-ao")
ENTRY_FIELDS = ("portee", "composants", "mots_cles", "resume", "empreinte")
# Date de création (incluse) à partir de laquelle un lien vers une ADR active doit porter un type de relation.
RELATIONS_TYPEES_DEPUIS = "2026-12-20"
RELATION_MOTS = ("remplace", "complete", "depend de")  # pliés (sans accent, minuscules)
MAX_CANDIDATES = 10
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")

# clé de section -> début (plié) du titre `## `
SECTIONS = {
    "status": "status",
    "date": "date de creation",
    "contexte": "contexte",
    "decision": "decision",
    "criteres": "criteres de decision",
    "consequences": "consequences",
    "alternatives": "alternatives etudiees",
    "impl": "notes d'implementation",
    "historique": "historique des amendements",
    "references": "references",
}
FINGERPRINT_SECTIONS = ("contexte", "decision", "impl", "historique")
SHOW_ORDER = tuple(SECTIONS)

W_COMPOSANT, W_MOT_CLE, W_TEXTE = 10, 3, 1
MAX_DEFAULT, MAX_ELARGI = 5, 15

FENCE_RE = re.compile(r"^\s*(```|~~~)")
ADR_FILE_RE = re.compile(r"^(\d{4})-.+\.md$")
LINK_RE = re.compile(r"\b(\d{4}-[a-z0-9][a-z0-9-]*)\.md")
MENTION_RE = re.compile(r"\bADR[ -]?(\d{4})\b")
PATH_RE = re.compile(r"\b((?:core|homelab|matching-cv-ao)/[\w./*-]*[\w*/])")
STATUS_LINK_RE = re.compile(r"\(([^)\s]+\.md)\)")


def fold(text: str) -> str:
    """Minuscules, sans accents, apostrophe droite : base des comparaisons."""
    text = text.replace("\u2019", "'")
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


# --------------------------------------------------------------------------- parsing d'une ADR


@dataclass
class Adr:
    name: str  # nom de fichier
    number: str
    title: str
    status_line: str
    status: str  # accepted | proposed | rejected | superseded | autre mot
    date: str
    supersedes: list[str]
    superseded_by: list[str]
    sections: list[tuple[str, str]]  # (titre brut, corps normalisé)
    text: str = field(repr=False, default="")

    @property
    def stem(self) -> str:
        return self.name[:-3]

    def section_item(self, key: str) -> tuple[str, str] | None:
        prefix = SECTIONS[key]
        for heading, body in self.sections:
            if fold(heading).startswith(prefix):
                return heading, body
        return None

    def section(self, key: str) -> str | None:
        item = self.section_item(key)
        return item[1] if item else None


def _split_front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end < 0:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip("\"'")
    newline = text.find("\n", end + 1)
    return meta, text[newline + 1:] if newline >= 0 else ""


def _split_sections(body: str) -> tuple[str, list[tuple[str, str]]]:
    """Titre H1 puis liste (titre brut, corps) des sections `## ` hors blocs de code."""
    title, current, sections, lines = "", None, [], []
    in_fence = False

    def close() -> None:
        if current is not None:
            text = "\n".join(line.rstrip() for line in lines).strip()
            sections.append((current, text))

    for line in body.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.startswith("## "):
            close()
            current, lines = line[3:].strip(), []
            continue
        elif not in_fence and not title and current is None and line.startswith("# "):
            title = line[2:].strip()
            continue
        if current is not None:
            lines.append(line)
    close()
    return title, sections


def _tokens(value: str) -> list[str]:
    return [t.strip() for t in value.split(",") if t.strip()]


def parse_adr(name: str, text: str) -> Adr | None:
    """None si le fichier n'est pas une ADR (aucune section `## Status`)."""
    text = text.replace("\r\n", "\n")
    meta, body = _split_front_matter(text)
    title, sections = _split_sections(body)
    found = {}
    for key in ("status", "date"):
        item = next((c for h, c in sections if fold(h).startswith(SECTIONS[key])), None)
        found[key] = item
    status_body = found["status"]
    if status_body is None:
        return None
    status_line = next((ln.strip() for ln in status_body.splitlines() if ln.strip()), "")
    words = re.findall(r"[A-Za-z]+", status_line.replace("*", ""))
    superseded_by = _tokens(meta.get("superseded_by", ""))
    superseded_by += STATUS_LINK_RE.findall(status_line)
    date_body = found["date"] or ""
    return Adr(
        name=name,
        number=name[:4],
        title=title or name,
        status_line=status_line,
        status=words[0].lower() if words else "",
        date=next((ln.strip() for ln in date_body.splitlines() if ln.strip()), ""),
        supersedes=_tokens(meta.get("supersedes", "")),
        superseded_by=superseded_by,
        sections=sections,
        text=text,
    )


def fingerprint(adr: Adr) -> str:
    digest = hashlib.sha256()
    for key in FINGERPRINT_SECTIONS:
        digest.update(f"{key}\0{adr.section(key) or ''}\0".encode("utf-8"))
    return digest.hexdigest()[:16]


# --------------------------------------------------------------------------- accès aux fichiers


class Source:
    """Lecture de `decisions/` : arbre de travail, ou état indexé par git (`staged`)."""

    def __init__(self, root: Path, staged: bool = False) -> None:
        self.root, self.staged = root, staged

    def _git(self, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        if done.returncode != 0:
            raise SystemExit(f"git {' '.join(args)} : {done.stderr.strip()}")
        return done.stdout

    def _files(self) -> list[str]:
        if self.staged:
            return sorted(self._git("ls-files", "--", "decisions").splitlines())
        base = self.root / "decisions"
        return sorted(p.relative_to(self.root).as_posix() for p in base.rglob("*") if p.is_file())

    def read(self, rel: str) -> str:
        if self.staged:
            return self._git("show", f":{rel}")
        return (self.root / rel).read_text(encoding="utf-8")

    def adrs(self) -> list[Adr]:
        found = []
        for rel in self._files():
            parts = rel.split("/")
            if len(parts) == 2 and ADR_FILE_RE.match(parts[1]):
                adr = parse_adr(parts[1], self.read(rel))
                if adr:
                    found.append(adr)
        return found

    def entries(self) -> tuple[dict[str, dict], dict[str, str]]:
        """(entrées lisibles par clé, erreurs de lecture par clé)."""
        good, bad = {}, {}
        for rel in self._files():
            parts = rel.split("/")
            if len(parts) != 3 or parts[1] != "index" or not parts[2].endswith(".json"):
                continue
            key = parts[2][:-5]
            try:
                data = json.loads(self.read(rel))
            except ValueError as exc:
                bad[key] = f"JSON illisible ({exc})"
                continue
            problem = entry_shape_error(data)
            if problem:
                bad[key] = problem
            else:
                good[key] = data
        return good, bad


def entry_shape_error(data: object) -> str | None:
    if not isinstance(data, dict):
        return "l'entrée n'est pas un objet JSON"
    missing = [f for f in ENTRY_FIELDS if f not in data]
    if missing:
        return "champs absents : " + ", ".join(missing)
    for name in ("composants", "mots_cles"):
        if not isinstance(data[name], list) or not all(isinstance(v, str) for v in data[name]):
            return f"`{name}` doit être une liste de textes"
    for name in ("portee", "resume", "empreinte"):
        if not isinstance(data[name], str):
            return f"`{name}` doit être un texte"
    if not data["resume"].strip():
        return "`resume` vide"
    return None


def entry_key(adr: Adr, adrs: list[Adr]) -> str:
    """Numéro seul, ou nom complet quand plusieurs ADR portent le même numéro."""
    return adr.number if sum(a.number == adr.number for a in adrs) == 1 else adr.stem


# --------------------------------------------------------------------------- références et remplacements


def resolve(token: str, adrs: list[Adr]) -> list[Adr]:
    """ADR désignées par un numéro (`0032`, `ADR-0032`), un nom (avec ou sans `.md`) ou un chemin."""
    t = token.strip().strip("`'\"").rsplit("/", 1)[-1]
    t = t[:-3] if t.endswith(".md") else t
    t = re.sub(r"^ADR[ -]?", "", t, flags=re.I)
    exact = [a for a in adrs if a.stem == t]
    if exact:
        return exact
    if re.fullmatch(r"\d{1,4}", t):
        return [a for a in adrs if a.number == t.zfill(4)]
    return []


def resolve_one(token: str, adrs: list[Adr]) -> Adr:
    found = resolve(token, adrs)
    if not found:
        raise SystemExit(f"ADR introuvable : {token}")
    if len(found) > 1:
        raise SystemExit(f"{token} est ambigu, préciser : " + ", ".join(a.stem for a in found))
    return found[0]


def successors(adrs: list[Adr]) -> dict[str, set[str]]:
    """Pour chaque ADR (nom), les ADR qui la remplacent : `superseded_by`, lien du statut, ou ADR
    `Accepted` qui la cite dans `supersedes`."""
    succ: dict[str, set[str]] = {a.stem: set() for a in adrs}
    for a in adrs:
        for token in a.superseded_by:
            succ[a.stem].update(t.stem for t in resolve(token, adrs))
        if a.status == "accepted":
            for token in a.supersedes:
                for target in resolve(token, adrs):
                    succ[target.stem].add(a.stem)
    for stem in succ:
        succ[stem].discard(stem)
    return succ


def is_replaced(adr: Adr, succ: dict[str, set[str]]) -> bool:
    return adr.status == "superseded" or bool(succ[adr.stem])


def chain_heads(stem: str, adrs: list[Adr], succ: dict[str, set[str]]) -> list[str]:
    """Têtes de chaîne (ADR non remplacées) atteintes en suivant les remplaçantes."""
    by_stem = {a.stem: a for a in adrs}
    seen, heads, stack = {stem}, [], [stem]
    while stack:
        for nxt in sorted(succ[stack.pop()]):
            if nxt in seen:
                continue
            seen.add(nxt)
            if is_replaced(by_stem[nxt], succ):
                stack.append(nxt)
            else:
                heads.append(nxt)
    return heads


def cited(adr: Adr, adrs: list[Adr]) -> set[str]:
    """Noms des ADR citées par `adr` (liens, mentions `ADR-NNNN`, `supersedes`, `superseded_by`)."""
    found: set[str] = set()
    for stem in LINK_RE.findall(adr.text):
        found.update(t.stem for t in resolve(stem, adrs))
    for number in MENTION_RE.findall(adr.text):
        found.update(t.stem for t in resolve(number, adrs))
    for token in adr.supersedes + adr.superseded_by:
        found.update(t.stem for t in resolve(token, adrs))
    found.discard(adr.stem)
    return found


# --------------------------------------------------------------------------- requête


def _norm_path(value: str) -> str:
    value = value.strip()
    for suffix in ("/**", "/*", "/"):
        if value.endswith(suffix):
            value = value[: -len(suffix)]
    return value


def path_match(a: str, b: str) -> bool:
    """Deux chemins ou globs se recoupent : glob, ou l'un est un répertoire parent de l'autre."""
    a, b = _norm_path(a), _norm_path(b)
    if not a or not b:
        return False
    return (
        a == b
        or fnmatch.fnmatchcase(a, b)
        or fnmatch.fnmatchcase(b, a)
        or a.startswith(b + "/")
        or b.startswith(a + "/")
    )


def score_entry(adr: Adr, entry: dict, composants: list[str], mots: list[str]) -> tuple[int, list[str]]:
    score, reasons = 0, []
    hit = [c for c in entry["composants"] if any(path_match(c, q) for q in composants)]
    if hit:
        score += W_COMPOSANT * len(hit)
        reasons.append("composant " + ",".join(hit[:2]))
    keywords = [fold(m) for m in mots]
    tags = [fold(t) for t in entry["mots_cles"]]
    tag_hit = [m for m in keywords if any(m == t or m in t for t in tags)]
    if tag_hit:
        score += W_MOT_CLE * len(tag_hit)
        reasons.append("mots_cles " + ",".join(tag_hit))
    text = fold(entry["resume"] + " " + adr.title)
    text_hit = [m for m in keywords if m not in tag_hit and m in text]
    if text_hit:
        score += W_TEXTE * len(text_hit)
        reasons.append("texte " + ",".join(text_hit))
    return score, reasons


@dataclass
class Match:
    adr: Adr
    score: int
    reasons: list[str]


def query(
    adrs: list[Adr],
    entries: dict[str, dict],
    *,
    portees: list[str],
    composants: list[str],
    mots: list[str],
    actives: bool,
) -> list[Match]:
    by_stem = {a.stem: a for a in adrs}
    succ = successors(adrs)
    scored: dict[str, Match] = {}
    for adr in adrs:
        entry = entries.get(entry_key(adr, adrs))
        if entry is not None:
            score, reasons = score_entry(adr, entry, composants, mots)
            scored[adr.stem] = Match(adr, score, reasons)
    if actives:
        for stem, match in list(scored.items()):
            if not is_replaced(match.adr, succ):
                continue
            if match.score:
                for head in chain_heads(stem, adrs, succ):
                    if head in scored and scored[head].score < match.score:
                        scored[head].score = match.score
                        scored[head].reasons = [f"remplace {match.adr.number}"] + scored[head].reasons
        scored = {
            s: m for s, m in scored.items() if m.adr.status != "rejected" and not is_replaced(by_stem[s], succ)
        }
    result = []
    signals = bool(composants or mots)
    for match in scored.values():
        entry = entries[entry_key(match.adr, adrs)]
        if portees and entry["portee"] not in portees:
            continue
        if signals and match.score == 0:
            continue
        if not signals:
            match.reasons = ["portée seule"]
        result.append(match)
    result.sort(key=lambda m: (-m.score, -int(m.adr.number), m.adr.name))
    return result


def describe(adr: Adr, summary: str, reason: str) -> str:
    tag = "" if adr.status == "accepted" else f"[{adr.status_line.split(' par ')[0]}] "
    return f"{adr.number} | {tag}{adr.title} | {summary} | {reason}"


# --------------------------------------------------------------------------- add / valider / check


def deduce(adr: Adr) -> tuple[str, list[str]]:
    """(portée, composants) déduits des chemins cités par l'ADR."""
    counts: dict[str, int] = {}
    for path in PATH_RE.findall(adr.text):
        path = path.rstrip(".,;:/")
        counts[path] = counts.get(path, 0) + 1
    paths = sorted(counts, key=lambda p: (-counts[p], p))[:10]
    per_workflow = {w: sum(n for p, n in counts.items() if p.startswith(w + "/")) for w in WORKFLOWS}
    cited_workflows = {w: n for w, n in per_workflow.items() if n}
    if not cited_workflows:
        return "hors-workflow", []
    total = sum(cited_workflows.values())
    best, best_n = max(cited_workflows.items(), key=lambda kv: kv[1])
    portee = best if len(cited_workflows) == 1 or best_n * 2 > total else PLACEHOLDER
    return portee, sorted(paths)


def workflow_of(adr: Adr) -> str:
    """Portée d'une ADR sans saisie : workflow nommé dans le titre, sinon majoritaire dans les chemins
    cités, sinon le plus mentionné ; `hors-workflow` si aucun."""
    def mentions(text: str) -> dict:
        return {w: len(re.findall(rf"(?<![\w-]){w}(?![\w-])", text)) for w in WORKFLOWS}

    named = [w for w, n in mentions(fold(adr.title)).items() if n]
    if len(named) == 1:
        return named[0]
    paths = PATH_RE.findall(adr.text)
    counts = {w: sum(p.startswith(w + "/") for p in paths) for w in WORKFLOWS} if paths else mentions(fold(adr.text))
    best = max(WORKFLOWS, key=lambda w: counts[w])
    return best if counts[best] else "hors-workflow"


def write_entry(src: Source, key: str, entry: dict) -> Path:
    path = src.root / "decisions" / "index" / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def workflow_adrs(src: Source, portee: str) -> list:
    """ADR de la portée et ADR communes (`hors-workflow`) ; une ADR sans entrée ou à portée invalide est gardée (échec fermé)."""
    adrs = src.adrs()
    entries, _ = src.entries()
    return [a for a in adrs
            if entries.get(entry_key(a, adrs), {}).get("portee") not in set(PORTEES) - {portee, "hors-workflow"}]


def check(src: Source, portee: str | None = None) -> list[str]:
    adrs = src.adrs()
    entries, unreadable = src.entries()
    errors: list[str] = []
    keys = {entry_key(a, adrs): a for a in adrs}
    for key in sorted(keys):
        if key not in entries and key not in unreadable:
            errors.append(f"sans-entree {key} : aucune entrée decisions/index/{key}.json")
    for key in sorted(set(entries) | set(unreadable)):
        if key not in keys:
            errors.append(f"entree-orpheline {key} : aucune ADR ne correspond à decisions/index/{key}.json")
    for key in sorted(unreadable):
        if key in keys:
            errors.append(f"entree-invalide {key} : {unreadable[key]}")
    for key in sorted(entries):
        if key not in keys:
            continue
        entry, adr = entries[key], keys[key]
        if PLACEHOLDER in json.dumps(entry, ensure_ascii=False):
            errors.append(f"a-completer {key} : l'entrée contient {PLACEHOLDER}")
        elif entry["portee"] not in PORTEES:
            errors.append(f"portee-invalide {key} : `{entry['portee']}` hors de {', '.join(PORTEES)}")
        if not any(v.strip() for v in entry["composants"] + entry["mots_cles"]):
            errors.append(f"cibles-vides {key} : `composants` et `mots_cles` sont vides")
        if entry["empreinte"] != fingerprint(adr):
            errors.append(f"empreinte-perimee {key} : relire l'entrée puis `adr_index.py valider {key}`")
    for adr in adrs:
        for token in adr.supersedes + adr.superseded_by:
            if not resolve(token, adrs):
                errors.append(f"supersedes-inexistant {adr.number} : "
                              f"`{token if re.fullmatch(r'[0-9]{4}(?:-[a-z0-9.-]{1,80})?', token) else 'valeur non affichée'}` "
                              f"ne désigne aucune ADR ({adr.name})")
    errors.extend(replacement_errors(adrs))
    errors.extend(relation_errors(adrs))
    if portee:
        # 2e mot d'une erreur : clé ou numéro de l'ADR ; une entrée orpheline reste toujours signalée.
        kept = {x for a in workflow_adrs(src, portee) for x in (a.number, a.stem)}
        errors = [e for e in errors if e.startswith("entree-orpheline") or e.split(" ")[1] in kept]
    return errors


def replacement_errors(adrs: list[Adr]) -> list[str]:
    """Cohérence `Superseded` ⇄ `supersedes` / `superseded_by`. Une ADR `Accepted` remplacée en partie
    (`supersedes` d'une remplaçante, sans `superseded_by`) reste valide."""
    errors: list[str] = []
    succ = successors(adrs)
    for adr in adrs:
        if adr.status == "superseded" and not adr.superseded_by and not succ[adr.stem]:
            errors.append(f"remplacement-sans-remplacante {adr.number} : statut Superseded sans `superseded_by` "
                          f"ni ADR qui la remplace ({adr.name})")
        targets = {t.stem: t for tok in adr.superseded_by for t in resolve(tok, adrs)}
        for stem in sorted(targets):
            target = targets[stem]
            if target.stem != adr.stem:
                cited_back = {t.stem for tok in target.supersedes for t in resolve(tok, adrs)}
                if adr.stem not in cited_back:
                    errors.append(f"remplacement-non-reciproque {adr.number} : `superseded_by` désigne {target.number}, "
                                  f"qui ne cite pas {adr.number} dans `supersedes` ({adr.name})")
    return errors


def relation_errors(adrs: list[Adr]) -> list[str]:
    """ADR créées à partir de `RELATIONS_TYPEES_DEPUIS` : un lien de `Références` vers une ADR active
    porte, après le lien, un type de relation (remplace, complète, dépend de)."""
    succ = successors(adrs)
    by_stem = {a.stem: a for a in adrs}
    found: list[str] = []
    for adr in adrs:
        if not DATE_RE.fullmatch(adr.date) or adr.date < RELATIONS_TYPEES_DEPUIS:
            continue
        declared = {t.stem for tok in adr.supersedes for t in resolve(tok, adrs)}
        untyped: list[str] = []
        for line in (adr.section("references") or "").splitlines():
            links = list(LINK_RE.finditer(line))
            if not links:
                continue
            targets = {t.stem for m in links for t in resolve(m.group(1), adrs)}
            targets -= declared | {adr.stem}
            active = sorted(s for s in targets if by_stem[s].status != "rejected" and not is_replaced(by_stem[s], succ))
            if active and not any(word in fold(line[links[-1].end():]) for word in RELATION_MOTS):
                untyped.extend(by_stem[s].number for s in active)
        if untyped:
            found.append(f"relation-non-typee {adr.number} : `Références` cite {', '.join(sorted(set(untyped)))} "
                         f"sans type de relation (remplace, complète, dépend de) ({adr.name})")
    return found


def candidates(new: Adr, composants: list[str], adrs: list[Adr], entries: dict[str, dict]) -> list[tuple[Adr, str]]:
    """ADR actives à qualifier pour `new` : citées par elle ou partageant un composant."""
    succ = successors(adrs)
    cited_by_new = cited(new, adrs)
    declared = {t.stem for tok in new.supersedes for t in resolve(tok, adrs)}
    found: list[tuple[Adr, str]] = []
    for adr in adrs:
        if adr.stem == new.stem or adr.status == "rejected" or is_replaced(adr, succ):
            continue
        reasons = []
        if adr.stem in declared:
            reasons.append("déclarée dans supersedes")
        elif adr.stem in cited_by_new:
            reasons.append("citée par la nouvelle ADR")
        entry = entries.get(entry_key(adr, adrs))
        hit = [c for c in (entry["composants"] if entry else []) if any(path_match(c, q) for q in composants)]
        if hit:
            reasons.append("composant " + ",".join(hit[:2]))
        if reasons:
            found.append((adr, "; ".join(reasons)))
    found.sort(key=lambda item: (not item[1].startswith(("déclarée", "citée")), -int(item[0].number), item[0].name))
    return found


# --------------------------------------------------------------------------- commandes


def cmd_query(args: argparse.Namespace) -> int:
    src = Source(args.root)
    adrs = src.adrs()
    if args.voisins:
        target = resolve_one(args.voisins, adrs)
        entries, _ = src.entries()
        outgoing = cited(target, adrs)
        incoming = {a.stem for a in adrs if target.stem in cited(a, adrs)}
        for stem in sorted(outgoing | incoming):
            adr = next(a for a in adrs if a.stem == stem)
            entry = entries.get(entry_key(adr, adrs), {})
            way = "cite et cité par" if stem in outgoing and stem in incoming else (
                "citée par " + target.number if stem in outgoing else "cite " + target.number)
            print(describe(adr, entry.get("resume", ""), way))
        if not (outgoing | incoming):
            print("Aucune ADR liée.")
        return 0
    entries, bad = src.entries()
    for key, problem in sorted(bad.items()):
        print(f"entrée {key} ignorée : {problem}", file=sys.stderr)
    portees = [p.strip() for p in (args.portee or "").split(",") if p.strip()]
    unknown = [p for p in portees if p not in PORTEES]
    if unknown:
        raise SystemExit(f"portée inconnue : {', '.join(unknown)} (attendu : {', '.join(PORTEES)})")
    mots = [m.strip() for m in (args.mots or "").split(",") if m.strip()]
    composants = args.composant or []
    if not (portees or composants or mots):
        raise SystemExit("préciser au moins --portee, --composant ou --mots")
    limit = args.max if args.max is not None else (MAX_ELARGI if args.elargir else MAX_DEFAULT)
    matches = query(adrs, entries, portees=portees, composants=composants, mots=mots, actives=args.actives)
    for match in matches[:limit]:
        entry = entries[entry_key(match.adr, adrs)]
        print(describe(match.adr, entry["resume"], "; ".join(match.reasons)))
    hidden = len(matches) - min(limit, len(matches))
    if not matches:
        print("Aucune ADR correspondante." + ("" if entries else " Index vide."))
    elif hidden:
        print(f"{hidden} autres ADR faiblement liées non affichées")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    adrs = Source(args.root).adrs()
    adr = resolve_one(args.adr, adrs)
    if not args.sections:
        print(adr.text.rstrip("\n"))
        return 0
    wanted = [s.strip() for s in args.sections.split(",") if s.strip()]
    unknown = [s for s in wanted if s not in SECTIONS]
    if unknown:
        raise SystemExit(f"section inconnue : {', '.join(unknown)} (attendu : {', '.join(SECTIONS)})")
    print(f"# {adr.number} — {adr.title}")
    for key in SHOW_ORDER:
        if key == "status" or key in wanted:
            item = adr.section_item(key)
            print(f"\n## {item[0] if item else key}\n")
            print(item[1] if item else "(section absente)")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    src = Source(args.root)
    adrs = src.adrs()
    adr = resolve_one(args.adr, adrs)
    key = entry_key(adr, adrs)
    existing, bad = src.entries()
    if key in existing or key in bad:
        raise SystemExit(f"decisions/index/{key}.json existe déjà")
    portee, composants = deduce(adr)
    entry = {
        "portee": portee,
        "composants": composants,
        "mots_cles": [PLACEHOLDER],
        "resume": PLACEHOLDER,
        "empreinte": fingerprint(adr),
    }
    path = write_entry(src, key, entry)
    print(f"{path.relative_to(src.root).as_posix()} créé : compléter `resume`, `mots_cles` et vérifier "
          f"`portee`/`composants`, puis `adr_index.py check`.")
    found = candidates(adr, composants, adrs, existing)
    if not found:
        print("Aucune ADR active liée à qualifier.")
        return 0
    print("ADR actives à qualifier avant rédaction (remplace, amende, complète, dépend de) :")
    for other, reason in found[:MAX_CANDIDATES]:
        print(describe(other, existing.get(entry_key(other, adrs), {}).get("resume", ""), reason))
    if len(found) > MAX_CANDIDATES:
        print(f"{len(found) - MAX_CANDIDATES} autres ADR actives non affichées")
    return 0


def cmd_reconstituer(args: argparse.Namespace) -> int:
    src = Source(args.root)
    index = src.root / "decisions" / "index"
    if index.exists() or index.is_symlink():
        raise SystemExit("decisions/index/ existe déjà : utiliser `add` ou `valider`")
    adrs = src.adrs()
    if not adrs:
        raise SystemExit("aucune ADR dans decisions/")
    entries = {}
    for adr in adrs:
        words = [w for w in re.findall(r"[a-z0-9-]{5,}", fold(adr.title))]
        entries[entry_key(adr, adrs)] = {
            "portee": workflow_of(adr),
            "composants": deduce(adr)[1],
            "mots_cles": list(dict.fromkeys(words))[:6] or ["adr"],
            "resume": adr.title,
            "empreinte": fingerprint(adr),
        }
    for key, entry in entries.items():
        write_entry(src, key, entry)
    print(f"{len(entries)} entrées créées dans decisions/index/")
    return 0


def cmd_valider(args: argparse.Namespace) -> int:
    src = Source(args.root)
    adrs = src.adrs()
    adr = resolve_one(args.adr, adrs)
    key = entry_key(adr, adrs)
    entries, bad = src.entries()
    if key in bad:
        raise SystemExit(f"entrée {key} invalide : {bad[key]}")
    if key not in entries:
        raise SystemExit(f"aucune entrée decisions/index/{key}.json : utiliser `add {adr.number}`")
    entry = entries[key]
    new = fingerprint(adr)
    if entry["empreinte"] == new:
        print(f"{key} : empreinte inchangée")
    else:
        entry["empreinte"] = new
        write_entry(src, key, entry)
        print(f"{key} : empreinte mise à jour")
    if PLACEHOLDER in json.dumps(entry, ensure_ascii=False):
        print(f"attention : l'entrée {key} contient encore {PLACEHOLDER}", file=sys.stderr)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    src = Source(args.root, staged=args.staged)
    if args.portee and args.portee not in PORTEES:
        raise SystemExit(f"portée inconnue : {args.portee}")
    errors = check(src, args.portee)
    for line in errors:
        print(f"erreur {line}")
    if errors:
        print(f"{len(errors)} écart(s) dans l'index des ADR", file=sys.stderr)
        return 1
    print("Index des ADR conforme")
    return 0


def build_parsers() -> tuple[argparse.ArgumentParser, argparse.ArgumentParser]:
    default_root = Path(".")

    def common(p: argparse.ArgumentParser, top: bool = False) -> None:
        # `--root` accepté avant ou après la sous-commande ; la valeur du sous-parseur prime si elle est donnée.
        p.add_argument("--root", type=Path, default=default_root if top else argparse.SUPPRESS, help="racine du dépôt")

    q = argparse.ArgumentParser(
        prog="adr_index.py",
        description="Présélection des ADR pertinentes. Sous-commandes : show, add, valider, check.",
    )
    common(q, top=True)
    q.add_argument("--portee", help="portée(s) séparées par des virgules : " + ", ".join(PORTEES))
    q.add_argument("--composant", action="append", help="chemin ou glob visé (répétable)")
    q.add_argument("--mots", help="mots-clés séparés par des virgules")
    q.add_argument("--actives", action="store_true", help="écarte les ADR Rejected et les ADR remplacées")
    q.add_argument("--max", type=int, help=f"nombre de lignes (défaut {MAX_DEFAULT})")
    q.add_argument("--elargir", action="store_true", help=f"élargit à {MAX_ELARGI} lignes")
    q.add_argument("--voisins", metavar="N", help="ADR citées par N ou qui citent N")
    q.set_defaults(func=cmd_query)

    sub = argparse.ArgumentParser(prog="adr_index.py")
    common(sub, top=True)
    subs = sub.add_subparsers(dest="cmd", required=True)
    s = subs.add_parser("show", help="affiche une ADR ou certaines sections")
    common(s)
    s.add_argument("adr")
    s.add_argument("--sections", help="parmi : " + ", ".join(s for s in SECTIONS if s != "status"))
    s.set_defaults(func=cmd_show)
    for name, func, text in (
        ("add", cmd_add, "crée l'entrée d'index d'une ADR"),
        ("valider", cmd_valider, "recalcule l'empreinte d'une entrée"),
    ):
        p = subs.add_parser(name, help=text)
        common(p)
        p.add_argument("adr")
        p.set_defaults(func=func)
    r = subs.add_parser("reconstituer", help="crée l'index d'un clone qui n'en a pas")
    common(r)
    r.set_defaults(func=cmd_reconstituer)
    c = subs.add_parser("check", help="contrôle l'index")
    common(c)
    c.add_argument("--staged", action="store_true", help="lit l'état indexé par git")
    c.add_argument("--portee", help="limite aux ADR d'une portée")
    c.set_defaults(func=cmd_check)
    return q, sub


def has_subcommand(argv: list[str]) -> bool:
    """Un mot de sous-commande hors valeur d'option (`--mots check` reste une requête)."""
    with_value = {"--root", "--portee", "--composant", "--mots", "--max", "--voisins"}
    skip = False
    for token in argv:
        if skip:
            skip = False
        elif token in with_value:
            skip = True
        elif token in ("show", "add", "valider", "check", "reconstituer"):
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    query_parser, sub_parser = build_parsers()
    parser = sub_parser if has_subcommand(argv) else query_parser
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
