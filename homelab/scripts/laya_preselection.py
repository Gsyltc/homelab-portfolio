#!/usr/bin/env python3
"""Stage `preselection` (Cadrage) : exécute les contrats Laya et écrit les sections de `preselection.json`.

  laya_preselection.py --preselection P --pages M --task T --stack S --laya-dir D [--cible C] [--delai 180] [--sans-objet décision=raison]

Une seule exécution pour D5 (`auth`), D6 (`database`), D7 (`kuma`), D8 (`main_group`, `groupe_additionnel`) et `valkey` :
service démarré une fois (délai d'attente `--delai`), pages lues une fois (manifeste `M`), un contrat par décision,
journal des passages. Le moteur reste dans la skill `laya` : ses scripts sont appelés en ligne de commande depuis
`--laya-dir` (répertoire `scripts/` de la skill). Les règles vivent dans les contrats (`decisions/<décision>/`).

Cible `C` (`docker-swarm` ou `proxmox`) : la cible choisie par l'humain. Obligatoire quand `cibles` offre Docker et Proxmox
(le script ne choisit jamais : code 2, à relancer avec la réponse de l'humain) ; sinon la seule cible disponible (ou `actuelle`).

Manifeste `M` (JSON) : `source` (lien de la documentation officielle, repli) et `pages`, liste de
`{"fichier": texte de la page, "url": lien, "decisions": ["auth", ...]}`. Chemins relatifs au manifeste.

Écrit dans `P` (qui contient déjà `cibles`) les sections `auth`, `database`, `kuma`, `main_group`, `groupe_additionnel`, `valkey`.
Format : sensor `preselection-complete`. Cas particuliers, jamais de valeur implicite :
- abstention, renvoi à l'humain, échec du canal ou page absente : `options`, sans `recommande` ;
- service indisponible après le délai : mode dégradé, `options` pour toutes les décisions applicables ;
- `auth` : sans objet uniquement pour `--sans-objet auth=infra-terraform` (toute autre raison : code 2) ;
- `main_group` : seulement si `forwardauth` ou `oidc` est possible et la cible est Docker Swarm ;
- `groupe_additionnel` : seulement si `oidc` est possible (propositions, jamais un choix) ;
- `valkey` : Docker Swarm et Proxmox ; Redis ou Valkey cité (section, variables `REDIS_*` ou `VALKEY_*`) : `true`, sinon `false` (règle du contrat, `alternatives` : `true`) ; doute : `options`.

Sortie (stdout, JSON) : trace du passage (mode, état du service, route et motif par décision, journal).
Aucun extrait ni secret. Code 0, y compris en mode dégradé ; 2 si l'entrée est invalide (aucune section écrite).

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DECISIONS_DIR = HERE / "decisions"
DEFAULT_DELAY = 180
MEASURE_TIMEOUT = 300
YES = 0.5  # seuil « oui » de la skill `laya` (noul)


@dataclass(frozen=True)
class Decision:
    name: str       # nom dans le manifeste et `--sans-objet`
    directory: str  # `decisions/<directory>/<directory>.questions.json`
    section: str    # section de preselection.json
    journal: str    # nom de la décision dans le journal de la skill
    others: bool    # alternatives : tous les autres choix (sinon : les autres réponses « oui »)

    @property
    def contract(self) -> Path:
        return DECISIONS_DIR / self.directory / f"{self.directory}.questions.json"


AUTH = Decision("auth", "auth-preselection", "auth", "auth", others=False)
DATABASE = Decision("database", "database-preselection", "database", "database", others=False)
KUMA = Decision("kuma", "kuma-level-preselection", "kuma", "kuma", others=True)
MAIN_GROUP = Decision("main_group", "main-group-preselection", "main_group", "groupe", others=True)
VALKEY = Decision("valkey", "valkey-need-preselection", "valkey", "valkey", others=True)
DECISIONS = (AUTH, DATABASE, KUMA, MAIN_GROUP, VALKEY)
SECTIONS = ("auth", "database", "kuma", "main_group", "groupe_additionnel", "valkey")
TARGET_DOCKER, TARGET_PROXMOX = "docker-swarm", "proxmox"
AUTH_EXEMPT = "infra-terraform"  # seul scope pour lequel l'authentification est sans objet
GROUP_AUTH = {"forwardauth", "oidc"}  # types d'authentification qui exigent un groupe Authentik


class InputError(RuntimeError):
    """Entrée invalide : rien n'est écrit."""


def load_json(path: Path, what: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"{what} illisible ({path}) : {exc}") from exc


# --- Contrat : valeurs possibles et correspondance question -> valeur -------------------------------------------

def _steps(rule: dict[str, Any]) -> list[dict[str, Any]]:
    return [step for step in rule.get("etapes", []) if "renvoi" not in step]


def choices(contract: dict[str, Any]) -> list[str]:
    """Valeurs que la décision peut recommander, dans l'ordre du contrat (renvois à l'humain exclus)."""
    rule = contract["regle"]
    if rule["type"] != "etapes":
        values = list(rule["valeurs"].values())
    else:
        values = [s["valeur"] for s in _steps(rule)] + [s["affinage"]["valeur"] for s in _steps(rule) if "affinage" in s]
        values += [rule["defaut"]["valeur"]] if "defaut" in rule else []
    return list(dict.fromkeys(values))


def question_values(contract: dict[str, Any]) -> dict[str, str]:
    """Question -> valeur qu'un « oui » désigne (renvois à l'humain exclus)."""
    rule = contract["regle"]
    if rule["type"] != "etapes":
        return dict(rule["valeurs"])
    mapping: dict[str, str] = {}
    for step in _steps(rule):
        mapping.update({question: step["valeur"] for question in step["questions"]})
        if "affinage" in step:
            mapping[step["affinage"]["question"]] = step["affinage"]["valeur"]
    return mapping


# --- Sections de preselection.json -------------------------------------------------------------------------------

def _yes_values(contract: dict[str, Any], artefact: dict[str, Any]) -> list[str]:
    """Valeurs désignées par une réponse « oui » (preuve non écartée), dans l'ordre des questions du contrat."""
    answers = (artefact.get("preuve") or {}).get("reponses") or {}
    found = []
    for question, value in question_values(contract).items():
        answer = answers.get(question) or {}
        if answer.get("noul", 0) >= YES and answer.get("preuve_trouvee") is not False:
            found.append(value)
    return list(dict.fromkeys(found))


def choice_section(contract: dict[str, Any], artefact: dict[str, Any], decision: Decision, source: str) -> dict[str, Any]:
    """Une ligne de décision : recommandation Laya, ou `options` sans proposition (doute, renvoi, échec)."""
    rule, result = contract["regle"], artefact.get("decision") or {}
    options, value, motif = choices(contract), result.get(rule["cle"]), str(result.get("motif") or "echec_canal_laya")
    if artefact.get("erreur") or result.get("route") != "auto" or value not in options:
        return {"options": options, "justification": f"Laya : renvoi à l'humain ({motif})", "source": source}
    excluded = result.get("exclusions") or []  # modes écartés (édition payante) : la règle a continué, l'humain doit le savoir
    note = f" ; exclusions : {', '.join(map(str, excluded))}" if excluded else ""
    section: dict[str, Any] = {"recommande": value, "justification": f"Laya : {motif}{note}", "source": source}
    if motif == (rule.get("sans_information") or {}).get("motif"):
        section["deduit"] = True  # l'extrait ne dit rien du sujet : valeur de repli du contrat
        return section
    others = [v for v in options if v != value] if decision.others else [v for v in _yes_values(contract, artefact) if v != value]
    if others:
        section["alternatives"] = others
    return section


def degraded_section(contract: dict[str, Any], reason: str, source: str) -> dict[str, Any]:
    return {"options": choices(contract), "justification": f"Laya : renvoi à l'humain ({reason})", "source": source}


def additional_section(artefact: dict[str, Any] | None, main: dict[str, Any], source: str) -> dict[str, Any]:
    """Groupes proposés en plus du groupe principal (mode choix) ; vide si le groupe principal revient à l'humain."""
    if artefact is None or "recommande" not in main:
        return {"propositions": [], "justification": "aucune proposition : groupe principal à trancher", "source": source}
    proposals = (artefact.get("decision") or {}).get("groupe_additionnel") or []
    return {"propositions": [g for g in proposals if g != main["recommande"]],
            "justification": "groupes dont la réponse Laya est « oui »", "source": source}


def _possible(section: dict[str, Any]) -> set[str]:
    return {section["recommande"]} if "recommande" in section else set(section.get("options", []))


def retained_target(cibles: dict[str, Any], choice: str | None) -> str:
    """Cible de la stack : `docker-swarm` ou `proxmox`. Jamais choisie ici quand l'humain a le choix."""
    if "actuelle" in cibles:
        available = [cibles["actuelle"]]
    else:
        available = [name for name, key in ((TARGET_DOCKER, "docker"), (TARGET_PROXMOX, "proxmox")) if cibles.get(key) is not None]
    if choice is not None and choice not in available:
        raise InputError(f"--cible {choice} : cible indisponible (disponibles : {', '.join(available) or 'aucune'})")
    if choice is None and len(available) != 1:
        raise InputError("Docker et Proxmox sont tous deux disponibles : demander à l'humain de choisir la cible, puis relancer avec --cible"
                         if available else "aucune cible disponible : le signaler à l'humain")
    return choice or available[0]


def not_applicable(name: str, target: str, sections: dict[str, Any], excluded: dict[str, str]) -> str | None:
    """Raison pour laquelle une décision est sans objet ; None si elle s'applique."""
    if name in excluded:
        return excluded[name]
    if name == "main_group":
        if target != TARGET_DOCKER:
            return "cible non Docker Swarm"
        auth = sections["auth"]
        if "sans_objet" in auth:
            return "authentification sans objet"
        if not _possible(auth) & GROUP_AUTH:
            return "ni forwardauth ni oidc"
    if name == "groupe_additionnel":
        main, auth = sections["main_group"], sections["auth"]
        if "sans_objet" in main:
            return main["sans_objet"]
        if "oidc" not in _possible(auth):
            return "oidc absent"
    return None


# --- Appels à la skill -------------------------------------------------------------------------------------------

def run(cmd: list[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)


def ensure_service(laya_dir: Path, delay: int) -> tuple[bool, str]:
    """Démarre le service si besoin et l'attend `delay` secondes : (disponible, état ou cause)."""
    try:
        done = run([sys.executable, str(laya_dir / "laya_ensure.py"), "ensure", "--timeout", str(delay)], delay + 30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"{type(exc).__name__}"
    try:
        state = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        state = {}
    return done.returncode == 0, str(state.get("etat") or f"code {done.returncode}")


def measure(laya_dir: Path, contract: Path, pages: list[Path], out: Path) -> dict[str, Any] | None:
    """Artefact de la mesure ; None si la mesure n'a rien produit de lisible (échec fermé côté appelant)."""
    cmd = [sys.executable, str(laya_dir / "laya_measure.py"), "--contract", str(contract), "--out", str(out)]
    for page in pages:
        cmd += ["--page", str(page)]
    try:
        done = run(cmd, MEASURE_TIMEOUT)
        return json.loads(out.read_text(encoding="utf-8")) if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def record(laya_dir: Path, decision: Decision, task: str, stack: str, artefact: Path) -> str:
    """Journal des passages (best-effort) : `ok` ou la cause."""
    cmd = [sys.executable, str(laya_dir / "laya_journal.py"), "record", "--task", task, "--stack", stack,
           "--decision", decision.journal, "--contract", str(decision.contract), "--artefact", str(artefact)]
    try:
        done = run(cmd, 60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__
    return "ok" if done.returncode == 0 else f"code {done.returncode}"


# --- Passage -----------------------------------------------------------------------------------------------------

def read_pages(manifest: Path) -> tuple[str, dict[str, list[tuple[Path, str]]]]:
    data = load_json(manifest, "manifeste")
    source = data.get("source") if isinstance(data, dict) else None
    pages = data.get("pages") if isinstance(data, dict) else None
    if not (isinstance(source, str) and source.strip() and isinstance(pages, list)):
        raise InputError("manifeste : `source` (lien) et `pages` (liste) requis")
    names = {d.name for d in DECISIONS}
    by_decision: dict[str, list[tuple[Path, str]]] = {name: [] for name in names}
    for page in pages:
        file, url, targets = (page.get("fichier"), page.get("url"), page.get("decisions")) if isinstance(page, dict) else (None,) * 3
        if not (isinstance(file, str) and isinstance(url, str) and url.strip() and isinstance(targets, list) and set(targets) <= names):
            raise InputError(f"manifeste : page invalide ({page!r}) ; décisions parmi {sorted(names)}")
        path = manifest.parent / file
        if not path.is_file():
            raise InputError(f"manifeste : page absente ({path})")
        for target in targets:
            by_decision[target].append((path, url))
    return source, by_decision


def parse_excluded(items: list[str]) -> dict[str, str]:
    names = {d.name for d in DECISIONS}
    excluded = {}
    for item in items:
        name, _, reason = item.partition("=")
        if name not in names or not reason.strip():
            raise InputError(f"--sans-objet : `décision=raison` attendu, décision parmi {sorted(names)}")
        if name == "auth" and reason.strip() != AUTH_EXEMPT:
            # La règle d'authentification est un invariant (RULE-GL-011) : seul le scope sans service exposé l'écarte.
            raise InputError(f"--sans-objet : `auth` n'est sans objet que pour `{AUTH_EXEMPT}`")
        excluded[name] = reason.strip()
    return excluded


def preselect(args: argparse.Namespace) -> dict[str, Any]:
    existing = load_json(args.preselection, "preselection.json")
    if not isinstance(existing, dict) or not isinstance(existing.get("cibles"), dict):
        raise InputError("preselection.json : section `cibles` requise (stage preselection, Step 1)")
    source, pages = read_pages(args.pages)
    excluded = parse_excluded(args.sans_objet)
    target = retained_target(existing["cibles"], args.cible)
    for script in ("laya_ensure.py", "laya_measure.py", "laya_journal.py"):
        if not (args.laya_dir / script).is_file():
            raise InputError(f"--laya-dir : {script} absent ({args.laya_dir})")
    contracts = {d.name: load_json(d.contract, f"contrat {d.directory}") for d in DECISIONS}

    available, state = ensure_service(args.laya_dir, args.delai)
    trace: dict[str, Any] = {"mode": "nominal" if available else "degrade", "service": state, "cible": target, "decisions": {}}
    sections: dict[str, Any] = {}
    artefacts: dict[str, dict[str, Any] | None] = {}

    with tempfile.TemporaryDirectory(prefix="laya-preselection-") as tmp:
        for decision in DECISIONS:
            name = decision.name
            reason = not_applicable(name, target, sections, excluded)
            if reason:
                sections[decision.section] = {"sans_objet": reason}
                trace["decisions"][name] = {"sans_objet": reason}
                continue
            mine = pages[name]
            link = mine[0][1] if mine else source
            item: dict[str, Any] = {}
            artefact = None
            if not available:
                item["motif"] = "mode_degrade"
            elif not mine:
                item["motif"] = "aucune_page_fournie"
            else:
                out = Path(tmp) / f"{name}.json"
                artefact = measure(args.laya_dir, decision.contract, list(dict.fromkeys(p for p, _ in mine)), out)
                if artefact is None:
                    item["motif"] = "echec_canal_laya"
                else:
                    sections[decision.section] = choice_section(contracts[name], artefact, decision, link)
                    result = artefact.get("decision") or {}
                    item.update(route=result.get("route"), motif=result.get("motif"))
                    if artefact.get("erreur"):
                        item["erreur"] = artefact["erreur"]
                    item["journal"] = record(args.laya_dir, decision, args.task, args.stack, out)
            if decision.section not in sections:
                sections[decision.section] = degraded_section(contracts[name], item["motif"], link)
                item["route"] = "review"
            artefacts[name] = artefact
            trace["decisions"][name] = item
            if name == "main_group":
                extra = not_applicable("groupe_additionnel", target, sections, excluded)
                sections["groupe_additionnel"] = ({"sans_objet": extra} if extra else
                                                  additional_section(artefact, sections["main_group"], link))
    if "main_group" not in artefacts:  # `main_group` sans objet : sa section et celle du groupe additionnel sont déjà posées
        sections.setdefault("groupe_additionnel", {"sans_objet": sections["main_group"]["sans_objet"]})
    write(args.preselection, existing, sections)
    trace["sortie"] = str(args.preselection)
    return trace


def write(path: Path, existing: dict[str, Any], sections: dict[str, Any]) -> None:
    merged = {**existing, **{name: sections[name] for name in SECTIONS if name in sections}}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--preselection", type=Path, required=True, help="preselection.json à compléter (contient `cibles`)")
    parser.add_argument("--pages", type=Path, required=True, help="manifeste des pages (JSON)")
    parser.add_argument("--task", required=True, help="identifiant de la tâche (journal)")
    parser.add_argument("--stack", required=True, help="nom de la stack (journal)")
    parser.add_argument("--laya-dir", type=Path, default=os.environ.get("LAYA_SCRIPTS_DIR"), help="répertoire `scripts/` de la skill `laya` ($LAYA_SCRIPTS_DIR)")
    parser.add_argument("--cible", choices=(TARGET_DOCKER, TARGET_PROXMOX), help="cible choisie par l'humain (obligatoire si Docker et Proxmox sont disponibles)")
    parser.add_argument("--delai", type=int, default=DEFAULT_DELAY, help="attente du service en secondes avant le mode dégradé")
    parser.add_argument("--sans-objet", action="append", default=[], metavar="DÉCISION=RAISON", help="décision sans objet (répétable)")
    args = parser.parse_args(argv)
    try:
        if args.laya_dir is None:
            raise InputError("--laya-dir (ou $LAYA_SCRIPTS_DIR) requis")
        args.laya_dir = Path(args.laya_dir)
        trace = preselect(args)
    except InputError as exc:
        sys.stderr.write(f"laya_preselection : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(trace, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
