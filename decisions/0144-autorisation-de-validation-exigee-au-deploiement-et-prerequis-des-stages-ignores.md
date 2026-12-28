---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Autorisation de Validation exigée au Déploiement et prérequis des stages ignorés

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : `version-key-write` écrit une clé Vault en ne déclarant que la version validée au Cadrage, alors que l'[ADR-0111](0111-version-image-placeholder-et-ecriture-cle-version.md) s'appuie aussi sur la validation des livrables.
- **Problème** : le protocole exige tous les `requires_stage` sans dire ce que vaut un stage dont la condition est fausse. Lu à la lettre, il arrête des parcours valides.
- **Technique** : le contrôle `deploiement-autorisation` accepte n'importe quel artefact obligatoire, y compris un artefact sans accord humain de Validation.
- **Technique** : la règle `gate-artefact` de `stage_lint.py` existe mais n'est pas activée pour `homelab`.
- **Métier** : aucune action réelle sans accord humain, et aucune question ajoutée.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque action du Déploiement déclare l'accord humain dont elle dépend | must (3) |
| CRI-002 | Un parcours valide n'est jamais arrêté par un stage ignoré | must (3) |
| CRI-003 | Une régression est détectée par un contrôle automatique | should (2) |
| CRI-004 | Aucune sollicitation humaine en plus | must (3) |

## Décision

- `version-key-write` consomme `validation_humaine_explicite` (`required: true`) et requiert `human-granular-validation`.
- Un stage `execution: CONDITIONAL` dont la `condition` est fausse compte comme satisfait pour `requires_stage`, motif consigné. Cette règle ne lève jamais un artefact obligatoire (`required: true` ou `required_on`), et ne vaut ni pour un stage `ALWAYS`, ni pour un stage en échec.
- `closure` consomme `adr_service` en facultatif : l'ADR de service n'existe que sur un ajout ou un retrait.
- Nouvelle règle facultative `autorisation-validation` : chaque stage de Déploiement consomme, en obligatoire ou par voie, un artefact produit en Validation. `rules-capitalization` est exclu, il suit la clôture.
- `homelab` active `autorisation-validation` et `gate-artefact`.

Justification : l'accord existe déjà sur tous les parcours concernés, il suffit de le déclarer et de le contrôler.

## Conséquences

### Positives

- **POS-001** : l'écriture de la clé de version est refusée sans validation des livrables.
- **POS-002** : le retrait d'une autorisation au Déploiement fait échouer le contrôle.
- **POS-003** : les parcours sans ajout ni retrait de service ne sont plus bloqués par l'ADR de service absente.

### Négatives

- **NEG-001** : la `condition` d'un stage reste un texte, qu'aucun contrôle n'évalue.
  - Mitigation : consigner le motif de chaque stage ignoré.
- **NEG-002** : la règle contrôle la présence d'un artefact de Validation, pas qu'il autorise l'action précise.
  - Mitigation : la clôture compare chaque action exécutée à son autorisation.

## Alternatives étudiées

### ALT-001 - Garder le Cadrage comme seul accord de la clé de version

Écrire l'exception dans le protocole et la tolérer dans le contrôle.

**Raison du rejet** : le graphe ne montre pas la validation des livrables dont l'écriture dépend.

### ALT-002 - Déplacer les prérequis conditionnels dans des voies

Exprimer chaque stage conditionnel par `requires_stage_any_of`.

**Raison du rejet** : une voie est choisie par le parcours, pas par la condition d'un stage ; un parcours valide dont la condition diffère resterait arrêté (CRI-002).

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 3 | 0 | 0 | 0 |
| **Total** | | **0** | **−5** | **−3** |

## Notes d'implémentation

- **IMP-001** : `version-key-write` (front-matter, Objectif, Step 1) et `closure` (front-matter `adr_service`, § 1.2).
- **IMP-002** : `stage-protocol` § Entrée et `stage-definition` (stage ignoré, contrôle, frontières consommatrices).
- **IMP-003** : `scripts/stage_lint.py`, `homelab/common/stage-lint.json`, tests.
- **IMP-004** : ajouter une entrée à l'historique des amendements de l'ADR-0111.
- **IMP-005** : `CHANGELOG.md` ; `workflow_check.py homelab` sans bloquant.

## Historique des amendements

- `2026-12-28` — Précisé par [ADR-0157](0157-adr-de-service-apres-les-decisions-de-cadrage.md) : l'ADR de service existe aussi sur un remplacement et sur une modification qui change une décision de cadrage.

## Références

- **REF-001** : [ADR-0098 - Voies exclusives](0098-voies-exclusives-requires-stage-any-of.md) — complète
- **REF-002** : [ADR-0111 - Version d'image et clé de version](0111-version-image-placeholder-et-ecriture-cle-version.md) — dépend de
- **REF-003** : [ADR-0135 - ADR de suivi des services](0135-adr-de-suivi-des-services-et-stacks-homelab.md) — dépend de
- **REF-004** : [ADR-0110 - Domaine à arbitrer](0110-domaine-a-arbitrer-deux-presentations-dans-un-seul-gate-leger.md) — dépend de
