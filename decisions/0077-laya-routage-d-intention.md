---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Routage d'intention : Laya non retenu

## Status

Accepted

## Date de création

2026-12-11

## Contexte

- **Problème** : une demande vise n8n, Home Assistant, Terraform ou Docker. Les règles actuelles (`n8n-absolute-rule`, `domain-triage`) reposent sur des mots explicites et un renvoi humain en cas d'ambiguïté.
- **Contrat essayé** : `intent-routing` v2, supprimé du dépôt après la décision. Cinq questions dans l'ordre de précédence : `n8n`, `home_assistant`, `terraform`, `proxmox`, `docker`. Règle `premier_oui`, preuves lexicales. v2 (commentaire du Responsable de la plateforme sur HOM-369) : domaine `proxmox` distinct de `terraform` ; mots-clés retenus : Home Assistant, capteur, Zigbee, entité, scène, automatisation (`home_assistant`), VM, LXC, machine virtuelle (`proxmox`), Swarm, conteneur, stack (`docker`) ; `terraform` seulement sur Terraform ou tfvars.
- **Mesure v2** (32 demandes fictives étiquetées, jeu supprimé après la décision, étiquettes corrigées par le Responsable) : 15 `auto`, 17 renvois. Accord 19, **0 faux positif**, 12 demandes à domaine explicite renvoyées (abstention de Laya sur un texte court), 5 demandes sans domaine renvoyées à raison. La v1 (28 demandes) donnait 2 faux positifs sur les demandes à deux domaines ; la précédence les résout.
- La seule règle lexicale (mêmes termes, même ordre, sans Laya) donne 32 sur 32 : le gain de Laya est nul, son coût est l'abstention. Cette comparaison est circulaire (les termes viennent des étiquettes) : à confirmer sur des demandes réelles.
- **Écart avec les stages actuels** : `automatisation` seul route vers `home_assistant` ici ; `n8n-absolute-rule` et `domain-triage` le traitent comme ambigu (recherche MCP puis renvoi humain). Ces stages restent inchangés.

## Critères de décision

Non consigné à la rédaction.

## Décision

Laya n'est **pas retenu** pour le routage d'intention.

- Le contrat `intent-routing` v2, son jeu de demandes et ses tests sont supprimés du dépôt. Rien n'est branché au stage `laya-preselection`.
- `n8n-absolute-rule` et `domain-triage` restent inchangés.
- Suite possible, non décidée ici : porter la table de précédence ci-dessus (termes et ordre, `proxmox` inclus) dans un script déterministe, après décision sur `automatisation` seul.

## Conséquences

### Positives

- **POS-001** : aucune régression sur le routage.

### Négatives

- **NEG-001** : pas de gain mesuré.

## Alternatives étudiées

### ALT-001 - Ajouter une règle de conflit au moteur

**Raison du rejet** : la règle lexicale actuelle fait déjà ce travail sans modèle.

## Notes d'implémentation

Non consigné à la rédaction.

## Historique des amendements

- 2026-12-16 : le lien vers `n8n-absolute-rule` (supprimé par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md)) est retiré ; `domain-triage` vise sa fiche actuelle, en Idéation. Sans changement de décision (HOM-508).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : rubriques « Critères de décision », « Notes d'implémentation » ajoutées avec la mention « Non consigné à la rédaction ».

## Références

- **REF-001** : HOM-369, analyse HOM-348
- **REF-002** : [ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md), [ADR-0072](0072-stage-unique-de-preselection-laya.md)
- **REF-003** : `n8n-absolute-rule` (stage supprimé, [ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md)), [`domain-triage`](../homelab/common/stages/ideation/domain-triage.md)
