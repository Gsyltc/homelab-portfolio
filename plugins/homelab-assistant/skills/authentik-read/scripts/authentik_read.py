#!/usr/bin/env python3
"""Lecture seule d'applications Authentik (API v3, requêtes GET uniquement).

  authentik_read.py <slug> [<slug> ...]

Environnement : AUTHENTIK_URL (https), AUTHENTIK_API_TOKEN.
Sortie : JSON `{"apps": {slug: {...}}}` limité aux champs listés ci-dessous. Aucun secret client,
aucune réponse brute. Code retour : 0 ; 2 si la lecture est impossible (rien n'est écrit sur stdout).

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")
APP_FIELDS = ("name", "slug", "group", "meta_launch_url", "meta_publisher")
PROXY_FIELDS = ("external_host", "mode", "skip_path_regex")
EMBEDDED = "goauthentik.io/outposts/embedded"


class ReadError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # le jeton ne suit jamais une redirection
        return None


def make_get(base: str, token: str):
    opener = urllib.request.build_opener(_NoRedirect)

    def get(path: str, **params):
        url = f"{base.rstrip('/')}/api/v3/{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, method="GET", headers={
            "Authorization": f"Bearer {token}", "Accept": "application/json"})
        try:
            with opener.open(req, timeout=20) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            if err.code == 404:
                return None
            raise ReadError(f"HTTP {err.code} sur {path}") from None
        except (urllib.error.URLError, OSError, ValueError) as err:
            raise ReadError(f"lecture impossible sur {path} ({type(err).__name__})") from None

    return get


def _results(get, path: str, **params) -> list:
    data = get(path, page_size=100, **params)
    if data is None:
        raise ReadError(f"HTTP 404 sur {path}")
    if (data.get("pagination") or {}).get("next"):
        raise ReadError(f"plus de 100 résultats sur {path} : lecture partielle")
    return data["results"]


def read_app(get, slug: str) -> dict:
    app = get(f"core/applications/{slug}/")
    if app is None:
        return {"found": False}
    out = {"found": True, **{k: app.get(k) for k in APP_FIELDS}}
    out["bindings"] = [
        {"group": (b.get("group_obj") or {}).get("name"), "enabled": b.get("enabled"), "negate": b.get("negate")}
        for b in _results(get, "policies/bindings/", target=app["pk"])]
    pk = app.get("provider")
    model = str((app.get("provider_obj") or {}).get("meta_model_name", ""))
    out["provider_type"] = "proxy" if model.endswith("proxyprovider") else \
        "oauth2" if model.endswith("oauth2provider") else model or None
    if out["provider_type"] == "proxy":
        provider = get(f"providers/proxy/{pk}/") or {}
        out["provider"] = {k: provider.get(k) for k in PROXY_FIELDS}
        outposts = _results(get, "outposts/instances/", managed__iexact=EMBEDDED)
        out["in_embedded_outpost"] = any(pk in (o.get("providers") or []) for o in outposts)
    elif out["provider_type"] == "oauth2":
        provider = get(f"providers/oauth2/{pk}/") or {}  # contient client_secret : jamais recopié
        names = {m["pk"]: m.get("name") for m in _results(get, "propertymappings/provider/scope/")}
        out["provider"] = {
            "redirect_uris": [{"matching_mode": u.get("matching_mode"), "url": u.get("url")}
                              for u in provider.get("redirect_uris") or []],
            "property_mappings": sorted(names.get(m) or str(m) for m in provider.get("property_mappings") or [])}
    return out


def main(argv: list[str]) -> int:
    base, token = os.environ.get("AUTHENTIK_URL", ""), os.environ.get("AUTHENTIK_API_TOKEN", "")
    if not argv or not all(SLUG_RE.match(s) for s in argv):
        print("usage : authentik_read.py <slug> [<slug> ...]", file=sys.stderr)
        return 2
    if not base.startswith("https://") or not token:
        print("AUTHENTIK_URL (https) ou AUTHENTIK_API_TOKEN non défini", file=sys.stderr)
        return 2
    try:
        get = make_get(base, token)
        apps = {slug: read_app(get, slug) for slug in argv}
    except (ReadError, KeyError, TypeError, AttributeError) as err:
        print(str(err) if isinstance(err, ReadError) else "réponse Authentik inattendue", file=sys.stderr)
        return 2
    print(json.dumps({"apps": apps}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
