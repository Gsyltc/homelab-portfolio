---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Verrou de stack posé dès l'Initialisation

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : `concurrency-lock-read` lit le verrou `active_step` mais ne le pose pas. La pose a lieu à la délégation, en Production. Rien ne protège la stack pendant l'Idéation et le Cadrage : deux demandes sur la même stack peuvent avancer en parallèle jusqu'à la délégation.
- **Technique** : le verrou est une clé de metadata d'issue, par artefact ([ADR-0039](0039-alignement-flux-a2a-new-stack-homelab.md)). Poser un verrou modifie l'état.
- **Organisation / humain** : décision Q15 du Responsable de la plateforme.
- **Tension** : protéger la stack tôt ⇄ un verrou posé tôt peut rester pris si l'issue est abandonnée.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un seul traitement actif par artefact (invariant inchangé) | must |
| CRI-002 | Deux artefacts disjoints (compose, `.tfvars`) progressent en parallèle | must |
| CRI-003 | Aucun verrou orphelin après abandon ou annulation | must |
| CRI-004 | Aucune question à l'humain en Initialisation | should |

## Décision

1. **Pose en Initialisation.** Le verrou de la stack visée est posé après `stack-detection`, avant tout cadrage. C'est une exception autorisée au rôle d'observation ([ADR-0078](0078-roles-de-phase-observer-quoi-comment.md)).
   - La clé est construite seulement à partir d'un nom de stack validé par `stack-detection` (existence vérifiée), jamais d'un texte libre de la demande. Pour une nouvelle stack, le nom passe la validation de nom habituelle.
   - Une demande n8n ou Home Assistant explicite ne pose aucun verrou de stack : elle est déléguée avant.
2. **Stack déjà occupée** : la demande est mise en file avec un commentaire « en attente », reprise à la libération. Aucune question.
3. **Affinage par artefact** : à la délégation, le verrou de stack est remplacé par une clé par artefact (compose, `.tfvars`). Les artefacts disjoints restent parallèles.
4. **Libération** : au retour contrôlé de chaque artefact, puis à la clôture. Une issue annulée ou abandonnée libère aussi son verrou. L'humain peut libérer un verrou à la main ; la libération est tracée sur l'issue.

Inchangé : lecture par artefact, sérialisation d'un même artefact, aucun livrable concurrent divergent.

## Conséquences

### Positives

- **POS-001** : la stack est protégée dès l'ouverture, pas seulement en Production.
- **POS-002** : deux demandes concurrentes sont détectées avant tout travail d'Idéation.

### Négatives

- **NEG-001** : une issue bloquée longtemps garde la stack verrouillée plus longtemps qu'avant. Atténuation : la libération sur annulation ou abandon, et l'humain peut libérer le verrou.
- **NEG-002** : une demande de pure lecture est aussi mise en file ; le verrou n'est pas modulé par le scope.

## Alternatives étudiées

### ALT-001 - Poser à la délégation (état actuel)

**Raison du rejet** : aucune protection pendant les deux phases d'échange avec l'humain.

### ALT-002 - Poser à la fin de l'Idéation

**Raison du rejet** : la file d'attente apparaîtrait après le gate léger et le travail de périmètre.

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0017](0017-passage-5-phases-et-mode-autonomie-homelab.md), « lecture du verrou de concurrence par stack » (étape 0.2) par une pose ; et précise [ADR-0039](0039-alignement-flux-a2a-new-stack-homelab.md) : le verrou par artefact (requalification validée) se pose à la délégation, en affinant le verrou de stack. Le reste de l'ADR-0039 est inchangé.
- **IMP-002** : mécanisme de metadata dans `homelab/common/protocols/plateforme.md` ; règle dans `governance-security.md`.
- **IMP-003** : revue de l'Architecte de sécurité Homelab (invariant « un seul traitement par artefact »).

## Historique des amendements

- 2026-12-12 : revue de l'Architecte de sécurité Homelab. Premier avis `NEEDS_CHANGES` : clé de verrou issue d'un nom de stack validé, jamais d'un texte libre ; libération manuelle tracée. Correctifs inscrits ; second avis `OK`.
- 2026-12-12 : `RULE-GL-004` (couche `global`) passe de « bloquée et remontée à l'humain » à « mise en file, consignée sur l'issue, sans question ». Ce changement est soumis au contrôle à l'admission SEC-2 de l'Architecte de sécurité Homelab. L'attente reste visible sur l'issue ; l'humain peut libérer le verrou à la main (§ Cycle de vie de `governance-security.md`).

## Références

- **REF-001** : [ADR-0017 - Passage à 5 phases](0017-passage-5-phases-et-mode-autonomie-homelab.md)
- **REF-002** : [ADR-0039 - Alignement du flux new-stack](0039-alignement-flux-a2a-new-stack-homelab.md)
- **REF-003** : [ADR-0078 - Rôles de phase](0078-roles-de-phase-observer-quoi-comment.md)
