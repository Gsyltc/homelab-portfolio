#!/usr/bin/env python3
"""Part « revue pair » (+10 %) de la checklist d'architecture, constatée sur l'enregistrement d'un commentaire.

  peer_review.py constater --projet P --issue I --element E --annonce F [--commentaire C]
  peer_review.py accepter  --projet P --issue I --element E --annonce F [--commentaire C]
  peer_review.py retirer   --projet P --issue I --element E --annonce F [--commentaire C]
  peer_review.py lire      --projet P --issue I
  peer_review.py elements

Le prédicat a sa source unique dans `core/common/protocols/architecture-checklist.md`, section 3 ; ce script
l'applique et ne le redéfinit pas. `--annonce` est l'enregistrement du commentaire exporté tel quel de la plateforme
d'exécution (format et commande d'export : `core/common/protocols/plateforme.md`), sous le projet. Un export de fil
(liste) exige `--commentaire`, l'identifiant du commentaire visé. Les faits (type et identifiant de l'auteur, humains
mentionnés, hors texte cité : bloc de code, code en ligne, ligne de citation) sont extraits ici, jamais recopiés par
l'agent. Les identifiants sont comparés sans casse.

Règle, calculée ici et jamais par un agent :
  - auteur qui n'est pas un humain : refus, code 2, rien d'écrit (les trois sous-commandes d'écriture) ;
  - élément hors de la liste fixe des 15 éléments (`elements`) : refus, code 2 ;
  - `constater` : pair = l'humain mentionné s'il y en a un seul, sinon l'auteur ; plusieurs humains mentionnés : refus
    (pair ambigu), code 2. Pair identique à l'acceptant déjà enregistré : part 0, motif `pair_egal_acceptant` ; sinon
    part 1, motif `revue_constatee` ;
  - `accepter` : enregistre l'acceptant (l'auteur). S'il est le pair, la part repasse à 0, motif `pair_egal_acceptant`.
    La part « acceptation humaine » n'est pas calculée ici ;
  - `retirer` : part 0, motif `retiree`. Avec `accepter`, seule voie de 1 vers 0.
`lire` rend, pour les 15 éléments, `part` (0 ou 1), `pair`, `acceptant`, `reference` et `motif`. Fichier absent,
refusé, illisible ou modifié (empreinte) : toutes les parts à 0, code 1. Jamais 1 par défaut.

Écriture atomique sous verrou exclusif voisin, seulement si l'empreinte du fichier est celle lue au départ ; sinon code
2, rien d'écrit. Chaque écriture ajoute une entrée à `historique` (action, élément, référence, empreinte de
l'enregistrement, avant, après, motif) ; aucune entrée n'est évincée (fichier au-delà de la borne : code 2). L'empreinte
détecte une écriture hors script, pas une falsification qui la recalcule ; l'enregistrement fourni n'est pas
authentifié (sa référence et son empreinte sont tracées pour être recoupées).

Écrit `<projet>/.a-valider/<issue>/revue_pair.json`. L'enregistrement est une donnée non fiable : lecture confinée au
projet, sans lien symbolique, taille bornée ; aucun extrait du contenu en sortie.

Codes retour : 0 ; 1 (`lire` : fichier absent ou modifié) ; 2 (entrée invalide ou refusée, rien d'écrit).
Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

try:
    import fcntl
except ImportError:  # pragma: no cover - plateforme sans verrou POSIX
    fcntl = None  # type: ignore[assignment]

sys.path.insert(0, str(Path(__file__).resolve().parent))

from security_impact import InputError, read_source, sha16  # noqa: E402
from sensorlib import review  # noqa: E402

OUTPUT_NAME = "revue_pair.json"
MAX_OUTPUT_BYTES = 1_048_576

# Les 15 éléments de la checklist (protocole, section 2), dans l'ordre du protocole : identifiant → (section, libellé).
ELEMENTS: dict[str, tuple[str, str]] = {
    "cadrage": ("Cadrage", "Cadrage"),
    "besoins-affaires": ("Besoins (MoSCoW)", "Entreprises et affaires"),
    "besoins-solution": ("Besoins (MoSCoW)", "Solutions"),
    "besoins-technologique": ("Besoins (MoSCoW)", "Technologique"),
    "besoins-securite": ("Besoins (MoSCoW)", "Sécurité"),
    "livrable-das": ("Livrables", "Architecture de solution (DAS)"),
    "livrable-logicielle": ("Livrables", "Architecture Logicielle détaillée"),
    "livrable-donnees": ("Livrables", "Architecture de données détaillée"),
    "livrable-securite": ("Livrables", "Architecture de sécurité détaillée"),
    "livrable-infrastructure": ("Livrables", "Architecture infrastructure détaillée"),
    "projet-planification": ("Projets", "Planification"),
    "projet-couts": ("Projets", "Coûts"),
    "projet-risques": ("Projets", "Risques"),
    "projet-exploitation": ("Projets", "Exploitation"),
    "projet-arrimages": ("Projets", "Arrimages"),
}

# --- Format d'export de la plateforme d'exécution (décrit dans `plateforme.md`) -------------------------------------
FIELD_ID, FIELD_AUTHOR_TYPE, FIELD_AUTHOR_ID, FIELD_CONTENT = "id", "author_type", "author_id", "content"
HUMAN_TYPES = frozenset({"member"})
_HUMAN_MENTION = re.compile(r"\]\(mention://member/([0-9A-Za-z][0-9A-Za-z_-]{2,79})\)")
# Texte cité (bloc de code, code en ligne, ligne de citation) : ses mentions ne désignent pas le pair.
_QUOTED = re.compile(r"(?ms)^\s*(`{3,}|~{3,}).*?(?:^\s*\1[^\n]*$|\Z)|(`+)[^\n]*?\2|^\s*>.*?$")
# ---------------------------------------------------------------------------------------------------------------------

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{2,79}$")
MOTIFS = frozenset({"aucune_revue", "revue_constatee", "pair_egal_acceptant", "retiree"})


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _identifier(value: Any, what: str) -> str:
    if not isinstance(value, str) or not _ID.match(value):
        raise InputError(f"enregistrement : `{what}` absent ou invalide")
    return value.casefold()


def load_announcement(projet: Path, value: str, comment: str | None) -> dict[str, Any]:
    """Faits extraits de l'enregistrement exporté : référence, auteur, humains mentionnés, empreinte."""
    _, text = read_source(projet, value, "annonce")
    try:
        raw = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise InputError("annonce : JSON invalide") from exc
    if isinstance(raw, list):
        if not comment:
            raise InputError("annonce : export de fil, `--commentaire` requis")
        found = [r for r in raw if isinstance(r, dict) and isinstance(r.get(FIELD_ID), str)
                 and r[FIELD_ID].casefold() == comment.casefold()]
        if len(found) != 1:
            raise InputError(f"annonce : commentaire {comment} introuvable ou en double dans l'export")
        raw = found[0]
    elif comment is not None and isinstance(raw, dict) and str(raw.get(FIELD_ID)).casefold() != comment.casefold():
        raise InputError("annonce : `--commentaire` ne correspond pas à l'enregistrement")
    if not isinstance(raw, dict):
        raise InputError("annonce : enregistrement de commentaire attendu (objet JSON)")
    reference = _identifier(raw.get(FIELD_ID), FIELD_ID)
    author_type = raw.get(FIELD_AUTHOR_TYPE)
    author = _identifier(raw.get(FIELD_AUTHOR_ID), FIELD_AUTHOR_ID)
    content = raw.get(FIELD_CONTENT)
    if not isinstance(author_type, str) or not isinstance(content, str):
        raise InputError("enregistrement : type d'auteur ou contenu absent")
    if author_type not in HUMAN_TYPES:
        raise InputError("annonce rédigée par un auteur qui n'est pas un humain : refusée, aucun agent ne vaut pair")
    mentions = sorted({m.casefold() for m in _HUMAN_MENTION.findall(_QUOTED.sub(" ", content))})
    digest = sha16(json.dumps(raw, ensure_ascii=False, sort_keys=True))
    return {"reference": reference, "auteur": author, "mentions": mentions, "empreinte": digest}


def check_element(element: str) -> str:
    if element not in ELEMENTS:
        raise InputError(f"élément inconnu : {element} (liste : `elements`)")
    return element


def empty_element() -> dict[str, Any]:
    return {"part": 0, "pair": None, "acceptant": None, "reference": None, "reference_acceptation": None,
            "motif": "aucune_revue"}


def fingerprint(data: dict[str, Any]) -> str:
    body = {"issue": data.get("issue"), "elements": data.get("elements"), "historique": data.get("historique")}
    return sha16(json.dumps(body, ensure_ascii=False, sort_keys=True))


def _valid_element(value: Any) -> bool:
    if not isinstance(value, dict) or set(value) != set(empty_element()):
        return False
    if type(value["part"]) is not int or value["part"] not in (0, 1):
        return False
    if not isinstance(value["motif"], str) or value["motif"] not in MOTIFS:
        return False
    if not all(value[k] is None or (isinstance(value[k], str) and _ID.match(value[k]))
               for k in ("pair", "acceptant", "reference", "reference_acceptation")):
        return False
    return value["part"] == 0 or (value["motif"] == "revue_constatee" and bool(value["pair"])
                                  and value["pair"] != value["acceptant"])


def read_existing(path: Path) -> tuple[dict[str, Any] | None, str]:
    if not path.exists() and not path.is_symlink():
        return None, ""
    if path.is_symlink() or not path.is_file():
        return None, "fichier_refuse"
    if path.stat().st_size > MAX_OUTPUT_BYTES:
        return None, "fichier_trop_gros"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None, "fichier_illisible"
    elements = data.get("elements") if isinstance(data, dict) else None
    if (not isinstance(elements, dict) or not set(elements) <= set(ELEMENTS)
            or not all(_valid_element(v) for v in elements.values()) or not isinstance(data.get("historique"), list)):
        return None, "fichier_invalide"
    if data.get("empreinte") != fingerprint(data):
        return None, "fichier_modifie"
    return data, ""


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    """Verrou exclusif voisin du fichier d'état, tenu de la comparaison à l'écriture."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path.parent / f".{path.name}.lock", os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError as exc:
        raise InputError(f"verrou de {OUTPUT_NAME} refusé ({type(exc).__name__}) : rien d'écrit") from exc
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def write_output(path: Path, data: dict[str, Any]) -> None:
    data["empreinte"] = fingerprint(data)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if len(text.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise InputError(f"{OUTPUT_NAME} dépasserait {MAX_OUTPUT_BYTES} octets : rien d'écrit, aucune entrée évincée")
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def project_and_path(args: argparse.Namespace) -> tuple[Path, str, Path]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    return projet, issue, review.output_path(projet, OUTPUT_NAME, issue)


def apply(args: argparse.Namespace) -> dict[str, Any]:
    """`constater`, `accepter`, `retirer` : lecture, règle, puis écriture sous verrou si le fichier n'a pas changé."""
    projet, issue, path = project_and_path(args)
    element = check_element(args.element)
    facts = load_announcement(projet, args.annonce, args.commentaire)
    prev, cause = read_existing(path)
    if cause:
        raise InputError(f"{OUTPUT_NAME} refusé ({cause}) : le corriger ou le retirer, rien d'écrit")
    data = {"version": 1, "issue": issue, "genere_le": now(),
            "elements": json.loads(json.dumps((prev or {}).get("elements") or {})),
            "historique": list((prev or {}).get("historique") or [])}
    before = data["elements"].get(element) or empty_element()
    after = dict(before)
    warnings: list[str] = []
    if args.commande == "constater":
        if len(facts["mentions"]) > 1:
            raise InputError("pair ambigu : plusieurs humains mentionnés, rien d'écrit ; mentionner le seul pair")
        pair = facts["mentions"][0] if facts["mentions"] else facts["auteur"]
        after.update({"pair": pair, "reference": facts["reference"]})
        if before["acceptant"] == pair:
            after.update({"part": 0, "motif": "pair_egal_acceptant"})
            warnings.append("pair identique à l'humain qui accepte : part à 0, à signaler à l'humain")
        else:
            after.update({"part": 1, "motif": "revue_constatee"})
    elif args.commande == "accepter":
        after.update({"acceptant": facts["auteur"], "reference_acceptation": facts["reference"]})
        if before["pair"] == facts["auteur"]:
            after.update({"part": 0, "motif": "pair_egal_acceptant"})
            if before["part"] == 1:
                warnings.append("l'humain qui accepte est le pair : part revue pair repassée à 0, à signaler")
    else:
        after.update({"part": 0, "pair": None, "reference": facts["reference"], "motif": "retiree"})
    data["elements"][element] = after
    data["historique"].append({"le": data["genere_le"], "action": args.commande, "element": element,
                               "reference": facts["reference"], "empreinte_annonce": facts["empreinte"],
                               "avant": before["part"], "apres": after["part"], "motif": after["motif"]})
    with _locked(path):
        current, cause = read_existing(path)
        if cause or (current or {}).get("empreinte") != (prev or {}).get("empreinte"):
            raise InputError(f"{OUTPUT_NAME} modifié pendant l'opération ({cause or 'ecriture_concurrente'}) : "
                             "rien d'écrit, relancer la commande")
        write_output(path, data)
    return {"element": element, **after, "sortie": str(path), "avertissements": warnings}


def report(data: dict[str, Any] | None) -> dict[str, Any]:
    elements = (data or {}).get("elements") or {}
    out = {}
    for name, (section, label) in ELEMENTS.items():
        value = elements.get(name) or empty_element()
        out[name] = {"section": section, "libelle": label, "part": value["part"], "pair": value["pair"],
                     "acceptant": value["acceptant"], "reference": value["reference"], "motif": value["motif"]}
    return out


def read_state(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    try:
        issue = review.check_issue(args.issue)
        path = review.output_path(projet, OUTPUT_NAME, issue)
    except review.ReviewError:
        return 1, {"motif": "non_evalue:sortie_refusee", "elements": report(None), "sortie": None}
    data, cause = read_existing(path)
    if data is None:
        return 1, {"motif": f"non_evalue:{cause or 'fichier_absent'}", "elements": report(None), "sortie": str(path)}
    return 0, {"motif": "", "elements": report(data), "sortie": str(path)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)
    for name in ("constater", "accepter", "retirer", "lire"):
        p = sub.add_parser(name)
        p.add_argument("--projet", required=True, help="répertoire du projet")
        p.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")
        if name != "lire":
            p.add_argument("--element", required=True, help="identifiant de l'élément (`elements`)")
            p.add_argument("--annonce", required=True, help="enregistrement exporté du commentaire, sous le projet")
            p.add_argument("--commentaire", help="identifiant du commentaire visé (requis pour un export de fil)")
    sub.add_parser("elements")
    args = parser.parse_args(argv)
    try:
        if args.commande == "elements":
            code, result = 0, {k: {"section": s, "libelle": label} for k, (s, label) in ELEMENTS.items()}
        elif args.commande == "lire":
            code, result = read_state(args)
        else:
            code, result = 0, apply(args)
    except (InputError, review.ReviewError) as exc:
        sys.stderr.write(f"peer_review : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
