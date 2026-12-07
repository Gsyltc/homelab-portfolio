---
auteurs: Sylvain Goubaud
parties_prenantes: Architecte de sécurité Homelab
accepte_par: ""
accepte_le: ""
supersedes: "[ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md)"
superseded_by: ""
---

# Valeurs provisoires `to_change` des clés Vault et blocage du déploiement Kestra

## Status

Proposed

> En attente de la **revue de l'Architecte de sécurité Homelab** et de l'**acceptation humaine**. L'[ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md) n'est ni modifié ni complété : son champ `superseded_by` reste vide et son contenu fait foi pour l'historique (décision 1).

## Date de création

2026-12-06

## Contexte

L'ADR-0054 autorise l'écriture des seules clés `generable` et `variable` d'une nouvelle stack ; les clés `humain` ne sont **jamais** écrites. Sur HOM-334, cinq clés `humain` ont été créées avec la valeur provisoire `-` sur décision humaine, en contradiction avec l'ADR-0054 et la skill `homelab-vault-access`. La règle D27 a été renvoyée par la revue sécurité pour ce conflit d'ADR.

Décision humaine du 2026-12-06 (D29 = option A) :

- un **nouvel ADR supersède l'ADR-0054**, sans modifier ce dernier ;
- les clés de catégorie `humain` sont **autorisées à être écrites** par l'agent ;
- les valeurs **sensibles ou secrètes** sont `generable` : valeur générée par l'agent, préfixée `to_change`, écrite par l'agent ;
- tant que l'humain n'a pas confirmé la modification des valeurs, le **déploiement Kestra est refusé** — obligatoire, contrôlé par un sensor ;
- **contrôle final** : aucune valeur de clé de la stack ne contient `to_change`, sinon afficher le **nom** de la clé à l'humain en indiquant un blocage, **jamais la valeur**.

Compléments humains du 2026-12-06 (HOM-338) :

- une valeur inconnue et non déductible est demandée **durant l'Idéation**, dans une `décision` listant les valeurs à définir et les valeurs déduites à valider ;
- après correction humaine, le sensor est **relancé** ; confirmation humaine + sensor conforme **autorisent** le déploiement mais ne le **lancent** pas ;
- le **lancement** exige une approbation humaine explicite distincte ;
- un contrôle refuse aussi une valeur **vide** ou égale à `-` ;
- application au **prochain workflow**, jamais aux issues en cours ;
- mise à jour des `README` et application des règles de rédaction du workspace.

## Décision

1. **Supersession.** Le présent ADR supersède l'ADR-0054. L'ADR-0054 reste inchangé (contenu et front-matter) ; l'absence de `superseded_by` sur 0054 est un écart assumé par décision humaine.
2. **Collecte au plus tôt.** Les valeurs inconnues et non déductibles sont listées dès l'**Idéation** dans une `décision` à deux listes : *valeurs à définir* et *valeurs déduites à valider*. Aucune valeur n'est devinée. Le Cadrage fige ensuite les noms et catégories dans `parametres.json`.
3. **Catégories et écriture** (remplace la décision 3 de l'ADR-0054) :
   - `generable` : toute valeur **sensible ou secrète** (mot de passe, clé, jeton, secret client). Valeur générée par l'agent, préfixée `to_change-<VALEUR GENEREE>`, écrite par l'agent.
   - `variable` : valeur **non secrète, connue et validée**. Écrite telle quelle.
   - `humain` : valeur **non secrète** que seul l'humain détient, issue d'un tiers ou dérivée de plusieurs valeurs. La clé est écrite par l'agent uniquement si une valeur provisoire non secrète est explicitement définie ; sinon elle reste à créer ou à renseigner par l'humain. Le préfixe `to_change` s'applique aux **valeurs générées** (`generable`), pas aux clés.
   - Doute sur la nature secrète d'une valeur → traitée `generable` (échec sûr). Absence de catégorie → `humain` (défaut 0054 conservé).
4. **Marqueur unique.** Seul `to_change` marque une valeur provisoire. `-` et la valeur vide ne sont plus des valeurs provisoires valides : elles sont réservées et refusées par `required-parameters`. `VERSION` reste exclu (D23 de HOM-334).
5. **Écriture encadrée.** Création seule, jamais d'écrasement. Garde-fous de l'ADR-0054 conservés : check-and-set KV v2, AppRole d'écriture dédié, injection par l'environnement, `trap`, révocation du token, noms validés. La portée s'étend aux clés `humain`.
6. **Blocage avant déploiement.** Le contrôle bloquant vit dans `kestra-deployment` Step 2, **avant** l'appel au flux, et non au gate `phase4-cloture` (situé après le déploiement). Pour **chaque** clé de la stack : valeur présente, non vide, différente de `-`, sans `to_change`. Échec → aucun lancement, issue `blocked`, message listant les **noms** de clés en cause.
7. **Autorisation et lancement séparés.** Le « oui » au déploiement recueilli au gate final **ne vaut pas lancement**. Confirmation humaine que les valeurs sont ajustées **et** sensor conforme = déploiement **autorisé**. Le **lancement** exige une approbation humaine explicite distincte, recueillie **après** un contrôle conforme. Après correction : relancer le sensor, puis redemander l'accord.
8. **Contrôle final.** À la clôture, la même règle de valeur s'applique. Une clé non conforme est affichée par son **nom** avec mention de blocage. Aucune valeur n'est jamais émise, journalisée ni transmise.
9. **Sensor.** Nouveau sensor bloquant dédié (nom indicatif `vault-placeholder-absent`), ou mode dédié d'un sensor existant. Il n'émet que des **noms de clés et verdicts**. Un Vault injoignable, un 403 ou un 404 est `⛔` **bloquant**, jamais lu comme conforme (SG-2). La voie de contrôle (lecture pour comparaison ou hash) est le point ouvert D-02.
10. **Périmètre d'application.** Prochain workflow uniquement. Aucune issue en cours n'est reprise ; HOM-334 reste une dérogation ponctuelle.
11. **Gouvernance.** Revue de l'Architecte de sécurité Homelab sur cet ADR et la skill `homelab-vault-access` ; QA de l'Analyste QA sur le sensor. Aucune modification de stage, de skill ou de sensor avant acceptation de cet ADR.

## Points tranchés

| Id | Question | Décision |
| --- | --- | --- |
| **D-01** | Valeur provisoire d'une clé `humain` **non secrète** inconnue : préfixe `to_change` aussi, ou réservé aux `generable` ? | `to_change` s'applique aux **valeurs générées** (`generable`) uniquement, pas aux clés `humain`. Une clé `humain` inconnue reste à renseigner par l'humain ; elle est bloquante tant qu'elle est absente, vide ou égale à `-`. |
| **D-02** | Le sensor doit chercher `to_change` dans les valeurs, alors que `vault-secret-exists` est « existence seule, jamais la valeur ». Quelle voie ? | Lecture pour comparaison **sans émission** (nom + verdict seulement). Métadonnées KV v2 ou hash restent des alternatives à instruire en revue sécurité. |
| **D-03** | Identité qui lit les valeurs pour le sensor. | Rôle de lecture existant (accès déjà nécessaire à la stack) ; aucun privilège nouveau. À confirmer en revue sécurité. |

## Conséquences

### Positives

- **POS-001** : les clés de la stack sont complètes dès le Cadrage ; une valeur manquante se voit tôt.
- **POS-002** : échec sûr — aucune valeur provisoire ne peut atteindre le déploiement.
- **POS-003** : contrôle unique sur la valeur effective (vide, `-`, présence de `to_change`) ; le marqueur `to_change` n'est produit que par les clés `generable`.
- **POS-004** : aucune valeur émise ; seuls les noms de clés sont affichés.

### Négatives

- **NEG-001** : l'ADR-0054 est superseded sans porter lui-même le lien inverse.
- **NEG-002** : exception bornée à l'invariant « existence seule, jamais la valeur » (comparaison sans émission), à valider par la revue sécurité.
- **NEG-003** : deux actes humains en fin de parcours (confirmation des valeurs, puis approbation du lancement).
- **NEG-004** : un secret `generable` écrit en placeholder est inutilisable tant que l'humain ne l'a pas remplacé ; c'est l'effet voulu.

## Alternatives étudiées

- **ALT-001** : conserver l'ADR-0054 et la dérogation `-`. Rejetée : conflit d'ADR non résolu, échec silencieux côté application.
- **ALT-002** : aucun placeholder ; blocage sur existence des clés + confirmation humaine. Rejetée : Kestra démarre avec un secret manquant et échoue tardivement.
- **ALT-003** : contrôle par hash ou métadonnées KV v2. Renvoyée à D-02 avec la revue sécurité.

## Notes d'implémentation

- **IMP-001** — Idéation : `homelab/common/stages/ideation/intent-capture.md` (décision « valeurs à définir / valeurs déduites »).
- **IMP-002** — Cadrage : `required-parameters-collection.md` (catégories, `etat` par clé, sentinels réservés) et sensor `required-parameters` (schéma).
- **IMP-003** — Validation : `human-granular-validation.md` (décisions 3 et 4), `kestra-deployment.md` (Step 2 bloquant), `deployment-prereqs-check.md`, `file-deposit.md` (Step 3 bis), `closure.md` (contrôle final).
- **IMP-004** — Protocoles : `conductor.md` (« élément dépendant d'une valeur manquante »), `output-format.md` (message de gate et blocage), `homelab/sensors/gates.md` (frontière et sensor).
- **IMP-005** — Skills : `homelab-vault-access` (Étape 4, règle absolue 7, description), `docker-composer` si son gabarit d'environnement porte encore `-`.
- **IMP-006** — Sensors : nouveau sensor bloquant + tests (403, 404, `⛔`, vide, `-`, `to_change`).
- **IMP-007** — Documentation : `plugins/homelab-assistant/README.md`, `CHANGELOG.md`, montée de version mineure du plugin ; règle de capitalisation en fin de boucle.

## Références

- **REF-001** : [ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md) — écriture Vault limitée à la création de clés.
- **REF-002** : HOM-334 — stack Overlook, cinq clés `humain` à `-`, décision D29.
- **REF-003** : HOM-338 — mise en œuvre, découpage et points ouverts.
