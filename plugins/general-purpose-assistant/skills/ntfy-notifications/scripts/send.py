#!/usr/bin/env python3
"""Envoie une notification ntfy en un seul appel.

Usage : send.py TITRE MESSAGE [PRIORITE] [LIEN] [TAGS]

Environnement : NTFY_URL, NTFY_CHANNEL, NTFY_USER, NTFY_PASSWORD.
Sortie : « OK <code> » ou « ERREUR <cause> ». Aucune valeur secrète n'est affichée.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

PRIORITES = {"min": 1, "low": 2, "default": 3, "high": 4, "urgent": 5}
REQUIS = ("NTFY_URL", "NTFY_CHANNEL", "NTFY_USER", "NTFY_PASSWORD")


def main(argv):
    if len(argv) < 3:
        return "ERREUR titre et message requis"
    titre, message = argv[1], argv[2]
    priorite = (argv[3] if len(argv) > 3 and argv[3] else "default").lower()
    lien = argv[4] if len(argv) > 4 else ""
    tags = argv[5] if len(argv) > 5 else ""

    manquantes = [n for n in REQUIS if not os.environ.get(n)]
    if manquantes:
        return "ERREUR variables absentes : " + ", ".join(manquantes)
    if priorite not in PRIORITES:
        return "ERREUR priorité inconnue : " + priorite

    corps = {
        "topic": os.environ["NTFY_CHANNEL"],
        "title": titre,
        "message": message,
        "priority": PRIORITES[priorite],
    }
    if lien:
        corps["click"] = lien
    if tags:
        corps["tags"] = [t.strip() for t in tags.split(",") if t.strip()]

    jeton = base64.b64encode(
        f"{os.environ['NTFY_USER']}:{os.environ['NTFY_PASSWORD']}".encode()
    ).decode()
    requete = urllib.request.Request(
        os.environ["NTFY_URL"].rstrip("/"),
        data=json.dumps(corps).encode(),
        headers={"Authorization": "Basic " + jeton, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(requete, timeout=15) as reponse:
            return f"OK {reponse.status}" if 200 <= reponse.status < 300 else f"ERREUR {reponse.status}"
    except urllib.error.HTTPError as e:
        return f"ERREUR HTTP {e.code}"
    except Exception as e:  # réseau, DNS, délai : jamais d'URL ni de secret dans la sortie
        return f"ERREUR {type(e).__name__}"


if __name__ == "__main__":
    resultat = main(sys.argv)
    print(resultat)
    sys.exit(0 if resultat.startswith("OK") else 1)
