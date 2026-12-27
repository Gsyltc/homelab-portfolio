---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0003"
superseded_by: ""
---

# Scope proposé par classification Laya, avec plancher

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : `scope-definition` (Steps 1 et 2) détecte le scope en prose, par les mots-clés `keywords` des fichiers `core/scopes/*.md`, puis départage par l'ordre `security-patch > enterprise > infra > feature > mvp > poc > express > standard` ([ADR-0003](0003-scopes-et-axes-depth-verification.md), « Auto-détection »).
- **Problème** : la présence d'un mot-clé ne mesure ni l'intention ni la confiance. Un correctif de sécurité décrit comme « correction rapide » peut être proposé en `express`, ou un prototype de durcissement en `poc`, ce qui allège la revue d'une surface de sécurité.
- **Problème** : le garde-fou « auto-détection = plancher » (R8 d'ADR-0003) n'est vérifié par rien : aucune trace ne distingue le scope proposé du scope retenu, ni un choix humain moins contrôlé que la proposition.
- **Technique** : l'identité des scopes est en données ([ADR-0010](0010-scopes-fichiers-par-scope-et-axes-review-cap.md)) ; l'ordre de priorité, le défaut et les énumérations ordonnées des axes sont dans `scope_schema` de `core/common/stage-lint.json`, contrôlés par la règle `schema-scopes`.
- **Technique** : le verdict d'impact structurant est déjà calculé en Ideation par un script sur contrat Laya `tous_les_oui`, avec plancher, empreinte, `lire` fail-closed et référence humaine obligatoire ([ADR-0139](0139-verdict-d-impact-structurant-calcule-par-contrat-laya.md)).
- **Tension** : proposer le scope le plus juste ⇄ coût d'erreur asymétrique (un scope trop léger allège les contrôles, un scope trop lourd coûte du temps).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Scope proposé reproductible et auditable, identique quel que soit l'agent | must |
| CRI-002 | Un doute ou une évaluation impossible ne peut que monter le contrôle | must |
| CRI-003 | `poc` et `express` proposés seulement sur un résultat sûr | must |
| CRI-004 | Ordre, défaut et axes lus dans les données existantes (`scope_schema`, `core/scopes/*.md`), jamais recopiés | must |
| CRI-005 | Scope retenu tracé avec la référence du commentaire de l'humain ; choix sous le plancher signalé | should |
| CRI-006 | Aucun stage, gate, agent ni artefact déclaré ajouté ; mécanisme Laya existant réutilisé | should |

## Décision

Le scope proposé est **calculé** par un script `core` qui combine un contrat Laya et les mots-clés des fichiers de scope, avec un plancher. L'humain confirme toujours le scope au gate léger d'Ideation.

1. **Contrat** : `core/scripts/scope/detection-scope.questions.json`, règle `tous_les_oui`, clé `scopes`, `min_confidence` 0,9, `model: multilingual`, sans champ `preuve`. Une question par scope non défaut ; `standard` n'a pas de question (défaut) :

   | Scope | Question |
   | --- | --- |
   | `security-patch` | La demande vise-t-elle à corriger une vulnérabilité, une faille ou une non-conformité de sécurité, ou à durcir un système existant ? |
   | `enterprise` | La demande est-elle un chantier structurant à fort impact, ou porte-t-elle un enjeu de conformité réglementaire (Loi 25, LPRPDE, RGPD, PCI DSS) ? |
   | `infra` | La demande porte-t-elle principalement sur l'infrastructure ou la plateforme (cloud, réseau, serveurs, administration Windows, migration, déploiement) ? |
   | `feature` | La demande ajoute-t-elle ou fait-elle évoluer une fonctionnalité d'un système existant ? |
   | `mvp` | La demande vise-t-elle un produit minimum viable, limité au cœur de valeur ? |
   | `poc` | La demande est-elle une preuve de concept ou un prototype jetable, explicitement non destiné à la production ? |
   | `express` | La demande est-elle un petit changement clair, localisé et à faible risque, sans déploiement ni action sur un environnement ? |

2. **Signal des mots-clés** : `keywords` de chaque fichier de scope, comparés sans casse ni accents, en mot entier. Un scope signalé par un mot-clé et non confirmé par un « oui » de Laya devient un **doute**. Un mot-clé seul ne produit jamais de « oui ».
3. **Règle**, calculée par le script, jamais par un agent :
   1. **Candidat** : le « oui » de plus haute priorité (`scope_schema.priority`) ; sans « oui », `scope_schema.default` (`standard`). Les autres « oui » sont listés dans `candidats`.
   2. **Ordre de contrôle** : deux scopes se comparent sur `verification`, puis `depth`, puis `review_cap` (présent = moins contrôlé), selon l'ordre des énumérations de `scope_schema.enums`.
   3. **Plancher** : un scope en doute, plus prioritaire que le candidat et au moins aussi contrôlé, devient le scope proposé, `a_confirmer`. Un doute sur un scope moins contrôlé est seulement listé.
   4. **Allègement** : un scope moins contrôlé que `standard` (`poc`, `express` aujourd'hui) n'est proposé que sur un « oui » sûr, sans aucun doute ni source tronquée. Sinon : `standard`, `a_confirmer`, motif `allegement_incertain:<scope>`.
   5. **Non évalué** (service indisponible, échec fermé, source absente) : mots-clés seuls, traités comme des doutes, mêmes règles ; toujours `a_confirmer`, motif `non_evalue:<cause>` ; jamais un scope moins contrôlé que `standard`.

   | Résultat | Scope proposé | `a_confirmer` |
   | --- | --- | --- |
   | « oui » sûrs, aucun doute plus prioritaire et au moins aussi contrôlé | candidat | non |
   | doute plus prioritaire et au moins aussi contrôlé | scope en doute | oui |
   | candidat moins contrôlé que `standard`, avec un doute ou une source tronquée | `standard` | oui |
   | aucun « oui », aucun doute | `standard` | non |
   | non évalué | règles sur les mots-clés, plancher `standard` | oui |

4. **Script** : `core/scripts/scope_detection.py`, sous-commandes `evaluer`, `retenir` et `lire`. Sortie `<projet>/.a-valider/<issue>/verdict_scope.json` : scope proposé, axes lus dans son fichier, motif, `evalue`, `a_confirmer`, `oui`, `doutes`, `mots_cles` (noms de scopes, jamais d'extrait), `candidats`, contrat (id, version, seuil), service, sources décrites, historique, empreinte.
5. **Retenue humaine** : `retenir --scope <S> --reference <commentaire de l'humain>` trace le Keep ou le Modify du gate et fixe `scope_retenu`. Un scope retenu moins contrôlé que le scope proposé, ou qui quitte `security-patch` / `enterprise`, porte `sous_plancher: true` (R3 d'ADR-0003). `retenir` ne s'invoque que sur le commentaire réel de l'humain, jamais sur une référence choisie par l'agent ; le coordinateur vérifie l'auteur. Les entrées humaines de l'historique ne sont jamais évincées.
6. **Lecture** : `lire` rend le scope en vigueur (`scope_retenu`, sinon le scope proposé avec `a_confirmer`). Fichier absent, refusé, illisible ou modifié (empreinte) : code 1, et aucun scope n'est en vigueur ; l'Ideation ne passe pas le gate léger sans nouvelle évaluation.
7. **Relance** : `evaluer` sur un fichier existant ne change jamais un `scope_retenu` ; le scope proposé ne peut que monter dans l'ordre de contrôle.
8. **Ideation** : `scope-definition` (Steps 1 et 2) lance `evaluer` sur l'intention capturée, puis arrête le service. `intent-scope-approval` présente le scope proposé, ses axes, le motif, les candidats et les doutes ; `a_confirmer` est présenté comme « à confirmer » ; Keep ou Modify ⇒ `retenir`.
9. **Sécurité des entrées** : intention traitée comme donnée non fiable, lectures confinées au projet, sans lien symbolique, taille bornée, aucun extrait en sortie ; écriture par fichier temporaire `mkstemp`.

Hors périmètre : la vérification mécanique des overrides Depth / vérification et le refus par lint d'un re-scoping descendant sans trace (T5.4). Invariants inchangés : confirmation explicite du scope avant démarrage, garde-fous R1 à R8, plancher OWASP / STRIDE, matrice stage × scope.

## Conséquences

### Positives

- **POS-001** : scope proposé reproductible et auditable (contrat versionné, motif, candidats, doutes, journal Laya).
- **POS-002** : un mot-clé ambigu ne peut plus alléger le contrôle : il ne produit qu'un doute, et un doute ne fait que monter.
- **POS-003** : le scope retenu et l'écart au plancher sont tracés avec la référence humaine, base du contrôle de T5.4.
- **POS-004** : aucune nouvelle donnée de scope : ordre, défaut et axes viennent du schéma contrôlé et des fichiers de scope.

### Négatives

- **NEG-001** : plus de `standard` à confirmer à la place de `poc` / `express`.
  - Mitigation : voulu ; l'humain retient le scope léger au gate en une réponse, tracée.
- **NEG-002** : service Laya indisponible ⇒ proposition sur mots-clés seuls, toujours à confirmer.
  - Mitigation : motif `non_evalue:<cause>` explicite ; jamais d'allègement dans ce mode.
- **NEG-003** : un second contrat Laya en Ideation (7 questions), en plus du verdict structurant.
  - Mitigation : service démarré une fois pour le stage, arrêté aussitôt après.
- **NEG-004** : `retenir` ne vérifie que la forme de la référence ; un agent qui a les droits du fichier peut forger une retenue.
  - Mitigation : le coordinateur vérifie l'auteur du commentaire ; `sous_plancher` et la référence sont affichés à chaque gate.
- **NEG-005** : seuil 0,9 non calibré pour cette classification.
  - Mitigation : passages journalisés, calibration différée sur le journal.

## Alternatives étudiées

### ALT-001 - Statu quo : mots-clés et ordre appliqués en prose

Référence de la comparaison.

**Raison du rejet** : aucune confiance mesurée ; un mot-clé ambigu peut alléger le contrôle ; plancher non vérifié.

### ALT-002 - Scoring déterministe des mots-clés seul

Pondération des mots-clés par scope, sans Laya.

**Raison du rejet** : reproductible hors ligne, mais la confiance reste celle d'un mot-clé ; l'intention n'est pas mesurée.

### ALT-003 - Contrat Laya `premier_oui` dans l'ordre de priorité

Les questions suivent l'ordre de priorité ; le premier « oui » donne le scope, un doute avant lui renvoie à l'humain.

**Raison du rejet** : l'ordre est recopié dans le contrat (deuxième source) ; les « oui » suivants sont perdus ; un doute sur un scope plus léger bloque inutilement.

### ALT-004 - Scope léger proposé tel quel, à confirmer

Sur un résultat incertain, `poc` ou `express` est proposé, signalé à confirmer.

**Raison du rejet** : la proposition par défaut est l'allègement ; un Keep distrait l'applique.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | +1 | +2 | +2 | +3 |
| CRI-003 | 3 | 0 | 0 | +1 | −1 | +3 |
| CRI-004 | 3 | 0 | +3 | −2 | +3 | +3 |
| CRI-005 | 2 | 0 | +2 | +2 | +2 | +2 |
| CRI-006 | 1 | 0 | +1 | +1 | +1 | +1 |
| **Total** | | **0** | **+10** | **+7** | **+10** | **+15** |

## Notes d'implémentation

- **IMP-001** : contrat `core/scripts/scope/detection-scope.questions.json` (sept questions de la décision 1, `intitules` par scope, sans `preuve`). Un test vérifie que les questions couvrent exactement les scopes de `scope_schema.priority` hors défaut, et que chaque nom correspond à un fichier `core/scopes/<name>.md`.
- **IMP-002** : script `core/scripts/scope_detection.py` (`evaluer --projet P --issue I --demande F [--laya-dir L] [--delai 180] [--limite 12000]`, `retenir --scope S --reference R`, `lire`) sur le modèle de `structural_impact.py` : fonctions partagées de `security_impact.py`, `sensorlib.review`, journal `--decision detection-scope`, écriture `mkstemp`, empreinte, historique borné. Lecture des fichiers de scope et de `scope_schema` à chaque appel.
- **IMP-003** : tests `core/scripts/tests/test_scope_detection.py` sur faux scripts Laya : un « oui », plusieurs « oui » (priorité), doute plus prioritaire, doute moins contrôlé, mot-clé seul, `express` sûr, `express` avec doute, source tronquée, service indisponible, échec fermé, source absente, relance monotone, `retenir` (référence absente refusée, `sous_plancher`), `lire` (absent, modifié), lecture confinée, lien symbolique refusé.
- **IMP-004** : `scope-definition` Steps 1 et 2 : dépôt de l'intention dans `.a-valider/<issue>/` (partagé avec le Step 3), lancement d'`evaluer`, présentation ; prose de détection retirée. L'arrêt du service reste après le Step 3.
- **IMP-005** : `intent-scope-approval` Step 1 (ligne 2) et Step 2 : scope proposé, axes, motif, candidats, doutes ; Keep ou Modify ⇒ `retenir --reference` sur le commentaire réel de l'humain ; `sous_plancher` présenté.
- **IMP-006** : `scopes-and-axes.md` (« Auto-détection & désambiguïsation ») : renvoi au script, énoncé du plancher, ordre conservé comme vue contrôlée ; `core/scopes/README.md` : `keywords` = signal ; `governance-security.md` : plancher porté par le script.
- **IMP-007** : amendement daté d'ADR-0003 (partie « Auto-détection » remplacée par la présente ADR) ; `adr_index.py add 0140`, `valider 0003`, `check` ; entrées `CHANGELOG` et `CONTRIBUTING`.
- **IMP-008** : contrôles avant livraison : `workflow_check.py core`, `stage_lint`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, deux revues indépendantes (cohérence, sécurité).

## Historique des amendements

## Références

- **REF-001** : [ADR-0003 - Scopes et axes Depth / vérification des livrables](0003-scopes-et-axes-depth-verification.md) — remplace
- **REF-002** : [ADR-0010 - Scopes : un fichier par scope + axe « vérification » mappé sur `review_cap`](0010-scopes-fichiers-par-scope-et-axes-review-cap.md) — dépend de
- **REF-003** : [ADR-0139 - Verdict d'impact structurant calculé par contrat Laya](0139-verdict-d-impact-structurant-calcule-par-contrat-laya.md) — dépend de
- **REF-004** : [ADR-0125 - Éligibilité CDAE-IA calculée par Laya en Initialization](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md) — dépend de
