# Évaluation hors ligne de Laya

Outil de mesure, **hors du workflow** : aucun agent ni stage ne l'exécute. Il s'appuie sur le moteur de la skill `laya` et sur les contrats de [`homelab/scripts/decisions/`](../../homelab/scripts/decisions/) et sert à calibrer un réglage (libellé, seuil, garde, checkpoint) et à détecter une régression avant de le changer. Rien dans le workflow ne l'importe.

Mesure D5 (authentification) et D6 (base de données) sur les stacks existantes de `${WORK_DIRECTORY}`, sans attendre de workflow réel. Contrats et règles : [`README.md`](../../homelab/scripts/decisions/README.md). Le réseau n'est pas mesuré : aucun contrat Laya (valeur lue dans le compose).

## Principe

1. **Vérité terrain** ([`ground_truth.py`](ground_truth.py)) : composes (`docker/stacks`) et `config.tfvars` (`terraform/swarm`). Elle décrit le **déploiement**, pas la fonctionnalité : une stack déployée en `forwardauth` peut documenter OIDC.
   - Authentification : `config.tfvars` d'abord (`oauth`, `forwardauth`, `saml`), sinon middleware Traefik. Plusieurs modes, `securedNoAuth` / `securedNoSSO` ou stack non exposée : exclue, motif consigné.
   - Base de données : image du moteur, sinon type explicite ou dépendance `use@postgres`. Aucun signal : `none`. Plusieurs moteurs ou outil de bases : exclue.
2. **Documentation** : URL officielles par stack dans `corpus.json` (privé, modèle : [`corpus.example.json`](corpus.example.json)) avec empreinte SHA-256. Aucune page copiée dans le dépôt (cache hors dépôt).
3. **Extrait** ([`laya_extract.py`](../../plugins/general-purpose-assistant/skills/laya/scripts/laya_extract.py), le même code qu'en production) : une fenêtre par groupe de termes de preuve du contrat (`preuve`, `extrait_contexte`), prises à tour de rôle ; plafond 6 000 caractères (`$LAYA_EXCERPT_MAX`, borné à 10 000, réduit à 3 000 si la mémoire disponible est basse : voir la skill `laya`).
   - `cible` (défaut) : comme en production.
   - `large` : mots-clés généraux de la décision, pour comparer.
4. **Exécution** : `laya_ensure.py ensure`, puis la décision (moteur `laya_measure` de la skill avec le contrat de chaque décision), garde de preuve comprise. La décision « Laya seule » est recalculée depuis les mêmes réponses, sans garde.
5. **Témoins** : documentation vide et documentation sans rapport, par décision.

## Classement

| Classe | Définition |
| --- | --- |
| `accord` | `auto` et valeur égale à la vérité terrain |
| `faux_positif` | `auto` et valeur différente |
| `abstention` | `humain` ou `review` (`saml` et `ldap` sont renvoyés à l'humain par le stage) |
| `auto_doc_ambigue` | `auto` alors que l'extrait fait moins de 200 caractères |

Un « faux positif » mesuré contre le déploiement n'est pas une erreur de Laya : la règle prend OIDC (ou PostgreSQL) dès qu'il est supporté, même si la stack est déployée autrement. Écart voulu, à relire au gate léger.

## Étiquettes et calibration

Étiquette = ce que dit la **documentation** (« oui » si le terme de preuve figure dans les pages). Fichiers `etiquettes-auth.json` et `etiquettes-database.json`, validés par un humain. `calibrate` calcule, par question et par seuil, vrais « oui », faux « oui » et « oui » perdus, avec et sans garde, puis le seuil minimal sans faux « oui ».

Réserve : les étiquettes « oui » reposent sur la présence du terme, donc la garde est favorisée par construction. Les cas « terme présent, fonctionnalité absente » (négation, sommaire, offre payante) ne sont pas dans le corpus : ils viendront du journal des verdicts ([`laya_journal.py`](../../plugins/general-purpose-assistant/skills/laya/scripts/laya_journal.py)).

## Données privées

`corpus.json`, étiquettes, résultats et rapports décrivent l'inventaire (stacks, URL) : **jamais dans git**. Emplacement par défaut : `$LAYA_DATA_DIR/evaluation/` (défaut `~/.local/share/laya/evaluation/`, mode 0700). Les options `--out` sont refusées dans un dépôt git ; `.gitignore` et le hook de pré-commit bloquent ces noms de fichiers. `LAYA_CORPUS` désigne un autre corpus.

## Utilisation

```bash
export WORK_DIRECTORY=/chemin/stacks
python3 evaluate_laya.py truth                                  # vérité terrain, sans réseau ni Laya
python3 evaluate_laya.py fetch [--update]                       # télécharge, compare ou écrit les empreintes
python3 evaluate_laya.py labels --decision database             # propose les étiquettes à valider (md + json)
python3 evaluate_laya.py calibrate --decision auth              # courbe seuil / couverture / précision
python3 evaluate_laya.py run                                    # évalue ; écrit resultats.json et rapport.md
python3 evaluate_laya.py kuma                                   # évalue D7 (criticité Uptime Kuma)
python3 evaluate_laya.py groupe                                 # évalue D8 (groupe Authentik principal)
```

Options : `--extrait cible|large`, `--only a,b` (sous-ensemble, utile par lots d'environ 10 stacks), `--repeat N --frais` (rejeu sans cache), `--garder` (ne pas arrêter Laya démarré par le script). Cache : `~/.cache/laya-eval` (`--cache`), indexé par décision, contrat (libellés et preuves compris), modèle et extrait : un rejeu complet est immédiat.

Une page dont l'empreinte change est listée dans le rapport (`fetch` renvoie 1).

## Décision D7 (criticité Uptime Kuma)

`kuma_eval.py`, sous-commande `kuma`. Pages : README bruts du corpus, sinon racine du site officiel (les pages d'authentification ou de base de données du corpus parlent d'un thème, pas de la fonction du service). Références :

- `kuma_level` déployé dans `config.tfvars` : historique antérieur à la grille, donc indicatif ;
- `etiquettes-kuma.json` (privé, `${LAYA_DATA_DIR}/evaluation/`) : `{"stack": "FATAL|ERROR|WARN|INFO"}`, niveau attendu par la grille, à faire valider par un humain.

Le rapport donne les motifs, l'accord avec chaque référence, les « oui » par question et par seuil (avec et sans garde), les abstentions et les témoins. Aucun seuil de promotion n'est défini pour D7.

## Décision D8 (groupe Authentik principal)

`group_eval.py`, sous-commande `groupe`, séparée de D7 (même principe de pages). Références :

- `main_group` déployé dans `config.tfvars` : historique, indicatif (la casse est ramenée à celle de la liste des groupes) ;
- `etiquettes-groupe.json` (privé, `${LAYA_DATA_DIR}/evaluation/`) : `{"stack": "Canada|Développeurs|Gestion Gaston"}`, à faire valider par un humain.

Le groupe additionnel (`oauth_additionnal_mapping`) n'est pas mesuré : choix de l'humain, sans Laya.

## Décisions D9 et D10

`candidates_eval.py`, sous-commande `candidats [--decision valkey|version]` (relecture des seuils). Contrats : [`homelab/scripts/decisions/`](../../homelab/scripts/decisions/README.md). Même extrait et même moteur que le workflow.

| Décision | Texte lu | Référence |
| --- | --- | --- |
| `valkey` | Pages du corpus | Compose mentionnant Valkey ou Redis (hors commentaires) ; outils listés dans `outils_de_cache` du corpus exclus |
| `version` | 3 dernières notes de version GitHub des dépôts du corpus, plus la section du `CHANGELOG.md` de la version (lecture anonyme, cache hors dépôt) | Aucune : le rapport donne les « oui » par question et par seuil |

`etiquettes-<décision>.json` (privé, `${LAYA_DATA_DIR}/evaluation/`) : `{"stack": "valeur"}`, prime sur le compose. Rapport : accord, faux positifs (`auto` différent de la référence), renvois, « oui » par seuil, abstentions, témoins. Aucun seuil de promotion automatique : l'accord humain décide.

## Modules

`evaluate_laya.py` (commandes `truth`, `fetch`, `run`), `kuma_eval.py` (`kuma`), `group_eval.py` (`groupe`), `candidates_eval.py` (`candidats`), `data_commands.py` (`labels`, `calibrate`), `documentation.py`, `layaio.py` (service, appel, cache), `config.py`, `ground_truth.py`, `labelling.py`, `calibration.py`, `reporting.py`. `layaio.py` charge un contrat JSON (adaptateur `RuleDecision`). Extrait et données privées : [`laya_extract.py`](../../plugins/general-purpose-assistant/skills/laya/scripts/laya_extract.py), [`laya_private.py`](../../plugins/general-purpose-assistant/skills/laya/scripts/laya_private.py).

## Tests

```bash
python3 -m unittest discover -s scripts/laya-evaluation -p "test_*.py"
```

Aucun réseau, aucun serveur.
