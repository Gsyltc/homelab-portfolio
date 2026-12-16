---
auteurs: Mika (agent), sur demande de Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-11"
supersedes: ""
superseded_by: ""
---

# Stage unique de pré-sélection Laya en Phase 0

## Status

Accepted

## Date de création

2026-12-11

## Contexte

- **Problème** : Laya pré-sélectionne quatre décisions (authentification, base de données, criticité Uptime Kuma, groupe Authentik) dans quatre stages `*-laya`. Chaque stage charge la skill, attend le service, appelle le contrat, consigne et journalise : mêmes étapes répétées quatre fois, quatre tours d'agent, une chaîne sérielle de dépendances entre stages sans lien entre eux.
- **Technique** : le canal ombre (stages `*-shadow`, `compare.py`, préfixe `[CANAL OMBRE]`) et les règles parallèles sont déjà retirés ([ADR-0060](0060-preselection-laya-authentification-obligatoire.md) et [ADR-0061](0061-preselection-laya-base-de-donnees-obligatoire.md) remplacent [ADR-0055](0055-canal-ombre-laya-preselection-advisory-parallele.md) et [ADR-0056](0056-canal-ombre-laya-preselection-base-de-donnees.md)). Le moteur de mesure est générique dans la skill ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)). Reste la mise en forme des quatre stages.
- **Organisation / humain** : le responsable de la plateforme veut Laya comme méthode standard, avec le moins de tours et de contexte possible, sans perdre la validation humaine au gate léger.
- **Tension** : une exécution unique ⇄ une règle de mise en forme (alternatives, options, applicabilité) déplacée du texte des stages vers un script.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune valeur implicite : doute, abstention et échec renvoient à l'humain | must |
| CRI-002 | Règle de chaque décision dans son contrat seulement | must |
| CRI-003 | Une seule exécution, pages lues une fois | should |
| CRI-004 | Workflow indépendant du code de la skill (appel en ligne de commande) | should |
| CRI-005 | Résultat vérifié par le sensor `initial-proposal` | should |

## Décision

Un stage unique `laya-preselection` en Phase 0 remplace `auth-preselection-laya`, `database-preselection-laya`, `kuma-level-preselection-laya` et `main-group-preselection-laya`.

- **Script** `homelab/scripts/laya_preselection.py` : démarre le service une fois, lit le manifeste des pages une fois, mesure chaque contrat avec les scripts de la skill (ligne de commande), journalise les passages, écrit les sections `auth`, `database`, `kuma`, `main_group` et `groupe_additionnel` de `preselection.json`.
- **Abstention** : ligne de décision sans proposition (`options`, toutes les valeurs du contrat, aucune `recommande`). Valeur hors contrat, échec du canal, page absente : même traitement.
- **Mode dégradé** : service indisponible après le délai d'attente (180 s) : `options` pour toutes les décisions applicables, motif `mode_degrade`, tracé sur l'issue. Le workflow continue, l'humain tranche au gate léger.
- **Applicabilité** : `main_group` seulement en Docker Swarm avec `forwardauth` ou `oidc` possible ; `groupe_additionnel` seulement si `oidc` est possible.
- **Chaîne de stages** : `laya-preselection` et `network-preselection` ne dépendent plus que de `deployment-target-preselection` ; ils s'exécutent indépendamment.
- **Sources uniques** : les tables des niveaux Uptime Kuma et des groupes Authentik restent dans le stage, section « Référentiel » : les agents lisent les stages, pas les README (les tests de contrat les lisent). Les README des décisions renvoient au stage.
- **Inchangé** : contrats, seuils, gardes de preuve, règles et valeurs ; verdict humain (`intent-scope-approval`) ; arrêt du service à l'acceptation du gate ; invariant `RULE-GL-011`.

## Conséquences

### Positives

- **POS-001** : un tour d'agent et un chargement de la skill au lieu de quatre.
- **POS-002** : mise en forme déterministe et testée (34 tests, dont un passage avec le vrai moteur de la skill sur un faux serveur), contrôlée par le sensor `initial-proposal`.
- **POS-003** : mode dégradé explicite au lieu de quatre attentes successives.

### Négatives

- **NEG-001** : le script décide de la forme de la section (alternatives, options, applicabilité). Une erreur peut présenter une valeur à tort. Atténuation : le script ne choisit jamais une valeur, il ne reprend que la décision du contrat ; l'humain valide chaque ligne.
- **NEG-002** : `alternatives` de l'authentification et de la base viennent des autres réponses « oui » de Laya, plus de l'appréciation du Tech Lead sur la documentation. Moins de choix proposés dans certains cas.
- **NEG-003** : l'invariant de sélection d'authentification (`RULE-GL-011`) traverse maintenant le script. Revue de l'Architecte de sécurité Homelab faite le 2026-12-11 (verdict OK) : `saml` et `ldap` ne sont jamais recommandés (absents des valeurs possibles), doute et indisponibilité donnent `options`. `auth` n'est sans objet que pour `infra-terraform` (toute autre raison est refusée, rien n'est écrit).

## Alternatives étudiées

### ALT-001 - Conserver quatre stages

**Raison du rejet** : étapes dupliquées, quatre tours, dépendances sérielles artificielles.

### ALT-002 - Orchestration dans la skill

La skill porte une commande qui lit un manifeste de décisions et écrit `preselection.json`.

**Raison du rejet** : le format de `preselection.json`, l'applicabilité et le nom des sections sont propres au workflow Homelab ; la skill reste sans connaissance d'un workflow ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)).

### ALT-003 - Un seul stage, mise en forme par l'agent

**Raison du rejet** : la forme des sections dépendrait de l'agent ; le script la rend identique et testable.

## Notes d'implémentation

- **IMP-001** : stage [`preselection`](../homelab/common/stages/cadrage/preselection.md) (ex-`laya-preselection`) ; script `homelab/scripts/laya_preselection.py` ; tests `homelab/scripts/tests/test_laya_preselection.py`.
- **IMP-002** : stages supprimés ; références mises à jour (`conductor`, `intent-capture`, `intent-scope-approval`, `network-preselection`, sensor `initial-proposal`, README des décisions).
- **IMP-003** : toute modification de contrat, de seuil, de garde de preuve ou de règle de mise en forme du script reste soumise à l'[ADR-0063](0063-garde-de-preuve-et-boucle-de-scoring-laya.md).

## Références

- **REF-001** : [ADR-0060](0060-preselection-laya-authentification-obligatoire.md), [ADR-0061](0061-preselection-laya-base-de-donnees-obligatoire.md)
- **REF-002** : [ADR-0069](0069-preselection-laya-criticite-uptime-kuma.md), [ADR-0070](0070-preselection-laya-groupe-authentik-et-groupe-secondaire.md)
- **REF-003** : [ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md), [ADR-0065](0065-regle-authentification-laya-v6.md)

## Historique des amendements

- 2026-12-11 : revue de l'Architecte de sécurité Homelab, premier verdict `NEEDS_CHANGES` (`--sans-objet auth=<raison libre>` retirait la règle d'authentification pour tout scope). Correctif : `auth` sans objet limité à `infra-terraform`, tests de rejet ajoutés. Second verdict `OK` ; `RULE-GL-011` inchangé. Décision acceptée.
- 2026-12-16 : le lien d'IMP-001 vise la fiche `preselection` (Cadrage, [ADR-0083](0083-preselections-en-cadrage.md)). Sans changement de décision (HOM-508).
