---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Passage de main après la décision sur une ADR et conservation d'une ADR refusée

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : dans `core`, après la décision humaine, rien ne dit qui sollicite l'auteur de l'ADR pour l'inscrire, ni avec quel statut d'issue.
- **Technique** : une ADR refusée annule le travail avant la mise à disposition des livrables, seul moment qui prévoit un commit. Son en-tête ne prévoit que les champs d'acceptation.
- **Organisation / humain** : le refus est conservé sans question de plus ; le retrait d'autres fichiers reste une décision humaine.
- **Tension** : publier sans question ⇄ aucune action à impact non voulue.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque transition a un responsable et un statut | must |
| CRI-002 | Le refus dit qui a refusé et quand | must |
| CRI-003 | Trace d'un refus conservée sans étape de plus pour l'humain | must |
| CRI-004 | Aucun retrait de fichier sans accord humain | must |

## Décision

Le coordinateur assure le passage de main. Une ADR refusée est signée du refus et publiée, avec la spécification abandonnée, par PR sans question préalable.

- La décision sur une ADR se répond `Acceptée`, `Refusée` ou `Modifier`. Seul `Refusée` vaut refus.
- Après la décision, le coordinateur passe l'issue de l'ADR « en cours » et sollicite l'Architecte de solution par mention active.
- L'Architecte de solution inscrit la décision, rejoue le contrôle de forme et rend la main.
- Au refus, `Status` vaut `Rejected`, et les clés `rejete_par` et `rejete_le` remplacent `accepte_par` et `accepte_le`.
- Le refus de l'humain vaut accord pour le commit, le push et la PR **du fichier de l'ADR et de la spécification abandonnée**, faits par l'Experte d'archivage. Le merge reste soumis à l'accord humain. La spécification est d'abord archivée sans fusion. Sans Git, ces fichiers sont archivés par dossier.
- Si d'autres fichiers ont été écrits, l'humain reçoit leur liste et décide du rollback : « oui » les remet dans leur état antérieur, « non » les laisse non commités. La spécification abandonnée n'en fait pas partie.
- L'issue de l'ADR puis l'issue d'origine passent ensuite à « annulé ».

## Conséquences

### Positives

- **POS-001** : chaque transition après la décision a un responsable et un statut.
- **POS-002** : un refus est daté, signé et conservé dans Git.

### Négatives

- **NEG-001** : un commit et une PR partent sans question distincte.
  - Mitigation : périmètre limité à l'ADR et à sa spécification abandonnée, aucun merge sans accord.
- **NEG-002** : un rollback peut détruire un travail utile.
  - Mitigation : liste des fichiers présentée avant accord ; seuls les changements non commités de ce travail sont concernés.
- **NEG-003** : l'issue reste ouverte tant que la question du rollback est sans réponse.
  - Mitigation : mention de l'humain et notification.

## Alternatives étudiées

### ALT-001 - Question « commit + PR » au refus

**Raison du rejet** : étape de plus pour des fichiers qui doivent de toute façon être conservés.

### ALT-002 - Nouvelle valeur `Cancelled` pour `Status`

**Raison du rejet** : `Rejected` dit déjà le refus, et le contrôle de statut resterait à changer partout.

### ALT-003 - L'humain commite lui-même

**Raison du rejet** : ajoute une manipulation manuelle.

## Notes d'implémentation

- **IMP-001** : le contrôle de forme accepte, pour une ADR `Rejected`, `rejete_par` et `rejete_le` à la place de `accepte_par` et `accepte_le` ; les ADR refusées existantes restent conformes. Modèle et tests alignés.
- **IMP-002** : décrire dans `core` le passage de main, à l'acceptation comme au refus.
- **IMP-003** : décrire le refus : PR de l'ADR et de la spécification abandonnée avec la branche cible résolue comme pour les livrables, question de rollback, annulations. Inscrire l'exception à l'accord de livraison là où la règle est énoncée.
- **IMP-004** : aligner la table des statuts et le schéma du flux.
- **IMP-005** : réussite si les tests et le contrôle du workflow passent et que les deux chemins se suivent sans étape implicite.

## Historique des amendements

- `2026-12-27` — Après acceptation, la spécification abandonnée a été ajoutée à la publication sans question (confirmé), et les réponses `Acceptée`, `Refusée`, `Modifier` ont été fixées (demande de Sylvain Goubaud).
- `2026-12-27` — Remplacée en partie par [ADR-0153](0153-reponses-de-validation-accepter-corriger-rejeter.md) : les réponses `Acceptée`, `Refusée`, `Modifier`.

## Références

- **REF-001** : [ADR-0151 - Une ADR non acceptée bloque la suite](0151-adr-non-acceptee-rien-n-est-engage-dans-les-trois-workflows.md) — complète
- **REF-002** : [ADR-0134 - Neutralité de plateforme du workflow core](0134-neutralite-de-plateforme-du-workflow-core.md) — dépend de
- **REF-003** : [ADR-0114 - Validation unique en Construction](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md) — dépend de
- **REF-004** : [ADR-0150 - Une seule règle de forme des ADR](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md) — complète
