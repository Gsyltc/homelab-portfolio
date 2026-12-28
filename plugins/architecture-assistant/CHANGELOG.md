# Changelog — architecture-assistant

Format basé sur [Keep a Changelog](https://keepachangelog.com/) ; versionnage
[SemVer](https://semver.org/).

## [Non publié]

### Changed
- **Skill `git-delivery`** (HOM-760) : `push_files.py --hooks` lance les hooks `pre-commit` du dépôt sur tous les fichiers du commit ; code 8 (hook en erreur) ou 9 (hooks impossibles à exécuter), sans commit ni push.
- **Skill `cdae-ai-eligibilite`** (HOM-703, ADR-0153) : réponses de validation `Accepter`, `Corriger`, `Rejeter`.
- **Skill `create-architecture-decision-record`** (HOM-703, ADR-0152) : pour une ADR `Rejected`, le contrôle de forme accepte `rejete_par` et `rejete_le` à la place de `accepte_par` et `accepte_le`.
- **Skill `create-architecture-decision-record`** (HOM-601) : elle porte aussi `adr_index.py` et `adr_links.py`, avec leurs tests.
- **Skill `create-architecture-decision-record`** (HOM-601) : le contrôle de forme des ADR est porté par la skill (`scripts/validate_adr.py`, autonome, avec tests) ; son contrôle de forme est autonome, commun à toutes les ADR (`decisions/` et ADR de service) et remplace les sensors de `core` et de `homelab`.
- **Skill `architecture-donnees-gabarits` : corrections de la revue finale et alignement TOGAF** (HOM-541). `references/protection-donnees.md` : Loi 25 présentée comme loi modificatrice des deux lois québécoises (suppression de « PPL 78 »), obligations communes (sécurité, destruction, responsable, EFVP, incidents, communication hors Québec), PIPEDA nommé avec la LPRPDE, sans date d'entrée en vigueur, sanctions par secteur (25 M$ ou 4 % et 10 M$ ou 2 % pour le privé, à vérifier), LPRPDE : transfert à un tiers par responsabilité et non par adéquation, seuils CCPA/CPRA corrigés, typos. Fiches `databricks`, `microsoft-fabric`, `sap`, `snowflake`, `denodo`, `ibm-guardium` : chiffres de prix retirés (une seule source datée, `cout_plateformes.py`, qui affiche un avertissement de péremption au-delà de 12 mois). `choix-plateforme.md` : colonne « Catégorie » et règle de source de vérité (la fiche fait foi). `choix-patron.md` : patrons complémentaires du catalogue `architecture-solution-gabarits`. `SKILL.md` : mention d'issue retirée, périmètre de `cout_plateformes.py` précisé. **Indépendance** : plus aucune référence à une autre skill (`architecture-solution-gabarits`, `create-architecture-decision-record`, `laya`) ; le scoring Laya (`scripts/scoring_plateformes.py`, contrat, tests) est retiré de la skill, reste dans l'historique git (HOM-536). Nouveau `references/alignement-togaf.md` (ADM, principes de données, livrables de la phase C, briques ABB/SBB, contrôle de conformité, rattachement à l'architecture d'entreprise sans nouvelle rubrique).
- **Skill renommée `data-architecture` → `architecture-donnees-gabarits`** (HOM-537). Répertoire, champ `name`, `README.md`, `CHANGELOG.md`, renvois des gabarits `06` et `15` de `architecture-solution-gabarits` et référence de l'agent `data-architect-agent` (`core/agents/`) mis à jour. Les entrées d'historique ci-dessous utilisent le nouveau nom.
- **Dédoublonnage des patrons de données** (HOM-537). Les fiches `cqrs`, `event-sourcing`, `transactional-outbox` et `transactional-inbox` sont retirées de `architecture-solution-gabarits/patron-architecture/` (catalogue de 45 à 41 patrons) : ces patrons sont portés uniquement par la skill `architecture-donnees-gabarits` (`patrons/`). Le contenu propre aux fiches retirées (prérequis, verrouillage `SKIP LOCKED`, déduplication et ordre côté Inbox, versioning des événements, piliers) est repris dans `outbox-inbox`, `cqrs` et `event-sourcing`. Les gabarits `06` et `15` et le `SKILL.md` de `architecture-solution-gabarits` renvoient vers `architecture-donnees-gabarits`.
- **Skill `architecture-donnees-gabarits` : 16 plateformes ajoutées** (HOM-537). Nouvelles fiches `plateformes/` : Azure (`azure-data-lake-storage`, `azure-synapse`, `power-bi`, `azure-cosmos-db`), AWS (`aws-glue`, `aws-athena`, `aws-redshift`, `aws-opensearch`, `aws-dynamodb`, `aws-rds-aurora`), `talend`, `debezium`, `microsoft-purview`, `apache-spark`, `neo4j-graphe` (et autres bases graphe), `elasticsearch`. `references/choix-plateforme.md` : lignes ajoutées au tableau de sélection existant et à la matrice d'intégrations. `references/mapping-patrons-plateformes.md` : vue d'ensemble réorganisée en plateformes × patrons (22 lignes) ; lignes ajoutées aux tableaux de détail avec complexité, effort et coût indicatifs, seulement pour les patrons auxquels la plateforme convient (lignes « non applicable » retirées). **Six patrons ajoutés** dans `patrons/` au format du catalogue `architecture-solution-gabarits` : `etl-elt`, `data-virtualization`, `reverse-etl`, `data-sharing`, `data-mesh`, `data-vault-dimensionnel` ; Saga et publication-abonnement ne sont pas repris (déjà dans `architecture-solution-gabarits`). `references/choix-patron.md` : besoins, matrice de compatibilité et pièges étendus. Les douze fiches de `patrons/` suivent le format du catalogue `architecture-solution-gabarits` (les six d'origine sont réécrites ; les services par plateforme passent dans « Prérequis > Infrastructure », uniquement pour les plateformes concernées). `SKILL.md` : liste des plateformes, description et déclencheurs. Hors périmètre : `cout_plateformes.py` et `scoring_plateformes.py` ne couvrent toujours que les six plateformes principales.
- **Skill `architecture-donnees-gabarits` : guide de choix des patrons et intégrations par patron** (HOM-539). Nouveau `references/choix-patron.md` : besoin dominant → patron(s) avec critères « éviter si », matrice de compatibilité des six patrons, pièges de combinaison, raccourci vers les fiches à charger. Les six fiches `patrons/*.md` gagnent une section « Intégrations possibles » (patrons et plateformes combinables) ; leurs puces et termes en anglais sont traduits (« eventual » → « à terme », « mechanisms »). `SKILL.md` : nouvelle ligne de routage lazy loading, description des fiches, références transverses et déclencheurs mis à jour ; `README.md` du plugin aligné.
- **Skill `architecture-donnees-gabarits` : guide de choix et d'intégration des plateformes** (HOM-536). Nouveau `references/choix-plateforme.md` : tableau de sélection rapide par plateforme (cas d'usage adaptés, simplicité d'intégration, sécurité native, pièges, intégrations natives), matrice d'intégrations inter-plateformes (mécanismes concrets + règle de décision native vs fédération Denodo), sélection en trois critères. **Scoring Laya** : nouveau `scripts/scoring_plateformes.py` + contrat `scripts/plateformes/scoring-plateformes.questions.json` (une question « noul » par critère × plateforme, appel Laya en une passe via la skill `laya`, agrégation pondérée déterministe, classement, échec fermé — doute ou indisponible → `non_evalue` et recommandation `humain` ; scores indicatifs, calibration du seuil différée). Tests : `scripts/tests/test_scoring_plateformes.py` (12 tests, faux service, aucun réseau). `references/aide-a-la-decision.md` et `gabarits/matrice-decision-donnees.md` : critère « Sécurité » ajouté à la matrice pondérée (poids rééquilibrés, somme toujours 100 %) ; typo « Écosystème et社区 » corrigée. `SKILL.md` : routage lazy loading mis à jour (le guide de choix est l'entrée unique du comparatif plateformes), description et déclencheurs enrichis, note sur le front matter (la spec Agent Skills n'en définit aucun hors `SKILL.md` ; le lazy loading repose sur la table de routage).
- **Skills : section `## Workflow` ajoutée** (HOM-518). Les 18 skills du plugin reçoivent une checklist `- Step N: …` (règle HOM-512, skill `skill-authoring`). Aucun changement de comportement ; `scripts/validate_skill_workflow.py --strict` passe.

### Added
- **Skill `git-delivery` : livraison `commit-seul` et alignement post-merge** (HOM-569, ADR-0137). Livraisons `pr` (défaut : commit + push + ouverture de la PR / MR selon la référence de la forge détectée), `push-seul` et `commit-seul` ; sur `401`, jeton absent ou outil manquant, blocage factuel sans repli sur un lien « nouvelle PR / MR » ni affichage de secret. Aucune fusion ni initiation de fusion ; alignement local non destructif après confirmation humaine du merge (`origin/master`, `git status --porcelain`, `git checkout master`, `git pull --ff-only`, arrêt sur divergence). `SKILL.md` et `references/{gitlab,github,depot-externe}.md` mis à jour sans référence croisée entre forges ; fiche de l'Experte d'archivage alignée, prérequis de plateforme dans les protocoles `plateforme.md`.
- **Skill `architecture-donnees-gabarits`** (HOM-535) : architecture de données — modélisation (7 familles de bases, formes normales, ACID), plateformes (Snowflake, Microsoft Fabric, Databricks, SAP, IBM Guardium, Denodo), patrons d'architecture (Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa), règlementation protection des données (Québec, Canada, Europe, USA), aide à la décision (matrice pondérée, TCO). Structure lazy loading : `plateformes/` (une fiche par plateforme), `patrons/` (une fiche par patron), `references/` (bases-de-donnees, protection-donnees, aide-a-la-decision), `scripts/cout_plateformes.py` (calculateur de coût unique multi-plateformes), `gabarits/` (matrice-decision-donnees, modele-de-donnees). Intégrée à l'agent `data-architect-agent` (workflow `core`).
- **Skill `laya`** (HOM-364) : démarrage à la demande de `laya-serve` (sonde `/health`, verrou, jamais deux démarrages, attente 180 s), appel générique de `/v1/systemone` avec un contrat fourni, arrêt. Scripts `laya_ensure.py` et `laya_call.py` testés avec faux serveur ; aucune décision de workflow. Déplacée dans `general-purpose-assistant` (HOM-378).
- **`README.md`** documentant le plugin : structure Agent Plugins v1.0.0, mapping
  des skills par **domaine et fonction** (architecture de solution, cycle
  OpenSpec/SDD, cybersécurité, architecture de données, présentation/avant-vente,
  transverse), statut MCP et règles de sécurité (HOM-278).
- **`mcp.json`** avec `mcpServers: {}` (aucun serveur MCP requis — valide selon
  la spec v1.0.0 §7.2.1) (HOM-278).
- **`CHANGELOG.md`** (ce fichier) pour tracer les modifications du plugin
  (HOM-278).

### Changed
- **`architecture-solution-gabarits` : principe `EA-P-005` renommé « Security First »** (HOM-520). Exemple de principe d'entreprise, libre de modification par client ; énoncé inchangé jusqu'à fourniture du texte par l'humain. Le verdict de conformité du Step 0 de `design-and-decisions` (workflow `core`) le vérifie déjà.
- **`cdae-ai-eligibilite` : verdict `Oui / Non` calculé par Laya en Initialization** (HOM-515). Le verdict n'est plus une analyse à la demande à trois issues (`Oui`, `Non`, `À déterminer`) : il est calculé systématiquement par le workflow `core` sur un contrat Laya dont les questions reprennent les critères des sections 1.1 à 1.3 (nouvelle section 1.4 de correspondance). `Oui` seulement si toutes les questions sont « oui » ; un doute ou un service indisponible donne `Non`. L'écriture de `CDAE-AI` est proposée au gate léger, en ligne distincte, sans écrasement. L'estimation du crédit reste à la demande explicite, si `CDAE-AI: Oui`. Critères et méthode de calcul inchangés.
- **`openspec-archiving` et `openspec-context-loading` : dossier d'archive `openspec/changes/archive/`** (HOM-505), celui des stages `core` et du sensor `openspec-valide` (au lieu de `openspec/archive/`). `openspec-archiving` : plus de question à l'humain, vérification des préconditions (tâches cochées, déploiement ou livraison) et signalement de ce qui manque à l'agent qui a délégué.
- **`architecture-solution-gabarits` et `openspec-*` : registre unique des besoins et exigences, matrice de traçabilité, checklist par couverture** (HOM-501). Gabarit `03` : section « Registre des besoins et exigences » (un tableau, `BA-nnn` et `EX-nnn` jamais réutilisés, MoSCoW, domaine, statut, issue d'origine) et section « Matrice de traçabilité » (une ligne par exigence : spécifications liées, solution et ADR liés, chapitres et paragraphes, `EA-…`, couvert) ; tableaux non numérotés. Gabarit `00-checklist-architecture.md` : colonne « Couverts / total » aux quatre éléments Besoins. `02` : tableau des NFR (Tableau 12) remplacé par un renvoi au registre (les NFR sont des `EX`) ; `06` : Tableaux 73 et 74 (satisfaction exigence → composant) remplacés par un renvoi à la matrice ; `13` et `001` alignés ; les tableaux suivants sont renumérotés (index du `001` compris). `SKILL.md` : règle 19 « Registre », exception à la règle 1 (ajout des sections à un `03` existant), `NFR-nnn` retiré. `openspec-proposal-creation` (Step 6b, gabarit `spec-delta.md`) et `openspec-workflow` : plus de matrice de traçabilité MoSCoW dans le `proposal.md` ; chaque requirement et scénario cite `BA-nnn` / `EX-nnn` du registre. Numérotation des tableaux : l'écart d'un numéro entre étiquettes et index des fichiers `07` à `10` existait avant ce changement et n'est pas corrigé ici.
- **Skills `openspec-*` : tâches par groupes, archivage sans déploiement, contexte en lecture seule** (HOM-509).
  `openspec-workflow` et le gabarit `tasks.md` de `openspec-proposal-creation` : `tasks.md` ne liste que les
  travaux nécessaires, rangés en groupes de tâches liées par spécialiste, tâches numérotées et cochables (plus
  de phases de rédaction, de validation ni d'archivage). `openspec-archiving` : archivage après déploiement, ou
  à la livraison quand il n'y a pas de déploiement ; contrôle des tâches cochées ; approuver n'archive jamais.
  `openspec-context-loading` : lecture seule des capacités touchées (index, puis specs recoupées).
  `openspec-implementation` : une tâche se coche par le spécialiste du groupe.
- **`git-delivery` : script du mode « dépôt externe », forges forcées, gabarits** (HOM-487). `scripts/push_files.py` exécute le mode 2 (base et branche contrôlées, clone jetable, pas d'écrasement, chemins validés, `sha256`, index limité au périmètre, commit avec l'identité fournie, push sans force, contrôle facultatif de l'empreinte SSH, `--dry-run`) et imprime un JSON de remontée ; `references/depot-externe.md` s'y réduit. `detect_forge.py` : forge forcée par `GIT_DELIVERY_FORGE` ou `git config git-delivery.forge` (instances auto-hébergées). `references/gabarits.md` : message de commit, titre et description de PR/MR. `SKILL.md` : lien vers le workflow retiré (inexistant hors dépôt), chemins relatifs au répertoire de la skill, identité du commit parmi les prérequis. Tests : `test_push_files.py` (dépôt distant local), `test_detect_forge.py`.
- **`git-delivery` : GitHub et GitLab, aiguillage automatique, mode « dépôt externe »** (HOM-487). `scripts/detect_forge.py` lit `remote.origin.url` (`.git/config`) et renvoie `github`, `gitlab`, `bitbucket` ou `unknown`. Procédures déplacées dans `references/github.md` (`gh`, procédure existante inchangée) et `references/gitlab.md` (`glab`, MR, jeton hors dépôt, repli sur le lien « nouvelle MR »). Nouveau mode 2, `references/depot-externe.md` : clone isolé quand le checkout cible est partagé ou sans branche d'issue, branche de base vérifiée (jamais remplacée en silence), pas d'écrasement, contrôle `sha256`, identité du commit passée par `-c`, clé d'hôte SSH contrôlée contre l'empreinte publiée sans toucher à `~/.ssh/known_hosts`, livraison `pr` ou `push-seul`. Tests : `scripts/test_detect_forge.py`.
- **`architecture-solution-gabarits` et `architecture-securite-gabarits`** : nouvelle sous-section
  « Lecture et écriture ciblées (lazy loading) » (lecture du front-matter d'abord, puis sections
  retenues ; mise à jour de `sujets` à la modification ; création depuis le gabarit) et renvoi au
  sensor `sujets-a-jour` (HOM-300). Corrections de gabarits : `11-securite.md`
  (commentaire non refermé), `00-checklist-architecture.md` (`sujets`).
- **`create-architecture-decision-record`** : gabarit ADR aligné sur arc42 §9
  (HOM-285) — front matter en tête de fichier avec clés normalisées
  (`accepte_par`, `accepte_le`, nouveau `parties_prenantes`), section
  `Critères de décision` et matrice de Pugh optionnelle, `Contexte` en forces en
  tension, `Historique des amendements`, règles d'immutabilité, « une décision =
  un ADR » et de significativité.
- **`architecture-solution-gabarits`** : porte désormais le **gabarit d'état de
  la checklist d'architecture** (`gabarits/00-checklist-architecture.md`),
  déplacé depuis `core/common/protocols/gabarits/`. C'est un **fichier d'état de
  processus** (copié en `documentation/00-checklist-architecture.md`), **pas** un
  fichier DAS : la **présence** est vérifiée en Initialization (stage
  `directory-check`, Step 3) et, **si absente**, l'init idempotente (copie du
  gabarit, 0 %) est **déléguée à la skill propriétaire** (par propriétaire,
  **sans couplage `core → plugin`**) ; règles de tenue (barème 80/10/10) en
  source unique dans `core/common/protocols/architecture-checklist.md`. Règle
  d'or **3-bis** ajoutée au `SKILL.md` (ADR-0047, HOM-286).
- **`architecture-solution-gabarits` — `SKILL.md` condensé** (HOM-286) : prose
  réduite au minimum sans perte, puces multi-niveaux, retrait des apartés et
  notes de processus, description resserrée. Les **20 règles d'or** et leurs
  numéros (dont `3-bis`, `5-bis`, 16, 17, 19, 20) sont **préservés** pour ne pas
  casser les renvois externes (gabarits, ADR). Objectif : économie de tokens.
- Alignement du plugin sur le standard du dépôt (modèle `homelab-assistant`) :
  `plugin.json` + `mcp.json` + `README.md` + `CHANGELOG.md` à la racine, skills
  conformes **Agent Skills** vérifiées par `scripts/validate_skills.sh`
  (20 skills, 0 échec) (HOM-278).

## [0.1.0]

### Added
- Manifeste `plugin.json` conforme Agent Plugins v1.0.0 (schéma fermé :
  `$schema` + `name` + métadonnées autorisées uniquement).
- Skills d'architecture de solution et de données sous `skills/`, chacune avec
  un `SKILL.md` conforme Agent Skills, regroupées par domaine :
  - **Architecture de solution** : `architecture-solution-gabarits`,
    `create-architecture-decision-record`, `aws-solution-architect`,
    `azure-solution-architect`, `windows-infrastructure-administration`,
    `project-defaults`.
  - **Cycle OpenSpec (SDD)** : `openspec-workflow`, `openspec-context-loading`,
    `openspec-proposal-creation`, `openspec-implementation`,
    `openspec-archiving`.
  - **Cybersécurité** : `cybersecurite`, `architecture-securite-gabarits`.
  - **Architecture de données** : `data-warehouse-ops`, `analytics-engineer`.
  - **Présentation & avant-vente** : `presentation-targeting`,
    `client-presentation-generation`, `sales-deck-generation`,
    `cdae-ai-eligibilite`.
  - **Transverse** : `git-delivery`.

### Security
- Aucun secret committé : les identifiants d'accès cloud et Git sont référencés
  via variables d'environnement / paramètres, jamais leurs valeurs.
