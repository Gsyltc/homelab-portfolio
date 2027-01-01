#!/usr/bin/env python3
"""Envoie une notification ntfy en un seul appel.

Usage : send.py --fichier NOTIFICATION.json

Le fichier est un objet JSON : titre, message, et au choix priorite, lien, tags.
Aucun texte n'est lu sur la ligne de commande : rien n'est interprété par le shell.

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


CHAMPS = ("titre", "message", "priorite", "lien", "tags")


def lire(argv):
    """Rend les champs du fichier, ou une chaîne « ERREUR … »."""
    if len(argv) != 3 or argv[1] != "--fichier":
        return "ERREUR usage : send.py --fichier NOTIFICATION.json"
    try:
        with open(argv[2], encoding="utf-8") as flux:
            champs = json.load(flux)
    except (OSError, ValueError) as e:
        return f"ERREUR fichier illisible : {type(e).__name__}"
    if not isinstance(champs, dict) or set(champs) - set(CHAMPS):
        return "ERREUR champs attendus : " + ", ".join(CHAMPS)
    if not all(isinstance(v, str) for v in champs.values()):
        return "ERREUR chaque champ est une chaîne"
    if not champs.get("titre") or not champs.get("message"):
        return "ERREUR titre et message requis"
    return champs


def main(argv):
    champs = lire(argv)
    if isinstance(champs, str):
        return champs
    titre, message = champs["titre"], champs["message"]
    priorite = (champs.get("priorite") or "default").lower()
    lien = champs.get("lien", "")
    tags = champs.get("tags", "")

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
