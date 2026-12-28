---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: "Sylvain Goubaud (refus)"
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Type de volume NFS : Laya refusé

## Status

Rejected

## Date de création

2026-12-11

## Contexte

- **Problème** : `nfs_path` dépend du type de volume (`services` pour la configuration, `databases` pour les données, [`environnement-homelab`](../homelab/common/protocols/environnement-homelab.md)).
- **Contrat essayé** : `volume-need` v1, supprimé du dépôt après le refus. Trois questions (`donnees_persistantes` → `databases`, `configuration_persistante` → `services`, `sans_etat` → `aucun`), règle `premier_oui`, preuves lexicales.
- **Mesure** (49 stacks) : 27 `auto`, 22 renvois. Sur 26 références (type NFS déployé) : 5 d'accord, **11 faux positifs** (`databases` proposé pour 10 stacks déployées en `services`), 10 renvois.
- Cause : la documentation d'une application décrit ses répertoires, pas la convention de rangement du Homelab. Un même logiciel stocke données et configuration.

## Critères de décision

Non consigné à la rédaction.

## Décision

Laya est **refusé** pour le type de volume NFS, par Sylvain Goubaud.

- Le contrat `volume-need`, ses tests et son entrée dans le harnais d'évaluation sont supprimés du dépôt.
- Le type de volume reste une règle de la skill `docker-composer` et de `environnement-homelab`, appliquée par le Tech Lead.

## Conséquences

### Positives

- **POS-001** : aucun risque de mauvaise pré-sélection en production.

### Négatives

- **NEG-001** : le besoin de volume reste lu à la main.

## Alternatives étudiées

### ALT-001 - Resserrer les preuves

**Raison du rejet** : le désaccord est de sens (données ou configuration), pas de formulation.

## Notes d'implémentation

Non consigné à la rédaction.

## Historique des amendements

- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : rubriques « Critères de décision », « Notes d'implémentation » ajoutées avec la mention « Non consigné à la rédaction ».

## Références

- **REF-001** : HOM-369, analyse HOM-348
- **REF-002** : [ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md), [ADR-0072](0072-stage-unique-de-preselection-laya.md)
