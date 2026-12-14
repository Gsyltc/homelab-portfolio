---
name: home-assistant-lecture
depth: standard
verification: standard
keywords: [automatisation, scène, script, entité, appareil, analyser, analyse, diagnostiquer, diagnostic, état, historique, optimiser, optimisation, expliquer, lire, analyze, diagnose, state, history, optimize, explain, read]
description: "Demande Home Assistant sans changement demandé (analyse, diagnostic, état, historique, optimisation) — scope par défaut en cas de doute, aucun effet d'écriture"
---

# Scope `home-assistant-lecture`

Demande Home Assistant **sans changement demandé** : analyse, diagnostic, état, historique,
optimisation.
Exemple : « Analyse l'automatisation du salon … ».

Détection sous le domaine `home-assistant` : objet (`automatisation`, `scène`, `script`, `entité`,
`appareil`) associé à un verbe de lecture
([`scope-detection`](../common/stages/ideation/scope-detection.md)). **Scope par défaut en cas de
doute** : proposé avec `scope_a_arbitrer`, la ligne de scope devient une décision du gate léger.

Aucune écriture : l'analyse s'appuie sur la documentation de l'élément. Seul l'humain fait passer de
lecture à écriture, par une demande de modification sur l'issue.

Axes par défaut : Depth `standard`, vérification `standard`.

Appartenance : matrice stage × scope de [`scopes-and-axes.md`](../common/protocols/scopes-and-axes.md).
