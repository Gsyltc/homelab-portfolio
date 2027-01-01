#!/usr/bin/env python3
"""Sensor `preselection-complete` — applique `homelab/sensors/sensors/preselection-complete.md`.

Vérifie que `preselection.json`, écrit par le stage de pré-sélection du Cadrage (`preselection`), est complet.
Une section absente ou remplie par « non vérifié » / « à trancher » sans options est un écart.

Parsing **statique** (SG-4). Aucune valeur de secret n'est lue ni affichée.

Exécution seule : `python3 homelab/scripts/sensors/preselection_complete.py --root <projet> [--path <fichier>...]`
(advisory : code retour 0 ; `--strict` renvoie 1 en cas d'écart ou de ⛔, usage CI).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx, no_scope, res  # noqa: E402
from sensorlib.decisions import contract_name, contract_values  # noqa: E402
from sensorlib.environnement import ENV_NAME, traefik_networks  # noqa: E402
from sensorlib.groups import D8_NAME, authentik_groups  # noqa: E402
from sensorlib.parametres import check_fqdn, check_storage, check_vault  # noqa: E402
from sensorlib.secrets import secret_gaps  # noqa: E402

ID = "preselection-complete"

SECTIONS = {"cibles", "auth", "database", "reseau", "kuma", "main_group", "groupe_additionnel", "valkey",
            "fqdn", "storage", "vault", "exposition"}
# Section -> contrat qui porte ses valeurs.
CONTRACTS = {"auth": "auth-preselection", "database": "database-preselection",
             "kuma": "kuma-level-preselection", "valkey": "valkey-need-preselection"}
# Valeurs admises que le contrat ne recommande jamais : `none` = service sans authentification.
EXTRA_VALUES = {"auth": {"none"}}
TARGETS = {"docker-swarm", "proxmox"}

URL_RE = re.compile(r"^https?://\S+$")
KUMA_OFF_RE = re.compile(r"^kuma_enabled = false\s*:\s*\S")
PROXMOX_RE = re.compile(
    r"^https://(?:raw\.githubusercontent\.com/community-scripts/ProxmoxVE/main/ct/[a-z0-9._-]+\.sh"
    r"|community-scripts\.org/scripts/[a-z0-9._-]+)$")
UNRESOLVED_RE = re.compile(
    r"non\s+(?:v[ée]rifi[ée]|recherch[ée]|consult[ée])|[àa]\s+v[ée]rifier|inconnu|<[^>]*>|\bTODO\b|\bTBD\b", re.I)


def _str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _unknown(obj: dict, allowed: set[str], where: str, gaps: list[str]) -> None:
    for k in sorted(set(obj) - allowed):
        gaps.append(f"{where}{k} : clé inconnue (attendues : {', '.join(sorted(allowed))})")


def _walk(node, path: str, gaps: list[str]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            _walk(v, f"{path}.{k}" if path else k, gaps)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", gaps)
    elif isinstance(node, str) and UNRESOLVED_RE.search(node):
        gaps.append(f"{path} : valeur non résolue (« non vérifié », gabarit ou TODO) — exécuter le stage")


def _check_cibles(c, gaps: list[str]) -> None:
    if not isinstance(c, dict):
        gaps.append("cibles : requis (deployment-target-preselection)")
        return
    if "actuelle" in c:  # stack existante
        _unknown(c, {"actuelle"}, "cibles.", gaps)
        if c["actuelle"] not in TARGETS:
            gaps.append(f"cibles.actuelle : valeurs {sorted(TARGETS)}")
        return
    _unknown(c, {"docker", "proxmox", "variantes_testees"}, "cibles.", gaps)
    for k in ("docker", "proxmox"):
        if k not in c:
            gaps.append(f"cibles.{k} : requis (objet si disponible, null sinon)")
    docker, proxmox = c.get("docker"), c.get("proxmox")
    if docker is not None:
        if not (isinstance(docker, dict) and _str(docker.get("image"))):
            gaps.append("cibles.docker.image : requis si Docker disponible")
        else:
            _unknown(docker, {"image"}, "cibles.docker.", gaps)
    if proxmox is not None:
        if not isinstance(proxmox, dict):
            gaps.append("cibles.proxmox : objet {script, source} attendu")
        else:
            _unknown(proxmox, {"script", "source"}, "cibles.proxmox.", gaps)
            if not (_str(proxmox.get("script")) and PROXMOX_RE.fullmatch(proxmox["script"])):
                gaps.append("cibles.proxmox.script : URL ct/<slug>.sh du dépôt community-scripts/ProxmoxVE attendue")
            if not (_str(proxmox.get("source")) and URL_RE.fullmatch(proxmox["source"])):
                gaps.append("cibles.proxmox.source : URL de la ligne `# Source:` du script requise (écarte les homonymes)")
    variantes = c.get("variantes_testees")
    if not (isinstance(variantes, list) and variantes and all(_str(v) for v in variantes)):
        gaps.append("cibles.variantes_testees : liste non vide requise (méthode de recherche Helper-Scripts)")
    if "docker" in c and "proxmox" in c and docker is None and proxmox is None:
        gaps.append("cibles : aucune cible disponible — le signaler à l'humain, ne pas poster une proposition vide")


def _check_alternatives(name: str, sec: dict, allowed: set[str], gaps: list[str], warnings: list[str]) -> None:
    """Une ligne sans alternative n'est pas une décision : `alternatives` (≥ 1) OU `deduit: true`.

    Ni l'un ni l'autre : avertissement (information, jamais un écart) ; une valeur mal formée reste un écart.
    """
    alts, deduit = sec.get("alternatives"), sec.get("deduit")
    if deduit is not None and deduit is not True:
        gaps.append(f"{name}.deduit : `true` attendu")
    elif deduit is True and "alternatives" in sec:
        gaps.append(f"{name} : `alternatives` et `deduit` incompatibles (une valeur déduite n'a pas d'alternative)")
    elif deduit is True:
        return
    elif not (isinstance(alts, list) and alts):
        warnings.append(f"{name} : ligne sans alternative — présentée en « Paramètres déduits » sauf `alternatives` (≥ 1) ; `deduit: true` pour le confirmer")
    elif not all(isinstance(a, str) and a in allowed and a != sec.get("recommande") for a in alts) or len(set(alts)) != len(alts):
        gaps.append(f"{name}.alternatives : valeurs distinctes de `recommande`, parmi {sorted(allowed)}")


def _check_choice(name: str, sec, allowed: set[str], stage: str, gaps: list[str], warnings: list[str]) -> None:
    if not isinstance(sec, dict):
        gaps.append(f"{name} : requis ({stage})")
        return
    if "sans_objet" in sec:
        _unknown(sec, {"sans_objet"}, f"{name}.", gaps)
        if not _str(sec["sans_objet"]):
            gaps.append(f"{name}.sans_objet : raison requise")
        return
    _unknown(sec, {"recommande", "options", "alternatives", "deduit", "justification", "source"}, f"{name}.", gaps)
    has_rec, has_opt = "recommande" in sec, "options" in sec
    if has_rec == has_opt:
        gaps.append(f"{name} : `recommande` OU `options` requis (un seul)")
    elif has_rec and sec["recommande"] not in allowed:
        gaps.append(f"{name}.recommande : valeurs {sorted(allowed)}")
    elif has_rec:
        _check_alternatives(name, sec, allowed, gaps, warnings)
    elif has_opt:
        if "alternatives" in sec or "deduit" in sec:
            gaps.append(f"{name} : `alternatives` et `deduit` sans objet avec `options`")
        opts = sec["options"]
        if not (isinstance(opts, list) and len(opts) >= 2 and all(o in allowed for o in opts)):
            gaps.append(f"{name}.options : au moins 2 valeurs parmi {sorted(allowed)}")
    if not _str(sec.get("justification")):
        gaps.append(f"{name}.justification : requise")
    if not _str(sec.get("source")):
        gaps.append(f"{name}.source : requise (lien vers la doc, ou configuration actuelle)")


def _check_additional(sec, groups: set[str], main: str | None, gaps: list[str]) -> None:
    """`groupe_additionnel` : propositions Laya (mode choix, 0 à n groupes), l'humain en retient un ou aucun."""
    if not isinstance(sec, dict):
        gaps.append("groupe_additionnel : requis (preselection)")
        return
    if "sans_objet" in sec:
        _unknown(sec, {"sans_objet"}, "groupe_additionnel.", gaps)
        if not _str(sec["sans_objet"]):
            gaps.append("groupe_additionnel.sans_objet : raison requise")
        return
    _unknown(sec, {"propositions", "justification", "source"}, "groupe_additionnel.", gaps)
    props = sec.get("propositions")
    if not (isinstance(props, list) and all(isinstance(g, str) and g in groups for g in props) and len(set(props)) == len(props)):
        gaps.append(f"groupe_additionnel.propositions : liste (éventuellement vide) de groupes distincts parmi {sorted(groups)}")
    elif main is not None and main in props:
        gaps.append("groupe_additionnel.propositions : ne doit pas contenir le groupe principal recommandé")
    if not _str(sec.get("justification")):
        gaps.append("groupe_additionnel.justification : requise")
    if not _str(sec.get("source")):
        gaps.append("groupe_additionnel.source : requise (lien vers la doc)")


def _check_fqdn_section(sec, gaps: list[str], warnings: list[str]) -> None:
    """`fqdn` : forme commune, valeur libre sous le domaine du Homelab (`recommande` + `alternatives` ou `deduit`)."""
    if not isinstance(sec, dict):
        gaps.append("fqdn : requis (preselection)")
        return
    _unknown(sec, {"recommande", "alternatives", "deduit", "justification", "source"}, "fqdn.", gaps)
    missing: list[str] = []
    check_fqdn(sec.get("recommande"), gaps, missing, "fqdn.recommande")
    gaps.extend(f"fqdn : {m}" for m in missing)
    alts, deduit = sec.get("alternatives"), sec.get("deduit")
    if deduit is not None and deduit is not True:
        gaps.append("fqdn.deduit : `true` attendu")
    elif deduit is True and "alternatives" in sec:
        gaps.append("fqdn : `alternatives` et `deduit` incompatibles (une valeur déduite n'a pas d'alternative)")
    elif deduit is not True:
        if not (isinstance(alts, list) and alts):
            warnings.append("fqdn : ligne sans alternative — présentée en « Paramètres déduits » sauf `alternatives` (≥ 1) ; `deduit: true` pour le confirmer")
        else:
            bad: list[str] = []
            for a in alts:
                check_fqdn(a, bad, missing, "fqdn.alternatives")
            if bad or len(set(alts)) != len(alts) or sec.get("recommande") in alts:
                gaps.append("fqdn.alternatives : noms de domaine complets distincts de `recommande`")
    if not _str(sec.get("justification")):
        gaps.append("fqdn.justification : requise")
    if not _str(sec.get("source")):
        gaps.append("fqdn.source : requise (convention du Homelab ou stack existante)")


def _check_exposure_section(sec, existing: bool, gaps: list[str]) -> None:
    """`exposition` : `cloudflare_dns_nb` proposé (`recommande` + `alternatives` ou `deduit`)."""
    if not isinstance(sec, dict):
        gaps.append("exposition : requis (preselection)")
        return
    _unknown(sec, {"recommande", "alternatives", "deduit", "justification", "source"}, "exposition.", gaps)
    rec, alts, deduit = sec.get("recommande"), sec.get("alternatives"), sec.get("deduit")

    def number(v) -> bool:
        return isinstance(v, str) and re.fullmatch(r"0|[1-9][0-9]?", v) is not None

    if not number(rec):
        gaps.append("exposition.recommande : nombre d'hôtes publics attendu, en chaîne (« 0 » = non exposé)")
    if "deduit" in sec and (deduit is not True or "alternatives" in sec):
        gaps.append("exposition : `deduit: true` seul, ou `alternatives`")
    elif deduit is not True and not (isinstance(alts, list) and alts and all(number(a) and a != rec for a in alts)
                                     and len(set(alts)) == len(alts)):
        gaps.append("exposition : `alternatives` (nombres distincts de `recommande`) ou `deduit: true` requis")
    if deduit is True and not existing:
        gaps.append("exposition.deduit : réservé à une stack existante ; un nouveau service propose `alternatives`")
    if not _str(sec.get("justification")):
        gaps.append("exposition.justification : requise (classement du service)")
    if not _str(sec.get("source")):
        gaps.append("exposition.source : requise (lien vers la doc, ou configuration actuelle)")


def _check_not_applicable(name: str, sec, gaps: list[str]) -> bool:
    """`{sans_objet: raison}` : True si la section l'est (écart signalé si la raison manque)."""
    if not (isinstance(sec, dict) and "sans_objet" in sec):
        return False
    _unknown(sec, {"sans_objet"}, f"{name}.", gaps)
    if not _str(sec["sans_objet"]):
        gaps.append(f"{name}.sans_objet : raison requise")
    return True


def section_values(section: str) -> set[str] | None:
    """Valeurs admises de la section ; None si son contrat est illisible."""
    values = contract_values(CONTRACTS[section])
    return None if values is None else values | EXTRA_VALUES.get(section, set())


def _check_decision(section: str, p: dict, gaps: list[str], warnings: list[str]) -> None:
    allowed = section_values(section)
    if allowed is None:
        gaps.append(f"{section} : valeurs illisibles ({contract_name(CONTRACTS[section])})")
    else:
        _check_choice(section, p.get(section), allowed, "preselection", gaps, warnings)


def check(p: dict, warnings: list[str] | None = None, stack: str | None = None) -> list[str]:
    """Écarts de `p` ; les avertissements (informatifs) sont ajoutés à `warnings` s'il est fourni.

    `stack` : nom de la stack (répertoire de `preselection.json`), pour le chemin de stockage.
    """
    gaps: list[str] = []
    warnings = [] if warnings is None else warnings
    _unknown(p, SECTIONS, "", gaps)
    _walk(p, "", gaps)
    gaps.extend(secret_gaps(p))
    _check_cibles(p.get("cibles"), gaps)
    _check_decision("auth", p, gaps, warnings)
    _check_decision("database", p, gaps, warnings)
    nets = traefik_networks()
    if nets is None:
        gaps.append(f"reseau : liste des réseaux Traefik illisible ({ENV_NAME})")
    else:
        _check_choice("reseau", p.get("reseau"), nets, "preselection", gaps, warnings)
    _check_decision("kuma", p, gaps, warnings)
    kuma = p.get("kuma")
    if isinstance(kuma, dict) and _str(kuma.get("sans_objet")) and not KUMA_OFF_RE.match(kuma["sans_objet"]):
        gaps.append("kuma.sans_objet : « kuma_enabled = false : <demande de l'humain ou configuration en place> » attendu")
    _check_decision("valkey", p, gaps, warnings)
    groups = authentik_groups()
    if groups is None:
        gaps.append(f"main_group : liste des groupes Authentik illisible ({D8_NAME})")
    else:
        _check_choice("main_group", p.get("main_group"), groups, "preselection", gaps, warnings)
        main = p.get("main_group")
        _check_additional(p.get("groupe_additionnel"), groups,
                          main.get("recommande") if isinstance(main, dict) else None, gaps)
    _check_fqdn_section(p.get("fqdn"), gaps, warnings)
    cibles = p.get("cibles")
    _check_exposure_section(p.get("exposition"), isinstance(cibles, dict) and "actuelle" in cibles, gaps)
    if not _check_not_applicable("storage", p.get("storage"), gaps):
        missing: list[str] = []
        check_storage(p.get("storage"), stack, gaps, missing)
        gaps.extend(f"storage : {m}" for m in missing)
    check_vault(p.get("vault"), gaps, "preselection.json")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    results: list[Result] = []
    for rel in ctx.targets:
        try:
            p = json.loads(ctx.text(rel))
        except json.JSONDecodeError as exc:
            results.append(Result(ID, rel, UNAVAILABLE, f"indisponible : JSON invalide (ligne {exc.lineno})"))
            continue
        if not isinstance(p, dict):
            results.append(Result(ID, rel, UNAVAILABLE, "indisponible : objet JSON attendu"))
            continue
        warns: list[str] = []
        gaps = check(p, warns, Path(rel).parent.name)
        if gaps:
            r = res(ID, rel, gaps, "", "pré-sélections manquantes ou non résolues")
            r.findings += [f"avertissement : {w}" for w in warns]
        else:
            n = len(warns)
            r = Result(ID, rel, OK, "pré-sélections complètes" + (f", {n} avertissement(s)" if n else ""),
                       [f"avertissement : {w}" for w in warns])
        results.append(r)
    return results or no_scope(ID, "aucun preselection.json sous .a-valider/<id-tâche>/<stack>/")


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
