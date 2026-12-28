---
name: laya
description: "Utilise le service d'inférence `laya-serve` : le démarre s'il est injoignable (jamais deux fois), attend sa disponibilité, appelle `/v1/systemone` avec un contrat de questions fourni, mesure (extrait ciblé, garde de preuve, règle `premier_oui`, `plus_fort_score`, `etapes` ou `tous_les_oui` du contrat, échec fermé, artefact), tient le journal des passages et la boucle d'amélioration du scoring, puis arrête le serveur. Utiliser dès qu'un workflow demande une réponse ou une décision de Laya, ou pour démarrer, vérifier ou arrêter le serveur. Déclencheurs : laya, laya-serve, systemone, mesure laya, journal laya, scoring, données privées, premier_oui, plus_fort_score, etapes, tous_les_oui, multi-étiquettes, garde de preuve, démarrer laya, arrêter laya, /health, contrat de questions."
license: MIT
compatibility: "Python >= 3.9 (stdlib), POSIX. `laya-serve` installé (venv `~/.venv`, paquet `laya`, checkpoint `multilingual` en cache)."
metadata:
  author: Gsyltc
---

# Laya : démarrer, appeler, mesurer, consigner, arrêter

La skill porte des **évaluateurs de règle** génériques (`premier_oui`, `plus_fort_score`, `etapes`, `tous_les_oui`), jamais leurs paramètres ni leurs valeurs. Le contrat de l'appelant fournit questions, seuil, termes de preuve, règle et valeurs ; elle ne dépend d'aucun workflow.

Scripts dans `scripts/` (chemins relatifs à cette skill), stdlib uniquement.

## Workflow

- Step 1: Configuration vérifiée (URL, variables d'environnement) ; service joignable : `scripts/laya_ensure.py start`, puis `ensure` avant l'appel → `etat` ≠ `indisponible`, code ≠ 3
- Step 2: Contrat de questions appelé : `scripts/laya_call.py --contract <contrat.json> --doc <document.txt>` → code 0 (code 4 = invalide)
- Step 3: Mesure faite (extrait, garde de preuve, règle) : `scripts/laya_measure.py --contract <contrat.json> --page <page.txt> --out <artefact.json>` → artefact JSON produit, `decision` présente
- Step 4: Passage consigné : `scripts/laya_journal.py record ...`, puis verdict humain : `scripts/laya_journal.py verdict ...`
- Step 5: Rapport de scoring produit si le journal compte assez de verdicts : `scripts/laya_journal.py report`
- Step 6: Aucune donnée privée dans git (journal et corpus sous `$LAYA_DATA_DIR`)
- Step 7: Serveur démarré par ce script arrêté : `scripts/laya_ensure.py stop`

## Critères de complétion

- [ ] `scripts/laya_ensure.py ensure` a renvoyé une ligne JSON dont `etat` n'est pas `indisponible` (code de sortie différent de 3).
- [ ] `scripts/laya_call.py` et `scripts/laya_measure.py` se terminent avec le code 0 ; l'artefact JSON contient `decision`, `preuve` et, sans échec fermé, pas de clé `erreur`.
- [ ] `scripts/laya_journal.py record` puis `verdict` se terminent avec le code 0 pour chaque décision humaine reçue.
- [ ] `git status` ne liste aucun journal, corpus, étiquette ni rapport Laya.
- [ ] Si le serveur a été démarré par `laya_ensure.py`, `scripts/laya_ensure.py stop` a été exécuté.
- [ ] Les tests `python3 -m unittest discover -s scripts -p "test_*.py"` passent si les scripts ont été modifiés.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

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
- Laya classe un contexte par un lot de questions en une passe ; elle ne génère pas de texte. Sans règle à appliquer, interpréter les réponses reste l'affaire de l'appelant : sinon, voir « 3. Mesurer ».

## 3. Mesurer

```bash
python3 scripts/laya_measure.py --contract <contrat.json> --page <page.txt> [--page <autre.txt>] [--out <artefact.json>]
```

- Enchaîne : extrait ciblé, appel (§ 2), garde de preuve, règle du contrat, artefact. Le service doit être joignable (§ 1).
- `--page` (répétable) : texte des pages ; l'extrait est construit (une fenêtre par terme de preuve, 6 000 caractères au plus, `$LAYA_EXCERPT_MAX` jusqu'à 10 000, 3 000 si la mémoire disponible tombe sous 2 000 Mo). `--doc <fichier>` ou `--doc -` (stdin) fournit un extrait déjà prêt. `python3 scripts/laya_extract.py --contract <contrat.json> --page <page.txt>` affiche l'extrait seul.
- **Échec fermé** : serveur indisponible, réponse ou contrat invalide, texte tronqué par le serveur : décision `humain` / `review`, cause dans `erreur`, code 0. Aucune valeur par défaut implicite.
- **Garde de preuve** : une question avec `preuve` dont le terme est absent de l'extrait vaut « non », quel que soit le score. Le champ n'est jamais envoyé au serveur.
- « Oui » : `noul` ≥ 0,5. **Doute** : abstention (`abstained`, `unevaluated`), `low_confidence`, ou `answer_confidence` < `min_confidence`.

### Contrat

JSON ; les questions sont ordonnées (l'ordre compte pour la règle).

| Champ | Rôle |
| --- | --- |
| `id`, `version` | Identité du contrat, consignée dans l'artefact |
| `min_confidence`, `max_len` | Seuil sur `answer_confidence` ; longueur lue par le serveur (sans elle, troncature silencieuse) |
| `model` | Facultatif : checkpoint imposé (`multilingual` pour des questions en français) |
| `extrait_contexte` | Facultatif : expression régulière ajoutée aux termes de l'extrait |
| `information_minimale` | Facultatif : expression régulière. Absente de l'extrait : aucun appel, la décision est `regle.sans_information` |
| `exclusion_payante` | Facultatif, pour `etapes` : `signal` (expression), `fenetre` (caractères de part et d'autre), `termes` (une expression par mode). Un mode est « signalé » si le signal figure dans la fenêtre autour d'un de ses termes |
| `questions` | Objet ordonné. Par question : `type` (`noul`, seul type géré), `instructions`, `preuve` (facultatif : expression régulière, sans casse) |
| `regle` | Voir ci-dessous |

`regle` :

| Champ | Rôle |
| --- | --- |
| `type` | `premier_oui`, `plus_fort_score`, `etapes` ou `tous_les_oui` |
| `artefact` | Nom de l'artefact produit |
| `cle` | Nom de la clé de valeur dans `decision` |
| `valeurs` | `premier_oui`, `plus_fort_score` et `tous_les_oui` : question → valeur émise. Mêmes noms et même ordre que `questions` ; `humain` est réservé |
| `motif_aucun` | Motif quand aucune question ne donne de « oui » (inutile si `etapes` a un `defaut`). `tous_les_oui` : motif de la décision `auto` à liste vide |
| `etapes` | Type `etapes` : liste ordonnée. Par étape : `questions` (une ou plusieurs), `valeur`, `renvoi` (facultatif : motif d'un renvoi à l'humain au lieu de `valeur`), `exclusion` (facultatif : mode de `exclusion_payante.termes`), `affinage` (facultatif : `question` et `valeur`). Les questions, dans l'ordre des étapes (`affinage` après les questions de son étape), sont exactement celles du contrat |
| `defaut` | `etapes`, facultatif : `valeur` et `motif` émis en `auto` quand aucune étape ne tranche |
| `sans_information` | `valeur` et `motif` émis en `auto` quand `information_minimale` est absente de l'extrait. Va avec `information_minimale` |
| `marge` | `plus_fort_score`, facultatif (défaut 0) : écart de score sous lequel la question la plus haute dans le contrat l'emporte |
| `secondaires` | `plus_fort_score`, facultatif : nom de la clé qui liste les valeurs des autres « oui » |

| Type | Comportement |
| --- | --- |
| `premier_oui` | Questions dans l'ordre du contrat. Le premier « oui » donne la valeur. Un doute avant lui renvoie à l'humain (`abstention_laya:<question>`) ; après lui, aucun effet. |
| `plus_fort_score` | Le « oui » de plus fort score donne la valeur ; à moins de `marge` du meilleur score, la question la plus haute dans le contrat l'emporte. Un doute est écarté tant qu'un « oui » existe, sinon renvoi à l'humain. `secondaires` : les autres « oui », du meilleur score au plus faible (vide si renvoi à l'humain). |
| `etapes` | Étapes dans l'ordre. Le premier « oui » d'une étape donne sa `valeur` (ou le `renvoi` à l'humain) ; avec `affinage`, un « oui » à la question d'affinage donne la valeur d'affinage. Si le mode `exclusion` de l'étape est signalé, l'étape est écartée, l'exclusion consignée (`decision.exclusions`, `<mode>_edition_payante`) et l'étape suivante décide. Un doute avant la décision renvoie à l'humain. Sans décision : `defaut`. |
| `tous_les_oui` | Multi-étiquettes. Chaque « oui » confiant ajoute sa valeur à la liste `<cle>` (ordre du contrat, sans doublon). Une question en doute n'est jamais un « oui » : elle va dans `decision.doutes` (ordre du contrat), la route est `review` et le motif `abstention_laya:<première question en doute>`. Sans doute : route `auto`, motif = questions « oui » jointes par `,`, ou `motif_aucun` si la liste est vide. Refusés : `sans_information` et `information_minimale`, `secondaires`, `marge`, `defaut`, `etapes`, et une `cle` égale à `doutes`, `route`, `motif` ou `exclusions`. |

Sans « oui » (hors `defaut` et `tous_les_oui`) : `humain` / `review`, motif `motif_aucun`.

`tous_les_oui` : `decision.<cle>` est une **liste** (`[]` si aucun « oui »), sauf en échec de canal, contrat ou réponses invalides où elle vaut `"humain"` comme pour les autres types. Tester `route` avant de lire la liste.

Exemple minimal :

```json
{"id": "exemple", "version": 1, "min_confidence": 0.8, "max_len": 8192, "model": "multilingual",
 "regle": {"type": "premier_oui", "artefact": "exemple_laya", "cle": "choix", "motif_aucun": "rien_determine",
           "valeurs": {"a_disponible": "a", "b_disponible": "b"}},
 "questions": {
   "a_disponible": {"type": "noul", "instructions": "La documentation annonce-t-elle A ?", "preuve": "alpha"},
   "b_disponible": {"type": "noul", "instructions": "La documentation annonce-t-elle B ?", "preuve": "beta"}}}
```

### Sortie

JSON, `stdout` ou `--out`.

| Champ | Contenu |
| --- | --- |
| `artefact` | `regle.artefact` ; `laya_mesure` si le contrat ou la règle est inutilisable |
| `run_id`, `horodatage` | Identifiant et date (UTC) du passage |
| `source` | `sha256`, `caracteres`, `tronquee` de l'extrait lu |
| `contrat` | `id`, `version`, `empreinte` (16 caractères, contrat sans `regle` ni `model`) |
| `base_url` | Service appelé |
| `decision` | `<cle>` : valeur ou `humain` (`valeur` si le contrat est inutilisable) ; `route` : `auto` ou `review` ; `motif` : question retenue, motif d'étape ou de `defaut`, `abstention_laya:<question>`, `motif_aucun` ou `echec_canal_laya` ; `<secondaires>` si défini ; `exclusions` (`etapes`) si une étape est écartée ; `doutes` (`tous_les_oui`) : liste des questions en doute |
| `preuve` | Sans échec : `min_confidence`, `max_len`, `information_minimale` (si le contrat la définit : `false` sans appel, `reponses` vide), `edition_payante` (modes signalés, si le contrat définit `exclusion_payante`), `reponses.<question>` (`noul`, `abstention`, `low_confidence`, `answer_confidence`, `preuve_trouvee`), `routing_model`, `usage` |
| `erreur` | En cas d'échec fermé : cause. Jamais de clé ni de secret. |

## 4. Consigner et améliorer le scoring

```bash
python3 scripts/laya_journal.py record  --task <id> --stack <nom> --decision <nom> --contract <contrat.json> --artefact <artefact.json>
python3 scripts/laya_journal.py verdict --task <id> --stack <nom> --decision <nom> --verdict <accepter|corriger|rejeter> [--valeur <v>]
python3 scripts/laya_journal.py report  [--min-verdicts 20] [--json]
```

- `record` après chaque mesure, `verdict` après la réponse humaine, `report` quand le journal compte assez de verdicts (20 par décision).
- Le rapport propose des seuils et des gardes de preuve à revoir ; il ne modifie rien. Les passages `tous_les_oui` (valeur liste) sont comptés à part (`multi_etiquettes`), sans seuil ni garde. Détail : [`references/boucle-amelioration.md`](references/boucle-amelioration.md).
- Une erreur d'écriture n'arrête pas l'appelant : la tracer et poursuivre.

## 5. Données privées

Journal, corpus d'évaluation, étiquettes et rapports décrivent un inventaire (piles, URL) : **jamais dans git**. Ils vivent dans `$LAYA_DATA_DIR` (défaut `~/.local/share/laya`, mode 0700). `scripts/laya_private.py` (`data_dir`, `private_file`, `private_output`) refuse tout chemin situé dans un arbre de travail git ; le dépôt appelant bloque en dernier recours ces noms de fichiers.

## 6. Arrêter

```bash
python3 scripts/laya_ensure.py stop
```

Aucun arrêt automatique : le workflow appelant décide du moment. N'arrête que le serveur démarré par ce script.

## Pièges

Seuil sur `answer_confidence`, checkpoint imposé pour du français, texte tronqué, ordre des options, 20 options au plus : règles et mesures dans [`references/pieges.md`](references/pieges.md). À lire avant d'écrire ou de modifier un contrat de questions.

## Règles

- Aucune clé en argument, dans une trace ou dans un fichier de sortie.
- Aucun processus lancé hors de `laya_ensure.py` : un serveur déjà joignable est réutilisé tel quel.

## Tests

```bash
python3 -m unittest discover -s scripts -p "test_*.py"
```

Faux serveur local, réponses simulées et répertoires temporaires, aucun réseau externe ni vrai `laya-serve`.
