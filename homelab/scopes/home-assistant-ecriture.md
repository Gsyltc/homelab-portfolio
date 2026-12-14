---
name: home-assistant-ecriture
depth: standard
verification: standard
keywords: [automatisation, scène, script, entité, appareil, ajouter, ajout, créer, création, modifier, modification, supprimer, suppression, activer, activation, désactiver, désactivation, commander, add, create, update, delete, enable, disable, turn on, turn off]
description: "Demande Home Assistant qui change un élément (ajout, création, modification, suppression, activation, désactivation, commande d'un appareil) — flux standard, Expert Home Assistant"
---

# Scope `home-assistant-ecriture`

Demande Home Assistant qui **change** un élément : ajout, création, modification, suppression,
activation, désactivation, commande d'un appareil.
Exemple : « Modifier l'automatisation du salon … ».

Détection sous le domaine `home-assistant` : objet (`automatisation`, `scène`, `script`, `entité`,
`appareil`) associé à un verbe d'écriture
([`scope-detection`](../common/stages/ideation/scope-detection.md)). Doute (objet absent, verbes
contradictoires ou absents) : `home-assistant-lecture` est proposé, jamais `home-assistant-ecriture`.

Flux standard : triage, intention, scope, documentation de l'élément, approbation, Cadrage,
Production, Validation, Déploiement. L'Expert Home Assistant produit et applique ; le Tech Lead
n'exécute ni ne lit aucun contenu Home Assistant. Aucune application sans autorisation humaine
explicite.

Axes par défaut : Depth `standard`, vérification `standard`.

Appartenance : matrice stage × scope de [`scopes-and-axes.md`](../common/protocols/scopes-and-axes.md).
