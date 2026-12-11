---
slug: kuma-level-preselection-laya
phase: initialisation
execution: ALWAYS
condition: "Always executes pour une demande de stack"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [kuma_level_preselectionne]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}]
requires_stage: [network-preselection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée + documentation officielle (lue à l'étape 3 de l'amorçage)"
outputs: "Criticité Uptime Kuma recommandée + justification"
---

# Pré-sélection Laya de la criticité Uptime Kuma

## Objectif

Recommander `kuma_level` (`FATAL`, `ERROR`, `WARN`, `INFO`), pour que l'humain le valide au gate léger. La règle (« oui » de plus fort score, à égalité la criticité la plus haute) vit dans le script Laya. Types de service et niveaux (source unique), du plus au moins critique :

| Ordre | Question | Type de service | Niveau |
| --- | --- | --- | --- |
| 1 | `dependance_multiple` | Plusieurs autres services en dépendent : serveur de fichiers, base de données, reverse proxy, serveur d'authentification, courtier de messages | `FATAL` |
| 2 | `domotique_critique` | Système domotique critique : serveur domotique, serveur d'équipements, serveur MQ | `FATAL` |
| 3 | `securite_reseau_alertes` | Sécurité, réseau ou alertes | `ERROR` |
| 4 | `automatisation` | Serveur d'automatisation | `ERROR` |
| 5 | `sauvegarde` | Serveur de sauvegarde | `WARN` |
| 6 | `administration` | Serveur d'administration | `WARN` |
| 7 | `developpement` | Serveur ou outil de développement | `INFO` |
| 8 | `application` | Application d'usage courant | `INFO` |

Un service relevant de plusieurs types reçoit le niveau le plus élevé. Le niveau est une proposition : l'humain l'ajuste au gate léger.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack, consigner le `kuma_level` actuel, lu dans son `config.tfvars` (`${WORK_DIRECTORY}/terraform/swarm` pour Docker Swarm, `${WORK_DIRECTORY}/terraform/services` pour Proxmox). Fin du stage : Laya n'est pas exécuté.

### Step 2 — Nouvelle stack : exécution Laya

`kuma_level` s'applique à Docker Swarm **et** à Proxmox : pas de `sans_objet` selon la cible. Charger la skill `laya` et garantir le service : `laya_ensure.py ensure` (démarre s'il est injoignable, jamais deux fois). Code 3 : tracer l'échec et poursuivre ; le script ci-dessous échoue alors fermé (`humain` / `review`). Le service n'est pas arrêté ici : l'arrêt suit l'acceptation du gate léger.

Fournir le texte des pages de **présentation du service** (artefact `lien_documentation_officielle` : README, accueil de la documentation). Une page d'authentification ou de base de données parle d'un thème, pas de la fonction du service. Le script construit lui-même l'extrait (une fenêtre par terme de preuve du contrat, 6 000 caractères au plus, `$LAYA_EXCERPT_MAX` pour l'ajuster dans la limite de 10 000 ; réduit si la mémoire disponible est basse). Le serveur ne doit rien tronquer (sinon échec fermé, `erreur`). Depuis `$CORE_HOME` :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/kuma-level-preselection/preselection_kuma_level.py" \
  --page <page.txt> [--page <autre-page.txt>] \
  --out <fichier-temporaire.json>
```

Contrat, script et tests : [`homelab/scripts/decisions/kuma-level-preselection/`](../../../../homelab/scripts/decisions/kuma-level-preselection/). Clé éventuelle du serveur : `LAYA_API_KEY_FILE` ou `LAYA_API_KEY`, jamais de valeur dans la commande, le commentaire ou l'artefact.

### Step 3 — Consignation

Lire `decision` dans l'artefact :

- `route: auto` : `recommande` = `kuma_level` ; `alternatives` = les trois autres niveaux ([`initial-proposal`](../../../sensors/sensors/initial-proposal.md)).
- `route: review` (`humain`) ou `erreur` : `options` = les quatre niveaux ; l'humain tranche au gate léger.

`justification` cite le motif Laya (question retenue) ; `source` est le lien vers la page lue.

### Step 4 — Journal du passage

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/laya_journal.py" record \
  --task <id-tâche> --stack <stack> --decision kuma --artefact <fichier-temporaire.json>
```

Le verdict humain (Keep / Modify / Redo) est consigné après la réponse au gate léger. Une erreur d'écriture est tracée sur l'issue et n'arrête pas le stage.

## Sensors

Outputs: `kuma_level_preselectionne` consigné sur l'issue et dans la section `kuma` de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Présenté au gate léger, repris sans redemander au Cadrage.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles tracés, remontés **en fin de workflow**, dans un message séparé. Seuils, termes de preuve et règle du contrat changent par ADR, après confirmation humaine et contrôle sécurité.
