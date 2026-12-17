---
name: export-cv
depth: minimal
keywords: [export cv, exporter cv, cv pdf, cv docx, cv word, cv livrable, cv entretien, export-cv]
description: "Export d'un CV livrable PDF ou DOCX depuis la dernière analyse (sans lecture de CV source, sans AO ni matching)"
skeleton: off
---

# Scope `export-cv`

Parcours **production seule** : remettre un CV livrable (PDF ou DOCX) d'un collaborateur déjà analysé. Il n'y a **ni lecture de CV source, ni analyse d'appel d'offres, ni matching, ni mise à jour des données**.

## Stage actif

Un seul stage s'exécute :

- **[`export-cv`](../common/stages/cloture/export-cv.md)** (Clôture) : réutilisation ou régénération du livrable, gabarit `cv-entretien` par défaut, contrôle ATS.

Il lit le dernier YAML de `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/`. Aucun YAML ⇒ halt-and-ask : demander une acquisition sous le scope [`format-cv`](format-cv.md).

## Exclusions explicites

Tous les autres stages sont hors périmètre, dont [`chargement-cv`](../common/stages/initialisation/chargement-cv.md), [`extraction-cv`](../common/stages/analyse/extraction-cv.md) et [`mise-a-jour-cv`](../common/stages/cloture/mise-a-jour-cv.md).

## Garde-fous

Comme tout scope, `export-cv` ne désactive aucun invariant : piste d'audit et communication YAML↔Markdown restent en vigueur. L'écriture et la suppression du livrable remplacé sont autorisées par la demande d'export de l'humain, tracée sur l'issue.

Appartenance : voir le champ `scopes:` de chaque fiche de stage et la matrice du [protocole scopes-and-axes](../common/protocols/scopes-and-axes.md).
