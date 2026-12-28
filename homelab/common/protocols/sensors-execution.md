# Protocole — exécution des sensors et des verification gates (Homelab)

**Source unique** de la manière dont s'exécutent les sensors et les gates : invocation, codes retour, sévérité, hook d'écriture, résultats. Les clauses SG-1..6 et la règle « aucun secret » ont leur source unique dans [`governance-security.md`](governance-security.md).

Deux mécanismes, tous deux advisory : les **verification gates** (traçabilité aux frontières de phases, [`gates.md`](../../sensors/gates.md)) et les **sensors** (checks déterministes, à l'écriture ou au gate, un manifeste par fichier sous [`homelab/sensors/sensors/`](../../sensors/sensors/)). Au gate, `--dir .a-valider/<id-tâche>/<stack>` limite les artefacts et les sensors à la stack en cours (sans elle, balayage de tout le projet) ; les frontières `livrables_deposes: true` y ajoutent les livrables déposés de la stack.

## Nature : manifeste déclaratif + exécutable Python

Chaque manifeste fixe le **contrat** (périmètre de déclenchement, règles, sortie). Un **dispatcher Python** l'exécute de façon déterministe. On garde la **forme déclarative** (le fond ne se redécide pas) **et** on l'exécute.

> **Convention d'invocation.**
>
> - Le harnais (`sensor.py`, manifestes, hook) vit dans le **checkout `homelab-portfolio`**, jamais dans le dépôt du projet vérifié.
> - Les commandes ci-dessous se lancent **depuis ce checkout**, avec un **chemin ancré** sur `$CORE_HOME` (racine du checkout). `--root <projet>` pointe le dépôt à vérifier.
> - Un chemin **relatif** (`homelab/scripts/sensor.py`) ne se résout que si le répertoire courant est ce checkout. Lancé depuis le dossier du projet, il échoue en « script introuvable ».

| Commande | Rôle |
| --- | --- |
| `python3 "$CORE_HOME/homelab/scripts/sensor.py" list` | Sensors, script associé, sévérité (et `override` par scope), état (`⛔` si script absent/invalide) |
| `python3 "$CORE_HOME/homelab/scripts/sensor.py" --root <projet> fire <id> [--path <fichier>...] [--scope <scope>]` | Exécute un sensor. Sans `--path` : balayage de gate sur le périmètre `matches`. `--scope` résout la sévérité conditionnelle |
| `python3 "$CORE_HOME/homelab/scripts/sensor.py" --root <projet> gate <frontière> [--scope <scope>] [--dir <répertoire>] [--condition <dim>=<val>...] [--attest a,b]` | Rapport de vérification d'une frontière de [`gates.md`](../../sensors/gates.md) (gère `blocking_on_scope`, `conditional_on_scope` et `conditional_on`) |
| `python3 "$CORE_HOME/homelab/scripts/sensors/<id avec _>.py" --root <projet> [--path <fichier>...]` | Exécute un sensor seul (ex. `yaml_validity.py`) : un script par sensor |
| `python3 "$CORE_HOME/homelab/sensors/hooks/post_write.py"` | Hook d'écriture : lit le JSON du harnais sur stdin, lance les sensors `fire_on: write` |

Python 3.9+, bibliothèque standard uniquement (hors `lint-<type>`, qui appellent `prettier` 3.10.3, `yamllint`, `terraform` ou `ansible-lint` ; `forme_seule.py` et `versions.py` requièrent PyYAML ; le parsing YAML des composes est assuré par un mini-analyseur **statique** interne, pas PyYAML). Tests : `python3 -m unittest discover -s homelab/scripts/tests`.

Le code retour est **0** même en écart. `--strict`, placé avant la sous-commande, renvoie 1 en cas d'écart ou de `⛔` : usage CI. `--format json` donne une sortie exploitable par un script.

### Sévérité conditionnelle par scope

**Sévérité des sensors** :

- `plaintext-secret` et `terraform-no-sni` (bloc `severity_overrides`) : **bloquants sur `security-patch` / `new-stack`**, advisory ailleurs.
- **Bloquants sur `new-stack` / `infra-terraform`** :
  - `version-livrables` : versions des livrables au gate `phase3-phase4` et avant le dépôt ; `versions.json` est produit par `homelab/scripts/versions.py` ;
  - `required-parameters` : contrôle de `parametres.json` au gate `phase2-sortie` ;
  - `preselection-complete` : contrôle de `preselection.json` du Cadrage, avant `required-parameters`, gate `phase2-sortie` ;
  - `version-impact-acceptance` (bloquant sur tous les scopes) : acceptation formelle dédiée de l'humain après un halt d'impact de version, gates `phase1-sortie-version-update` et `phase1-sortie` (analyse présente, y compris après report vers `security-patch`).

**Bloquants sur tous les scopes** : `lint-compose`, `lint-terraform`, `lint-ansible`, contrôles de passage d'une production. `lint-ansible` attend son producteur.

Sensors de faits branchés à la sortie de l'Initialisation (`phase0-sortie`) : `workspace-resolved` (bloquant), `stack-detection`, `domain-detection`. `version-impact-checks` est branché à `phase1-sortie-version-update`.

**Résolution** :

- Le dispatcher résout la sévérité effective via `--scope <scope>` (ou la variable `SENSORS_SCOPE`).
- Sur ces scopes, un écart est signalé **BLOQUANT** : à corriger, ou à lever explicitement et à tracer (décision humaine + contrôle sécurité de l'Analyste QA, SG-1).
- La sévérité ne passe **jamais** par le code retour du dispatcher (toujours 0) : elle est portée par le rapport et le workflow.

### Hooks

Le hook lance, à chaque écriture de fichier, les sensors `fire_on: write` dont `matches` correspond. Il sort **toujours en 0**. `--sensors a,b` le restreint aux sensors déclarés par le stage actif ; `--scope <scope>` résout la sévérité conditionnelle.

Le hook est **branché par défaut** sur les **agents producteurs de livrables** homelab (champ `hooks.postToolUse`, matcher `fs_write`) comme **filet déterministe** : **Spécialiste Docker** (compose) et **Spécialiste Terraform** (`.tf`/`.tfvars`). Il déclenche les sensors `fire_on: write` à chaque écriture, sans dépendre de la discipline manuelle. Il **ne remplace pas** le lancement explicite des sensors au temps 4 du [`stage-protocol`](stage-protocol.md) ni le compte rendu `## Sensors` — il reste **advisory** (code 0, jamais bloquant).

**Enregistrement** : champ `hooks.postToolUse` de la fiche de l'agent, matcher `fs_write`, avec un chemin **ancré** sur le checkout (`$CORE_HOME`) pour que le hook se déclenche quand le répertoire courant est le dépôt du projet vérifié. Le repli `${CORE_HOME:-.}` ne vaut que si le répertoire courant est ce checkout. Exemple (Kiro CLI) :

```json
{ "matcher": "fs_write", "command": "python3 \"${CORE_HOME:-.}/homelab/sensors/hooks/post_write.py\"" }
```

## Garde-fou : advisory par défaut, bloquant conditionnel (sécurité)

- La grande majorité des gates et sensors **ne bloquent jamais** : ils laissent une trace d'audit factuelle sans arrêter le flux.
- **Exception sécurité confirmée** : `plaintext-secret` et `terraform-no-sni` sont **bloquants sur les scopes `security-patch` / `new-stack`** (`severity_overrides`) — une détection **arrête l'avancée du workflow** jusqu'à correction ou levée humaine explicite tracée. Partout ailleurs, ils restent advisory. Même logique pour `required-parameters` et `preselection-complete`, bloquants sur `new-stack` / `infra-terraform`.
- Même bloquant, un sensor **ne remplace jamais** la **validation humaine granulaire** (unique gate décisionnel de fond), ni le **contrôle QA systématique**, ni le contrôle qualité central du Tech Lead : bloquer, c'est forcer la correction ou une levée humaine tracée, pas décider à la place de l'humain.
- Un signal **au vert ne vaut pas validation** ; un signal **en échec n'autorise aucun raccourci**.
- Toute évolution de la sévérité d'un sensor (bascule bloquant/advisory, périmètre de scopes) est une décision structurante explicite (ADR + contrôle sécurité Analyste QA, SG-1).

## Intégration à la piste d'audit

Les résultats vivent **sur l'issue** (piste d'audit existante), jamais dans un fichier `audit.md` :

- **Rapport de gate** posté à chaque frontière de phase, avant la validation humaine.
- **Signal de sensor** consigné à l'écriture d'un artefact (compose, `.tfvars`).
- Faits vérifiables uniquement (jamais un jugement) ; le jugement reste humain.
- Un écart advisory **récurrent** peut alimenter un **candidat-règle** de la boucle d'apprentissage ([`learning-loop.md`](learning-loop.md)) via le déclencheur `SENSOR_PROPOSED`, sans court-circuiter la validation.
