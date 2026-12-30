#!/usr/bin/env python3
"""Compare l'état réel d'un service déployé à sa configuration attendue (aucun appel réseau).

  post_deploy_check.py --tfvars F --environment <prod|lab> (--compose F | --no-compose)
      --since <fin du déploiement, ISO 8601> --report <rapport.json>
      [--authentik F] [--kuma F]
      [--traefik-routes F] [--traefik-config F] [--traefik-services F]
  post_deploy_check.py --reduce <routes|config|services>     (entrée standard : réponse Traefik Manager)
  post_deploy_check.py --verify <rapport.json> --environment <prod|lab>

Les fichiers JSON sont les sorties des skills `authentik-read`, `uptime-kuma-read` et
`traefik-manager-read` (`/api/routes/all`, `/api/routes`, `/api/traefik/services`).

Une ligne par point : ✅ conforme, ⚠️ écart, ⛔ indisponible, ➖ sans objet. Seuls les champs comparés
sont affichés. Code retour : 0 conforme ; 1 au moins un écart ; 2 au moins un contrôle indisponible.

Une lecture antérieure à la fin du déploiement, ou vieille de plus de 15 minutes, est indisponible.

Source des conventions comparées : module Terraform `terraform/swarm` du répertoire de travail.
- `variables.tf` : noms et défauts de `kuma_*` (dont `kuma_tcp_name`, `kuma_ports`, `kuma_url`, `kuma_active`,
  `kuma_notification_names`), `main_group` (défaut `Canada`), `forwardauth`, `oauth`, `skip_path_regex`, `publisher`.
- `main.tf` : index communs avec `service_url`, slug Authentik, groupe d'application `title(domain)`, groupe
  autorisé `main_group`, mode `forward_single`, outpost embarqué, tag de criticité `(kuma_level, domain)`,
  groupe Kuma `domain`, notification.
- `datas.tf` : production = `ENVIRONMENT == "prod"`, mapping « OAuth Mapping: Email Verified: True ».

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

OK, GAP, UNAVAILABLE, NA = "✅", "⚠️", "⛔", "➖"
# Défauts du module Terraform, repris quand `config.tfvars` omet la variable.
DEFAULTS = {"kuma_interval": [120], "kuma_timeout": [20], "kuma_retry_interval": [60],
            "kuma_resend_interval": [30], "kuma_max_retries": [5], "kuma_level": "INFO",
            "kuma_notification_names": ["nodered"], "kuma_active": True, "main_group": "Canada"}
KUMA_VALUES = (("interval", "kuma_interval"), ("retryInterval", "kuma_retry_interval"),
               ("resendInterval", "kuma_resend_interval"), ("maxretries", "kuma_max_retries"))
EMAIL_MAPPING = "OAuth Mapping: Email Verified: True"
MAX_AGE = 15 * 60

TOKEN_RE = re.compile(r'\s+|#[^\n]*|//[^\n]*|/\*.*?\*/|("(?:\\.|[^"\\\n])*")|([\[\]{}=,:])|([^\s\[\]{}=,:"#/]+)', re.S)
LABEL_RE = re.compile(r"""traefik\.http\.routers\.([\w-]+)\.(rule|middlewares|entrypoints)["']?\s*[=:]\s*(.+?)\s*$""",
                      re.M | re.I)
HOST_RE = re.compile(r"Host\(([^)]*)\)")


# --- config.tfvars -----------------------------------------------------------------------------

def parse_tfvars(text: str) -> dict:
    """Affectations littérales : chaînes, nombres, booléens, listes et objets."""
    tokens, pos = [], 0
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        if not m:
            raise ValueError("config.tfvars illisible")
        pos = m.end()
        if m.group(1):
            tokens.append(("str", json.loads(m.group(1))))
        elif m.group(2):
            tokens.append(("sym", m.group(2)))
        elif m.group(3):
            tokens.append(("word", m.group(3)))
    i = 0

    def take():
        nonlocal i
        if i >= len(tokens):
            raise ValueError("config.tfvars incomplet")
        i += 1
        return tokens[i - 1]

    def value():
        nonlocal i
        kind, tok = take()
        if kind == "str":
            return tok
        if kind == "word":
            if tok in ("true", "false"):
                return tok == "true"
            return int(tok)
        if tok not in ("[", "{"):
            raise ValueError("valeur inattendue dans config.tfvars")
        end = "]" if tok == "[" else "}"
        out = [] if tok == "[" else {}
        while True:
            if i < len(tokens) and tokens[i] == ("sym", end):
                i += 1
                return out
            if i < len(tokens) and tokens[i] == ("sym", ","):
                i += 1
                continue
            if tok == "[":
                out.append(value())
            else:
                key = take()[1]
                if take()[1] not in ("=", ":"):
                    raise ValueError("objet invalide dans config.tfvars")
                out[key] = value()

    result = {}
    while i < len(tokens):
        name = take()[1]
        if take() != ("sym", "="):
            raise ValueError("affectation invalide dans config.tfvars")
        result[name] = value()
    return result


# --- outils ------------------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.lines: list[tuple[str, str]] = []

    def add(self, verdict: str, subject: str, detail: str = ""):
        self.lines.append((verdict, f"{subject}{' : ' + detail if detail else ''}"))

    def compare(self, subject: str, expected, actual):
        if expected is None:
            self.add(UNAVAILABLE, subject, "valeur attendue absente de config.tfvars")
        elif expected == actual:
            self.add(OK, subject)
        else:
            self.add(GAP, subject, f"attendu {json.dumps(expected, ensure_ascii=False)}, "
                                   f"constaté {json.dumps(actual, ensure_ascii=False)}")

    def code(self) -> int:
        verdicts = {v for v, _ in self.lines}
        return 2 if UNAVAILABLE in verdicts else 1 if GAP in verdicts else 0

    def verdict(self) -> str:
        return {0: "conforme", 1: "écart", 2: "indisponible"}[self.code()]

    def render(self, environment: str) -> str:
        skipped = sum(v == NA for v, _ in self.lines)
        head = f"Contrôle post-déploiement : {self.verdict()} (environnement {environment}, {skipped} point(s) sans objet)"
        return "\n".join([head] + [f"- {v} {t}" for v, t in self.lines])


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fresh(report: Report, path: str | None, since: float) -> str | None:
    """Chemin d'une lecture récente ; None (donc indisponible) si elle précède le déploiement ou date trop."""
    if not path or not Path(path).is_file():
        return None
    mtime = Path(path).stat().st_mtime
    if mtime < since or time.time() - mtime > MAX_AGE:
        report.add(UNAVAILABLE, f"Lecture {Path(path).name}", "périmée : à relire")
        return None
    return path


def reduce_traefik(kind: str, data) -> dict:
    """Ne garde que les champs comparés : les middlewares détaillés et messages d'erreur ne sont pas écrits."""
    if kind == "routes":
        keys = ("name", "rule", "enabled", "middlewares", "entryPoints", "service_name")
        return {"apps": [{k: r.get(k) for k in keys} for r in data["apps"]]}
    if kind == "config":
        return {"configErrors": [{"file": e.get("file")} for e in data["configErrors"]]}
    keys = ("name", "status", "serverStatus")
    out = {"http": [{k: s[k] for k in keys if k in s} for s in data["http"]]}
    for service in out["http"]:  # les URL des backends ne sont pas recopiées
        if isinstance(service.get("serverStatus"), dict):
            service["serverStatus"] = dict(enumerate(service["serverStatus"].values()))
    if "reachable" in data:
        out["reachable"] = data["reachable"]
    return out


def verify(path: str, environment: str) -> int:
    """Relit le rapport écrit par le contrôle : verdict conforme, environnement et entrées inchangées."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        problems = []
        if data["verdict"] != "conforme" or data["code"] != 0:
            problems.append("verdict non conforme")
        if data["environment"] != environment:
            problems.append("environnement différent de celui du déploiement")
        problems += [f"entrée modifiée ou absente : {Path(p).name}"
                     for p, digest in data["inputs"].items() if not Path(p).is_file() or sha256(p) != digest]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        problems = ["rapport absent ou illisible"]
    print("Rapport de contrôle : " + ("; ".join(problems) if problems else "conforme et intègre"))
    return 1 if problems else 0


def load_json(path: str | None):
    if not path:
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def item(values, index):
    return values[index] if isinstance(values, list) and 0 <= index < len(values) else None


def slug(name: str) -> str:
    return name.lower().replace(" ", "_")


def bare(name) -> str:
    return str(name).split("@")[0]


def auth_mode(tfvars: dict, index: int) -> str:
    """Mode d'authentification de `service_url[index]`, selon les index du module Terraform."""
    if index < len(tfvars.get("forwardauth", [])):
        return "forwardauth"
    return "oauth" if index < len(tfvars.get("oauth", [])) else "aucune"


# --- Authentik ---------------------------------------------------------------------------------

def check_authentik(report: Report, tfvars: dict, data, prod: bool):
    wanted = [(mode, i, name) for mode in ("forwardauth", "oauth") for i, name in enumerate(tfvars.get(mode, []))]
    if not wanted:
        return report.add(NA, "Authentik", "aucune authentification déclarée")
    if not prod:
        return report.add(NA, "Authentik", "hors production")
    if not isinstance(data, dict) or not isinstance(data.get("apps"), dict):
        return report.add(UNAVAILABLE, "Authentik", "lecture absente ou illisible")
    for mode, i, name in wanted:
        subject = f"Authentik {name}"
        app = data["apps"].get(slug(name))
        if app is None:
            report.add(UNAVAILABLE, subject, "application non lue")
            continue
        if not app.get("found"):
            report.add(GAP, subject, "application absente")
            continue
        url = item(tfvars.get("service_url"), i)
        main_group = tfvars.get("main_group", DEFAULTS["main_group"])
        missing = [k for k, v in (("service_url", url), ("domain", tfvars.get("domain")),
                                  ("main_group", main_group)) if not v]
        if mode == "oauth" and item(tfvars.get("allowed_redirect_uris"), i) is None:
            missing.append("allowed_redirect_uris")
        if missing:
            report.add(UNAVAILABLE, subject, f"absent de config.tfvars : {', '.join(missing)}")
            continue
        report.compare(f"{subject} groupe d'application", str(tfvars.get("domain", "")).casefold(),
                       str(app.get("group", "")).casefold())
        report.compare(f"{subject} URL de lancement", str(url).rstrip("/"),
                       str(app.get("meta_launch_url")).rstrip("/"))
        groups = [b.get("group") for b in app.get("bindings", []) if b.get("enabled") and not b.get("negate")]
        report.compare(f"{subject} groupes autorisés", [main_group], groups)
        kind = "proxy" if mode == "forwardauth" else "oauth2"
        report.compare(f"{subject} type de provider", kind, app.get("provider_type"))
        if app.get("provider_type") != kind:
            continue
        provider = app.get("provider") or {}
        if mode == "forwardauth":
            report.compare(f"{subject} mode", "forward_single", provider.get("mode"))
            report.compare(f"{subject} external_host", str(url).rstrip("/"),
                           str(provider.get("external_host")).rstrip("/"))
            report.compare(f"{subject} skip_path_regex", item(tfvars.get("skip_path_regex", [""]), i) or "",
                           (provider.get("skip_path_regex") or "").strip())
            report.compare(f"{subject} outpost embarqué", True, app.get("in_embedded_outpost"))
        else:
            def uris(values):
                return sorted([u.get("matching_mode"), u.get("url")] for u in values or [])
            report.compare(f"{subject} URI de redirection",
                           uris(item(tfvars.get("allowed_redirect_uris"), i)), uris(provider.get("redirect_uris")))
            report.compare(f"{subject} éditeur", item(tfvars.get("publisher"), i), app.get("meta_publisher"))
            mappings = provider.get("property_mappings") or []
            extra = tfvars.get("oauth_additionnal_mapping")
            if extra:
                report.compare(f"{subject} mapping additionnel", True, extra in mappings)
            if "oauth_email_verified" in tfvars:
                report.compare(f"{subject} mapping e-mail vérifié", tfvars["oauth_email_verified"],
                               EMAIL_MAPPING in mappings)


# --- Traefik -----------------------------------------------------------------------------------

def compose_routers(text: str) -> dict:
    routers: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        m = LABEL_RE.search(line)
        if m:
            routers.setdefault(m.group(1), {})[m.group(2).lower()] = m.group(3).strip().strip("\"'").strip()
    return routers


def rule_hosts(rule: str) -> set:
    return {h for group in HOST_RE.findall(rule or "") for h in re.findall(r"[`'\"]([^`'\"]+)[`'\"]", group)}


def names(value: str) -> list:
    return sorted(bare(v.strip()) for v in value.split(",") if v.strip())


def check_traefik(report: Report, tfvars: dict, compose: str | None, routes, config, services):
    if not isinstance(routes, dict) or not isinstance(routes.get("apps"), list):
        return report.add(UNAVAILABLE, "Traefik", "routes non lues")
    if not isinstance(config, dict) or not isinstance(config.get("configErrors"), list):
        report.add(UNAVAILABLE, "Traefik erreurs de configuration", "non lues")
    elif config["configErrors"]:
        report.add(GAP, "Traefik erreurs de configuration",
                   ", ".join(str(e.get("file")) for e in config["configErrors"]))
    else:
        report.add(OK, "Traefik erreurs de configuration")
    known = None
    if isinstance(services, dict) and services.get("reachable") is not False and isinstance(services.get("http"), list):
        known = {bare(s.get("name")): s for s in services["http"]}
    labels = compose_routers(compose) if compose is not None else {}

    first_tcp = len(tfvars.get("kuma_http_name", []))
    tcp = range(first_tcp, first_tcp + len(tfvars.get("kuma_tcp_name", [])))
    urls = [(i, u) for i, u in enumerate(tfvars.get("service_url", [])) if i not in tcp]
    if not urls:
        return report.add(UNAVAILABLE, "Traefik", "aucune URL dans config.tfvars")
    for index, url in urls:
        host = urlsplit(url if "://" in url else f"https://{url}").hostname or url
        found = [r for r in routes["apps"] if host in rule_hosts(r.get("rule"))
                 and "outpost.goauthentik.io" not in r.get("rule", "")]
        if not found:
            report.add(GAP, f"Traefik {host}", "aucune route")
            continue
        mode = auth_mode(tfvars, index)
        for route in found:
            name = bare(str(route.get("name")).split("::")[-1])
            subject = f"Traefik {host} ({name})"
            report.compare(f"{subject} active", True, route.get("enabled"))
            actual = sorted(bare(m) for m in route.get("middlewares") or [])
            forward = any(re.search(r"forwardauth|outpost|authentik", m, re.I) for m in actual)
            report.compare(f"{subject} middleware ForwardAuth présent", mode == "forwardauth", forward)
            if compose is None:
                report.add(NA, f"{subject} middlewares et points d'entrée détaillés", "aucun compose (Proxmox)")
            else:
                expected = next((v for v in labels.values() if host in rule_hosts(v.get("rule"))),
                                labels.get(name))
                if expected is None or "${" in expected.get("middlewares", "") + expected.get("entrypoints", ""):
                    report.add(UNAVAILABLE, subject, "routeur du compose non identifié ou labels à variables")
                else:
                    report.compare(f"{subject} middlewares", names(expected.get("middlewares", "")), actual)
                    if expected.get("entrypoints"):
                        report.compare(f"{subject} points d'entrée", names(expected["entrypoints"]),
                                       sorted(route.get("entryPoints") or []))
            if known is None:
                report.add(UNAVAILABLE, f"{subject} service", "services Traefik non lus")
                continue
            service = known.get(bare(route.get("service_name")))
            if service is None:
                report.add(GAP, f"{subject} service", "service inconnu de Traefik")
                continue
            servers = service.get("serverStatus") or {}
            report.compare(f"{subject} service actif", True, service.get("status", "enabled") == "enabled")
            if servers:
                report.compare(f"{subject} service joignable", True, "UP" in servers.values())
            else:
                report.add(NA, f"{subject} service joignable", "non vérifiable, Traefik ne rend pas l'état des backends")


# --- Uptime Kuma -------------------------------------------------------------------------------

def mask_query(url):
    return url.split("?", 1)[0] + "?***" if isinstance(url, str) and "?" in url else url


def check_kuma(report: Report, tfvars: dict, data, prod: bool):
    http, tcp = tfvars.get("kuma_http_name", []), tfvars.get("kuma_tcp_name", [])
    if not http and not tcp:
        return report.add(NA, "Uptime Kuma", "aucun moniteur déclaré")
    if not prod:
        return report.add(NA, "Uptime Kuma", "hors production")
    if not isinstance(data, dict) or not isinstance(data.get("monitors"), list):
        return report.add(UNAVAILABLE, "Uptime Kuma", "lecture absente ou illisible")

    def var(name):
        return tfvars.get(name, DEFAULTS.get(name))

    for index, name in enumerate(list(http) + list(tcp)):
        subject = f"Kuma {name}"
        kind = "http" if index < len(http) else "port"
        found = [m for m in data["monitors"] if str(m.get("name")).casefold() == name.casefold()]
        if len(found) != 1:
            report.add(GAP, subject, "moniteur absent" if not found else f"{len(found)} moniteurs de ce nom")
            continue
        monitor = found[0]
        report.compare(f"{subject} type", kind, monitor.get("type"))
        url = item(tfvars.get("service_url"), index)
        if not url or not tfvars.get("domain"):
            report.add(UNAVAILABLE, subject, "service_url ou domain absent de config.tfvars")
            continue
        if kind == "http":
            path = item(tfvars.get("kuma_url"), index)
            expected = f"{url}/{path}" if tfvars.get("kuma_url") else url
            report.compare(f"{subject} URL", mask_query(expected), mask_query(monitor.get("url")))
            report.compare(f"{subject} timeout", item(var("kuma_timeout"), index), monitor.get("timeout"))
        else:
            report.compare(f"{subject} hôte", url, monitor.get("hostname"))
            report.compare(f"{subject} port", item(tfvars.get("kuma_ports"), index), monitor.get("port"))
        for field, key in KUMA_VALUES:
            report.compare(f"{subject} {field}", item(var(key), index), monitor.get(field))
        report.compare(f"{subject} actif", var("kuma_active"), bool(monitor.get("active")))
        tags = [[t.get("name"), t.get("value")] for t in monitor.get("tags") or []]
        report.compare(f"{subject} tag de criticité", True, [var("kuma_level"), tfvars.get("domain")] in tags)
        report.compare(f"{subject} groupe", str(tfvars.get("domain", "")).casefold(),
                       str(monitor.get("group")).casefold())
        report.compare(f"{subject} notifications", sorted(set(var("kuma_notification_names"))),
                       sorted(monitor.get("notifications") or []))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reduce", choices=("routes", "config", "services"))
    parser.add_argument("--verify")
    parser.add_argument("--environment", choices=("prod", "lab"))
    compose_group = parser.add_mutually_exclusive_group()
    compose_group.add_argument("--compose")
    compose_group.add_argument("--no-compose", action="store_true")
    for name in ("tfvars", "since", "report", "authentik", "kuma", "traefik-routes", "traefik-config",
                 "traefik-services"):
        parser.add_argument(f"--{name}")
    args = parser.parse_args(argv)
    if args.reduce:
        try:
            print(json.dumps(reduce_traefik(args.reduce, json.load(sys.stdin)), ensure_ascii=False))
        except (ValueError, KeyError, TypeError, AttributeError):
            print("réponse Traefik Manager inexploitable", file=sys.stderr)
            return 2
        return 0
    if not args.environment:
        parser.error("--environment requis")
    if args.verify:
        return verify(args.verify, args.environment)
    if not (args.tfvars and args.since and args.report and (args.compose or args.no_compose)):
        parser.error("--tfvars, --since, --report et --compose ou --no-compose requis")
    report, prod, inputs = Report(), args.environment == "prod", {}
    try:
        moment = datetime.fromisoformat(args.since.replace("Z", "+00:00"))
        if moment.tzinfo is None:
            raise ValueError("fuseau absent")
        reads = {name: fresh(report, getattr(args, name), moment.timestamp())
                 for name in ("authentik", "kuma", "traefik_routes", "traefik_config", "traefik_services")}
        inputs = {str(Path(p).resolve()): sha256(p)
                  for p in (args.tfvars, args.compose, *reads.values()) if p}
        tfvars = parse_tfvars(Path(args.tfvars).read_text(encoding="utf-8"))
        compose = Path(args.compose).read_text(encoding="utf-8") if args.compose else None
        check_authentik(report, tfvars, load_json(reads["authentik"]), prod)
        check_traefik(report, tfvars, compose, load_json(reads["traefik_routes"]),
                      load_json(reads["traefik_config"]), load_json(reads["traefik_services"]))
        check_kuma(report, tfvars, load_json(reads["kuma"]), prod)
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as err:
        report.add(UNAVAILABLE, "Entrées", f"illisibles ({type(err).__name__})")
    text = report.render(args.environment)
    Path(args.report).write_text(json.dumps({
        "verdict": report.verdict(), "code": report.code(), "environment": args.environment,
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "inputs": inputs,
        "lines": [f"{v} {line}" for v, line in report.lines]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(text)
    return report.code()


if __name__ == "__main__":
    sys.exit(main())
