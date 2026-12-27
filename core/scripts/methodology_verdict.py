#!/usr/bin/env python3
"""Découverte de la méthodologie d'un projet : règle déclarative `methodologie/decouverte.json`, lancée en Initialization.

  methodology_verdict.py evaluer --projet P --issue I [--description F]

Déterministe, sans réseau ni Laya, sans question à l'humain. Sources, dans l'ordre du contrat :
  - avec `--description` (la plateforme fournit la description de projet) : la ligne `Méthodologie - <nom>` de la
    description, puis l'ADR du projet ;
  - sans : la ligne `- Méthodologie du projet : <nom>` sous `## Méthodologie` du `README.md` du projet, puis l'ADR du
    projet ;
  - ADR du projet : fichier `decisions/*.md` au statut `Accepted` dont le titre est `Méthodologie de projet - <nom>`.

États :
  - `connue` : toutes les déclarations donnent le même nom ; la première source qui répond est retenue. `Aucune`
    est une valeur connue ;
  - `inconnue` : aucune déclaration ; proposition `OpenSpec` (contrat) ;
  - `a_confirmer` : noms différents (dans une source ou entre sources) ou plusieurs ADR de méthodologie. Aucun choix.

Les blocs de code sont ignorés. Les sources sont des données non fiables : lectures confinées au projet, sans lien
symbolique, taille bornée, lignes de plus de `longueur_ligne_max` caractères ignorées ; seuls le fichier, la ligne et le nom reconnu sont restitués, jamais d'extrait.
Écrit `<projet>/.a-valider/<issue>/verdict_methodologie.json`. Aucune écriture dans la description, le README ni
`decisions/`.

Codes retour : 0 ; 2 (entrée invalide, rien d'écrit). Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))

from security_impact import InputError, read_source  # noqa: E402
from sensorlib import ea, review  # noqa: E402

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / "methodologie" / "decouverte.json"
OUTPUT_NAME = "verdict_methodologie.json"
README = "README.md"
DECISIONS = "decisions"
MAX_ADR = 2_000
ADR_HEAD = 65_536  # octets lus par ADR : titre et statut sont en tête
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_HEADING = re.compile(r"^#{1,2}\s")
_STATUS = re.compile(r"^##\s+Status\s*$", re.IGNORECASE)
_NAME_TRIM = "`*_ \t"
SOURCES = ("description", "readme", "adr")


def load_contract(path: Path = CONTRACT) -> dict[str, Any]:
    """Contrat lu et vérifié ; expressions compilées sous `_re`."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        motifs = data["motifs"]
        compiled = {k: re.compile(motifs[k], re.IGNORECASE) for k in ("description", "readme_section", "readme_ligne", "adr_titre")}
        compiled["nom"] = re.compile(data["nom"])
        for key in ("avec_description", "sans_description"):
            order = data["sources"][key]
            if not order or any(s not in SOURCES for s in order):
                raise ValueError(f"sources.{key} : valeurs parmi {', '.join(SOURCES)}")
        if not compiled["nom"].match(data["proposition"]) or not compiled["nom"].match(data["aucune"]):
            raise ValueError("proposition ou aucune : nom invalide")
        if not isinstance(data.get("repertoires", {}), dict) or not isinstance(motifs["adr_statut"], str):
            raise ValueError("repertoires ou adr_statut invalide")
        if not isinstance(data["longueur_ligne_max"], int) or not 16 <= data["longueur_ligne_max"] <= 4096:
            raise ValueError("longueur_ligne_max : entier entre 16 et 4096")
    except (OSError, ValueError, KeyError, TypeError, re.error) as exc:
        raise InputError(f"contrat illisible : {exc}") from exc
    data["_re"] = compiled
    return data


def lines_outside_code(text: str) -> Iterator[tuple[int, str]]:
    """(numéro, ligne) hors des blocs de code délimités ; un bloc se ferme par une clôture du même caractère, au
    moins aussi longue."""
    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        match = _FENCE.match(line)
        if match:
            mark = match.group(1)
            if not fence:
                fence = mark
                continue
            if mark[0] == fence[0] and len(mark) >= len(fence) and not line.strip()[len(mark):].strip():
                fence = ""
            continue
        if not fence:
            yield number, line


def canonical(raw: str, contract: dict[str, Any]) -> str | None:
    """Nom normalisé (`OpenSpec`, `Aucune` à la casse du contrat), ou None si la valeur n'est pas un nom admis."""
    name = raw.strip(_NAME_TRIM)
    if not contract["_re"]["nom"].match(name):
        return None
    for known in (contract["proposition"], contract["aucune"], *contract.get("repertoires", {})):
        if name.casefold() == known.casefold():
            return known
    return name


def _declarations(lines: Iterator[tuple[int, str]], pattern: re.Pattern[str], fichier: str, contract: dict[str, Any],
                  warnings: list[str]) -> list[dict[str, Any]]:
    found = []
    for number, line in lines:
        if len(line) > contract["longueur_ligne_max"]:
            if pattern.match(line[:contract["longueur_ligne_max"]]):
                warnings.append(f"ligne trop longue ignorée : {fichier}:{number}")
            continue
        match = pattern.match(line)
        if not match:
            continue
        name = canonical(match.group("nom"), contract)
        if name is None:
            warnings.append(f"nom de méthodologie ignoré (forme non admise) : {fichier}:{number}")
            continue
        found.append({"fichier": fichier, "ligne": number, "nom": name})
    return found


def from_description(text: str, fichier: str, contract: dict[str, Any], warnings: list[str]) -> list[dict[str, Any]]:
    return _declarations(lines_outside_code(text), contract["_re"]["description"], fichier, contract, warnings)


def from_readme(text: str, contract: dict[str, Any], warnings: list[str]) -> list[dict[str, Any]]:
    """Déclarations de la (des) section(s) `## Méthodologie`, jusqu'au titre de niveau 1 ou 2 suivant."""
    section: list[tuple[int, str]] = []
    inside = False
    for number, line in lines_outside_code(text):
        if contract["_re"]["readme_section"].match(line):
            inside = True
            continue
        if inside and _HEADING.match(line):
            inside = False
        if inside:
            section.append((number, line))
    return _declarations(iter(section), contract["_re"]["readme_ligne"], README, contract, warnings)


def adr_status(text: str) -> str:
    """Première ligne non vide sous `## Status` (hors blocs de code), en minuscules."""
    lines = iter(lines_outside_code(text))
    for _, line in lines:
        if _STATUS.match(line):
            for _, value in lines:
                if value.strip():
                    return value.strip().strip(_NAME_TRIM).casefold()
            break
    return ""


def from_adrs(projet: Path, contract: dict[str, Any], warnings: list[str]) -> list[dict[str, Any]]:
    """ADR `Accepted` du projet titrées `Méthodologie de projet - <nom>` (premier titre de niveau 1 hors code)."""
    base = ea.confined(projet, DECISIONS)
    if base is None:
        if (projet / DECISIONS).exists() or (projet / DECISIONS).is_symlink():
            warnings.append(f"{DECISIONS}/ ignoré (lien symbolique ou hors projet)")
        return []
    if not base.is_dir():
        return []
    found: list[dict[str, Any]] = []
    for index, path in enumerate(sorted(base.glob("*.md"))):
        if index >= MAX_ADR:
            warnings.append(f"{DECISIONS}/ : plus de {MAX_ADR} fichiers, suite ignorée")
            break
        rel = f"{DECISIONS}/{path.name}"
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as handle:
            text = handle.read(ADR_HEAD).decode("utf-8", errors="replace")
        title = next(((n, line) for n, line in lines_outside_code(text) if line.startswith("# ")), None)
        if title is None or adr_status(text) != contract["motifs"]["adr_statut"]:
            continue
        found += _declarations(iter([title]), contract["_re"]["adr_titre"], rel, contract, warnings)
    return found


def decide(contract: dict[str, Any], order: list[str], found: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Verdict pur : `connue`, `inconnue` ou `a_confirmer` à partir des déclarations par source."""
    names: list[str] = []
    for source in order:
        for decl in found.get(source, []):
            if decl["nom"].casefold() not in {n.casefold() for n in names}:
                names.append(decl["nom"])
    base: dict[str, Any] = {"methodologie": None, "source": None, "repertoire": None, "proposition": None}
    if len(found.get("adr", [])) > 1:
        return {**base, "etat": "a_confirmer", "motif": "plusieurs_adr", "proposition": names}
    for source in order:
        if len({d["nom"].casefold() for d in found.get(source, [])}) > 1:
            return {**base, "etat": "a_confirmer", "motif": f"source_contradictoire:{source}", "proposition": names}
    if len(names) > 1:
        return {**base, "etat": "a_confirmer", "motif": "sources_divergentes", "proposition": names}
    if not names:
        return {**base, "etat": "inconnue", "motif": "aucune_declaration", "proposition": contract["proposition"]}
    source = next(s for s in order if found.get(s))
    name = names[0]
    return {**base, "etat": "connue", "motif": "declare", "methodologie": name, "source": source,
            "repertoire": contract.get("repertoires", {}).get(name)}


def write_output(path: Path, data: dict[str, Any]) -> None:
    """Écriture atomique par un fichier temporaire créé de façon exclusive dans le même répertoire (aucun lien suivi)."""
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    contract = load_contract()
    warnings: list[str] = []
    found: dict[str, list[dict[str, Any]]] = {}
    if args.description:
        order = list(contract["sources"]["avec_description"])
        rel, text = read_source(projet, args.description, "description du projet")
        if "description" in order:
            found["description"] = from_description(text, rel, contract, warnings)
    else:
        order = list(contract["sources"]["sans_description"])
    if "readme" in order:
        try:
            _, text = read_source(projet, README, "README du projet")
        except InputError as exc:
            if (projet / README).exists() or (projet / README).is_symlink():
                warnings.append(str(exc))
            text = ""
        found["readme"] = from_readme(text, contract, warnings)
    if "adr" in order:
        found["adr"] = from_adrs(projet, contract, warnings)
    out_path = review.output_path(projet, OUTPUT_NAME, issue)
    verdict = decide(contract, order, found)
    data = {"version": 1, "issue": issue, "genere_le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "contrat": {"id": contract["id"], "version": contract["version"]}, **verdict, "ordre": order,
            "declarations": {s: found.get(s, []) for s in order}, "avertissements": warnings}
    write_output(out_path, data)
    report = {k: data[k] for k in ("etat", "motif", "methodologie", "source", "repertoire", "proposition")}
    report.update({"sortie": str(out_path), "avertissements": warnings})
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)
    p = sub.add_parser("evaluer")
    p.add_argument("--projet", required=True, help="répertoire du projet")
    p.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")
    p.add_argument("--description", help="fichier de la description du projet, sous le projet (plateforme avec description de projet)")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args)
    except (InputError, review.ReviewError) as exc:
        sys.stderr.write(f"methodology_verdict : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
