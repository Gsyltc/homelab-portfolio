#!/usr/bin/env python3
"""Lecture seule des moniteurs Uptime Kuma (Socket.IO, transport polling).

  uptime_kuma_read.py <nom-de-moniteur> [<nom> ...]

Environnement : UPTIME_KUMA_URL (https) ; UPTIME_KUMA_USERNAME et UPTIME_KUMA_PASSWORD, tous deux
définis (authentification) ou tous deux absents ou vides (authentification désactivée dans Kuma).
Le seul événement émis est `login` (liste fermée READ_EVENTS), et aucun sans authentification : Kuma
envoie de lui-même les moniteurs et les notifications. Sortie : JSON limité aux champs listés. Code retour : 0 ; 2 si la
lecture est impossible (rien n'est écrit sur stdout).

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

READ_EVENTS = frozenset({"login"})
WANTED = ("monitorList", "notificationList")
MONITOR_FIELDS = ("name", "type", "url", "hostname", "port", "interval", "retryInterval", "resendInterval",
                  "maxretries", "timeout", "active")
SEPARATOR = "\x1e"
TIMEOUT = 30


class ReadError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check_frame(body: str) -> None:
    """Filtre de toute trame émise : ouverture, pong, fermeture ou événement de READ_EVENTS."""
    if body in ("40", "3", "1"):
        return
    if body.startswith("420["):
        frame = json.loads(body[3:])
        if len(frame) == 2 and frame[0] in READ_EVENTS:
            return
    raise ReadError("trame refusée (lecture seule)")


def http_transport():
    opener = urllib.request.build_opener(_NoRedirect)

    def send(url: str, body: str | None = None) -> str:
        if body is not None:
            check_frame(body)
        data = None if body is None else body.encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "text/plain;charset=UTF-8"})
        try:
            with opener.open(req, timeout=TIMEOUT) as resp:
                return resp.read().decode()
        except (OSError, ValueError) as err:
            raise ReadError(f"Uptime Kuma injoignable ({type(err).__name__})") from None

    return send


def packet(event: str, payload: dict) -> str:
    """Seule fabrique d'événement : tout ce qui n'est pas dans READ_EVENTS est refusé."""
    if event not in READ_EVENTS:
        raise ReadError(f"événement refusé (lecture seule) : {event}")
    return "420" + json.dumps([event, payload])


def fetch(send, base: str, username: str = "", password: str = "") -> dict:
    root = f"{base.rstrip('/')}/socket.io/?EIO=4&transport=polling"
    opening = send(root)
    if not opening.startswith("0"):
        raise ReadError("poignée de main Socket.IO inattendue")
    url = f"{root}&sid={json.loads(opening[1:])['sid']}"
    send(url, "40")
    auth = bool(username and password)
    connected, logged, data = False, not auth, {}
    deadline = time.monotonic() + TIMEOUT
    while not (logged and all(k in data for k in WANTED)):
        if time.monotonic() > deadline:
            hint = "" if auth else " (l'authentification est-elle active dans Kuma ?)"
            raise ReadError(f"délai dépassé avant la réception des moniteurs{hint}")
        for message in send(url).split(SEPARATOR):
            if message == "2":
                send(url, "3")
            elif message.startswith("40") and not connected:
                connected = True
                if auth:
                    send(url, packet("login", {"username": username, "password": password, "token": ""}))
            elif message.startswith("430"):
                ack = json.loads(message[3:])[0]
                if not ack.get("ok"):
                    raise ReadError("connexion refusée (identifiants, ou double authentification activée)")
                logged = True
            elif message.startswith("42["):
                event = json.loads(message[2:])
                if event[0] == "loginRequired" and not auth:
                    raise ReadError("Uptime Kuma exige une authentification : définir UPTIME_KUMA_USERNAME "
                                    "et UPTIME_KUMA_PASSWORD")
                if event[0] in WANTED:
                    data[event[0]] = event[1]
            elif message in ("1", "41"):
                raise ReadError("connexion fermée par Uptime Kuma")
    send(url, "1")
    return data


def select(data: dict, names: list[str]) -> dict:
    monitors = list(data["monitorList"].values())
    by_id = {m.get("id"): m.get("name") for m in monitors}
    notifications = {str(n.get("id")): n.get("name") for n in data["notificationList"]}
    wanted = {n.casefold() for n in names}
    out = []
    for m in monitors:
        if str(m.get("name", "")).casefold() not in wanted:
            continue
        item = {k: m.get(k) for k in MONITOR_FIELDS}
        item["url"] = _strip_userinfo(item["url"])
        item["group"] = by_id.get(m.get("parent"))
        item["tags"] = [{"name": t.get("name"), "value": t.get("value")} for t in m.get("tags") or []]
        item["notifications"] = sorted(str(notifications.get(str(i), i))
                                       for i, on in (m.get("notificationIDList") or {}).items() if on)
        out.append(item)
    return {"monitors": out}


def _strip_userinfo(url):
    """Retire les identifiants `user:pass@` et masque la query string d'une URL de moniteur."""
    if not isinstance(url, str) or "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    head, query, _ = rest.split("#", 1)[0].partition("?")
    host, slash, path = head.partition("/")
    return f"{scheme}://{host.rsplit('@', 1)[-1]}{slash}{path}" + ("?***" if query else "")


def check_environment(url: str, username: str, password: str) -> str | None:
    """Motif du refus, nommant la variable en cause ; None si la configuration est exploitable."""
    if not url.startswith("https://"):
        return "UPTIME_KUMA_URL non défini ou sans https"
    if bool(username) != bool(password):
        missing = "UPTIME_KUMA_PASSWORD" if username else "UPTIME_KUMA_USERNAME"
        return f"{missing} non défini : définir les deux variables, ou aucune sans authentification"
    return None


def main(argv: list[str]) -> int:
    env = [os.environ.get(f"UPTIME_KUMA_{k}", "") for k in ("URL", "USERNAME", "PASSWORD")]
    if not argv:
        print("usage : uptime_kuma_read.py <nom-de-moniteur> [<nom> ...]", file=sys.stderr)
        return 2
    problem = check_environment(*env)
    if problem:
        print(problem, file=sys.stderr)
        return 2
    try:
        result = select(fetch(http_transport(), *env), argv)
    except (ReadError, ValueError, KeyError, TypeError, AttributeError, IndexError) as err:
        print(str(err) if isinstance(err, ReadError) else "réponse Uptime Kuma inattendue", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
