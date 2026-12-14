---
name: n8n-lecture
depth: standard
verification: standard
keywords: [flux, workflow, analyser, analyse, diagnostiquer, diagnostic, optimiser, optimisation, expliquer, lire, analyze, diagnose, optimize, explain, read]
description: "Demande n8n sans changement demandé (analyse, diagnostic, optimisation) — scope par défaut en cas de doute, aucun effet d'écriture"
---

# Scope `n8n-lecture`

Demande n8n **sans changement demandé** : analyse, diagnostic, optimisation.
Exemple : « Analyse le workflow n8n … ».

Détection sous le domaine `n8n` : mot `flux` ou `workflow` associé à un verbe de lecture
([`scope-detection`](../common/stages/ideation/scope-detection.md)). **Scope par défaut en cas de
doute** : proposé avec `scope_a_arbitrer`, la ligne de scope devient une décision du gate léger.

Aucune écriture : l'analyse s'appuie sur la documentation du flux. Seul l'humain fait passer de
lecture à écriture, par une demande de modification sur l'issue.

Axes par défaut : Depth `standard`, vérification `standard`.

Appartenance : matrice stage × scope de [`scopes-and-axes.md`](../common/protocols/scopes-and-axes.md).
