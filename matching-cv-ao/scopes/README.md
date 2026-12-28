---
title: Scopes — un fichier par scope (source d'identité)
---

# Scopes — un fichier de données par scope

> Explication pour les humains. Le contrat (déclaration d'un scope, schéma du front-matter, auto-détection, désambiguïsation, invariants) est porté par le protocole [scopes-and-axes](../common/protocols/scopes-and-axes.md).

Un scope se lit à deux endroits : son identité dans `scopes/<name>.md`, la liste de ses stages dans le champ `scopes:` des fiches de stage.

| Scope | Parcours |
| --- | --- |
| `standard` | Matching AO ↔ CV complet (défaut) |
| `complex` | Même parcours, artefacts plus détaillés |
| `express` | Même parcours, chemin allégé |
| `format-cv` | Acquisition de CV seule, sans AO ni matching |
| `export-cv` | Production d'un CV livrable depuis la dernière analyse |
