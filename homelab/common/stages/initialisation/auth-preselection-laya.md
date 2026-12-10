---
slug: auth-preselection-laya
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
produces: [auth_type_preselectionne]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}]
requires_stage: [deployment-target-preselection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée + documentation officielle (lue à l'étape 3 de l'amorçage)"
outputs: "Type d'authentification recommandé + justification"
---

# Pré-sélection Laya du type d'authentification

## Objectif

Recommander le type d'authentification, pour que l'humain le valide au gate léger. La règle de décision vit dans le script Laya (contrat v5, ordre de priorité strict) ; le modèle ne choisit jamais le type.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack, consigner le type actuel, déduit de sa configuration (règle de la skill `configuration-applications`, [`authentification.md`](../../../../plugins/homelab-assistant/skills/configuration-applications/references/authentification.md)). Fin du stage : Laya n'est pas exécuté.

### Step 2 — Nouvelle stack : exécution Laya

Charger la skill `laya` et garantir le service : `laya_ensure.py ensure` (démarre s'il est injoignable, jamais deux fois). Code 3 : tracer l'échec et poursuivre ; le script ci-dessous échoue alors fermé (`humain` / `review`). Le service n'est pas arrêté ici : l'arrêt suit l'acceptation du gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 4).

Reprendre l'extrait de la section authentification de la documentation officielle (artefact `lien_documentation_officielle`). Depuis `$CORE_HOME` :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/auth-preselection/preselection_auth.py" \
  --doc <extrait.txt> \
  --out <fichier-temporaire.json>
```

Répertoire du script, du contrat (`auth-preselection.questions.json`) et des tests : [`homelab/scripts/decisions/auth-preselection/`](../../../../homelab/scripts/decisions/auth-preselection/). `laya-serve` écoute en loopback (`LAYA_BASE_URL`, défaut `http://127.0.0.1:8000`). Si le serveur exige une clé, elle vient de `LAYA_API_KEY_FILE` ou `LAYA_API_KEY` : jamais de valeur dans la commande, le commentaire ou l'artefact.

### Step 3 — Consignation

Lire `decision` dans l'artefact :

- `route: auto` et `auth_type` parmi `oidc`, `forwardauth`, `local` : `recommande` = ce type ; `alternatives` ou `deduit: true` ([`initial-proposal`](../../../sensors/sensors/initial-proposal.md)).
- `route: auto` et `auth_type` = `saml` ou `ldap` : types non implémentés (ADR-0024). Ne pas recommander : traiter comme le cas suivant.
- `route: review` (`humain`), `erreur` (service indisponible, réponse ou contrat invalide) ou cas précédent : `options` = au moins 2 types parmi `oidc`, `forwardauth`, `local`, listés d'après la documentation ; l'humain tranche au gate léger. Le doute ne bascule jamais vers un choix implicite.

Dans tous les cas, `justification` cite le motif Laya ; `source` est le lien vers la section de la documentation.

## Sensors

Outputs: `auth_type_preselectionne` consigné sur l'issue et dans la section `auth` de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Sans objet (ex. `infra-terraform`) : `sans_objet` + raison. Présenté dans [`intent-scope-approval`](../ideation/intent-scope-approval.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (patterns d'auth par famille d'applications) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)). La règle de sélection (script et contrat) est un **invariant** (non abaissable par une règle apprise — SEC-1) ; toute modification passe par un ADR et un contrôle sécurité.
