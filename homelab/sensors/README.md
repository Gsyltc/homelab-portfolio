# Verification gates & Sensors Homelab — fiabilisation déterministe

Ce répertoire contient les **manifestes** des verification gates ([`gates.md`](gates.md)) et des sensors ([`sensors/`](sensors/)) du workflow Homelab.

Ce README est une aide pour l'humain. Le contrat vit dans les protocoles :

- invocation, codes retour, sévérité, hook et piste d'audit : [`sensors-execution.md`](../common/protocols/sensors-execution.md) ;
- clauses SG-1..6 et règle « aucun secret » : [`governance-security.md`](../common/protocols/governance-security.md).

## Enregistrement du hook d'écriture (exemple)

Kiro CLI (agent, `hooks.postToolUse`) — chemin **ancré** sur le checkout (`$CORE_HOME`), afin que le hook se déclenche même quand le répertoire courant est le dépôt du projet vérifié :

```json
{ "matcher": "fs_write", "command": "python3 \"${CORE_HOME:-.}/homelab/sensors/hooks/post_write.py\"" }
```

> Le repli `${CORE_HOME:-.}` conserve le comportement historique (chemin relatif au cwd) quand `$CORE_HOME` n'est pas défini et que l'agent tourne déjà depuis le checkout.

## Contrôle des fiches de stage

Le contrôle de cohérence des fiches (`consumes` produits en amont, `requires_stage`, Initialisation sans gate ni question ni remontée, garde-fou avant l'action, renvois) est assuré par le linter générique `scripts/stage_lint.py`, commun à tous les workflows. Règles, options et hook : [`CONTRIBUTING.md`](../../CONTRIBUTING.md#fiches-de-stage).

- Phase d'observation de ce workflow : [`../common/stage-lint.json`](../common/stage-lint.json) (`initialisation`).
- Mode bloquant : la clé `strict` de ce fichier est à `true` (hook et CI).

## Sensors définis

Un manifeste par sensor sous [`sensors/`](sensors/), `id` = nom du fichier. Liste, sévérité et état : `python3 "$CORE_HOME/homelab/scripts/sensor.py" list`. Schéma de manifeste : voir « Format d'un manifeste de sensor ». Les `id` sont importés **par id nu** dans le champ `sensors:` des fiches de stage.

> **Sensors prioritaires** (confirmés) : `yaml-validity`, `swarm-deploy-section`, `plaintext-secret`, `terraform-no-sni`. **Complémentaire** : `traefik-coherence`. `vault-secret-exists` est **actif** (arbitrage 4), en existence seule.
>
> **Sévérité — advisory par défaut, bloquant conditionnel** (confirmé) : `plaintext-secret` et `terraform-no-sni` sont **bloquants sur les scopes `security-patch` / `new-stack`** (front-matter `severity_overrides`), advisory partout ailleurs. Sur ces scopes, une détection **arrête l'avancée** jusqu'à correction ou levée humaine explicite tracée. Contrôle sécurité assuré par l'Analyste QA (SG-1). Tous les autres sensors restent advisory.

## Format d'un manifeste de sensor (contrat amont)

Le front-matter est un **descripteur de capacité pur** (ce qu'est le check et comment il s'invoque) ; il ne cite aucun stage. La liaison stage ↔ sensor vit côté stage (`sensors:`), c'est le **pull-authoring**.

```yaml
id: <identifiant>            # kebab-case, = stem du fichier (obligatoire)
kind: deterministic          # seule valeur acceptée aujourd'hui (obligatoire)
command: <commande d'invocation>  # (obligatoire) — python3 homelab/scripts/sensor.py fire <id>
default_severity: advisory   # advisory | blocking (obligatoire) — blocking global = ADR + contrôle sécurité
severity_overrides:          # (optionnel) sévérité conditionnelle par scope (ADR + contrôle sécurité)
  - scopes: [security-patch, new-stack]
    severity: blocking
description: <une ligne>     # description humaine (obligatoire)
category: <label libre>      # (optionnel) — compose-shape | security | traefik
fire_on: gate                # (optionnel) write | gate — défaut : write
matches: <glob>              # (optionnel) filtre de chemin ; au gate, glob absent ⇒ tout livrable
input: environment           # (optionnel) check d'une variable d'environnement : aucun fichier cible, `matches` ignoré
absent_hors_scope: <scope>   # (optionnel) artefact attendu sous ce seul scope ; sans fichier sous un autre scope : sans objet (✅)
origine: ALI-<n>             # (SG-1) provenance traçable — obligatoire côté gouvernance
```

Le corps (après le front-matter) porte le **contrat de vérification** (`checks`), la forme de la **sortie** advisory et les **garde-fous** — lisible et déterministe ; son exécution est assurée par `homelab/scripts/sensor.py`.
