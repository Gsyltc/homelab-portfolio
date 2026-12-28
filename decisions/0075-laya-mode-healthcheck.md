---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: "Sylvain Goubaud (refus)"
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Forme du healthcheck : Laya refusé

## Status

Rejected

## Date de création

2026-12-11

## Contexte

- **Problème** : un healthcheck `curl` ou `wget` échoue sur une image sans shell ou sans ces binaires ; l'absence est relevée en revue QA (HOM-334).
- **Contrat essayé** : `healthcheck-mode` v1, supprimé du dépôt après le refus. Trois questions ordonnées : `image_sans_shell` → `cmd_sans_shell`, `commande_sante_integree` → `cmd_integre`, `endpoint_sante_http` → `http`. Règle `premier_oui`, aucun « oui » : `humain`.
- **Mesure** (49 stacks) : 5 `auto`, 44 renvois. **Aucune référence** : les pages du corpus (authentification, base de données) ne traitent pas du healthcheck ; les étiquettes `etiquettes-healthcheck.json` n'existent pas. Témoins renvoyés.
- La mesure n'a pas permis de promouvoir ; le refus est une décision du responsable.

## Critères de décision

Non consigné à la rédaction.

## Décision

Laya est **refusé** pour la forme du healthcheck, par Sylvain Goubaud.

- Le contrat `healthcheck-mode`, ses tests et son entrée dans le harnais d'évaluation sont supprimés du dépôt.
- La règle QA actuelle (healthcheck obligatoire, skill `docker-composer`) reste la source unique.

## Conséquences

### Positives

- **POS-001** : aucune décision en production, aucun fichier à maintenir.

### Négatives

- **NEG-001** : la forme du healthcheck reste choisie par le Tech Lead.

## Alternatives étudiées

### ALT-001 - Étiqueter une trentaine de stacks puis réévaluer

**Raison du rejet** : refus du responsable.

### ALT-002 - Évaluer sur les healthchecks déployés

**Raison du rejet** : ils décrivent le choix de l'auteur du compose, pas ce que la documentation permet.

## Notes d'implémentation

Non consigné à la rédaction.

## Historique des amendements

- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : rubriques « Critères de décision », « Notes d'implémentation » ajoutées avec la mention « Non consigné à la rédaction ».

## Références

- **REF-001** : HOM-369, analyse HOM-348
- **REF-002** : [ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md), [ADR-0072](0072-stage-unique-de-preselection-laya.md)
