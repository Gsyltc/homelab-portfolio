---
slug: main-group-preselection-laya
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
produces: [main_group_preselectionne, groupe_additionnel_propose]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}, {artifact: auth_type_preselectionne, required: true}]
requires_stage: [auth-preselection-laya, kuma-level-preselection-laya]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée + documentation officielle + type d'authentification pré-sélectionné"
outputs: "Groupe Authentik principal recommandé et groupe additionnel possible + justification"
---

# Pré-sélection Laya du groupe Authentik principal et du groupe additionnel

## Objectif

Recommander `main_group` et proposer, en mode choix, le groupe additionnel `oauth_additionnal_mapping`, pour que l'humain les valide au gate léger. Groupes et usages (source unique), du plus restreint au plus large :

| Ordre | Question | Usage | Groupe |
| --- | --- | --- | --- |
| 1 | `administratif_technique` | Applications administratives ou techniques | `Gestion Gaston` |
| 2 | `developpement` | Applications de développement | `Développeurs` |
| 3 | `usage_courant` | Applications pour les utilisateurs standard | `Canada` |

Un groupe plus large que nécessaire élargit l'accès : les propositions ne sont jamais validées implicitement. Les deux décisions s'appuient sur les mêmes trois questions : une seule exécution de Laya.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack, consigner `main_group` et `oauth_additionnal_mapping` actuels, lus dans son `config.tfvars` (`${WORK_DIRECTORY}/terraform/swarm`). Fin du stage : Laya n'est pas exécuté.

### Step 2 — Applicabilité

Lire la section `auth` de `preselection.json` (artefact `auth_type_preselectionne`) :

- `main_group` : seulement si `forwardauth` ou `oidc` est recommandé ou figure dans `options`. Sinon section `main_group` en `sans_objet` avec la raison. Docker Swarm indisponible : `sans_objet`.
- `oauth_additionnal_mapping` : seulement si `oidc` est recommandé ou figure dans `options`. Sinon section `groupe_additionnel` en `sans_objet`.

### Step 3 — Nouvelle stack : exécution Laya (`main_group`)

Charger la skill `laya`, puis lancer la mesure avec le contrat `$CORE_HOME/homelab/scripts/decisions/main-group-preselection/main-group-preselection.questions.json` et le texte des pages de **présentation du service** (artefact `lien_documentation_officielle` : README, accueil de la documentation). Une page d'authentification ou de base de données parle d'un thème, pas de la fonction du service. Résultat : un artefact JSON, dans un fichier temporaire.

Service indisponible (code 3) : tracer l'échec et poursuivre ; la mesure échoue alors fermé (`humain` / `review`, `erreur`). Le service n'est pas arrêté ici : l'arrêt suit l'acceptation du gate léger.

### Step 4 — Consignation

Lire `decision` dans l'artefact :

- `route: auto` : section `main_group` : `recommande` = `main_group` ; `alternatives` = les deux autres groupes.
- `route: review` (`humain`) ou `erreur` : section `main_group` : `options` = les trois groupes ; l'humain tranche au gate léger.
- `oauth_additionnal_mapping` (section `groupe_additionnel`, mode choix) : `propositions` = `decision.groupe_additionnel`, les groupes **autres que** `main_group` dont la réponse Laya est « oui », du meilleur score au plus faible (liste vide possible, toujours vide si `main_group` est renvoyé à l'humain). Laya propose, l'humain retient un groupe ou aucun. Un groupe additionnel élargit l'accès : la proposition par défaut présentée au gate est `aucun`, les propositions sont les alternatives. Sans choix : clé absente de `parametres.json`.

`justification` cite le motif Laya ; `source` est le lien vers la page lue.

### Step 5 — Journal du passage

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/laya_journal.py" record \
  --task <id-tâche> --stack <stack> --decision groupe --artefact <fichier-temporaire.json>
```

Le verdict humain sur `main_group` est consigné (le groupe additionnel n'a pas de verdict : choix libre parmi les propositions) après la réponse au gate léger. Une erreur d'écriture est tracée et n'arrête pas le stage.

## Sensors

Outputs: `main_group_preselectionne` et `groupe_additionnel_propose` consignés sur l'issue et dans les sections `main_group` et `groupe_additionnel` de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Présenté au gate léger, repris sans redemander au Cadrage.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles tracés, remontés **en fin de workflow**, dans un message séparé. Règle, marge et termes de preuve du contrat changent par ADR, après confirmation humaine et contrôle sécurité.
