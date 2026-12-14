"""Contrôles communs à `parametres.json` et `preselection.json` : FQDN, stockage NFS, liste Vault.

Source unique des règles : les deux sensors (`required-parameters`, `preselection-complete`) appellent ces fonctions.
Valeurs de référence lues dans `common/protocols/environnement-homelab.md` (le domaine : variable `HOMELAB_DOMAIN`) ; `missing_src` reçoit les sources illisibles
(jamais un vert, SG-2). Aucune valeur de secret n'est lue ni affichée.
"""

from __future__ import annotations

import re

from sensorlib.environnement import DOMAIN_VAR, ENV_NAME, homelab_domain, nfs_server

STORAGE_KEYS = {"server", "paths"}
VAULT_KEYS = {"secrets", "variables"}
VAULT_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,127}$")
VAULT_ENTRY_KEYS = {"nom", "besoin", "categorie", "etat"}
VAULT_CATEGORIES = {"generable", "variable", "humain"}  # défaut implicite : humain
ETATS = {"a_renseigner", "renseigne"}
HOST_RE = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def nonempty_str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def unknown_keys(obj: dict, allowed: set[str], where: str, gaps: list[str]) -> None:
    for k in sorted(set(obj) - allowed):
        gaps.append(f"{where}{k} : clé inconnue (attendues : {', '.join(sorted(allowed))})")


def check_fqdn(fqdn, gaps: list[str], missing_src: list[str], where: str = "fqdn") -> None:
    if not nonempty_str(fqdn):
        gaps.append(f"{where} : requis (déduit : <stack_name>.<domaine du homelab>)")
    elif not HOST_RE.match(fqdn):
        gaps.append(f"{where} : nom de domaine complet invalide")
    else:
        domain = homelab_domain()
        if domain is None:
            missing_src.append(f"domaine du homelab absent (variable {DOMAIN_VAR} non définie)")
        elif not fqdn.endswith("." + domain):
            gaps.append(f"{where} : hors du domaine du homelab ({DOMAIN_VAR})")


def check_storage(storage, stack, gaps: list[str], missing_src: list[str]) -> None:
    if not isinstance(storage, dict):
        gaps.append("storage : requis sur Docker Swarm (NFS du Homelab)")
        return
    unknown_keys(storage, STORAGE_KEYS, "storage.", gaps)
    server = nfs_server()
    if server is None:
        missing_src.append(f"serveur NFS illisible ({ENV_NAME})")
    elif storage.get("server") != server:
        gaps.append(f"storage.server : doit valoir « {server} » (NFS du Homelab)")
    paths = storage.get("paths")
    if not (isinstance(paths, list) and paths):
        gaps.append("storage.paths : liste non vide requise")
        return
    name = re.escape(stack) if nonempty_str(stack) else r"[^/]+"
    path_re = re.compile(rf"^/mnt/datas/(?:\$\{{ENVIRONMENT\}}|[a-z]+)/(?:services|databases)/{name}$")
    for i, p in enumerate(paths):
        if not (isinstance(p, str) and path_re.match(p)):
            gaps.append(f"storage.paths[{i}] : attendu /mnt/datas/${{ENVIRONMENT}}/<services|databases>/<stack_name>")


def check_vault(vault, gaps: list[str], artefact: str = "parametres.json") -> None:
    if not isinstance(vault, dict):
        gaps.append("vault : requis (objet { secrets: [...], variables: [...] }, listes d'objets {nom, besoin}, éventuellement vides)")
        return
    unknown_keys(vault, VAULT_KEYS, "vault.", gaps)
    for k in sorted(VAULT_KEYS):
        names = vault.get(k)
        if not isinstance(names, list):
            gaps.append(f"vault.{k} : liste requise (vide si aucun)")
            continue
        seen: set[str] = set()
        for i, e in enumerate(names):
            where = f"vault.{k}[{i}]"
            if not isinstance(e, dict):
                gaps.append(f"{where} : objet {{nom, besoin}} attendu")
                continue
            unknown_keys(e, VAULT_ENTRY_KEYS, f"{where}.", gaps)
            nom = e.get("nom")
            if not (isinstance(nom, str) and VAULT_NAME_RE.match(nom)):
                gaps.append(f"{where}.nom : nom de clé attendu (lettre ou _ en tête, puis lettres, chiffres, _ . -), jamais une valeur")
            elif nom in seen:
                gaps.append(f"{where}.nom : doublon dans vault.{k}")
            else:
                seen.add(nom)
            if not nonempty_str(e.get("besoin")):
                gaps.append(f"{where}.besoin : requis (pourquoi ce secret / cette variable existe)")
            cat = e.get("categorie", "humain")
            if cat not in VAULT_CATEGORIES:
                gaps.append(f"{where}.categorie : valeurs {sorted(VAULT_CATEGORIES)} (défaut humain)")
            elif cat == "generable" and k != "secrets":
                gaps.append(f"{where}.categorie : « generable » réservé à vault.secrets")
            elif cat == "variable" and k != "variables":
                gaps.append(f"{where}.categorie : « variable » réservé à vault.variables")
            if e.get("etat") not in ETATS:
                gaps.append(f"{where}.etat : requis, valeurs {sorted(ETATS)}")
            for forbidden in ("valeur", "value", "contenu"):
                if forbidden in e:
                    gaps.append(f"{where}.{forbidden} : champ interdit ({artefact} ne porte que nom, catégorie et état)")
