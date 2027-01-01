#!/usr/bin/env python3
"""Lecture seule d'applications Authentik (API v3, requêtes GET uniquement).

  authentik_read.py [<slug> ...] [--user <nom>] [--group <nom>]

Environnement : AUTHENTIK_URL (https), AUTHENTIK_API_TOKEN.
Sortie : JSON `{"apps": {slug: {...}}}`, plus `users` et `groups` s'ils sont demandés, limité aux
champs listés dans SKILL.md. Aucun secret client, aucune valeur d'attribut, aucune réponse brute. Code retour : 0 ; 2 si la lecture est impossible (rien n'est écrit sur stdout).

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SLUG_RE = re.compile(r"^[A-Za-z0-9_-]+$")
NAME_RE = re.compile(r"^[A-Za-z0-9_.@ -]+$")
APP_FIELDS = ("name", "slug", "group", "meta_launch_url", "meta_publisher")
PROXY_FIELDS = ("external_host", "mode", "skip_path_regex", "intercept_header_auth", "basic_auth_enabled",
                # noms des clés d'attributs lues par le provider, pas leurs valeurs
                "basic_auth_user_attribute", "basic_auth_password_attribute")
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


# Authentik ignore un filtre inconnu : chaque résultat est revérifié ici.
def read_user(get, username: str) -> dict:
    found = [u for u in _results(get, "core/users/", username=username) if u.get("username") == username]
    if not found:
        return {"found": False}
    user = found[0]
    tokens = _results(get, "core/tokens/", user__username=username, intent="app_password")
    return {"found": True, "type": user.get("type"), "is_active": user.get("is_active"),
            "groups": sorted(g.get("name") for g in user.get("groups_obj") or []),
            "attribute_names": sorted(user.get("attributes") or {}),
            "app_passwords": sorted(
                t.get("identifier") for t in tokens
                if t.get("intent") == "app_password" and (t.get("user_obj") or {}).get("username") == username)}


def read_group(get, name: str) -> dict:
    found = [g for g in _results(get, "core/groups/", name=name, include_users="false") if g.get("name") == name]
    if not found:
        return {"found": False}
    return {"found": True, "attribute_names": sorted(found[0].get("attributes") or {})}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="authentik_read.py")
    parser.add_argument("slugs", nargs="*")
    parser.add_argument("--user", action="append", default=[])
    parser.add_argument("--group", action="append", default=[])
    args = parser.parse_args(argv)
    base, token = os.environ.get("AUTHENTIK_URL", ""), os.environ.get("AUTHENTIK_API_TOKEN", "")
    if not (args.slugs or args.user or args.group) or not all(SLUG_RE.match(s) for s in args.slugs) \
            or not all(NAME_RE.match(n) for n in args.user + args.group):
        print("usage : authentik_read.py [<slug> ...] [--user <nom>] [--group <nom>]", file=sys.stderr)
        return 2
    if not base.startswith("https://") or not token:
        print("AUTHENTIK_URL (https) ou AUTHENTIK_API_TOKEN non défini", file=sys.stderr)
        return 2
    try:
        get = make_get(base, token)
        out = {"apps": {slug: read_app(get, slug) for slug in args.slugs}}
        if args.user:
            out["users"] = {name: read_user(get, name) for name in args.user}
        if args.group:
            out["groups"] = {name: read_group(get, name) for name in args.group}
    except (ReadError, KeyError, TypeError, AttributeError) as err:
        print(str(err) if isinstance(err, ReadError) else "réponse Authentik inattendue", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
