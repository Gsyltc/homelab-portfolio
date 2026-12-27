---
title: Scopes — un fichier par scope (source d'identité)
contract: Contrat amont « Scopes » (Harness Engineer Guide)
---

# Scopes — un fichier de données par scope

Cette couche porte l'**identité** de chaque scope, en données déclaratives.

## Le contrat en deux moitiés

Un scope se déclare en **deux endroits**, et cette séparation est l'idée maîtresse :

1. **L'identité** vit dans son propre fichier — `core/scopes/<name>.md` (un fichier par scope,
   à l'image de `core/sensors/`). Il porte le nom du scope, ses métadonnées de routage
   (`keywords`) et ses **valeurs par défaut** d'axes (`depth`, niveau de vérification →
   `review_cap`).
2. **L'appartenance** (quels stages s'exécutent sous ce scope) vit **transposée sur les
   stages** : chaque fiche de stage (`core/common/stages/<phase>/<slug>.md`) nomme dans son
   front-matter `scopes:` les scopes sous lesquels elle s'exécute. Un stage qui ne nomme pas un
   scope est ignoré (`SKIP`) sous ce scope ; les **3 stages d'Initialization** nomment **tous**
   les scopes (ils s'exécutent toujours).

La liaison entre les deux est le **nom du scope**. L'appartenance est ainsi déclarée **une seule
fois, sur le stage**, jamais redéclarée dans huit blocs de scope séparés.

> **Source d'identité.** Ces fichiers sont désormais la **source d'identité** des scopes. Le
> tableau de [`../common/protocols/scopes-and-axes.md`](../common/protocols/scopes-and-axes.md)
> reste une **vue lisible** (matrice stage × scope, ordre de désambiguïsation, garde-fous) ;
> en cas d'écart sur l'identité d'un scope (nom, depth, mots-clés, vérification), **le fichier de
> scope fait foi**.

## Schéma du front-matter

```yaml
name: <scope>                 # requis — nom du scope (= stem du fichier)
depth: minimal|standard|comprehensive   # requis — détail des artefacts par défaut
verification: advisory|standard|renforcé # requis (maison) — niveau de vérification par défaut
review_cap: advisory                   # optionnel — plafond de classe de revue ; absent = pas d'abaissement
keywords: [ ... ]             # optionnel — signal de détection FR / EN (liste plate) ; seul, un doute
description: "<une ligne>"    # optionnel — libellé court (vue d'aide / lisible)
skeleton: on|off              # optionnel — cérémonie walking-skeleton en Construction
```

Valeurs autorisées, mapping `verification` → `review_cap` et ses exceptions nommées, plancher de
`security-patch` / `enterprise` : schéma `scope_schema` de
[`../common/stage-lint.json`](../common/stage-lint.json), contrôlé par `stage_lint.py` (règle
`schema-scopes`). Ce bloc n'en est qu'un aperçu ; en cas d'écart, le schéma fait foi.

Le corps Markdown qui suit le front-matter porte l'**intention en prose** : pourquoi ces stages,
pourquoi ceux-là sont allégés ou ignorés.

## Garde-fous (non désactivables par un scope)

Rappel des invariants (détail : [`../common/protocols/governance-security.md`](../common/protocols/governance-security.md)) :

- Validation humaine granulaire, ADR sur décision structurante, piste d'audit, contrôle sécurité
  minimal (OWASP / STRIDE) — **aucun scope ne les désactive**.
- Sur `security-patch` / `enterprise` : `depth` ≥ `standard` et `verification` ≥ `renforcé` ;
  aucun `review_cap` abaissant.
- Scope calculé = **plancher** : la confirmation humaine peut monter le contrôle, jamais le
  descendre sans validation tracée (`scope_detection.py retenir` marque `sous_plancher`).
- Valeurs d'axes de ce répertoire = **défauts** : un override ne fait que les relever
  (`scope_detection.py ajuster`) ; les axes en vigueur d'un travail sont ceux que rend `lire`.

## Non applicable ici (tooling amont)

Pas de compilation `scope-grid.json`, pas de moteur TypeScript, pas de champs `runner` /
`freeform_default` : l'exécution passe par **Multica**, pas par le harness AI-DLC. On adopte la
**forme déclarative** (un fichier par scope, front-matter, appartenance transposée) sans importer.

## Ordre de désambiguïsation

Ordre de priorité en cas de correspondances multiples de mots-clés, et scope par défaut : voir
[`../common/protocols/scopes-and-axes.md`](../common/protocols/scopes-and-axes.md), section
« Auto-détection & désambiguïsation » (vue contrôlée par le lint, issue de `priority` et `default`
du schéma).
