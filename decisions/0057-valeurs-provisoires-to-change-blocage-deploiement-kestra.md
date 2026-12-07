---
auteurs: Sylvain Goubaud
parties_prenantes: Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-06"
supersedes: "0054-ecriture-vault-creation-cles-nouvelle-stack.md"
superseded_by: ""
---

# Valeurs provisoires `to_change` des clés Vault et blocage du déploiement Kestra

## Status

Accepted

> Statut **Accepted** : acceptation humaine du 2026-12-06 (`accepte_par`, HOM-339). Revue de l'Architecte de sécurité Homelab : **APPROUVÉ**, aucun constat critique ou majeur ; la réserve 404 est portée par les critères de HOM-343. L'[ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md) reste la référence historique et porte le lien inverse `superseded_by`.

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

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Échec sûr : aucune valeur provisoire n'atteint un déploiement | must |
| CRI-002 | Aucune valeur de secret émise, journalisée ou transmise | must |
| CRI-003 | Aucun privilège Vault nouveau au-delà de l'écriture encadrée de l'ADR-0054 | must |
| CRI-004 | Contrôle unique, sur la valeur effective, avec un seul marqueur | should |
| CRI-005 | Détection des valeurs manquantes au plus tôt, dès l'Idéation | should |

## Décision

1. **Supersession.** Le présent ADR supersède l'ADR-0054. L'ADR-0054 n'est pas réécrit : seul son front-matter porte le lien inverse `superseded_by` vers le présent ADR (décision humaine du 2026-12-06), son contenu reste la référence historique. **Portée exacte de la supersession** : les décisions 1, 2, 4, 5, 6 et 7 de l'ADR-0054 sont **reprises à l'identique** et s'étendent aux clés `humain` (déclenchement par « oui » explicite, écrivain, policy, limites du rôle, garde-fous techniques — détail en décision 5) ; **seule sa décision 3 est remplacée** (décision 3 ci-dessous). Tout ce que l'ADR-0054 énonce et que le présent ADR ne reprend pas explicitement reste en vigueur.
2. **Collecte au plus tôt.** Les valeurs inconnues et non déductibles sont listées dès l'**Idéation** dans une `décision` à deux listes : *valeurs à définir* et *valeurs déduites à valider*. Aucune valeur n'est devinée. Le Cadrage fige ensuite les noms et catégories dans `parametres.json`.
3. **Catégories et écriture** (remplace la décision 3 de l'ADR-0054) :
   - `generable` : toute valeur **sensible ou secrète** (mot de passe, clé, jeton, secret client). Valeur générée par l'agent, préfixée `to_change-<VALEUR GENEREE>`, écrite par l'agent.
   - `variable` : valeur **non secrète, connue et validée**. Écrite telle quelle.
   - `humain` : valeur **non secrète** que seul l'humain détient, issue d'un tiers ou dérivée de plusieurs valeurs. La clé est écrite par l'agent uniquement si une **valeur déduite a été validée par l'humain à l'Idéation** ; une clé `humain` inconnue n'est **pas écrite** et bloque par absence. Le préfixe `to_change` s'applique aux **valeurs générées** (`generable`) uniquement : aucune valeur de clé `humain` ne porte de marqueur. Un secret détenu par un tiers (client secret OIDC) reste `generable` : `to_change` généré, à remplacer par l'humain.
   - Doute sur la nature secrète d'une valeur → traitée `generable` (échec sûr). Absence de catégorie → `humain` (défaut 0054 conservé).
4. **Marqueur unique.** Seul `to_change` marque une valeur provisoire. `-` et la valeur vide ne sont plus des valeurs provisoires valides : elles sont réservées et refusées par `required-parameters`. `VERSION` reste exclu (D23 de HOM-334).
5. **Écriture encadrée** — décisions 2, 4, 5, 6 et 7 de l'ADR-0054 reprises à l'identique, étendues aux clés `humain` :
   - **Déclenchement** : « oui » explicite à la décision « écriture des clés Vault », sur la liste `vault` montrée à l'humain (défaut « non », absence de réponse = non). Une liste modifiée après le « oui » annule l'accord. Ce « oui » d'**écriture** reste distinct du « oui » de **lancement** (décision 7).
   - **Écrivain** : le **Tech Lead Homelab, lui seul**, via l'**AppRole d'écriture dédié** ; identifiants portés uniquement par l'environnement de cet agent, **jamais de repli sur le rôle de lecture** (échec propre si absents).
   - **Policy** : `read` + `create` + `update` **nominatifs** sur `services/data/<stack>` et `env_variables/data/<stack>` de la stack traitée ; aucun joker, ni `delete`, ni `destroy`, ni `list`. **Aucune capability nouvelle.**
   - **Limites du rôle** : `token_ttl` court et `token_max_ttl` identique, `token_num_uses` borné, `secret_id_ttl` et `secret_id_num_uses` limités, `token_bound_cidrs` sur l'hôte du Tech Lead si possible ; variables d'écriture **absentes** de l'environnement des autres agents.
   - **Garde-fous techniques** : **création seule**, jamais d'écrasement ; check-and-set KV v2 ; injection par l'environnement (`env.K`, `env.V`), jamais en argument de commande ; `trap` effaçant les variables et révoquant le token ; noms de stack et de clés validés par expression régulière.
6. **Blocage avant déploiement.** Le contrôle bloquant vit dans `kestra-deployment` Step 2, **avant** l'appel au flux, et non au gate `phase4-cloture` (situé après le déploiement). Pour **chaque** clé de la stack (ensemble attendu défini en IMP-008) : valeur présente, non vide, différente de `-`, sans `to_change`. Échec → aucun lancement, issue `blocked`, message listant les **noms** de clés en cause.
7. **Autorisation et lancement séparés.** Le « oui » au déploiement recueilli au gate final **ne vaut pas lancement**. Confirmation humaine que les valeurs sont ajustées **et** sensor conforme = déploiement **autorisé**. Le **lancement** exige une approbation humaine explicite distincte, recueillie **après** un contrôle conforme : le Step 2 **rejoue le contrôle immédiatement avant l'appel**, sans réutiliser un résultat antérieur. La `metadata.version` KV v2 des deux chemins est relevée au contrôle conforme (donnée non secrète) ; une version différente au lancement **annule l'approbation**. L'approbation est un message humain postérieur au contrôle conforme, jamais une parole d'agent. Après correction : relancer le sensor, puis redemander l'accord.
8. **Contrôle final.** À la clôture, la même règle de valeur s'applique. Une clé non conforme est affichée par son **nom** avec mention de blocage. Aucune valeur n'est jamais émise, journalisée ni transmise.
9. **Sensor.** Un **nouveau sensor distinct**, `vault-placeholder-absent` (nom indicatif), déclaré dans son propre manifeste comme exception bornée à l'invariant « existence seule, jamais la valeur ». `vault-secret-exists` reste **inchangé** : aucune lecture de valeur n'y est ajoutée, **même en mode dédié**. Le sensor n'émet que des **noms de clés et motifs** (absente, vide, tiret, `to_change`) ; ni longueur, ni hash, ni extrait de valeur, ni empreinte dans `versions.json`. Vault injoignable, 403, 404 ou lecture partielle = `⛔` **bloquant**, jamais conforme (SG-2). Voie de contrôle retenue : **lecture pour comparaison sans émission** (D-02).
10. **Périmètre d'application.** Prochain workflow uniquement. Aucune issue en cours n'est reprise ; HOM-334 reste une dérogation ponctuelle.
11. **Gouvernance.** Revue de l'Architecte de sécurité Homelab sur cet ADR et la skill `homelab-vault-access` ; QA de l'Analyste QA sur le sensor. Aucune modification de stage, de skill ou de sensor avant acceptation de cet ADR.

## Points tranchés

| Id | Question | Décision |
| --- | --- | --- |
| **D-01** | Valeur provisoire d'une clé `humain` **non secrète** inconnue : préfixe `to_change` aussi, ou réservé aux `generable` ? | `to_change` s'applique aux **valeurs générées** (`generable`) uniquement, pas aux clés `humain`. Une clé `humain` inconnue reste à renseigner par l'humain ; elle est bloquante tant qu'elle est absente, vide ou égale à `-`. |
| **D-02** | Le sensor doit chercher `to_change` dans les valeurs, alors que `vault-secret-exists` est « existence seule, jamais la valeur ». Quelle voie ? | **Lecture pour comparaison sans émission** (nom + motif seulement). Hash écarté : Vault ne le calcule pas, il faut lire la valeur, et un hash ne détecte pas un préfixe `to_change-<aléa>`. Métadonnées KV v2 (`custom_metadata`) écartées : elles ne suivent pas la valeur (une correction dans l'interface ne les met pas à jour → faux conforme ou blocage durable) et exigent une capability d'écriture supplémentaire. |
| **D-03** | Identité qui lit les valeurs pour le sensor. | Rôle de **lecture** existant ; aucun privilège nouveau. Le sensor ne doit **jamais** utiliser le rôle d'écriture, réservé au Tech Lead, ni se replier dessus. Le rôle de lecture partagé couvre déjà `services/data/*` et `env_variables/data/*` ; le restreindre un jour par stack réduirait l'exposition (hors périmètre, observation). |

## Conséquences

### Positives

- **POS-001** : les clés de la stack sont complètes dès le Cadrage ; une valeur manquante se voit tôt.
- **POS-002** : échec sûr — aucune valeur provisoire ne peut atteindre le déploiement.
- **POS-003** : contrôle unique sur la valeur effective (vide, `-`, présence de `to_change`) ; le marqueur `to_change` n'est produit que par les clés `generable`.
- **POS-004** : aucune valeur émise ; seuls les noms de clés sont affichés.

### Négatives

- **NEG-001** : l'ADR-0054 est superseded ; son contenu n'est plus la source de vérité et seul son front-matter renvoie au présent ADR.
- **NEG-002** : exception bornée à l'invariant « existence seule, jamais la valeur » (comparaison sans émission), validée par la revue sécurité (D-02, P3).
- **NEG-003** : deux actes humains en fin de parcours (confirmation des valeurs, puis approbation du lancement).
- **NEG-004** : un secret `generable` écrit en placeholder est inutilisable tant que l'humain ne l'a pas remplacé ; c'est l'effet voulu.

## Alternatives étudiées

- **ALT-001** : conserver l'ADR-0054 et la dérogation `-`. Rejetée : conflit d'ADR non résolu, échec silencieux côté application.
- **ALT-002** : aucun placeholder ; blocage sur existence des clés + confirmation humaine. Rejetée : Kestra démarre avec un secret manquant et échoue tardivement.
- **ALT-003** : contrôle par hash ou métadonnées KV v2. Rejetée (D-02) : le hash n'est pas calculé par Vault et ne détecte pas un préfixe `to_change-<aléa>` ; les métadonnées ne suivent pas la valeur et exigent une capability d'écriture supplémentaire.

## Notes d'implémentation

- **IMP-001** — Idéation : `homelab/common/stages/ideation/intent-capture.md` (décision « valeurs à définir / valeurs déduites »).
- **IMP-002** — Cadrage : `required-parameters-collection.md` (catégories, `etat` par clé, sentinels réservés) et sensor `required-parameters` (schéma).
- **IMP-003** — Validation : `human-granular-validation.md` (décisions 3 et 4), `kestra-deployment.md` (Step 2 bloquant), `deployment-prereqs-check.md`, `file-deposit.md` (Step 3 bis), `closure.md` (contrôle final).
- **IMP-004** — Protocoles : `conductor.md` (« élément dépendant d'une valeur manquante »), `output-format.md` (message de gate et blocage), `homelab/sensors/gates.md` (frontière et sensor).
- **IMP-005** — Skills : `homelab-vault-access` (Étape 4, règle absolue 7, description), `docker-composer` si son gabarit d'environnement porte encore `-`.
- **IMP-006** — Sensors : nouveau sensor bloquant `vault-placeholder-absent` (manifeste, script, déclaration dans `gates.md`) + tests (403, 404, `⛔`, vide, `-`, `to_change`) ; identifiant ajouté à l'enum de `report-format.schema.yaml`.
- **IMP-007** — Documentation : `plugins/homelab-assistant/README.md`, `CHANGELOG.md`, montée de version mineure du plugin ; règle de capitalisation en fin de boucle.
- **IMP-008** — Périmètre du contrôle (critères de HOM-343) : ensemble attendu issu de `parametres.json` et des références du compose, **jamais** des clés trouvées dans Vault ; ensemble vide ou illisible = `⛔` ; les deux montages lus sans repli vers `secret/` ; non conformes : absente, `null`, non-chaîne, vide ou espaces seuls, `-`, `to_change` sans distinction de casse ; lecture dans le processus (jamais en `argv`), `set +x`, `stderr` supprimé, aucun fichier temporaire ni trace de corps de réponse ; tests à valeurs synthétiques.

## Références

- **REF-001** : [ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md) — écriture Vault limitée à la création de clés.
- **REF-002** : HOM-334 — stack Overlook, cinq clés `humain` à `-`, décision D29.
- **REF-003** : HOM-338 — mise en œuvre, découpage et points ouverts.
- **REF-004** : rapport `review-securite-adr-0057.yaml` (HOM-339) — RENVOI du 2026-12-06, constats P1 à P5.
