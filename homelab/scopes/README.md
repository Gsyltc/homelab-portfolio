---
title: Scopes Homelab — un fichier par scope (source d'identité)
contract: Contrat amont « Scopes »
---

# Scopes Homelab — un fichier de données par scope

Cette couche porte l'**identité** de chaque scope, en données déclaratives. La table des scopes, les axes, la désambiguïsation, les garde-fous et la matrice stage × scope sont portés **une seule fois** par [`scopes-and-axes.md`](../common/protocols/scopes-and-axes.md).

## Deux moitiés

1. **Identité** : un fichier `homelab/scopes/<name>.md` par scope (nom, mots-clés de routage `keywords`, valeurs par défaut des axes `depth` et `verification`). **Le fichier de scope fait foi** sur ces valeurs.
2. **Appartenance** : le champ `scopes:` du front-matter de chaque fiche de stage ([`../common/stages/`](../common/stages/)) nomme les scopes sous lesquels le stage s'exécute. Un stage qui ne nomme pas un scope est ignoré (`SKIP`) sous ce scope.

La liaison entre les deux est le **nom du scope**. L'appartenance est déclarée une seule fois, sur le stage.

## Schéma du front-matter

```yaml
name: <scope>                 # requis — nom du scope (= stem du fichier)
depth: minimal|standard|comprehensive     # requis — détail des artefacts par défaut
verification: advisory|standard|renforcé  # requis — intensité de la vérification QA par défaut
branch: false|autonome                    # optionnel — branche autonome (n8n / Home Assistant)
keywords: [ ... ]             # optionnel — déclencheurs d'auto-détection FR / EN (liste plate)
description: "<une ligne>"    # optionnel — libellé court
```

Le corps Markdown qui suit le front-matter porte l'intention en prose : pourquoi ces stages, pourquoi certains sont allégés, ignorés ou renforcés.
