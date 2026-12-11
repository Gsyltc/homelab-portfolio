---
slug: database-preselection-laya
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
produces: [database_service_preselectionne]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}]
requires_stage: [deployment-target-preselection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée + documentation officielle (lue à l'étape 3 de l'amorçage)"
outputs: "Base de données recommandée + justification"
---

# Pré-sélection Laya du type de base de données

## Objectif

Recommander le service de base de données, pour que l'humain le valide au gate léger. La règle (`postgres` mutualisé du Homelab jamais recréé, sinon moteur exigé, sinon `none`) vit dans le script Laya.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack, consigner la base actuelle, lue dans sa configuration. Fin du stage : Laya n'est pas exécuté.

### Step 2 — Nouvelle stack : exécution Laya

Charger la skill `laya` et garantir le service : `laya_ensure.py ensure` (démarre s'il est injoignable, jamais deux fois). Code 3 : tracer l'échec et poursuivre ; le script ci-dessous échoue alors fermé (`humain` / `review`). Le service n'est pas arrêté ici : l'arrêt suit l'acceptation du gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 4).

Fournir le texte des pages de la documentation officielle (artefact `lien_documentation_officielle`, section base de données / stockage) : le script construit lui-même l'extrait (une fenêtre par terme de preuve du contrat, 6 000 caractères au plus, `$LAYA_EXCERPT_MAX` pour l'ajuster dans la limite de 10 000 ; réduit si la mémoire disponible est basse). Le serveur ne doit rien tronquer (sinon échec fermé, `erreur`). Depuis `$CORE_HOME` :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/database-preselection/preselection_database.py" \
  --page <page.txt> [--page <autre-page.txt>] \
  --out <fichier-temporaire.json>
```

Répertoire du script, du contrat (`database-preselection.questions.json`) et des tests : [`homelab/scripts/decisions/database-preselection/`](../../../../homelab/scripts/decisions/database-preselection/). `laya-serve` écoute en loopback (`LAYA_BASE_URL`, défaut `http://127.0.0.1:8000`). Si le serveur exige une clé, elle vient de `LAYA_API_KEY_FILE` ou `LAYA_API_KEY` : jamais de valeur dans la commande, le commentaire ou l'artefact.

### Step 3 — Consignation

Lire `decision` dans l'artefact :

- `route: auto` : `recommande` = `database_type` (`postgres`, `mysql`, `mariadb`, `mongodb`, `none`) ; `alternatives` ou `deduit: true` ([`initial-proposal`](../../../sensors/sensors/initial-proposal.md)).
- `route: review` (`humain`) ou `erreur` (service indisponible, réponse ou contrat invalide) : `options` = au moins 2 valeurs parmi `postgres`, `mysql`, `mariadb`, `mongodb`, `none`, listées d'après la documentation ; l'humain tranche au gate léger.

Un « non » sans appel au score vient de la garde de preuve (`reponses.<question>.preuve_trouvee` à `false`) : le nom du moteur est absent de l'extrait.

Dans tous les cas, `justification` cite le motif Laya ; `source` est le lien vers la section de la documentation.

### Step 4 — Journal du passage

Consigner le passage (scores, décision, empreinte de l'extrait ; ni extrait ni secret) dans le journal privé (`$LAYA_DATA_DIR/journal.jsonl`, défaut `~/.local/share/laya/`, hors git, jamais versionné) :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/laya_journal.py" record \
  --task <id-tâche> --stack <stack> --decision database --artefact <fichier-temporaire.json>
```

Le verdict humain est consigné au gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 2 bis). Une erreur d'écriture est tracée sur l'issue et n'arrête pas le stage.

## Sensors

Outputs: `database_service_preselectionne` consigné sur l'issue et dans la section `database` de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Sans objet (ex. `infra-terraform`) : `sans_objet` + raison. Présenté dans [`intent-scope-approval`](../ideation/intent-scope-approval.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (moteurs de base par famille d'applications) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)).

**Boucle de scoring Laya** : en fin de workflow, si le journal compte au moins 20 verdicts pour cette décision, lancer `python3 "$CORE_HOME/homelab/scripts/decisions/laya_journal.py" report`. Seuils et gardes proposés deviennent un candidat-règle **structurant** (contrat, seuil et garde changent par ADR, après confirmation humaine et contrôle sécurité) ; le rapport ne modifie rien.
