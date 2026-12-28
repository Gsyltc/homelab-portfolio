#!/usr/bin/env python3
"""Scope proposé (Ideation) : contrat Laya `tous_les_oui` + mots-clés des fichiers de scope en signal, avec plancher.

  scope_detection.py evaluer --projet P --issue I --demande F [--laya-dir L] [--delai 180] [--limite 12000]
                             [--task T] [--stack S]
  scope_detection.py retenir --projet P --issue I --scope S --reference RÉF
  scope_detection.py ajuster --projet P --issue I (--depth D | --verification V) --point invocation|confirmation|gate
                             --motif M [--reference RÉF]
  scope_detection.py lire    --projet P --issue I

Données lues à chaque appel, jamais recopiées : `scope_schema` de `core/common/stage-lint.json` (`priority`, `default`,
`enums`) et le front-matter de `core/scopes/<name>.md` (`depth`, `verification`, `review_cap`, `keywords`). Le contrat
`scope/detection-scope.questions.json` porte une question par scope hors défaut.

Règle, calculée ici et jamais par un agent :
  - mots-clés (sans casse ni accents, mot entier) : un scope signalé et non confirmé par un « oui » de Laya est un doute ;
    un mot-clé seul ne donne jamais un « oui ». Les mots-clés du scope par défaut ne sont pas un signal ;
  - candidat : le « oui » de plus haute priorité, sinon le défaut ; les autres « oui » vont dans `candidats` ;
  - ordre de contrôle : `verification`, puis `depth`, puis `review_cap` (présent = moins contrôlé), selon `enums` ;
  - plancher : un doute plus prioritaire que le candidat et au moins aussi contrôlé devient le scope proposé, à confirmer ;
  - allègement : un scope moins contrôlé que le défaut n'est proposé que sur un « oui » sûr, sans doute ni source
    tronquée ; sinon le défaut, à confirmer, motif `allegement_incertain:<scope>` ;
  - non évalué (service indisponible, échec fermé, source absente) : mots-clés seuls, mêmes règles, toujours à
    confirmer, motif `non_evalue:<cause>`, jamais moins contrôlé que le défaut.

Relance : `evaluer` ne change jamais `scope_retenu` ; le scope proposé ne fait que monter dans l'ordre de contrôle (à
contrôle égal, le plus prioritaire reste). `retenir` trace l'`Accepter` ou le `Corriger` du gate léger avec la référence du
commentaire de l'humain ; il marque `sous_plancher` un scope moins contrôlé que la proposition ou que le scope déjà
retenu, ou qui quitte un scope gardé (`scope_schema.guarded`). Le script ne vérifie que la forme de la référence : son
auteur est vérifié par le coordinateur. `lire` rend le scope en vigueur et ses axes en vigueur ; fichier absent,
refusé, illisible ou modifié (empreinte) : aucun scope, code 1.

Overrides d'axes (`ajuster`) : relever seulement. Une valeur strictement plus haute que la valeur en vigueur (ordre de
`enums`) est retenue dans `axes_releves` et tracée ; égale ou plus basse : refus, code 2, rien d'écrit. Abaisser le
contrôle passe uniquement par un re-scoping (`retenir`). Axes en vigueur : pour chaque axe, le maximum entre la valeur du
scope en vigueur et la valeur relevée ; un re-scoping ne fait jamais tomber un relèvement. `review_cap` en vigueur :
celui du scope, sauf vérification relevée (alors `review_cap_by_verification`). Planchers des scopes gardés
(`guarded`) contrôlés à chaque écriture : axes en vigueur sous plancher ou `review_cap` non nul ⇒ code 2, rien d'écrit.

Écriture : sous verrou exclusif voisin, et seulement si l'empreinte du fichier est celle lue au départ ; sinon code 2,
rien d'écrit (une écriture concurrente ne perd jamais un relèvement ni une retenue). L'empreinte détecte une écriture
hors script, pas une falsification délibérée qui la recalcule. Sans verrou POSIX (`fcntl`), seule la comparaison
d'empreinte protège.

Écrit `<projet>/.a-valider/<issue>/verdict_scope.json`. L'intention est une donnée non fiable : lecture confinée au
projet, sans lien symbolique, taille bornée ; aucun extrait en sortie. Seuil provisoire, calibration différée.

Codes retour : 0 ; 1 (`lire` : aucun scope en vigueur) ; 2 (entrée invalide, override refusé ou plancher d'un scope gardé, rien d'écrit). Python >= 3.9, stdlib.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

try:
    import fcntl
except ImportError:  # pragma: no cover - plateforme sans verrou POSIX
    fcntl = None  # type: ignore[assignment]

sys.path.insert(0, str(Path(__file__).resolve().parent))

from security_impact import (  # noqa: E402
    DEFAULT_DELAY, DEFAULT_LIMIT, MAX_LIMIT, InputError, build_extract, ensure_service, measure, read_source, run, sha16,
)
from sensorlib import review  # noqa: E402

HERE = Path(__file__).resolve().parent
CORE = HERE.parent
CONTRACT = HERE / "scope" / "detection-scope.questions.json"
SCHEMA = CORE / "common" / "stage-lint.json"
SCOPES_DIR = CORE / "scopes"
OUTPUT_NAME = "verdict_scope.json"
NOTE = "calibration différée : seuil provisoire"
MAX_OUTPUT_BYTES = 1_048_576
MAX_HISTORY = 200
_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/#-]{2,79}$")
_FM_LINE = re.compile(r"^([a-z_]+):\s*(.*)$")
HUMAN_ACTIONS = frozenset({"retenir", "ajuster"})
AXES = ("depth", "verification")
POINTS = ("invocation", "confirmation", "gate")
MAX_MOTIF = 200
FIELDS = ("scope_propose", "motif", "evalue", "a_confirmer", "oui", "doutes", "mots_cles", "candidats",
          "scope_retenu", "reference", "sous_plancher")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _front_matter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise InputError(f"fichier de scope sans front-matter : {path.name}")
    out: dict[str, Any] = {}
    for line in text.split("\n---", 1)[0].splitlines()[1:]:
        match = _FM_LINE.match(line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if value.startswith("[") and value.endswith("]"):
            out[key] = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        else:
            out[key] = value.strip("\"'")
    return out


def load_model() -> dict[str, Any]:
    """Schéma des scopes, fichiers de scope et contrat. Toute incohérence échoue fermé (code 2)."""
    try:
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))["scope_schema"]
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(f"schéma ou contrat illisible : {exc}") from exc
    priority, default, enums = list(schema["priority"]), schema["default"], schema["enums"]
    scopes: dict[str, dict[str, Any]] = {}
    for name in priority:
        path = SCOPES_DIR / f"{name}.md"
        try:
            data = _front_matter(path)
        except OSError as exc:
            raise InputError(f"fichier de scope illisible : {name}") from exc
        if data.get("name") != name or data.get("depth") not in enums["depth"] or data.get("verification") not in enums["verification"]:
            raise InputError(f"fichier de scope invalide : {name}")
        cap = data.get("review_cap") or None
        scopes[name] = {"depth": data["depth"], "verification": data["verification"], "review_cap": cap,
                        "keywords": list(data.get("keywords") or []),
                        "rang": (enums["verification"].index(data["verification"]), enums["depth"].index(data["depth"]),
                                 0 if cap else 1)}
    rule = contract.get("regle") or {}
    values = rule.get("valeurs") or {}
    if (rule.get("type") != "tous_les_oui" or list(values) != list(contract.get("questions") or {})
            or sorted(values.values()) != sorted(n for n in priority if n != default)):
        raise InputError("contrat invalide : règle `tous_les_oui` et une question par scope hors défaut attendues")
    guarded = schema.get("guarded") or {}
    return {"schema": schema, "priority": priority, "default": default, "scopes": scopes, "contract": contract,
            "enums": {k: list(enums[k]) for k in AXES}, "cap_by_verification": dict(schema["review_cap_by_verification"]),
            "guarded": list(guarded.get("scopes") or []),
            "floors": {"depth": guarded.get("min_depth"), "verification": guarded.get("min_verification")}}


def rank(model: dict[str, Any], name: str) -> tuple[int, int, int]:
    return model["scopes"][name]["rang"]


def by_priority(model: dict[str, Any], names: set[str]) -> list[str]:
    return [n for n in model["priority"] if n in names]


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))


def keyword_hits(model: dict[str, Any], text: str) -> list[str]:
    folded = _fold(text)
    hits = set()
    for name, data in model["scopes"].items():
        if name == model["default"]:
            continue
        for word in data["keywords"]:
            if re.search(r"(?<!\w)" + re.escape(_fold(word)) + r"(?!\w)", folded):
                hits.add(name)
                break
    return by_priority(model, hits)


def decide(model: dict[str, Any], artefact: dict[str, Any] | None, reason: str, truncated: bool,
           hits: list[str]) -> dict[str, Any]:
    """Scope proposé d'un passage. Plancher : un doute ne fait que monter le contrôle ; l'allègement exige la certitude."""
    default = model["default"]
    rule = model["contract"]["regle"]
    result = (artefact or {}).get("decision") or {}
    values = result.get(rule["cle"])
    evaluated = not (artefact is None or artefact.get("erreur") or not isinstance(values, list))
    if evaluated and not result.get("doutes") and result.get("route") != "auto":
        evaluated, reason = False, f"route_{result.get('route')}"
    if evaluated:
        yes = by_priority(model, set(values) & set(model["scopes"]))
        laya_doubts = {rule["valeurs"].get(q, q) for q in result.get("doutes") or []}
    else:
        yes, laya_doubts = [], set()
        reason = reason or "echec_canal_laya"
    doubts = by_priority(model, (laya_doubts | set(hits)) - set(yes) - {default})
    candidate = yes[0] if yes else default
    proposed, motif, confirm = candidate, (f"scope:{candidate}" if yes else rule.get("motif_aucun", "aucun_scope_detecte")), False
    floor = [d for d in doubts
             if model["priority"].index(d) < model["priority"].index(candidate) and rank(model, d) >= rank(model, candidate)]
    if floor:
        proposed, motif, confirm = floor[0], f"doute:{floor[0]}", True
    if rank(model, proposed) < rank(model, default) and (doubts or truncated or not evaluated):
        motif, proposed, confirm = f"allegement_incertain:{proposed}", default, True
    if not evaluated:
        motif, confirm = f"non_evalue:{reason}", True
    return {"scope_propose": proposed, "motif": motif, "evalue": evaluated, "a_confirmer": confirm, "oui": yes,
            "doutes": doubts, "mots_cles": hits, "candidats": [y for y in yes if y != proposed]}


def _key(model: dict[str, Any], name: str) -> tuple[tuple[int, int, int], int]:
    return rank(model, name), -model["priority"].index(name)


def below_floor(model: dict[str, Any], chosen: str, refs: list[str]) -> bool:
    for ref in refs:
        if rank(model, chosen) < rank(model, ref) or (ref in model["guarded"] and chosen != ref):
            return True
    return False


def merge(model: dict[str, Any], prev: dict[str, Any] | None, new: dict[str, Any], warnings: list[str]) -> dict[str, Any]:
    """Relance monotone : la proposition ne descend jamais ; le scope retenu par l'humain ne change jamais."""
    out = dict(new)
    out.update({"scope_retenu": None, "reference": None, "sous_plancher": False,
                "axes_releves": dict((prev or {}).get("axes_releves") or empty_raised())})
    if prev is None:
        return out
    if _key(model, prev["scope_propose"]) > _key(model, new["scope_propose"]):
        out.update({"scope_propose": prev["scope_propose"], "motif": prev["motif"], "a_confirmer": prev.get("a_confirmer"),
                    "evalue": bool(prev.get("evalue"))})
        out["candidats"] = [y for y in new["oui"] if y != prev["scope_propose"]]
    retained = prev.get("scope_retenu")
    if retained:
        out.update({"scope_retenu": retained, "reference": prev.get("reference"),
                    "sous_plancher": bool(prev.get("sous_plancher")) or below_floor(model, retained, [out["scope_propose"]])})
        if out["sous_plancher"] and not prev.get("sous_plancher"):
            warnings.append(f"scope retenu `{retained}` sous la nouvelle proposition `{out['scope_propose']}` : à présenter à l'humain")
    return out


def empty_raised() -> dict[str, Any]:
    return {k: None for k in AXES}


def current_scope(data: dict[str, Any]) -> str:
    return data.get("scope_retenu") or data["scope_propose"]


def effective_axes(model: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    """Axes en vigueur : maximum (ordre de `enums`) entre le scope en vigueur et les relèvements ; plafond recalculé."""
    base = model["scopes"][current_scope(data)]
    raised = data.get("axes_releves") or {}
    out: dict[str, Any] = {}
    for key in AXES:
        order, value = model["enums"][key], base[key]
        if raised.get(key) in order and order.index(raised[key]) > order.index(value):
            value = raised[key]
        out[key] = value
    order = model["enums"]["verification"]
    lifted = order.index(out["verification"]) > order.index(base["verification"])
    out["review_cap"] = model["cap_by_verification"].get(out["verification"]) if lifted else base["review_cap"]
    return out


def check_floors(model: dict[str, Any], data: dict[str, Any]) -> None:
    """Contrôle défensif des scopes gardés à chaque écriture (impossible quand `schema-scopes` passe)."""
    name = current_scope(data)
    if name not in model["guarded"]:
        return
    eff = effective_axes(model, data)
    for key in AXES:
        floor, order = model["floors"][key], model["enums"][key]
        if floor in order and order.index(eff[key]) < order.index(floor):
            raise InputError(f"scope gardé `{name}` : `{key}: {eff[key]}` sous le plancher `{floor}`, rien d'écrit")
    if eff["review_cap"] is not None:
        raise InputError(f"scope gardé `{name}` : `review_cap: {eff['review_cap']}` interdit, rien d'écrit")


def fingerprint(data: dict[str, Any]) -> str:
    body = {k: data.get(k) for k in FIELDS}
    if "axes_releves" in data:
        body["axes_releves"] = data["axes_releves"]
    body["historique"] = data.get("historique")
    return sha16(json.dumps(body, ensure_ascii=False, sort_keys=True))


def read_existing(model: dict[str, Any], path: Path) -> tuple[dict[str, Any] | None, str]:
    if not path.exists() and not path.is_symlink():
        return None, ""
    if path.is_symlink() or not path.is_file():
        return None, "fichier_refuse"
    if path.stat().st_size > MAX_OUTPUT_BYTES:
        return None, "fichier_trop_gros"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "fichier_illisible"
    raised = data.get("axes_releves") if isinstance(data, dict) else None
    if (not isinstance(data, dict) or data.get("scope_propose") not in model["scopes"]
            or data.get("scope_retenu") not in (None, *model["scopes"]) or not isinstance(data.get("historique"), list)
            or not (raised is None or (isinstance(raised, dict) and set(raised) <= set(AXES)
                                       and all(v is None or v in model["enums"][k] for k, v in raised.items())))):
        return None, "fichier_invalide"
    if data.get("empreinte") != fingerprint(data):
        return None, "fichier_modifie"
    return data, ""


def existing_or_fail(model: dict[str, Any], path: Path) -> dict[str, Any] | None:
    data, cause = read_existing(model, path)
    if cause:
        raise InputError(f"{OUTPUT_NAME} refusé ({cause}) : le corriger ou le retirer, puis relancer `evaluer`")
    return data


def write_output(path: Path, data: dict[str, Any], model: dict[str, Any] | None = None) -> None:
    """Écriture atomique par fichier temporaire exclusif ; entrées humaines de l'historique jamais évincées."""
    if model is not None:
        check_floors(model, data)
    history = data["historique"]
    if len(history) > MAX_HISTORY:
        human = [h for h in history if h.get("action") in HUMAN_ACTIONS]
        slots = MAX_HISTORY - len(human)
        others = [h for h in history if h.get("action") not in HUMAN_ACTIONS][-slots:] if slots > 0 else []
        kept = {id(h) for h in human + others}
        data["historique"] = [h for h in history if id(h) in kept]
    data["empreinte"] = fingerprint(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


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


def commit(model: dict[str, Any], path: Path, prev: dict[str, Any] | None, data: dict[str, Any]) -> None:
    """Écrit seulement si le fichier n'a pas changé depuis sa lecture (empreinte) : aucune mise à jour perdue."""
    with _locked(path):
        current, cause = read_existing(model, path)
        if cause or (current or {}).get("empreinte") != (prev or {}).get("empreinte"):
            raise InputError(f"{OUTPUT_NAME} modifié pendant l'opération ({cause or 'ecriture_concurrente'}) : "
                             "rien d'écrit, relancer la commande")
        write_output(path, data, model)


def axes(model: dict[str, Any], name: str | None) -> dict[str, Any] | None:
    if not name:
        return None
    data = model["scopes"][name]
    return {"depth": data["depth"], "verification": data["verification"], "review_cap": data["review_cap"]}


def base_document(model: dict[str, Any], issue: str, prev: dict[str, Any] | None) -> dict[str, Any]:
    contract = model["contract"]
    return {"version": 1, "issue": issue, "genere_le": now(),
            "contrat": {"id": contract["id"], "version": contract["version"], "questions": len(contract["questions"]),
                        "min_confidence": contract["min_confidence"], "note": NOTE},
            "historique": list((prev or {}).get("historique") or [])}


def project_and_path(args: argparse.Namespace) -> tuple[Path, str, Path]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    return projet, issue, review.output_path(projet, OUTPUT_NAME, issue)


def record(laya_dir: Path, task: str, stack: str, artefact: Path) -> str:
    cmd = [sys.executable, str(laya_dir / "laya_journal.py"), "record", "--task", task, "--stack", stack,
           "--decision", "detection-scope", "--contract", str(CONTRACT), "--artefact", str(artefact)]
    try:
        done = run(cmd, 60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__
    return "ok" if done.returncode == 0 else f"code {done.returncode}"


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    projet, issue, out_path = project_and_path(args)
    if not 1_000 <= args.limite <= MAX_LIMIT:
        raise InputError(f"--limite : entre 1000 et {MAX_LIMIT}")
    model = load_model()
    prev = existing_or_fail(model, out_path)
    _, text = read_source(projet, args.demande, "demande")
    warnings: list[str] = []
    trace: dict[str, Any] = {}
    described: list[dict[str, Any]] = []
    if not text.strip():
        new = decide(model, None, "sources_absentes", False, [])
        trace["service"] = {"mode": "aucun", "etat": "non_sollicite"}
    else:
        hits = keyword_hits(model, text)
        extract, described = build_extract([("Demande", text)], args.limite)
        truncated = any(s["tronquee"] for s in described)
        if truncated:
            warnings.append("source tronquée : Demande")
        laya_dir = Path(args.laya_dir) if args.laya_dir else None
        available, state = ensure_service(laya_dir, args.delai)
        trace["service"] = {"mode": "nominal" if available else "degrade", "etat": state}
        artefact, reason = None, ("" if available else "service_indisponible")
        with tempfile.TemporaryDirectory(prefix="scope-detection-") as tmp:
            extract_file = Path(tmp) / "extrait.txt"
            extract_file.write_text(extract, encoding="utf-8")
            if available:
                out = Path(tmp) / "mesure.json"
                artefact = measure(laya_dir, CONTRACT, extract_file, out)  # type: ignore[arg-type]
                if artefact is None:
                    reason = "echec_canal_laya"
                else:
                    trace["journal"] = record(laya_dir, args.task or issue, args.stack or projet.name, out)  # type: ignore[arg-type]
        new = decide(model, artefact, reason, truncated, hits)
    verdict = merge(model, prev, new, warnings)
    data = base_document(model, issue, prev)
    data.update(verdict)
    data.update({"axes": axes(model, verdict["scope_propose"]), "service": trace["service"], "sources": described,
                 "avertissements": warnings})
    data["historique"].append({"le": data["genere_le"], "action": "evaluer", "scope_propose": verdict["scope_propose"],
                               "motif": verdict["motif"], "passage": new["motif"]})
    commit(model, out_path, prev, data)
    return report(model, data, out_path, trace.get("journal"))


def check_reference(reference: str) -> str:
    if not reference or not _REF.match(reference):
        raise InputError("--reference : identifiant du commentaire de l'humain requis (3 à 80 caractères, sans espace)")
    return reference


def retain(args: argparse.Namespace) -> dict[str, Any]:
    _, issue, out_path = project_and_path(args)
    check_reference(args.reference)
    model = load_model()
    if args.scope not in model["scopes"]:
        raise InputError(f"scope inconnu : {args.scope}")
    prev = existing_or_fail(model, out_path)
    if prev is None:
        raise InputError(f"{OUTPUT_NAME} absent : lancer `evaluer` avant de retenir un scope")
    refs = [prev["scope_propose"]] + ([prev["scope_retenu"]] if prev.get("scope_retenu") else [])
    under = below_floor(model, args.scope, refs)
    data = base_document(model, issue, prev)
    data.update({k: prev.get(k) for k in FIELDS})
    data["axes_releves"] = dict(prev.get("axes_releves") or empty_raised())
    data.update({"scope_retenu": args.scope, "reference": args.reference, "sous_plancher": under, "a_confirmer": False,
                 "axes": axes(model, prev["scope_propose"]), "service": prev.get("service"),
                 "sources": prev.get("sources") or [], "avertissements": []})
    data["historique"].append({"le": data["genere_le"], "action": "retenir", "scope_retenu": args.scope,
                               "reference": args.reference, "avant": prev.get("scope_retenu") or prev["scope_propose"],
                               "sous_plancher": under})
    commit(model, out_path, prev, data)
    return report(model, data, out_path, None)


def adjust(args: argparse.Namespace) -> dict[str, Any]:
    """Override d'un axe : relever seulement ; égal ou plus bas refusé (abaisser passe par `retenir`)."""
    _, issue, out_path = project_and_path(args)
    if args.reference is not None:
        check_reference(args.reference)
    motif = (args.motif or "").strip()
    if not motif or len(motif) > MAX_MOTIF or any(unicodedata.category(c)[0] == "C" or unicodedata.category(c) in ("Zl", "Zp")
                                                  for c in motif):
        raise InputError(f"--motif : une ligne non vide, {MAX_MOTIF} caractères au plus")
    key, value = ("depth", args.depth) if args.depth is not None else ("verification", args.verification)
    model = load_model()
    order = model["enums"][key]
    if value not in order:
        raise InputError(f"--{key} : valeur hors énumération ({', '.join(order)})")
    prev = existing_or_fail(model, out_path)
    if prev is None:
        raise InputError(f"{OUTPUT_NAME} absent : lancer `evaluer` avant d'ajuster un axe")
    before = effective_axes(model, prev)[key]
    if order.index(value) <= order.index(before):
        raise InputError(f"`{key}: {value}` n'est pas plus haut que la valeur en vigueur `{before}` : un override ne fait "
                         "que relever ; abaisser le contrôle passe par un re-scoping tracé (`retenir --reference`)")
    data = base_document(model, issue, prev)
    data.update({k: prev.get(k) for k in FIELDS})
    data["axes_releves"] = {**empty_raised(), **(prev.get("axes_releves") or {}), key: value}
    data.update({"axes": axes(model, prev["scope_propose"]), "service": prev.get("service"),
                 "sources": prev.get("sources") or [],
                 "avertissements": [f"axe relevé : `{key}` {before} → {value} ({args.point}) : à signaler à l'humain"]})
    data["historique"].append({"le": data["genere_le"], "action": "ajuster", "point": args.point, "axe": key,
                               "avant": before, "apres": value, "motif": motif, "reference": args.reference})
    commit(model, out_path, prev, data)
    return report(model, data, out_path, None)


def read_scope(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    model = load_model()
    empty = {"scope": None, "retenu": False, "a_confirmer": True}
    try:
        out_path = review.output_path(projet, OUTPUT_NAME, issue)
    except review.ReviewError:
        return 1, {**empty, "motif": "non_evalue:sortie_refusee", "sortie": None}
    data, cause = read_existing(model, out_path)
    if data is None:
        return 1, {**empty, "motif": f"non_evalue:{cause or 'fichier_absent'}", "sortie": str(out_path)}
    return 0, report(model, data, out_path, None)


def report(model: dict[str, Any], data: dict[str, Any], out_path: Path, journal: str | None) -> dict[str, Any]:
    current = data.get("scope_retenu") or data["scope_propose"]
    out = {"scope": current, "retenu": bool(data.get("scope_retenu")), "axes_scope": axes(model, current),
           "axes_en_vigueur": effective_axes(model, data),
           "axes_releves": dict(data.get("axes_releves") or empty_raised())}
    out.update({k: data.get(k) for k in FIELDS})
    out.update({"axes": axes(model, data["scope_propose"]), "sortie": str(out_path), "service": data.get("service"),
                "journal": journal, "avertissements": data.get("avertissements") or [], "calibration": NOTE})
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--projet", required=True, help="répertoire du projet")
        p.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")

    p = sub.add_parser("evaluer")
    common(p)
    p.add_argument("--demande", required=True, help="fichier de l'intention capturée, sous le projet")
    p.add_argument("--laya-dir", default=os.environ.get("LAYA_SCRIPTS_DIR"), help="répertoire `scripts/` de la skill `laya`")
    p.add_argument("--delai", type=int, default=DEFAULT_DELAY, help="attente du service en secondes avant le mode dégradé")
    p.add_argument("--limite", type=int, default=DEFAULT_LIMIT, help="taille de l'extrait lu par Laya, en caractères")
    p.add_argument("--task", help="identifiant de la tâche (journal ; défaut : l'issue)")
    p.add_argument("--stack", help="nom du projet (journal)")
    p = sub.add_parser("retenir")
    common(p)
    p.add_argument("--scope", required=True, help="scope retenu par l'humain au gate léger")
    p.add_argument("--reference", required=True, help="identifiant du commentaire de l'humain")
    p = sub.add_parser("ajuster")
    common(p)
    axis = p.add_mutually_exclusive_group(required=True)
    axis.add_argument("--depth", help="Depth relevée (valeur de `scope_schema.enums.depth`)")
    axis.add_argument("--verification", help="vérification relevée (valeur de `scope_schema.enums.verification`)")
    p.add_argument("--point", required=True, choices=POINTS, help="point d'override")
    p.add_argument("--motif", required=True, help="motif du relèvement (une ligne)")
    p.add_argument("--reference", help="identifiant du commentaire de l'humain, s'il en est à l'origine")
    p = sub.add_parser("lire")
    common(p)
    args = parser.parse_args(argv)
    try:
        if args.commande == "lire":
            code, result = read_scope(args)
        else:
            code, result = 0, {"evaluer": evaluate, "retenir": retain, "ajuster": adjust}[args.commande](args)
    except (InputError, review.ReviewError) as exc:
        sys.stderr.write(f"scope_detection : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
