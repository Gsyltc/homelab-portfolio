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

Recommander le type d'authentification, pour que l'humain le valide au gate léger. La règle de décision vit dans le script Laya (contrat v6, ordre de priorité strict) ; le modèle ne choisit jamais le type.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack, consigner le type actuel, déduit de sa configuration (règle de la skill `configuration-applications`, [`authentification.md`](../../../../plugins/homelab-assistant/skills/configuration-applications/references/authentification.md)). Fin du stage : Laya n'est pas exécuté.

### Step 2 — Nouvelle stack : exécution Laya

Charger la skill `laya` et garantir le service : `laya_ensure.py ensure` (démarre s'il est injoignable, jamais deux fois). Code 3 : tracer l'échec et poursuivre ; le script ci-dessous échoue alors fermé (`humain` / `review`). Le service n'est pas arrêté ici : l'arrêt suit l'acceptation du gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 4).

Fournir le texte des pages de la documentation officielle (artefact `lien_documentation_officielle`, section authentification), **et** la page des éditions ou tarifs de l'outil (`pricing`, `plans`, `editions`, `license`) quand elle existe : Laya ne distingue pas l'édition, le script y cherche le signal d'offre payante près d'OIDC, SAML et LDAP. Le script construit lui-même l'extrait (une fenêtre par terme de preuve du contrat, 6 000 caractères au plus, `$LAYA_EXCERPT_MAX` pour l'ajuster dans la limite de 10 000 ; réduit si la mémoire disponible est basse). Le serveur ne doit rien tronquer (sinon échec fermé, `erreur`). Depuis `$CORE_HOME` :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/auth-preselection/preselection_auth.py" \
  --page <page.txt> [--page <autre-page.txt>] \
  --out <fichier-temporaire.json>
```

Répertoire du script, du contrat (`auth-preselection.questions.json`) et des tests : [`homelab/scripts/decisions/auth-preselection/`](../../../../homelab/scripts/decisions/auth-preselection/). `laya-serve` écoute en loopback (`LAYA_BASE_URL`, défaut `http://127.0.0.1:8000`). Si le serveur exige une clé, elle vient de `LAYA_API_KEY_FILE` ou `LAYA_API_KEY` : jamais de valeur dans la commande, le commentaire ou l'artefact.

### Step 3 — Consignation

Lire `decision` dans l'artefact :

- `route: auto` et `auth_type` parmi `oidc`, `forwardauth`, `local` : `recommande` = ce type ; `alternatives` ou `deduit: true` ([`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Motif `defaut_forwardauth_sans_information` : l'extrait ne parle pas d'authentification, `deduit: true` et la justification le signale.
- `exclusions` contient `oidc_edition_payante`, `saml_edition_payante` ou `ldap_edition_payante` : ce mode existe mais en édition payante, il est exclu et la règle continue ; la justification le signale. Sans page d'éditions, l'exclusion ne peut pas jouer : le signaler si le mode retenu est `oidc`.
- `route: review` (`humain` : `saml_non_implemente`, `ldap_non_implemente`, `abstention_laya:<question>`), `erreur` (service indisponible, réponse ou contrat invalide) : `options` = au moins 2 types parmi `oidc`, `forwardauth`, `local`, listés d'après la documentation ; l'humain tranche au gate léger. Le doute ne bascule jamais vers un choix implicite.

Un « non » sans appel au score vient de la garde de preuve (`reponses.<question>.preuve_trouvee` à `false`) : le terme de la question est absent de l'extrait.

Dans tous les cas, `justification` cite le motif Laya ; `source` est le lien vers la section de la documentation.

### Step 4 — Journal du passage

Consigner le passage (scores, décision, empreinte de l'extrait ; ni extrait ni secret) dans le journal privé (`$LAYA_DATA_DIR/journal.jsonl`, défaut `~/.local/share/laya/`, hors git, jamais versionné) :

```bash
python3 "$CORE_HOME/homelab/scripts/decisions/laya_journal.py" record \
  --task <id-tâche> --stack <stack> --decision auth --artefact <fichier-temporaire.json>
```

Le verdict humain est consigné au gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 2 bis). Une erreur d'écriture est tracée sur l'issue et n'arrête pas le stage.

## Sensors

Outputs: `auth_type_preselectionne` consigné sur l'issue et dans la section `auth` de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Sans objet (ex. `infra-terraform`) : `sans_objet` + raison. Présenté dans [`intent-scope-approval`](../ideation/intent-scope-approval.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (patterns d'auth par famille d'applications) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)). La règle de sélection (script et contrat) est un **invariant** (non abaissable par une règle apprise — SEC-1) ; toute modification passe par un ADR et un contrôle sécurité.

**Boucle de scoring Laya** : en fin de workflow, si le journal compte au moins 20 verdicts pour cette décision, lancer `python3 "$CORE_HOME/homelab/scripts/decisions/laya_journal.py" report`. Seuils et gardes proposés deviennent un candidat-règle **structurant** (contrat, seuil et garde changent par ADR, après confirmation humaine et contrôle sécurité) ; le rapport ne modifie rien.
