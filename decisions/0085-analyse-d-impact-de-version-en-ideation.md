---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire avant promotion)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Analyse d'impact de version en Idéation, sans gate propre

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : `version-impact-analysis` est en Initialisation ([ADR-0076](0076-laya-impact-de-version.md)) alors que sa condition (scope `service-version-update`) n'est connue qu'après `scope-detection`, en Idéation. L'Initialisation décide aussi du halt (issue `blocked`, alerte), ce que son rôle d'observation exclut ([ADR-0078](0078-roles-de-phase-observer-quoi-comment.md)).
- **Technique** : l'analyse est une faisabilité, donc du QUOI. Le halt est un invariant non abaissable (`RULE-GL-014`, SEC-1) : seul l'humain le lève, par une acceptation formelle dédiée, contrôlée par le sensor `version-impact-acceptance`.
- **Organisation / humain** : décision Q13 du Responsable de la plateforme : un seul gate léger par parcours ([ADR-0084](0084-gate-leger-unique-et-conditionnel.md)). Le parcours a déjà son gate léger unique ([ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)).
- **Tension** : analyse au bon endroit ⇄ aucun affaiblissement du halt.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Halt, acceptation dédiée et sensor inchangés (SEC-1, SG-3) | must |
| CRI-002 | Aucun choix ni halt en Initialisation ([ADR-0078](0078-roles-de-phase-observer-quoi-comment.md)) | must |
| CRI-003 | Pas de gate propre à l'analyse ([ADR-0084](0084-gate-leger-unique-et-conditionnel.md)) | should |
| CRI-004 | Analyse lancée seulement quand le scope est connu | should |

## Décision

1. **`version-impact-analysis` passe en Idéation**, après `scope-detection`, sans gate propre (`human_gate: none`). Il quitte l'Initialisation. L'Initialisation garde le fait de détection (`stack-detection` : type de service, stack existante).
2. **Le halt est un arrêt, pas un gate.** Il ne compte pas dans « un seul gate léger » et reste intégralement en vigueur :
   - une rupture, une version non stable, une migration, une variable d'environnement modifiée, ou un doute de Laya sur `rupture_declaree` passe l'issue en `blocked`, poste l'analyse et alerte l'humain ;
   - rien d'autre n'est engagé tant que l'issue est bloquée ;
   - seul l'humain débloque, par une acceptation formelle dédiée (auteur humain, postérieure au blocage, version et chaque enjeu nommés, trace citée sur l'issue) ;
   - Laya ne lève jamais un blocage ; un commentaire ordinaire, un Keep d'un autre gate ou le silence ne valent pas acceptation ;
   - le sensor `version-impact-acceptance` reste bloquant et la Validation ne démarre pas sans lui.
3. **Le gate léger unique reste celui de `version-update-application`** ([ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)). Il présente aussi l'enjeu accepté (version, enjeux, référence de l'acceptation). Il ne remplace pas l'acceptation dédiée du point 2.
4. **Le halt « service introuvable » d'une mise à jour de version**, qui dépend du scope, quitte aussi l'Initialisation : l'Initialisation consigne le constat, l'Idéation décide du halt.
5. **Inchangé** : contrat `version-impact` v4, preuve « breaking change », contrôles déterministes avant Laya, impact sécurité reporté vers `security-patch`, exception d'écriture Vault étroite.

## Conséquences

### Positives

- **POS-001** : l'analyse s'exécute quand le scope est connu, sans condition à évaluer en Initialisation.
- **POS-002** : aucun gate de plus : le parcours garde un seul gate léger.
- **POS-003** : l'invariant du halt n'est modifié dans aucune de ses conditions de déblocage.

### Négatives

- **NEG-001** : une demande de mise à jour devient bloquante un peu plus tard (après `intent-capture` et `scope-detection`). Aucune production n'a lieu avant.
- **NEG-002** : deux interactions humaines possibles sur le parcours en cas de halt (acceptation dédiée, puis gate léger de la Validation). Le gate léger ne vaut pas acceptation : fusionner les deux abaisserait [ADR-0076](0076-laya-impact-de-version.md) et exigerait un nouvel ADR et une nouvelle revue de sécurité.
- **NEG-003** : le texte de [ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) (« phase Idéation ») redevient exact alors que [ADR-0076](0076-laya-impact-de-version.md) disait l'inverse ; les deux restent à lire ensemble avec le présent ADR.

## Alternatives étudiées

### ALT-001 - Garder l'analyse en Initialisation

**Raison du rejet** : le halt y décide et bloque, ce que le rôle d'observation exclut ; la condition de scope y est inconnue.

### ALT-002 - Analyse en début de Validation

**Raison du rejet** : tout l'amont (Cadrage, Production) s'exécuterait avant de savoir si la mise à jour est faisable.

### ALT-003 - Fusionner l'acceptation du halt avec le gate léger

**Raison du rejet** : un Keep du gate ne nomme ni la version ni chaque enjeu ; la fusion abaisserait la condition de déblocage de [ADR-0076](0076-laya-impact-de-version.md) (SEC-1).

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0076](0076-laya-impact-de-version.md), « le **déplacer en Initialisation** : un seul stage [...] fait le check avant toute idéation (il quitte la phase Idéation décrite par l'[ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) [...]) » et IMP-001 (stage déplacé en Initialisation). Tout le reste d'ADR-0076 est inchangé : halt, déblocage, sensor, « Pas de halt par Laya », revue de sécurité, alternatives.
- **IMP-002** : [ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) n'est pas remplacé : sa décision 2 (stage en Idéation, `human_gate: none`) redevient exacte.
- **IMP-003** : `requires_stage` : `stack-detection` et `scope-detection` ; `consumes` : faits de détection et `scope_propose`. La mise en œuvre met à jour les renvois (fiche, scope, `scopes-and-axes`, sensor, README des contrats).
- **IMP-004** : revue de l'Architecte de sécurité Homelab : halt, acceptation dédiée, sensor bloquant, point 3 (le gate ne vaut pas acceptation).

## Historique des amendements

- 2026-12-12 : revue de l'Architecte de sécurité Homelab : halt, acceptation dédiée et sensor bloquant conformes ; séparation du halt et du gate léger approuvée ; halt « service introuvable » en Idéation approuvé. Décision acceptée par le Responsable de la plateforme.
- 2026-12-13 : le gate léger unique du point 3 est celui de `version-update-approval` ; `version-update-application` n'écrit que la clé de version ([ADR-0093](0093-parcours-version-approbation-et-application-scindees.md)).

## Références

- **REF-001** : [ADR-0076 - Conditions de la mise à jour de version](0076-laya-impact-de-version.md)
- **REF-002** : [ADR-0044 - Parcours `service-version-update`](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)
- **REF-003** : [ADR-0078 - Rôles de phase](0078-roles-de-phase-observer-quoi-comment.md)
- **REF-004** : [ADR-0084 - Gate léger unique et conditionnel](0084-gate-leger-unique-et-conditionnel.md)
