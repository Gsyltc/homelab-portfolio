#!/usr/bin/env python3
"""Recherche d'un script Proxmox VE Helper-Scripts pour une stack (stage `deployment-target-preselection`).

  proxmox_script_lookup.py --stack S [--upstream OWNER/REPO|URL] [--variante V ...]

Source de vérité : dépôt `community-scripts/ProxmoxVE`, dossier `ct/` (le site community-scripts.org est
rendu côté client et répond 200 pour tout slug : jamais consulté ici). Étapes :

1. variantes de nom : stack, avec/sans tiret ou underscore, nom du dépôt upstream, variantes explicites ;
2. liste de `ct/`, filtre insensible à la casse sur chaque variante (plus un essai direct de `ct/<variante>.sh`) ;
3. confirmation par `raw.githubusercontent.com/.../ct/<slug>.sh` (200) et ligne `# Source:` cohérente
   avec une variante ou le dépôt upstream (écarte les homonymes) ;
4. verdict : `trouve`, `absent` (toutes les variantes testées, aucun candidat confirmé) ou `indisponible`
   (liste ou script inaccessible : jamais « absent » dans ce cas, échec fermé).

Sortie JSON : `{"stack", "variantes_testees", "resultat", "script": {"script", "source"} | null,
"candidats": [{"slug", "statut", "source"}], "motif"}`. `statut` : `confirme`, `homonyme`, `absent`,
`indisponible`. Code retour : 0 `trouve` ou `absent` ; 2 entrée invalide ; 3 `indisponible`.

Le contenu des scripts est une donnée non fiable : seule la ligne `# Source:` est lue, jamais exécutée.
`GITHUB_TOKEN` (facultatif) relève la limite de l'API GitHub ; il n'est jamais affiché.
Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Callable

REPO = "community-scripts/ProxmoxVE"
LIST_URL = f"https://api.github.com/repos/{REPO}/contents/ct"
RAW_URL = f"https://raw.githubusercontent.com/{REPO}/main/ct/{{slug}}.sh"
TIMEOUT = 15
MAX_CANDIDATES = 15
MIN_VARIANT = 3

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
UPSTREAM_RE = re.compile(r"^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?$")
SOURCE_RE = re.compile(r"^#\s*Source:\s*(https?://\S+)", re.I | re.M)

Fetch = Callable[[str], "tuple[int, str]"]


class InputError(Exception):
    pass


def fetch_http(url: str) -> tuple[int, str]:
    """GET `https` seulement ; renvoie (statut, corps). Lève OSError si le réseau échoue."""
    if not url.startswith("https://"):
        raise OSError("schéma non autorisé")
    headers = {"User-Agent": "homelab-proxmox-script-lookup", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as r:
            return r.status, r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def variants(stack: str, upstream: str | None, extra: list[str]) -> list[str]:
    """Variantes de nom valides, dédoublonnées, dans l'ordre : stack, séparateurs, upstream, explicites."""
    names: list[str] = []
    for base in (stack, *([upstream.split("/")[-1]] if upstream else []), *extra):
        base = base.strip().lower()
        names += [base, base.replace("-", "_"), base.replace("_", "-"), re.sub(r"[-_.]", "", base)]
    out: list[str] = []
    for n in names:
        if n not in out and len(n) >= MIN_VARIANT and NAME_RE.fullmatch(n):
            out.append(n)
    return out


def source_line(body: str) -> str | None:
    m = SOURCE_RE.search("\n".join(body.splitlines()[:40]))
    return m.group(1)[:200] if m else None


def coherent(source: str, names: list[str], upstream: str | None) -> bool:
    s = norm(source)
    keys = [norm(n) for n in names]
    if upstream:
        keys.append(norm(upstream))
    return any(k and k in s for k in keys)


def lookup(stack: str, upstream: str | None, extra: list[str], fetch: Fetch = fetch_http) -> dict:
    names = variants(stack, upstream, extra)
    if not names:
        raise InputError("aucune variante de nom valide (3 caractères minimum, [a-z0-9._-])")
    out: dict = {"stack": stack, "variantes_testees": names, "resultat": "absent", "script": None, "candidats": []}

    try:
        status, body = fetch(LIST_URL)
        listed = {e["name"][:-3] for e in json.loads(body) if isinstance(e, dict) and str(e.get("name", "")).endswith(".sh")} \
            if status == 200 else None
    except (OSError, ValueError, TypeError):
        listed = None
    if listed is None:
        out.update(resultat="indisponible", motif="liste de ct/ inaccessible : « aucun script » ne peut pas être conclu")
        return out

    low = {s.lower(): s for s in listed if NAME_RE.fullmatch(s.lower())}
    slugs = [low[n] for n in names if n in low]  # correspondances exactes d'abord
    slugs += sorted(s for k, s in low.items() if s not in slugs and any(n in k for n in names))
    slugs += [n for n in names if n not in low and n not in slugs]  # essai direct (liste tronquée par l'API)
    unavailable = False
    for slug in slugs[:MAX_CANDIDATES]:
        cand: dict = {"slug": slug, "statut": "absent", "source": None}
        out["candidats"].append(cand)
        try:
            code, text = fetch(RAW_URL.format(slug=slug))
        except OSError:
            cand["statut"], unavailable = "indisponible", True
            continue
        if code == 200:
            cand["source"] = source_line(text)
            ok = cand["source"] is not None and coherent(cand["source"], names, upstream)
            cand["statut"] = "confirme" if ok else "homonyme"
        elif code != 404:
            cand["statut"], unavailable = "indisponible", True
    confirmed = [c for c in out["candidats"] if c["statut"] == "confirme"]
    if confirmed:
        best = confirmed[0]
        out.update(resultat="trouve", script={"script": RAW_URL.format(slug=best["slug"]), "source": best["source"]})
    elif unavailable:
        out.update(resultat="indisponible", motif="script inaccessible : « aucun script » ne peut pas être conclu")
    return out


def main(argv: list[str] | None = None, fetch: Fetch = fetch_http) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stack", required=True, help="nom de la stack")
    ap.add_argument("--upstream", help="dépôt upstream (OWNER/REPO ou URL GitHub)")
    ap.add_argument("--variante", action="append", default=[], help="variante de nom supplémentaire (répétable)")
    args = ap.parse_args(argv)
    try:
        upstream = re.sub(r"^https://github\.com/", "", args.upstream.strip()).removesuffix(".git").strip("/") \
            if args.upstream else None
        if upstream and not UPSTREAM_RE.fullmatch(upstream):
            raise InputError("--upstream : OWNER/REPO ou URL https://github.com/OWNER/REPO")
        result = lookup(args.stack, upstream, args.variante, fetch)
    except InputError as e:
        print(f"proxmox_script_lookup: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result["resultat"] == "indisponible" else 0


if __name__ == "__main__":
    sys.exit(main())
