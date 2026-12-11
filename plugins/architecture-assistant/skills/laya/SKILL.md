---
name: laya
description: "Utilise le service d'inférence `laya-serve` : le démarre s'il est injoignable (jamais deux fois), attend sa disponibilité, appelle `/v1/systemone` avec un contrat de questions fourni, puis l'arrête. Utiliser dès qu'un workflow demande une réponse de Laya, ou pour démarrer, vérifier ou arrêter le serveur. Déclencheurs : laya, laya-serve, systemone, démarrer laya, arrêter laya, /health, contrat de questions."
license: MIT
compatibility: "Python >= 3.9 (stdlib), POSIX. `laya-serve` installé (venv `~/.venv`, paquet `laya`, checkpoint `multilingual` en cache)."
metadata:
  author: Gsyltc
---

# Laya : démarrer, appeler, arrêter

Capacité technique uniquement. Les **décisions** (règles, contrats de questions, interprétation des réponses) appartiennent au workflow appelant : cette skill ne les contient pas.

Scripts dans `scripts/` (chemins relatifs à cette skill), stdlib uniquement.

## Configuration

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `LAYA_BASE_URL` | `http://127.0.0.1:8000` | Adresse du service |
| `LAYA_START_CMD` | `laya-serve --host <hôte> --port <port>` | Commande de démarrage (sans shell) |
| `LAYA_STATE_DIR` | `~/.cache/laya-ensure/` | Verrou, PID, journal `serve.log` |
| `LAYA_API_KEY_FILE` / `LAYA_API_KEY` | absentes | Clé facultative, fichier prioritaire |

Environnement du serveur, sauf valeur déjà définie : `HF_HUB_OFFLINE=1`, `OMP_NUM_THREADS=4`, `LAYA_MODELS=multilingual`, `LAYA_DEFAULT_MODEL=multilingual`, `LAYA_HOST`, `LAYA_PORT`.

## 1. Démarrer

```bash
python3 scripts/laya_ensure.py start    # sonde, démarre si besoin, sans attendre
python3 scripts/laya_ensure.py ensure   # idem, puis attend `/health` (180 s max, appel bloquant)
```

- Sonde `GET /health` d'abord : joignable, rien n'est démarré.
- **Jamais deux démarrages** : verrou exclusif, seconde sonde sous verrou, puis contrôle du PID connu. Un démarrage en cours est attendu, jamais relancé.
- Démarrage seulement pour une URL de boucle locale (autre hôte : refusé).
- `/health` répond après environ 18 s. Démarrer tôt avec `start`, attendre juste avant l'appel avec `ensure`.
- Sortie : une ligne JSON (`etat` : `deja_demarre`, `demarre`, `demarrage_en_cours`, `indisponible`). Code 3 si indisponible : tracer l'échec (journal : `LAYA_STATE_DIR/serve.log`) et laisser l'humain décider. Ne jamais relancer en boucle.

## 2. Appeler

```bash
python3 scripts/laya_call.py --contract <contrat.json> --doc <document.txt> [--out <réponse.json>]
```

- Le contrat est fourni par le workflow : `questions` (objet), `min_confidence`, `max_len`, `model` (facultatif : `multilingual` pour des questions en français).
- `--doc -` lit sur stdin. Document tronqué à 50 000 caractères (limite serveur).
- Sortie : réponse du serveur inchangée (`answers.<question>`, `usage`, `routing`). Code 4 si serveur, réponse ou contrat invalide, ou document tronqué par le serveur : le message est sur stderr.
- Laya classe un contexte par un lot de questions en une passe ; elle ne génère pas de texte. Interpréter les réponses reste l'affaire du workflow.

## 3. Arrêter

```bash
python3 scripts/laya_ensure.py stop
```

Aucun arrêt automatique : le workflow appelant décide du moment. N'arrête que le serveur démarré par ce script.

## Pièges

Seuil sur `answer_confidence`, checkpoint imposé pour du français, texte tronqué, ordre des options, 20 options au plus : règles et mesures dans [`references/pieges.md`](references/pieges.md). À lire avant d'écrire ou de modifier un contrat de questions.

## Règles

- Aucune clé en argument, dans une trace ou dans un fichier de sortie.
- Aucun processus lancé hors de ce script : un serveur déjà joignable est réutilisé tel quel.

## Tests

```bash
python3 -m unittest discover -s scripts -p "test_*.py"
```

Faux serveur local, aucun réseau externe ni vrai `laya-serve`.
