---
name: n8n-ecriture
depth: standard
verification: standard
keywords: [flux, workflow, ajouter, ajout, créer, création, modifier, modification, supprimer, suppression, publier, publication, add, create, update, delete, publish]
description: "Demande n8n qui change un flux (ajout, création, modification, suppression, publication) — flux standard, Expert n8n"
---

# Scope `n8n-ecriture`

Demande n8n qui **change** un flux : ajout, création, modification, suppression, publication.
Exemple : « Modifier le flux n8n … ».

Détection sous le domaine `n8n` : mot `flux` ou `workflow` associé à un verbe d'écriture
([`scope-detection`](../common/stages/ideation/scope-detection.md)). Doute (mot absent, verbes
contradictoires ou absents) : `n8n-lecture` est proposé, jamais `n8n-ecriture`.

Flux standard : triage, intention, scope, documentation du flux, approbation, Cadrage, Production,
Validation, Déploiement. L'Expert n8n produit et applique ; le Tech Lead n'exécute ni ne lit aucun
contenu n8n. Aucune application sans autorisation humaine explicite.

Axes par défaut : Depth `standard`, vérification `standard`.

Appartenance : matrice stage × scope de [`scopes-and-axes.md`](../common/protocols/scopes-and-axes.md).
