---
name: complex
depth: comprehensive
keywords: [multi-profils, complexe, exigences nombreuses, cross-fonctionnel, programme, lots]
description: "AO multi-profils, exigences nombreuses — parcours complet + approfondissement"
skeleton: off
---

# Scope `complex`

Parcours de matching pour un appel d'offres complexe (multi-profils, exigences
nombreuses, cross-fonctionnel). Le matching est approfondi avec analyse croisée des
compétences.

Tous les stages des 5 phases s'exécutent avec Depth `comprehensive`. Le stage
[`croisement-profils`](../common/stages/matching/croisement-profils.md) produit une analyse détaillée par critère.

## CV utilisés par défaut

Comme en `standard` et `express`, ce scope suit la **règle de sélection de la source CV** (pièce jointe extraite en priorité, sinon dernière version déjà extraite : YAML pour le flux A2A, fiche Markdown du jour pour le téléchargement humain). Règle complète, versionnage et journalisation d'audit : compétence `cv-analyse` (plugin `rh-assistant`, § Règle de sélection de la source CV, § Versionnage YAML), chargée par l'agent `Gestionnaire CV`.

Appartenance : voir le champ `scopes:` de chaque fiche de stage et la matrice du [protocole scopes-and-axes](../common/protocols/scopes-and-axes.md).
