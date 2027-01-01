# Changelog

Toutes les évolutions notables de ce dépôt sont consignées ici.

Le format s'inspire de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Les décisions structurantes sont tracées dans [`decisions/`](decisions/) (ADR numérotés) ;
ce fichier en donne la lecture chronologique côté produit.

## [Non publié]

### Changed
- **Spécialiste Déploiement Kestra : accès à Kestra lancé directement** (HOM-914, sans ADR). `kestra_check.py` et les requêtes à Kestra utilisent l'identité de l'environnement de l'agent, hors du script de chargement des secrets. Après la fusion : skill `kestra-connexion-homelab` à réimporter et instructions de l'agent à resynchroniser.
- **Les fiches d'agent ne nomment plus les outils de secrets et d'identité** (HOM-871, sans ADR : formulation). Les fiches des trois workflows et de `common/` parlent du « coffre de secrets » et du « fournisseur d'identité » ; l'interdiction de contourner est inchangée. Les identifiants (`homelab-vault-access`, `authentik-read`) restent. Après la fusion : instructions des agents à resynchroniser.

### Added
- **Tous les agents chargent leurs secrets Vault** (HOM-859, ADR-0172, remplace en partie ADR-0171) : les fiches des trois workflows et de `common/` lisent `agent-secrets` après leurs instructions. Après la fusion, dans cet ordre : skills à réimporter et rattacher, puis instructions des agents à resynchroniser ; secrets d'agent à créer (notification : `agents_secrets/common/`).
- **`homelab` : supervision et exposition déclarées pour chaque service** (HOM-860, ADR-0173, ADR-0145 amendée). `kuma_enabled` (booléen, défaut `true`), `cloudflare_dns_nb` proposé à `0` pour un service de gestion, de supervision ou sensible, `authentik_mandatory = false` pour un service exposé à authentification locale ; un service exposé sans authentification est en écart. `terraform-qa` refuse désormais `${SNI}` au lieu de l'exiger. Après la fusion : skills `configuration-applications` et `terraform-qa` à mettre à jour dans le workspace ; variables Terraform : HOM-866.
- **Chef cuisinier : présentation en 5 cartes de décision lundi-vendredi et détection Home Assistant à 19h00** (AUQU-279, sans ADR : fiche d'agent temporaire). Carte de décision Multica de 5 questions (une par jour) : Conserver ou Sélection (suggestion) et Autre (zone de texte, `allow_other`) ; en cas de remplacement, l'humain choisit le jour. Déjà appliqué dans les instructions de l'agent Multica ; fiche `temporaire/agents/chef-cuisinier-clinique-biboumed.md`.
- **Les Tech Leads créent les agents authentifiés** (HOM-833, ADR-0171 amendée) : skill `agent-onboarding` (plugin `homelab-assistant` 1.7.0), déclarée dans la fiche du Tech Lead Homelab. Droits contrôlés avant écriture et demandés à l'humain ; l'App Password et l'environnement des agents restent à l'humain. Après la fusion : import de la skill, rattachement au Tech Lead et fiche de l'agent à resynchroniser.
- **Secrets Vault propres à chaque agent** (HOM-833, ADR-0171) : skill `agent-secrets` (plugin `general-purpose-assistant` 0.2.0), authentification OIDC Authentik puis Vault, chargement par commande. Après la fusion : mise en place Authentik et Vault, import de la skill et rattachement aux agents.
- **`homelab` : retour vers n8n sur un refus pendant le blocage de l'analyse d'impact** (HOM-844, ADR-0170, remplace en partie ADR-0168). Un refus écrit d'un halt d'enjeu envoie `refusée` et annule la demande ; le compte-rendu de blocage annonce cet effet. Après la fusion : agents Tech Lead et Expert n8n à comparer avec leurs fiches.
- **Sources HTML des guides `homelab` et `matching-cv-ao` versionnées** (HOM-830, sans ADR : documentation), dans la skill `guide-utilisation-workflow-generation` ; le gabarit `core` est renommé `guide-utilisation-workflow-core.html`.
- **`homelab` : mise à jour manuelle sous Proxmox et clé de version écrite seulement si le déploiement est possible** (HOM-839, ADR-0169, remplace en partie ADR-0044). Proxmox : aucun flux Kestra, clé écrite après confirmation. Docker Swarm : accès Kestra vérifié avant l'écriture, ancien numéro remis sur abandon écrit. Plugin `homelab-assistant` 1.6.1 (référence d'écriture de `homelab-vault-access`). Après la fusion : skill du workspace à mettre à jour.
- **`homelab` : retour vers n8n sur le sort d'une mise à jour de version** (HOM-838, ADR-0168). Sous `service-version-update`, l'Expert n8n exécute par MCP « FLOW - Confirmation de mise à jour de Service » avec `service`, `version` et `statut` (`refusée`, `terminée`, `échec`) ; mission de retour confiée à l’Expert n8n. Prérequis avant la fusion : flux adapté et publié (HOM-840) ; agents Tech Lead et Expert n8n à resynchroniser.
- **Skill `kestra-connexion-homelab`** (HOM-837) : connexion du Spécialiste Kestra à travers Authentik, plugin `homelab-assistant` 1.6.0, skill déclarée dans la fiche du Spécialiste Déploiement Kestra. Prérequis : import dans le workspace, rattachement à l'agent et variable `HOMELAB_DOMAIN` dans son environnement.

### Changed
- **Guides d'utilisation `core` v2.4, `homelab` v2.4 et `matching-cv-ao` v2.1** (HOM-829) : nouveau sens des réponses de validation (ADR-0165 à 0167), et en `homelab` les propositions par défaut « oui » de l'écriture Vault et du déploiement Kestra.
- **`homelab` : options de validation nommées** (HOM-823, ADR-0166). Une option `Corriger : <alternative>` par alternative (4 au plus), retenue sans saisie ; `Rejeter` rejette sans autre proposition et annule la demande sur la ligne d'intention ; à la livraison Git, `Commit seul` devient une alternative. L'écriture Vault et le déploiement Kestra proposent « oui » (`Rejeter` = non, sans réponse = non, réponse propre exigée). `gate.py` attend `alternatives` en liste.
- **`core` : options de validation nommées** (HOM-823, ADR-0165). Mêmes réponses, avec la carte de question décrite au protocole de plateforme.
- **`matching-cv-ao` : options de validation nommées** (HOM-823, ADR-0167). Mêmes réponses, avec la carte de question ; `Rejeter` sur un profil l'écarte.
- **`homelab` : plusieurs notifications Uptime Kuma par stack** (HOM-785 ; sans ADR). Le contrôle post-déploiement compare la liste `kuma_notification_names` (défaut `["nodered"]`), qui remplace `kuma_notification_name` dans le module Terraform.

### Changed
- **`homelab` : contrôle post-déploiement d'un Uptime Kuma sans authentification** (HOM-785, ADR-0164 amendée). La skill `uptime-kuma-read` lit les moniteurs sans identifiants quand ils sont absents ou vides.

### Fixed
- **`homelab` : contrôle post-déploiement, `main_group` absent de `config.tfvars`** (HOM-785 ; sans ADR). Le script applique le défaut Terraform `Canada` au lieu de rendre « indisponible », ce qui bloquait la clôture des stacks concernées.

### Added
- **`homelab` : contrôle en lecture seule après le déploiement d'un service** (HOM-785, ADR-0164). Nouveau stage `post-deployment-check` : le Tech Lead compare Authentik, Traefik Manager et Uptime Kuma à la configuration attendue (`post_deploy_check.py`) ; écart ou contrôle indisponible : issue bloquée et notification ; déploiement manuel : confirmation de l'humain attendue. Nouvelles skills `authentik-read` et `uptime-kuma-read`. Plugin `homelab-assistant` 1.5.0. Prérequis : variables d'environnement du Tech Lead et agent à resynchroniser.

### Changed
- **`homelab` : nom du flux Kestra corrigé** (HOM-781 ; sans ADR). Le flux de déploiement s'appelle `configure_services` (namespace `gaston.deploiement`), non `configure_service`, dans `kestra-deployment`, `version-update-approval`, le scope `service-version-update` et `RULE-GL-013`.
- **`homelab` : revues livrées « en revue » et réveil à la livraison** (HOM-771, ADR-0162). Le reviewer passe sa tâche en revue (bloqué sur écart critique ou majeur), sans mention ; le Tech Lead clôt les revues après lecture, relance une fois une revue sans rapport et vérifie le réglage de réveil avant d'en ouvrir. Remplace la règle de HOM-767 ci-dessous. Prérequis : Multica 0.18.0 ou plus, réglage « Une fois toutes livrées » ; agents reviewers à resynchroniser.
- **`core` : revues livrées « en revue » et réveil à la livraison** (HOM-771, ADR-0163). Les reviewers passent leur tâche en revue, sans mention ; le coordinateur la clôt après lecture et vérifie le réglage de réveil avant d'ouvrir des revues. Mêmes prérequis.
- **`homelab` : les reviewers ferment leur tâche de revue** (HOM-767 ; sans ADR). La règle de clôture prime sur la consigne de statut de la plateforme, à chaque passe. Mentions inchangées.
- **`homelab` : lint avant la livraison Git** (HOM-760, ADR-0161). Formateur, lint et sensor de passage bloquant par type (`lint-compose` avec Prettier 3.10.3, `lint-terraform`, `lint-ansible` en attente de son producteur). `remote-push` lance les hooks Git sur tout le commit : un seul renvoi au producteur, puis notification. Une correction de forme seule prouvée (`forme_seule.py`) ne redemande pas de validation ; `versions.json` est conservé jusqu'à la clôture.
- **`matching-cv-ao` : le conducteur déclare les README des dossiers du workflow hors workflow** (HOM-758 ; sans ADR), comme celui de `core`.
- **`homelab` : le conducteur déclare les README des dossiers du workflow hors workflow** (HOM-757 ; sans ADR), comme celui de `core`.
- **Contrôle `readme-reference` étendu** (HOM-755, ADR-0128 amendée). Il signale aussi les chemins avec dossier écrits sans lien vers un README existant, et contrôle les agents de `common/agents/`.
- **Guide d'utilisation `homelab` v2.3** (HOM-756) : ADR de service après le Cadrage, cartes de question, actions humaines, écarts critiques et majeurs, commentaires des livrables, scan de secrets des ADR.
- **`homelab` : scan de secrets des ADR de service renforcé** (HOM-748 ; sans ADR). Dans les tableaux, hors comparatifs et catalogues, un paramètre au nom de secret n'accepte plus de valeur libre ; seules les clés de coffre déclarées sont exemptées ; mise en forme, libellés français et toutes les colonnes sont analysés ; `--path` imposé avant le push ; scan rejoué après toute correction de l'ADR.
- **`homelab` : actions humaines confirmées une par une avant le lancement** (HOM-736, ADR-0159), déploiement bloqué sinon.
- **`homelab` : carte de question sur Multica** (HOM-736, ADR-0158). `gate.py` écrit la carte (`--card`) et lit ses réponses.
- **`homelab` : écarts graves, rappels et corrections** (HOM-736, ADR-0160). Gravité `major` ajoutée ; écart critique ou majeur : revue bloquée, halt-and-ask, notification. Les producteurs rappellent toujours le Tech Lead. Correctifs dans les tâches existantes.
- **`homelab` : ADR de service après le Cadrage** (HOM-736, ADR-0157). Elle porte le tableau des valeurs retenues et couvre ajout, modification de cadrage, suppression et remplacement. Les changements de paramètres de sécurité la déclenchent toujours, et `plaintext-secret` l'analyse avant ses revues.
- **`homelab` : commentaires concis** dans le `docker-compose.yml` et le `config.tfvars` (HOM-736 ; sans ADR) : une ligne par bloc.
- **`matching-cv-ao` : les README sont hors workflow** (HOM-524, ADR-0128 amendée). La procédure de lancement des sensors passe dans le protocole `sensors-execution.md`, la déclaration d'un scope dans `scopes-and-axes.md`. Aucun fichier du workflow ne renvoie plus à un README ; la règle `readme-reference` de `stage_lint` le vérifie.

## [v2.2-portfolio] — 2026-12-27

### Changed
- **Guides d'utilisation des trois workflows mis à jour** (HOM-727) : `core` v2.3, `homelab` v2.2, `matching-cv-ao` v2.0. Le gabarit du guide `core` est mis à jour en même temps que son PDF.
- **ADR : correction de forme** (HOM-688, ADR-0150 ; sans ADR). Décisions inchangées, chaque correction tracée dans l'historique de l'ADR. Sections absentes ajoutées avec la mention « Non consigné à la rédaction ». Fichier de l'ADR-0001 renommé en `0001-alignement-core-workflow-sur-ai-dlc-2-0.md`. L'ADR-0032 « adaptation du CV selon le mandat » devient l'ADR-0156. Le plan d'application de l'ADR-0039 passe dans `docs/`.
- **`matching-cv-ao` : clauses de sécurité SG-1 à SG-6 des gates et sensors** (HOM-722 ; sans ADR). Ajoutées au protocole de gouvernance. Les manifestes portent `origine` et `date` ; chaque verdict cite sa source `<manifeste> @ <commit>`.
- **`matching-cv-ao` : réponses de validation `Accepter`, `Corriger`, `Rejeter`** (HOM-710). Elles remplacent `Keep`, `Modify`, `Redo`. `Rejeter` fait proposer une alternative ; `Corriger : exclure` écarte un profil ; à la validation d'une ADR, `Rejeter` sur la décision, un choix ou un impact de sécurité la refuse.
- **`homelab` : réponses de validation `Accepter`, `Corriger`, `Rejeter`** (HOM-709, ADR-0155). Elles remplacent `Keep`, `Modify`, `Redo` ; les anciens mots et leurs synonymes (`valider`, `modifier`, `refaire`) ne sont plus reconnus. À la livraison Git, `Rejeter` fait proposer `Commit seul`. Au gate de l'ADR de service, `Rejeter` refuse l'ADR sur le service, la décision et les notes de sécurité.
- **`core` : `Rejeter` propose une alternative** (HOM-703, ADR-0154). L'élément reste à valider. Sur la décision, un choix ou un impact de sécurité d'une ADR, `Rejeter` refuse toujours l'ADR.
- **`core` : réponses de validation `Accepter`, `Corriger`, `Rejeter`** (HOM-703, ADR-0153). Elles remplacent `Keep`, `Modify`, `Redo`. L'effet de `Rejeter` est celui de l'ADR-0154, ci-dessus.

### Added
- **CI : tests des scripts de `core` et `homelab`** (HOM-698 ; sans ADR). Le workflow GitHub `test-workflow-scripts` lance `core/scripts/tests` et `homelab/scripts/tests` à chaque PR et à chaque push sur `main`.
- **`core` : passage de main après la décision sur une ADR, et conservation d'une ADR refusée** (HOM-703, ADR-0152). Le coordinateur sollicite l'Architecte de solution, issue ADR en cours. Une ADR refusée porte `rejete_par` et `rejete_le`, son fichier et la spécification OpenSpec abandonnée partent en PR sans question, le rollback des autres fichiers est demandé à l'humain, puis les issues sont annulées.
- **ADR non acceptée : rien n'est engagé, dans les trois workflows** (HOM-601, ADR-0151). Copie identique de `scripts/adr_status.py` dans `core`, `homelab` et `matching-cv-ao`. `core` et `matching-cv-ao` décrivent le passage de l'ADR remplacée à `Superseded`.
- **Contrôle unique d'un workflow** (HOM-601, ADR-0147 ; remplace en partie ADR-0133). `adr_links.py` vérifie les liens relatifs des ADR (hook et CI `validate-adr-links`) ; `workflow_check.py` l'enchaîne (`adr-liens`) et affiche le verdict et un indice de conformité indicatif, avec `--reference` pour son évolution. Les ADR communes sont contrôlées par les trois workflows. Sur un clone neuf, l'index des ADR est reconstitué (`adr_index.py reconstituer`). Les contrôles d'ADR portent sur les seules ADR du workflow ; les règles `agent-inconnu` et `conducteur-stages` sont actives sur `homelab` et `matching-cv-ao` comme sur `core`. Le contrôle n'exécute plus les suites de tests (option `--skip-tests` retirée). Deux liens cassés corrigés (ADR-0137, ADR-0144).

### Changed
- **Tous les scripts d'ADR sont portés par la skill `create-architecture-decision-record`** (HOM-601, ADR-0150) : `adr_index.py`, `adr_links.py`, `validate_adr.py` et leurs tests. Les exemptions de liens sont dans `decisions/liens-exemptes.tsv`.
- **`core` : sensor `required-sections-adr` retiré** (HOM-601, ADR-0150). La forme des ADR est contrôlée à la rédaction par `scripts/validate_adr.py` de la skill `create-architecture-decision-record`, de façon **obligatoire et bloquante** dans les trois workflows. Une seule règle de forme : critères toujours exigés, `POS-` / `NEG-` / `ALT-` ou `Sans Object`, statut sur une ligne, secrets refusés, nom, numéro et remplacements contrôlés. Le sensor `adr-service-sections` de `homelab` est retiré.
- **Relation non typée entre ADR : erreur** (ADR-0148 ; remplace en partie ADR-0132) dans `adr_index.py check`.
- **Revues du contrôle final bornées** (ADR-0149 ; remplace en partie ADR-0133) : 30 s par commande, écarts bloquants ou mineurs, deux tours au plus sur les mineurs.

### Fixed
- **`homelab` : écarts de la relecture de sécurité du Cadrage et de l'analyse de version** (HOM-572, HOM-674 ; sans ADR). `adr_status.py` refuse un bloc de code non refermé et tout second `## Status`, même cité. Recherche de secrets, `service_url` et commentaires HTML : temps linéaire, une référence n'est exemptée que si elle forme toute la valeur, plus de retour à la ligne final accepté. `env_diff.py` lit le BOM et répond « diff indisponible » sur une clé étiquetée, ancrée ou donnée par alias. `existing_config.py` ne déduit plus Valkey d'une variable fausse ou d'une image voisine, et ignore un fichier de plus de 1 Mo. Un bloc de code n'est refermé que par le même caractère, au moins aussi long et sans texte après et sans retrait supplémentaire de plus de trois colonnes. Une ADR avec un bloc HTML brut avant `## Status` est refusée ; un texte de plus de 200 000 caractères n'est pas analysé et compte comme écart ; les titres Markdown sont lus en temps linéaire, un `<!--` non fermé refuse l'ADR, `env_diff.py` refuse une clé `services` sous une autre forme, et les contrôles de format n'acceptent plus de retour à la ligne final. Les stages valident les arguments des appels de statut d'ADR, de configuration existante et de FQDN avant le shell.

### Added
- **`homelab` : contrôles déterministes de l'analyse d'impact de version** (HOM-608 : HOM-645 à HOM-647, ADR-0146). Les notes de toutes les versions traversées sont lues ; `env_diff.py` compare les variables du fichier déclaratif amont ; un identifiant CVE ou GHSA bloque ; le halt précède le report vers `security-patch` ; `version_report.py` compose le compte-rendu. `version-impact-acceptance` contrôle aussi `phase1-sortie` (report vers `security-patch`), exige le bloc `rapport` et un enjeu par motif. Entrée du sensor `version-impact-checks` : `VERSION_SOURCES_FILE` remplace `VERSION_TARGET`, `RELEASE_NOTES_FILE`, `CHANGELOG_FILE` et `CHANGELOG_ABSENT`. Aucun contrat Laya modifié.
- **`homelab` : contrôles déterministes du Cadrage** (HOM-607 : HOM-638 à HOM-642, HOM-644, ADR-0145). `adr_status.py` bloque une ADR de service non `Accepted` ; `existing_config.py` lit Kuma, groupes, FQDN, réseau et Valkey d'une stack existante ; `fqdn.py` dérive le FQDN. `required-parameters` exige la clé de version sur Swarm (hors `infra-terraform`) et un secret sous `oidc` ; les deux sensors du Cadrage refusent les identifiants en clair. Aucun contrat Laya ; HOM-643 clos sans code.
- **Skill `pfsense-apex-aliases`** (HOM-570, plugin `homelab-assistant` 1.4.0) : ajout et suppression d'aliases sur l'entrée apex du DNS Resolver via l'API officielle Netgate Nexus, avec `PFSENSE_NEXUS_URL` et `PFSENSE_JWT` en variables d'environnement, sauvegarde préalable de la configuration, sensors de vérification (`apex-config-backup`, `apex-alias-state`, `apex-alias-dns`) et rollback automatique en cas d'écart bloquant. Aucune écriture sans accord explicite ; 7 tests hors ligne.

### Changed
- **`homelab` : les valeurs de pré-sélection ont une seule source, le contrat Laya** (HOM-606, sans ADR : valeurs acceptées inchangées). Le sensor `preselection-complete` lit les valeurs d'authentification, de base de données, de criticité Kuma et de Valkey dans le bloc `regle` des contrats (`sensorlib/decisions.py`) ; `none` reste admis pour l'authentification ; contrat illisible : écart. Schéma du contrat `auth` : `$id` `laya-auth.json`. Test d'extrait Actual Budget, resté en contrat v5, supprimé. `preselection.md` : `deduit: true` ne concerne que l'authentification sans information, Valkey porte des `alternatives`. Tests : parité contrat ↔ sensor ; `test_ce_n_est_pas_une_preselection` n'examine plus le front-matter du stage.
- **`homelab` : autorisations et prérequis du Déploiement** (HOM-605 : HOM-625 à HOM-632, ADR-0144 ; amende ADR-0111 ; ADR-0110 acceptée). `version-key-write` exige `validation_humaine_explicite`. `stage-protocol` : un stage `CONDITIONAL` ignoré satisfait `requires_stage`, sans jamais lever un artefact obligatoire ; `closure` consomme `adr_service` en facultatif ; voies et exception du domaine à arbitrer rappelées. `scripts/stage_lint.py` : nouvelle règle `autorisation-validation`, activée pour `homelab` avec `gate-artefact`. Prose : `config-change` n'ignore que `terraform-configuration`, stages exécutés avant que le scope soit connu, artefacts consommés par les frontières.
- **`homelab` : vocabulaire périmé et renvois vers `core` retirés** (HOM-604 : HOM-621 à HOM-624). Plus aucun chemin ni lien vers `core` ; « autonomie » et « branches autonomes » remplacés par les scopes concernés ou par « sans accord humain explicite » ; « allégé » et « grille binaire » remplacés par « chemin court » ; champ de scope `branch` retiré. `stack-update` : le Tech Lead n'a plus la latitude d'alléger des étapes.
- **`homelab` : doublons et contradictions de prose corrigés** (HOM-603, sans ADR : alignement sur les décisions actives, aucun gate, sensor ni stage modifié). Commande de gate à source unique (`conductor.md`), acceptation d'enjeu distincte du gate léger de version, accord unique de `kestra-deployment`, délégation aux Experts au stage de documentation, revues formulées par voie de Production, exception `human_gate` de `service-adr`, exemple de rapport `phase3-phase4`, diagramme et checklist du conducteur, écriture des clés de version au Déploiement.
- **`homelab` : aucun fichier du workflow ne renvoie à un README** (HOM-602 ; amende ADR-0128, ADR-0015, ADR-0016, ADR-0022, ADR-0051, ADR-0067, ADR-0076 et ADR-0081). Nouveaux protocoles `learning-loop.md` et `sensors-execution.md` ; les clauses SEC et SG complètes et l'invariant du halt d'impact de version sont dans `governance-security.md` ; les README `rules/` et `sensors/` sont réduits à l'explication humaine ; `readme-reference` est activé dans `stage-lint.json`. `preselection.md` : la source « README du projet » devient la page de présentation du service.
- **`core` : le barème 80/10/10 et le gate ≥ 80 % de la checklist d'architecture sont calculés par script** (HOM-600, ADR-0143 ; complète ADR-0043, remplace en partie ADR-0048, amendée). Nouveau script `core/scripts/checklist_score.py` (`calculer`, `elements`), en lecture seule : il lit les faits constatés du fichier d'état (conformité, `couverts / total`, sections conformes, rôles d'Arrimages, acceptation), la part revue pair de `peer_review.py lire` et le pack `loi-25` de `impacts_securite.json` (6 rôles, 5 sinon, 6 si inconnu), puis rend le % de chaque élément, de chaque section, le % global, le verdict du gate et les écarts avec les % portés. Arrondi au demi supérieur sur fraction exacte ; gate sur le % global, `bloque` sous 80 ou sur un fait illisible, `deblocable` toujours soumis à décision humaine ; acceptation `oui` sans acceptant enregistré ⇒ part 0. Le sensor `checklist-progress` restitue les % calculés et le verdict, et émet ⚠️ sur écart (advisory, n'écrit rien). `architecture-checklist.md` (sections 3 à 5) et `consolidation-handoff` renvoient au script. Tests : `core/scripts/tests/test_checklist_score.py` (33 cas), `test_sensors.py`.
- **`core` : la part « revue pair » (+10 %) de la checklist d'architecture est constatée par script** (HOM-599, ADR-0142 ; complète ADR-0043). Nouveau script `core/scripts/peer_review.py` (`constater`, `accepter`, `retirer`, `lire`, `elements`), qui écrit `.a-valider/<issue>/revue_pair.json` à partir de l'enregistrement exporté du commentaire : auteur non humain refusé, élément hors des 15 refusé, pair = humain mentionné sinon l'auteur, plusieurs humains mentionnés refusé ; pair égal à l'acceptant ⇒ part 0 ; fichier absent ou modifié ⇒ parts à 0 ; écriture sous verrou, refusée si le fichier a changé depuis sa lecture ; historique jamais évincé. `architecture-checklist.md` (sections 3 et 4) et `consolidation-handoff` renvoient au script ; `plateforme.md` décrit l'export d'un commentaire. Mentions dans un texte cité ignorées, identifiants comparés sans casse. Tests : `core/scripts/tests/test_peer_review.py` (33 cas).
- **`core` : les overrides Depth / vérification sont calculés, relever seulement** (HOM-598, ADR-0141 ; complète ADR-0003 et ADR-0140). Nouvelle sous-commande `core/scripts/scope_detection.py ajuster` (`--depth` | `--verification`, `--point invocation|confirmation|gate`, `--motif`, `--reference`) : une valeur plus haute que la valeur en vigueur est retenue et tracée, une valeur égale ou plus basse est refusée (code 2). Axes en vigueur = maximum entre le scope en vigueur et les relèvements ; un re-scoping descendant ne fait jamais tomber un relèvement ; `review_cap` recalculé par `review_cap_by_verification` quand la vérification est relevée ; planchers des scopes gardés contrôlés à chaque écriture ; écriture sous verrou, refusée si le fichier a changé depuis sa lecture. `lire` rend `axes_en_vigueur`, lu par `requirements-analysis` et `openspec-proposal`. `scope-definition` (Step 2) et `intent-scope-approval` (Steps 1-2) tracent les overrides par `ajuster`. Aucune règle de lint nouvelle. Tests : `core/scripts/tests/test_scope_detection.py` (54 cas, dont écriture concurrente).
- **`core` : le scope proposé est calculé par une classification Laya avec plancher** (HOM-597, ADR-0140 ; remplace en partie ADR-0003, amendée). Nouveau contrat `core/scripts/scope/detection-scope.questions.json` (une question par scope hors défaut, `tous_les_oui`, seuil 0,9, sans garde de preuve) et script `core/scripts/scope_detection.py` (`evaluer`, `retenir`, `lire`), qui écrit `.a-valider/<issue>/verdict_scope.json`. Les mots-clés des fichiers de scope deviennent un signal (seul, un doute) ; priorité, défaut et axes sont lus dans `scope_schema` et `core/scopes/*.md`. Un doute ne fait que monter le contrôle ; `poc` et `express` ne sont proposés que sur un « oui » sûr, sinon `standard` à confirmer ; Laya indisponible : mots-clés seuls, jamais plus léger que `standard`. `scope-definition` (Steps 1-2) lance le script ; `intent-scope-approval` présente la proposition et trace le Keep / Modify par `retenir --reference`, qui marque `sous_plancher`. `scopes-and-axes.md`, `core/scopes/README.md`, `governance-security.md` : renvois. Tests : `core/scripts/tests/test_scope_detection.py` (38 cas).
- **`core` : le verdict d'impact structurant est calculé par un contrat Laya avec un plancher fail-closed** (HOM-596, ADR-0139 ; complète ADR-0121, amendée). Nouveau contrat `core/scripts/structurant/impact-structurant.questions.json` (dix-neuf questions `tous_les_oui`, `min_confidence` 0,9, sans garde de preuve : architecture, architecture logicielle, Well-Architected, effort et coûts, risques, cloud, lois et réglementations, besoins d'affaires, architecture d'entreprise) et script `core/scripts/structural_impact.py` (`evaluer`, `relever`, `abaisser`, `confirmer`, `lire`) : au moins un « oui » ⇒ `Oui` ; doute, service indisponible, échec ou source absente ⇒ `Oui` à confirmer ; `Non` seulement sur dix-neuf « non » sûrs ; relance monotone ; abaissement seulement par `abaisser --reference <commentaire de l'humain>` ; fichier modifié à la main détecté. `scope-definition` (Step 3) lance le script ; `intent-scope-approval` présente motif et catégories et abaisse sur Modify ; `intake-framing` (Step 4) relance sur le cadrage ; conducteur, `deliverables-breakdown` et `design-and-decisions` lisent le verdict en vigueur dans le fichier. Tests : `core/scripts/tests/test_structural_impact.py` (36 cas).
- **`core` : la méthodologie du projet est découverte par un script, proposée si elle est inconnue, puis tracée dans le projet** (HOM-595, ADR-0138 ; remplace en partie ADR-0115 et ADR-0121, amendées). Nouveau contrat `core/scripts/methodologie/decouverte.json` et script `core/scripts/methodology_verdict.py evaluer` (déterministe, sans réseau ni Laya, lectures confinées, nom en un seul jeton de 32 caractères au plus traité comme une donnée, lignes de plus de 256 caractères ignorées et signalées) : avec la description de projet, la ligne `Méthodologie - <nom>` puis l'ADR du projet `Méthodologie de projet - <nom>` (`Accepted`) ; sinon la ligne `- Méthodologie du projet : <nom>` de la section `## Méthodologie` du README, puis l'ADR ; états `connue` (`Aucune` comprise), `inconnue` (proposition OpenSpec) et `a_confirmer` (sources divergentes, plusieurs ADR) ; sortie `.a-valider/<issue>/verdict_methodologie.json`, source (fichier et ligne) tracée sur l'issue et rappelée au gate léger. Les marqueurs `OpenSpec: Non` / `Méthodologie: <autre>`, l'étiquette et la demande explicite ne sont plus des sources. `project-bootstrap` Step 3b lance le script, sans question. `intent-scope-approval` : ligne distincte « méthodologie de projet » (Keep : OpenSpec ; Modify : autre ou `Aucune`), nouvel artefact `methodologie_projet`, Step 3 de trace (ADR du projet, section README, ligne de la description). `openspec-proposal` consomme `methodologie_projet` ; `openspec-context`, `deliverables-breakdown`, `requirements-analysis`, `deployment-under-validation`, `openspec-agent.md`, `governance-security.md`, `plateforme.md` (marqueur de la primitive « Description de projet »), `scopes-and-axes.md` (gates selon le cas), `CONTRIBUTING.md` et `conductor.md` (§ « Activation d'une méthodologie » réécrit, phrase cassée retirée) alignés. Tests : `core/scripts/tests/test_methodology_verdict.py` (36 cas).
- **`core` : le lint et le contrôle final détectent les écarts de l'audit T1.1, T2.5, T3.2 et T3.3** (HOM-593, sans ADR : contrôle automatique, aucune fiche, aucun protocole, gate ni agent modifié). `scripts/stage_lint.py` : la règle `frontmatter` refuse un `review_class` hors de l'énumération lue dans la ligne `review_class: <a|b|c>` du `stage-definition.md` de chaque workflow (les 67 fiches des trois workflows sont conformes) ; nouvelle règle facultative `compartiments`, activée pour `core` par `body_sections: [Objectif, Steps, Sensors, Learn]` dans `core/common/stage-lint.json` : titre `##` hors gabarit, section absente, ordre différent. La cohérence ✅ / ➖ de la matrice reste portée par `matrice-scopes` (HOM-590). `scripts/workflow_check.py`, contrôle `redaction` : ⚠️ sur toute commande d'outil écrite en code dans un `.md` de `core` hors `plateforme.md` et hors exemptions de sa règle (harnais `python3`, Git local sans publication, suppression ni réécriture), chaque commande d'une chaîne contrôlée seule ; 35 commandes actuelles, toutes exemptées. Vérifié par mutation : `review_class: granular`, `## Clôture et couverture` et `## Flux ADR` en `##`, ✅ / ➖ inversés, `git push`, `gh pr create`, `git commit --amend`, `python3` hors harnais, `curl` en citation, commande enchaînée après une commande exemptée, `/usr/bin/git push` sont signalés. Tests : `scripts/tests/test_stage_lint_core.py`, `scripts/tests/test_workflow_check.py`, `CONTRIBUTING.md`.
- **`core` : axes, `review_cap` et ordre de désambiguïsation validés par un schéma déclaratif** (HOM-592, sans ADR : contrôle automatique, aucune valeur de scope, aucun gate ni stage modifié). `core/common/stage-lint.json` : nouvelle clé `scope_schema` (énumérations ordonnées de `depth`, `verification`, `review_cap`, `skeleton` ; mapping `verification` → `review_cap` ; exception nommée `express`, vérification `standard` et `review_cap: advisory`, avec son motif ; plancher `depth` ≥ `standard`, `verification` ≥ `renforcé` et aucun `review_cap` sur `security-patch` et `enterprise` ; ordre de priorité ; défaut `standard`). `scripts/stage_lint.py` : nouvelle règle facultative `schema-scopes`, activée pour `core`, qui confronte au schéma les 8 fichiers `core/scopes/*.md` et la vue de `core/common/protocols/scopes-and-axes.md` (ligne d'ordre, ligne « Défaut », tableau des axes). `scopes-and-axes.md` : l'ordre et le tableau des axes sont déclarés vue contrôlée ; la phrase du mapping nomme l'exception `express`, que le tableau MAP-001 d'ADR-0010 ne montrait pas. `core/scopes/README.md` : `review_cap: none` retiré (absent = pas d'abaissement), l'ordre de désambiguïsation n'est plus recopié (renvoi à la vue). Tests : `scripts/tests/test_stage_lint_core.py` (26 cas), `CONTRIBUTING.md`.
- **`core` : le nombre d'interventions humaines par scope est calculé depuis les fiches et contrôlé par le lint** (HOM-591, sans ADR : contrôle automatique, aucun gate ni stage modifié). `core/common/protocols/scopes-and-axes.md` : la phrase « `poc` 2, ou 3 avec ADR ; `express` 3, ou 4 avec ADR ; les six autres scopes : 5 » devient la section « Interventions humaines par scope », un tableau du minimum au maximum avec les gates toujours présents et les gates selon le cas, condition comprise (`poc` 2 à 3, `express` 2 à 4, six autres 3 à 5 : OpenSpec et déploiement sont désormais comptés comme conditionnels). `scripts/stage_lint.py` : nouvelle règle facultative `interventions-humaines` (clé `interventions_table`), activée pour `core` ; le décompte (`gated_stages`, `interventions`, `declared_scopes`) y est la seule règle, appelée par `scripts/workflow_map.py` (sortie de la carte inchangée). Tests : `scripts/tests/test_stage_lint_core.py`, `CONTRIBUTING.md`.
- **`core` : les ✅ / ➖ de la matrice stage × scope sont contrôlés par le front-matter** (HOM-590, sans ADR : contrôle automatique, aucun gate ni stage modifié). Nouveau champ facultatif `scopes_alleges` (`core/common/protocols/stage-definition.md`) : scopes sous lesquels la fiche décrit un traitement réduit, inclus dans `scopes` et cités dans le corps. Posé à `[poc, express]` sur `feasibility-constraints`, `openspec-context`, `requirements-analysis` (Step 1 : niveau Minimale sous ces scopes, Depth par défaut de leur fichier de scope), `openspec-proposal`, `deliverables-breakdown`, `design-and-decisions` et `security-consistency-check`. `scripts/stage_lint.py` : `frontmatter` contrôle la forme du champ ; `matrice-scopes` exige ➖ sur un scope allégé et ✅ sur un scope actif non allégé. `core/common/protocols/scopes-and-axes.md` : légende (la fiche fait foi), ligne « Ideation (1.x) » remplacée par `intent-capture`, `scope-definition` et `intent-scope-approval` (✅ sous `poc` et `express`, aucun allègement décrit), `existing-context-loading` ✅ sous `standard` et `mvp`. `scripts/workflow_map.py` affiche `allégé:`. Tests : `scripts/tests/test_stage_lint_core.py`, `CONTRIBUTING.md`.
- **`core` : la matrice stage × scope marque `poc` ✅ sur `consolidation-handoff` et `delivery-handoff`** (HOM-586, sans ADR : alignement de la vue lisible sur les fiches, aucune règle modifiée). `core/common/protocols/scopes-and-axes.md`, matrice stage × scope : la cellule `poc` passe de ➖ à ✅ sur les deux lignes, comme `express`. Les deux fiches s'exécutent à l'identique sous `poc` et `express` (`consolidation-handoff`, Step 1 « Sous `express` et `poc` » ; `delivery-handoff` sans traitement par scope), et ADR-0131 conserve le gate de consolidation sous `poc`. Fiches de stage et `stage_lint.py` inchangés ; le contrôle ✅ / ➖ par le lint relève de HOM-590 et HOM-593.
- **`core` : deux fiches d'Inception reviennent au corps en trois compartiments** (HOM-585, sans ADR : niveau de titre, aucune règle modifiée). `core/common/stages/inception/deliverables-breakdown.md` : `## Clôture et couverture` devient `###`, dernière sous-section de `## Steps`. `core/common/stages/inception/design-and-decisions.md` : `## Flux ADR — impact structurant = Oui` devient `###` sous `## Steps`, et sa sous-section « Reflet du cycle de vie de l'ADR sur le statut d'issue » passe en `####`. Les deux sections sont désormais lues comme instructions de `Steps` par `stage_lint.py` (contrôle `garde-fou-ordre`). Texte, titres et renvois inchangés ; `stage-definition.md` et `stage_lint.py` inchangés.
- **`core` : la part +10 % « revue pair » de la checklist d'architecture est la revue d'un pair humain** (HOM-584, sans nouvelle ADR : amendement d'ADR-0043). `core/common/protocols/architecture-checklist.md` § 3 : prédicat de la part (pair humain distinct de l'humain qui accepte l'élément, aucun agent ; à tout moment ; trace = commentaire d'un humain sur l'issue nommant l'élément et le pair, éventuellement rapporté ; constat cité par le coordinateur dans la piste d'audit, part à 0 sans annonce ou en cas de doute ; distinction revérifiée à l'acceptation, part remise à 0 si l'acceptant est le pair ; plafond à 90 % sans second humain). Préambule et sections 2, 4 et 6 : renvois au prédicat. `core/common/protocols/reviewer.md` : les revues d'agents (proposition, ADR, contrôle final) n'alimentent pas cette part. Barème 80/10/10, gate à 80 %, gabarit d'état et sensor `checklist-progress` inchangés.
- **`core` : la règle de neutralité de `plateforme.md` déclare ses exceptions harnais local et Git** (HOM-582, sans nouvelle ADR : amendement d'ADR-0134, aucune commande déplacée). `core/common/protocols/plateforme.md`, « Règle » : les commandes du harnais local (`python3` et scripts de `core/scripts/`, de `core/sensors/` et de la skill `laya`, `$CORE_HOME`, exécution locale sans appel à la plateforme) et les commandes Git locales de mise à disposition (branche, commit, staging par hunk ; ni publication, ni suppression, ni réécriture d'historique) sont exclues de la règle, qui reste entière pour la plateforme d'exécution, les syntaxes de mention et les identifiants de statut. Les 43 lignes concernées hors README (hooks des agents, manifestes de sensors, `gates.md`, `stage-protocol.md`, `sensors-execution.md`, `conductor.md`, fiches de stage, `delivery-handoff.md`) restent en place. ADR-0134 : entrée d'amendement datée.
- **`core` : les conditions du bloc `revue` ne sont plus réécrites en prose** (HOM-581, sans ADR : suppression d'un doublon, aucune règle modifiée). `core/common/conductor.md`, puce « Impacts de sécurité » : l'énumération « sur impact critique ou doute » est remplacée par les champs `ciblee_requise` et `adr_complete` du bloc `revue` de `impacts_securite.json` et un renvoi à `security_impact.py`, seule source des conditions. `core/common/protocols/reviewer.md` § 2 : la revue ciblée de la proposition suit `ciblee_requise` (critères « impact critique, doute, impact sans ADR » et formule `ciblee_requise: false` retirés) ; la revue d'ADR complète suit `adr_complete`. Mêmes renvois pour les autres copies : diagramme de séquence de `conductor.md`, `governance-security.md` (rôle du Reviewer de sécurité, § revues ADR et proposition, plancher SG-3), `design-and-decisions.md` Step 3 et `openspec-proposal.md` Steps 4 (`--sans-adr`) et 5. Le principe « requise par défaut, jamais allégée » (SG-3) est conservé.
- **`core` : le cycle de vie de l'ADR n'est plus recopié dans `outputs` de `deliverables-breakdown` ni dans le conductor** (HOM-580, sans ADR : suppression d'un doublon, aucune règle modifiée). `core/common/stages/inception/deliverables-breakdown.md`, champ `outputs` du front-matter : réduit aux sorties réelles (`decoupage_livrables`, unités de travail et agent par unité, issue ADR parente puis sous-issues sur impact structurant, issues directes en réserve sinon), avec renvoi aux Steps 3 et 4 et à `design-and-decisions` « Reflet du cycle de vie de l'ADR sur le statut d'issue » ; retrait de la machine à états (`Proposed`, blocages, annulation en cascade, archivage OpenSpec, `ADR Acceptée`). `core/common/conductor.md` § « Garde-fous », « ADR obligatoire sur impact structurant » : les issues du gate et la clôture `ADR Acceptée` sont remplacées par l'invariant « aucun livrable avant l'acceptation humaine de l'ADR » et un renvoi aux deux sources uniques.
- **`core` : la checklist d'architecture du conductor se limite à un renvoi** (HOM-579, sans ADR : suppression d'un doublon, aucune règle modifiée). `core/common/conductor.md` § « Checklist d'architecture (état d'avancement) » : retrait de la copie partielle du barème 80/10/10, des +10 %, du gate `< 80 %` / `≥ 80 %`, de la traçabilité et de la copie publiée (la copie omettait Arrimages, le dénominateur dynamique et la revue pair). La section ne garde que le fichier d'état, le renvoi à `protocols/architecture-checklist.md`, source unique, et les garde-fous. La puce « Checklist d'architecture » de « Publication dans l'espace documentaire » renvoie à la section 1 du protocole ; l'entrée de la liste des protocoles ne cite plus de valeur chiffrée.
- **`core` : antécédent explicite dans l'exception `reviewer: Reviewer de sécurité`** (HOM-576, sans ADR : correction de prose, aucune modification de règle ni de schéma). `core/common/protocols/stage-definition.md` § « Règles de cohérence (advisory) » : « Ce stage déclare `reviewer: Reviewer de sécurité` » → « `security-consistency-check` déclare `reviewer: Reviewer de sécurité` », pour lever l'ambiguïté avec le stage producteur de Construction (`walking-skeleton`, `detailed-deliverables`) ; les deux autres exceptions sont conservées. Conforme au front-matter de `core/common/stages/construction/security-consistency-check.md`.
- **`core` : casse de « Architecte Cybersécurité » alignée sur `display_name`** (HOM-575, sans ADR : correction orthographique, aucune modification de fonction ni de routage). 12 occurrences dans 9 fichiers du workflow `core` (fiches d'agents, protocoles, fiche de stage, scope `security-patch`, sensor `data-lifecycle`) passent de « Architecte cybersécurité » à « Architecte Cybersécurité », conformément à `core/agents/cybersecurity-architect-agent.md:3` et à la comparaison sensible à la casse de `stage_lint.py`. `description:` libre de la fiche d'agent et README exclus. `stage_lint.py --root . --workflow core` : 20 stages, 0 écart.
- **`core` : correspondance `review_class` ↔ nature de revue explicite, `granular` retiré** (HOM-574, sans ADR : correction de documentation ; s'appuie sur ADR-0009). `core/common/protocols/reviewer.md` § 1 : `review_class: advisory` ou `granular` selon le stage → `review_class: advisory` pour la revue de cohérence ; § 2 : `review_class: adversarial` pour la revue de sécurité. `core/common/protocols/stage-definition.md` § `review_class` : correspondance énoncée (`advisory` si revue de cohérence, `adversarial` si revue de sécurité, `none` sans revue indépendante). Aucune fiche de stage ni règle modifiée.
- **Skill `architecture-donnees-gabarits` : corrections de la revue finale et alignement TOGAF** (HOM-541). `references/protection-donnees.md` : Loi 25 présentée comme loi modificatrice des deux lois québécoises (suppression de « PPL 78 »), obligations communes (sécurité, destruction, responsable, EFVP, incidents, communication hors Québec), PIPEDA nommé avec la LPRPDE, sans date d'entrée en vigueur, sanctions par secteur (25 M$ ou 4 % et 10 M$ ou 2 % pour le privé, à vérifier), LPRPDE : transfert à un tiers par responsabilité et non par adéquation, seuils CCPA/CPRA corrigés, typos. Fiches `databricks`, `microsoft-fabric`, `sap`, `snowflake`, `denodo`, `ibm-guardium` : chiffres de prix retirés (une seule source datée, `cout_plateformes.py`, qui affiche un avertissement de péremption au-delà de 12 mois). `choix-plateforme.md` : colonne « Catégorie » et règle de source de vérité (la fiche fait foi). `choix-patron.md` : patrons complémentaires du catalogue `architecture-solution-gabarits`. `SKILL.md` : mention d'issue retirée, périmètre de `cout_plateformes.py` précisé. **Indépendance** : plus aucune référence à une autre skill (`architecture-solution-gabarits`, `create-architecture-decision-record`, `laya`) ; le scoring Laya (`scripts/scoring_plateformes.py`, contrat, tests) est retiré de la skill, reste dans l'historique git (HOM-536). Nouveau `references/alignement-togaf.md` (ADM, principes de données, livrables de la phase C, briques ABB/SBB, contrôle de conformité, rattachement à l'architecture d'entreprise sans nouvelle rubrique).
- **Skill renommée `data-architecture` → `architecture-donnees-gabarits`** (HOM-537). Répertoire, champ `name`, `README.md`, `CHANGELOG.md`, renvois des gabarits `06` et `15` de `architecture-solution-gabarits` et référence de l'agent `data-architect-agent` (`core/agents/`) mis à jour. Les entrées d'historique ci-dessous utilisent le nouveau nom.
- **Dédoublonnage des patrons de données** (HOM-537). Les fiches `cqrs`, `event-sourcing`, `transactional-outbox` et `transactional-inbox` sont retirées de `architecture-solution-gabarits/patron-architecture/` (catalogue de 45 à 41 patrons) : ces patrons sont portés uniquement par la skill `architecture-donnees-gabarits` (`patrons/`). Le contenu propre aux fiches retirées (prérequis, verrouillage `SKIP LOCKED`, déduplication et ordre côté Inbox, versioning des événements, piliers) est repris dans `outbox-inbox`, `cqrs` et `event-sourcing`. Les gabarits `06` et `15` et le `SKILL.md` de `architecture-solution-gabarits` renvoient vers `architecture-donnees-gabarits`.
- **Skill `architecture-donnees-gabarits` : 16 plateformes ajoutées** (HOM-537). Nouvelles fiches `plateformes/` : Azure (`azure-data-lake-storage`, `azure-synapse`, `power-bi`, `azure-cosmos-db`), AWS (`aws-glue`, `aws-athena`, `aws-redshift`, `aws-opensearch`, `aws-dynamodb`, `aws-rds-aurora`), `talend`, `debezium`, `microsoft-purview`, `apache-spark`, `neo4j-graphe` (et autres bases graphe), `elasticsearch`. `references/choix-plateforme.md` : lignes ajoutées au tableau de sélection existant et à la matrice d'intégrations. `references/mapping-patrons-plateformes.md` : vue d'ensemble réorganisée en plateformes × patrons (22 lignes) ; lignes ajoutées aux tableaux de détail avec complexité, effort et coût indicatifs, seulement pour les patrons auxquels la plateforme convient (lignes « non applicable » retirées). **Six patrons ajoutés** dans `patrons/` au format du catalogue `architecture-solution-gabarits` : `etl-elt`, `data-virtualization`, `reverse-etl`, `data-sharing`, `data-mesh`, `data-vault-dimensionnel` ; Saga et publication-abonnement ne sont pas repris (déjà dans `architecture-solution-gabarits`). `references/choix-patron.md` : besoins, matrice de compatibilité et pièges étendus. Les douze fiches de `patrons/` suivent le format du catalogue `architecture-solution-gabarits` (les six d'origine sont réécrites ; les services par plateforme passent dans « Prérequis > Infrastructure », uniquement pour les plateformes concernées). `SKILL.md` : liste des plateformes, description et déclencheurs. Hors périmètre : `cout_plateformes.py` et `scoring_plateformes.py` ne couvrent toujours que les six plateformes principales.
- **Skill `architecture-donnees-gabarits` : guide de choix et d'intégration des plateformes** (HOM-536). Nouveau `references/choix-plateforme.md` : tableau de sélection rapide par plateforme (cas d'usage adaptés, simplicité d'intégration, sécurité native, pièges, intégrations natives), matrice d'intégrations inter-plateformes avec règle de décision (natif en écosystème unique, fédération Denodo en multi-plateforme), sélection en trois critères. **Scoring Laya** : nouveau `scripts/scoring_plateformes.py` + contrat `scripts/plateformes/scoring-plateformes.questions.json` (une question par critère × plateforme, appel Laya en une passe, agrégation pondérée déterministe, échec fermé) ; tests `scripts/tests/test_scoring_plateformes.py`. Critère « Sécurité » ajouté à la matrice pondérée (`references/aide-a-la-decision.md`, `gabarits/matrice-decision-donnees.md`, poids rééquilibrés à 100 %). `SKILL.md` : routage lazy loading mis à jour (le guide de choix est l'entrée unique du comparatif), description et déclencheurs enrichis.

### Fixed
- **`core` : la note des verification gates décrit les 5 phases en vigueur** (HOM-588, sans nouvelle ADR : amendements d'ADR-0005 et ADR-0006, aucun gate modifié). `core/sensors/gates.md` : la note « la matrice suivra l'ossature à 5 phases au stage ultérieur » est remplacée par l'état réel (4 frontières sur 5 phases, `entree-inception` contrôle aussi les artefacts d'Initialization et d'Ideation, frontière Initialization → Ideation volontairement sans gate) ; le libellé `frontiere` de `entree-inception` passe de « Entrée → Inception » à « Ideation → Inception », l'id ne change pas. `core/common/conductor.md` (chargement de l'architecture d'entreprise) aligné. ADR-0005 et ADR-0006 (IMP-002) : entrées d'amendement datées. Artefacts, checks et sensors inchangés.
- **`core` : l'évaluateur CDAE-IA de `project-bootstrap` est lancé par un chemin ancré sur `$CORE_HOME`** (HOM-587, sans ADR : alignement sur la convention d'invocation de `stage-protocol`, aucune règle modifiée). Step 3c : `python3 "$CORE_HOME/core/scripts/cdae_eligibility.py" evaluer ...` remplace le chemin relatif `core/scripts/cdae_eligibility.py`, qui échouait en « script introuvable » depuis le dépôt du projet et faisait tomber le verdict en `non_evalue`. `--description` est précisé relatif au projet (le script le résout sous `--projet`). L'arrêt du service s'écrit `python3 <scripts/ de la skill laya>/laya_ensure.py stop`, comme dans `openspec-proposal`. `cdae_eligibility.py` et ses tests inchangés.

### Added
- **`homelab` : mise à disposition par PR/MR, fusion sur seconde approbation humaine et alignement local** (HOM-569, ADR-0137 ; remplace partiellement ADR-0112). À la décision 2 de `human-granular-validation`, proposition par défaut ✅ `Commit + Push + PR/MR`, Redo `Commit seul`, Modify libre ; un seul accord couvre le niveau retenu, jamais la fusion. `remote-push` délègue à l'Experte d'archivage : création de la PR ou de la MR selon la forge détectée, lien et récapitulatif remontés, `401` / outil absent signalés comme blocage sans repli ni secret, prérequis propres à la plateforme confinés dans les protocoles `plateforme.md`. La fusion demande toujours une seconde approbation humaine explicite ; après confirmation, vérification du commit dans `origin/master`, bascule `master` et `git pull --ff-only` en préservant les modifications non commitées, arrêt sur divergence. Fichiers touchés : `common/agents/archiving-agent.md`, skill `git-delivery` (`SKILL.md`, `references/{gitlab,github,depot-externe}.md`), `remote-push.md`, `human-granular-validation.md`, `conductor.md`, `closure.md`, `governance-security.md`, `plateforme.md`, `homelab/agents/README.md`, `homelab/rules/phases/deploiement.md`, amendement d'ADR-0112.
- **`core` : publication dans l'espace documentaire de la plateforme** (HOM-550, ADR-0136 ; complète ADR-0134, dépend d'ADR-0048). Nouvelle primitive « espace documentaire » dans `plateforme.md` (copies à sens unique, recherche avant création, aucun secret ni donnée personnelle, retrait par l'humain faute de suppression sur Multica, via une mention qui liste les documents). Publiés : copie de la checklist d'architecture (créée à l'initialisation, mise à jour à chaque changement de %), copie de chaque ADR proposée (retirée à l'acceptation ou au rejet), livrables d'architecture à relire (retirés après le verdict). Fichiers touchés : `plateforme.md`, `conductor.md`, `architecture-checklist.md`, `stage-protocol.md`, `governance-security.md`, `project-bootstrap`, `design-and-decisions`.
- **Skill `architecture-donnees-gabarits`** (HOM-535) : architecture de données — modélisation (7 familles de bases, formes normales, ACID), plateformes (Snowflake, Microsoft Fabric, Databricks, SAP, IBM Guardium, Denodo), patrons d'architecture (Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa), règlementation protection des données (Québec, Canada, Europe, USA), aide à la décision (matrice pondérée, TCO). Structure lazy loading : `plateformes/` (une fiche par plateforme), `patrons/` (une fiche par patron), `references/` (bases-de-donnees, protection-donnees, aide-a-la-decision), `scripts/cout_plateformes.py` (calculateur de coût unique multi-plateformes), `gabarits/` (matrice-decision-donnees, modele-de-donnees). Intégrée à l'agent `data-architect-agent` (workflow `core`).
- **Rattrapage : section `## Workflow` dans les 44 skills existantes** (HOM-518), tous plugins. Le contrôle `scripts/validate_skill_workflow.py` ne signale plus aucune skill (48 conformes). Chaque skill porte aussi une section `## Critères de complétion` (critères observables adossés à un outil existant, boucle valider-corriger) ; la règle est dans `skill-authoring`. Les plugins `investment-assistant` et `rh-assistant` n'ont ni README ni CHANGELOG : non créés.
- **Contrôle final d'un workflow, `core` d'abord** (HOM-530, ADR-0133 ; complète ADR-0117, s'appuie sur ADR-0132 et ADR-0098). Nouveau `scripts/workflow_check.py <workflow>` (lecture seule, bibliothèque standard) : enchaîne `stage_lint`, `validate_agents`, `adr_index.py check` et les tests, puis contrôle liens, fichiers non référencés, cloisonnement, sécurité heuristique, rédaction et ADR actives des fichiers modifiés. Verdicts ✅ / ⚠️ / ⛔ / `indisponible` ; un ⛔ ou un contrôle indisponible bloque la livraison. Skill `workflow-modification` : étape de contrôle final (script, puis revues de cohérence et de sécurité en parallèle) et référence `controle-final.md`. `homelab`, `matching-cv-ao`, CI et hook : différés.
- **Relations entre ADR : verdict obligatoire et contrôles de remplacement** (HOM-528, ADR-0132 ; s'appuie sur l'immutabilité des ADR). Skill `workflow-modification` : chaque ADR retenue reçoit un verdict validé avec la fiche (`Remplace` total ou partiel, `Amende`, `Complète`, `Dépend de`), avec son effet (`supersedes`, entrée datée dans `Historique des amendements`, lien typé dans `Références`) ; le gabarit de fiche gagne la section « Relations avec les ADR existantes ». `scripts/adr_index.py` : `add` liste les ADR actives citées par la nouvelle ADR ou partageant un composant (10 au plus) ; `check` échoue sur une ADR `Superseded` sans remplaçante et sur un `superseded_by` dont la cible ne cite pas l'ADR dans `supersedes`, et avertit (code 0) d'un lien non typé dans `Références` pour les ADR créées à partir du 2026-12-20. Historique : `check` passe sans écart sur les 133 ADR ; les remplacements partiels (ADR-0108, ADR-0109) restent valides. Tests : `scripts/tests/test_adr_index.py`. Sensor `required-sections-adr` et skill `create-architecture-decision-record` inchangés ; verdict par Laya reporté après mesure.
- **`core` : outillage d'audit et verrou « aucun README comme référence »** (HOM-522, sans ADR : outil de contrôle ; s'appuie sur ADR-0128). `scripts/workflow_map.py` lit aussi `common/agents/` (plus de `(?)` pour l'Experte d'archivage et l'Agent de notifications, dans `core` comme dans `homelab` ; un agent commun n'est listé dans « Agents » que s'il est cité par un stage) et affiche, par scope, le nombre d'interventions humaines (gates `light`, `granular`, `explicit` des stages actifs, stages conditionnels nommés) : sur `main`, 5 par scope dont 2 conditionnels (`openspec-proposal`, `deployment-under-validation`), 4 sous `poc`. `scripts/stage_lint.py` gagne deux règles facultatives, activées pour `core` seulement (`enabled_rules`, clé `conductor` de `core/common/stage-lint.json`) : `conducteur-stages` (le tableau des phases de `conductor.md` liste exactement les stages des fiches, chacun sous la phase de son dossier) et `readme-reference` (aucun `.md`, `.json` ou `.py` du workflow ne renvoie à un `README.md` : lien vers un README existant ou chemin qualifié par le nom du workflow ; un `README.md` nu du projet ou du client reste autorisé). Un seul écart révélé et corrigé : la phrase de principe du conducteur (§ Références) ne cite plus de chemin de README (sens inchangé). `core/agents/README.md` marque `client-presentation-agent` et `sales-proposals-agent` « hors flux ». Hook `pre-commit` et CI `validate-stages` surveillent aussi le conducteur, les protocoles, `rules/`, `scopes/` et les scripts Python du workflow (CI : aussi `workflow_map.py` et `scripts/tests/`). `homelab` et `matching-cv-ao` n'activent aucune règle facultative : contrôle inchangé. Tests : `scripts/tests/test_stage_lint_core.py`, `scripts/tests/test_workflow_map.py`. Graphe du workflow inchangé.
- **`core` : parcours du contrôle final sous `poc` et `express`** (HOM-514, ADR-0127 ; amende ADR-0117). `security-consistency-check` déclare deux voies exclusives (`requires_stage_any_of`) : `complet` (`standard`, `feature`, `infra`, `security-patch`, `mvp`, `enterprise` ; requiert `detailed-deliverables` et `design-and-decisions`, `livrables_detailles` obligatoire) et `allege` (`poc`, `express` ; requiert `design-and-decisions`, `couverture_solution` obligatoire, lot contrôlé = fichiers modifiés, inchangé). Le contrôle final reste actif sous les huit scopes et le plancher de sécurité est inchangé. `core/common/stage-lint.json` gagne `route_scopes` et perd l'entrée `tolerated` `scope-prerequis` (5 tolérances restantes) ; `strict` conservé, `stage_lint.py --workflow core` sans écart. `stage-definition.md` de `core` documente `requires_stage_any_of` et `required_on` ; `scopes-and-axes.md` porte le tableau des voies. Aucun champ ni règle de lint nouveau. Tests : `scripts/tests/test_stage_lint_core.py`. Deux constats hors périmètre consignés dans l'ADR : `consolidation-handoff` exige `controle_securite_coherence` alors que le contrôle final est sauté sous `express` sans déploiement ; la frontière `construction-operation` exige `livrables_detailles` sans producteur actif sous `poc` et `express`.
- **`core` : éligibilité CDAE-IA calculée par Laya en Initialization** (HOM-515, ADR-0125 ; amende ADR-0114 et ADR-0006, s'appuie sur l'évaluateur `tous_les_oui` de la skill `laya`). Nouveau Step 3c de `project-bootstrap`, sous tous les scopes et sans question à l'humain : `core/scripts/cdae_eligibility.py` (sous-commande `evaluer`) lit la description du projet, le `README.md` du projet et celui du client, puis mesure le contrat `core/scripts/cdae/cdae-ia.questions.json` (dix questions, une par critère des sections 1.1 à 1.3 de la skill `cdae-ai-eligibilite`, seuil provisoire 0,9, calibration différée). `oui` seulement si toutes les questions sont « oui » sans doute ; sinon `non` (`critere_non`, `doute` à confirmer, ou `non_evalue` si le service est indisponible : jamais `oui` par défaut, sans blocage). Une déclaration `CDAE-AI: Oui|Non` de la description prime, sans appel à Laya. Sortie `verdict_cdae_ai.json` dans le répertoire de relecture. Le stage `cdae-ai-eligibility` est supprimé (21 stages deviennent 20 ; Inception garde deux gates granulaires) : `intent-scope-approval` consomme `verdict_cdae_ai` et propose l'écriture de `CDAE-AI` dans la description en ligne distincte (Keep / Modify / Redo), sauf verdict non évalué ou valeur déjà présente. L'estimation du crédit reste à la demande, hors `project-bootstrap`. Initialization se qualifie « sans question à l'humain » (plus « déterministe »). Matrice stage × scope, `stage-lint.json` (entrée `tolerated` retirée), conducteur, fiche de l'Architecte de solution et skill `cdae-ai-eligibilite` alignés. Tests : `core/scripts/tests/test_cdae_eligibility.py`.
- **`core` : validation des fiches de stage par `stage_lint`** (HOM-503, sans ADR : outil de contrôle). Quatre règles facultatives, activées par `enabled_rules` dans `<workflow>/common/stage-lint.json` (sans la clé, aucun changement pour `homelab` et `matching-cv-ao`) : `matrice-scopes` (matrice stage × scope confrontée aux `scopes` des fiches, clé `scope_matrix`), `gate-artefact` (chaque artefact de `sensors/gates.md` a un producteur), `agent-inconnu` (agents des fiches confrontés aux `display_name`), `adr-dans-workflow` (aucun numéro ni lien d'ADR dans les fichiers du workflow hors `README.md`). Nouveau `core/common/stage-lint.json` : plafonds de gate (`initialization` none, `ideation` light, `inception` et `construction` granular, `operation` explicit), `strict: true`, 7 écarts tolérés avec motif (`requirements-analysis`, `mockups`, `cdae-ai-eligibility`, `project-bootstrap`, `completion-notification`, `deployment-under-validation`, `security-consistency-check`). Corrections de `core` : `requires_stage` complétés (`intent-scope-approval`, `scope-definition`, `deliverables-breakdown`, `design-and-decisions`, `existing-context-loading`) ; `demande_brute_consignee` (`intent-capture`), `adr_conception` (`design-and-decisions`), `adr_a_jour` et `coherence_doc_adr` (`security-consistency-check`) ajoutés aux `produces` ; `scope_confirme` et `scope_et_axes_confirmes` remplacés par `intention_perimetre_approuves` dans `gates.md` (tests d'attestation mis à jour) ; matrice de `scopes-and-axes.md` alignée sur les fiches (lignes `walking-skeleton`, `mockups`, `cdae-ai-eligibility`, `deployment-under-validation`, `completion-notification`) ; numéros et liens d'ADR retirés de 7 fichiers. Hook `pre-commit` et CI `validate-stages` surveillent aussi `scopes-and-axes.md`, `sensors/gates.md`, les manifestes de sensors et les agents ; `CONTRIBUTING.md` documente les règles. Tests : `scripts/tests/test_stage_lint_core.py`.
- **`core` : script d'impacts de sécurité combiné à Laya** (HOM-502, ADR-0123 ; amende ADR-0117 et ADR-0122, s'appuie sur l'évaluateur `tous_les_oui` de la skill `laya`, ADR-0071). Nouveau Step 1b de `design-and-decisions`, sous tous les scopes : `core/scripts/security_impact.py` (sous-commandes `lancer`, `verifier`, `ecarter`) lit la demande, les entrées touchées du registre, la classification des données et les diagrammes, mesure un contrat par pack (`core/scripts/securite/`, huit fichiers, règle `tous_les_oui`, questions en français « un impact est-il possible ? ») et écrit `impacts_securite.json` dans `.a-valider/<issue>/` (`SI-nnn` stables, catégorie `STRIDE-S`, `OWASP-A01`…, source et empreinte, mode `laya` ou `regle`, confiance, statut `détecté` ou `à confirmer`). Socle toujours actif : STRIDE (6) et OWASP Top 10 (10) ; NIST CSF et COBIT avec `--risques-documentes` ; PCI DSS, GDPR, Loi 25 et LPRPDE seulement par `--norme <pack>=<id du commentaire de l'humain>` (refus sans référence). Règles déterministes : flux externe sur un diagramme fourni, renseignement personnel dans la classification. Doute, échec fermé, entrée absente ou service indisponible : impact « à confirmer » (un par pack en mode dégradé), jamais un silence. Chaque impact est tracé puis converti en `EX-nnn` de domaine `securite`, une ligne du gate (Step 5, ou gate unique sous `express` et `poc`) ; `verifier` signale un `SI-nnn` sans exigence ni écart tracé. Ce n'est pas un sensor : le plancher SG-3 est inchangé (revue de l'ADR et contrôle final). Artefact `impacts_securite` produit par `design-and-decisions`, consommé (facultatif) par `security-consistency-check` (qui requiert désormais `design-and-decisions`), exigé à la frontière `inception-construction` (`gates.md`, sonde par fichier dans `sensor.py`). Seuil provisoire `min_confidence` 0,9, orienté rappel : **la calibration reste à faire** (différée par l'humain). Skill `laya` ajoutée à l'Architecte de solution ; renvois dans `conductor.md`, `governance-security.md`, `reviewer.md`, `consolidation-handoff.md` et `CONTRIBUTING.md`. Tests : `core/scripts/tests/test_security_impact.py` (faux scripts de la skill, vrai moteur contre un faux serveur). `stage_lint` sur `core` : 16 constats avant et après (aucun nouveau). Le guide d'utilisation PDF de `core` est à régénérer (HOM-504).
- **`matching-cv-ao` : export de CV séparé de l'acquisition, contrôle ATS** (HOM-510, ADR-0118, ADR-0119, ADR-0120). Nouveau stage `export-cv` (Clôture, Gestionnaire CV, sans gate) et scope dédié `export-cv` : le CV livrable (PDF converti depuis le DOCX rempli, ou DOCX ; Markdown sur demande) est produit depuis le dernier YAML, sans lecture de CV source ni matching. Gabarit `cv-entretien` par défaut (types `cv-entretien`, `cv-long`, `cv-<client>` ; `cv-court` retiré). Un livrable du même format et gabarit de moins de 7 jours, et non antérieur à la dernière modification du YAML, est réutilisé ; sinon il est régénéré (durées et mois recalculés au rendu, YAML inchangé) puis l'ancien livrable du même format et gabarit est supprimé. `mise-a-jour-cv` se limite aux données (gate explicite conservée). Skill `cv-generation` réduite à la production, `cv-analyse` reprend la mise à jour des données et porte la règle de recalcul des durées et des mois (plugin `rh-assistant` 0.2.0). Nouveau script `scripts/ats_check.py` (règles ATS, bloquant pour `cv-entretien`, avertissement pour les autres gabarits) et ses tests ; règles de rédaction du livrable, texte courant justifié et sous-paragraphes de mandat « Projets » puis « Responsabilités et réalisations » (Titre 3) quand un mandat porte les deux (gabarit `cv-entretien.docx` mis à jour). Scopes, README, conducteur et fiche du Gestionnaire CV alignés. `stage_lint.py` : 15 écarts avant et après, aucun nouveau. Prérequis humain : styles Titre 1 / Titre 2 dans `cv-entretien.docx` (fait) ; la langue `fr-FR` et les propriétés du document sont réglées par l'agent à la production.
- **Skill `laya` : évaluateur de règle `tous_les_oui`** (HOM-497, plugin `general-purpose-assistant` ; amende ADR-0071). Retourne tous les « oui » d'un lot de questions (liste dans l'ordre du contrat, sans doublon) et la liste des questions en doute (`doutes`) ; route `auto` sans doute, `review` sinon. Les évaluateurs `premier_oui`, `plus_fort_score` et `etapes`, la garde de preuve, l'échec fermé et l'artefact ne changent pas ; aucun workflow modifié. Le rapport du journal compte à part les passages multi-étiquettes. Premier usage prévu : impacts de sécurité (HOM-502). Calibration du seuil : différée.
- **Stage `remote-push` : push des fichiers déposés vers le dépôt distant** (HOM-490, ADR-0112). Nouveau stage de Déploiement après `file-deposit`, `vault-keys-write` et `version-key-write`, avant `kestra-deployment`. Le Tech Lead délègue à l'Experte d'archivage le commit et le push sur une branche dédiée (push seul, sans force, sans PR/MR). L'autorisation de dépôt (`autorisation_depot`) couvre le push : la décision 2 de `human-granular-validation` montre le dépôt distant et la branche. Un échec avertit l'humain sans bloquer ; `closure` indique « poussé » ou « non poussé ». Rôle « Experte d'archivage » ajouté à `plateforme.md`, `governance-security.md` et au README des agents.
- **Skill `workflow-modification`** (HOM-475, plugin `general-purpose-assistant`) et renvois dans `AGENTS.md` et `CONTRIBUTING.md` : toute modification de workflow consulte les ADR pertinentes par l'index local (`adr_index.py`), passe par une fiche de changement non versionnée, puis une ADR si elle est structurante. Règle de mise à jour de l'index à chaque rédaction ou amendement d'ADR.

### Changed
- **`core` : neutralité de plateforme, mécanismes concrets dans `plateforme.md` seulement** (HOM-530, ADR-0134 ; complète ADR-0107, remplace ADR-0038 devenue `Superseded`). `plateforme.md` porte les primitives neutres (annuaires, mention active, accusé de déclenchement, statut en sept termes dont « en réserve » et « annulé », piste d'audit, pièce jointe, étiquette de notification, description de projet) et regroupe commandes, syntaxe de mention et correspondance des statuts. Neutralisés dans 14 fichiers de `core` : `governance-security`, `stage-protocol`, `output-format`, `reviewer`, `stage-definition`, `architecture-entreprise`, conducteur, `RULE-WS-003` et six fiches de stage (`delivery-handoff`, `feasibility-constraints`, `deliverables-breakdown`, `design-and-decisions`, `intake-framing`, `project-bootstrap`). Le conducteur charge `plateforme.md` au démarrage. Comportement inchangé sur la plateforme actuelle ; plus de repli sur fichiers (halt-and-ask), le hook d'écriture et l'audit par fichier des sensors restent. Le contrôle de rédaction de `workflow_check.py` signale la plateforme, la syntaxe de mention et les identifiants de statut.
- **`core` : guide d'utilisation v2.1 et compteurs de fiches de stage remis en accord avec `main`** (HOM-527, sans ADR : documentation). Guide PDF régénéré depuis le gabarit de la skill `guide-utilisation-workflow-generation` (26 pages, 24 avant) sur la carte `workflow_map.py core` (20 stages, 5 phases). Corrige : impacts de sécurité exécutés par `openspec-proposal` (Step 4, sur le brouillon, avant le gate) et relancés par `design-and-decisions` (Step 1b) ; revue de sécurité ciblée de la proposition (conditionnelle, sans gate) ; aucune revue pour `mockups` et `requirements-analysis` ; revue de l'ADR complète aussi sur impact critique ou douteux ; `openspec-context` en ligne et sauté sans spécification ; sous `poc` et `express`, `openspec-proposal` sans gate propre (gate de l'ADR s'il y a une ADR, sinon gate unique), contrôle final toujours produit (« sans objet » sans déploiement ni action à impact) ; diagramme 5.1 (deux flèches ajoutées) et annexe des scopes alignés. Compteurs : `AGENTS.md` et `README.md` donnent 20 fiches de stage pour `core` ; les compteurs périmés qui figuraient sous `homelab` (26, 28, 30) passent à 35 fiches sur 6 phases, d'après `workflow_map.py homelab`.
- **`core` : cohérence finale des gates sous `poc` et `express`, contrôle final toujours produit** (HOM-526, ADR-0131 ; amende ADR-0115, ADR-0117, ADR-0121, ADR-0127, ADR-0129 et ADR-0130). Aucun gate humain ajouté. Sous `poc` et `express`, `openspec-proposal` n'a plus de gate propre ; le gate de l'ADR est conservé dès que l'impact structurant est `Oui` et porte alors en tête les lignes du registre, des impacts, de la revue ciblée, de la spécification et de la couverture (la spécification reste validée avant l'ADR) ; sans ADR, ces lignes et les choix non couverts vont au gate unique de `consolidation-handoff`. Interventions humaines : `poc` 2 (3 avec ADR), `express` 3 (4 avec ADR), autres scopes inchangés (5). `security-consistency-check` passe en `ALWAYS` : il produit toujours `controle_securite_coherence` (sans déploiement sous `poc` et `express` : « sans objet : plancher OWASP / STRIDE actif », aucune revue ; sans ADR : `adr_a_jour` et `coherence_doc_adr` « sans objet : aucune ADR »), ce qui lève l'entrée obligatoire sans producteur de `consolidation-handoff`. Nouveau champ de front-matter facultatif `gate_par_scope` (`{scope: none|conditional}`) : validé par `stage_lint` (règle `frontmatter`), lu par `workflow_map.py` (décompte des interventions humaines, affichage du stage). Frontière `construction-operation` : l'attestation du coordinateur prime sur la sonde de fichier pour `adr_conception`, `adr_a_jour`, `coherence_doc_adr` et `livrables_detailles` (`sensor.py`, `gates.md`). Phrase tronquée de `core/scopes/express.md` rétablie. `requirements-analysis` (Step 4) et `reviewer.md` : lignes et rapport portés par le gate de l'ADR quand il y en a une, sous `poc` et `express`. Fiche de l'Architecture Solution & Intégration : chemin du conducteur d'un autre workflow retiré (interdiction conservée). Tests : `scripts/tests/test_core_gates_poc_express.py`, `test_workflow_map.py`, `test_stage_lint_scopes.py`, `core/scripts/tests/test_gate_attestation.py`. Aucun changement pour `homelab` et `matching-cv-ao`.
- **`core` : OpenSpec allégé (`inline`, sauté sans specs) et lot explicite sous `poc` et `express`** (HOM-521, ADR-0130 ; amende ADR-0121 et ADR-0127). `openspec-context` passe en `inline` et est sauté quand `openspec/specs/` est absent ou sans capacité (saut tracé sur l'issue, `capacites_touchees` non produit). `openspec-proposal` s'exécute `inline` sous `poc` et `express` (front-matter inchangé : `subagent`). `consolidation-handoff` et `scopes-and-axes.md` disent qui produit le lot sous `poc` et `express` (unité de travail unique du découpage) et où il se consigne (liste des fichiers modifiés sur l'issue avant le contrôle final). Aucun gate, stage ni arête ajouté ou retiré ; la carte ne change que d'une ligne (mode d'`openspec-context`). Mentions alignées dans `conductor.md` et `openspec-agent.md`. Test `scripts/tests/test_core_openspec_allege.py`.
- **`core` : revues de sécurité fondées sur l'impact critique, impacts identifiés avant le gate de la proposition** (HOM-520, ADR-0129 ; amende ADR-0117, ADR-0123, ADR-0008 et ADR-0009). Aucun gate humain ajouté (même carte : `reviewer` déclaré seulement par `design-and-decisions`, `security-consistency-check` et `deployment-under-validation`). Revues de cohérence de `mockups` et `requirements-analysis` retirées (`reviewer: null`, `review_class: none`). Le script d'impacts de sécurité passe de `design-and-decisions` à `openspec-proposal` (Step 4, appui de l'Architecte de solution) : il s'exécute sur le brouillon, avant le gate, avec `--avant-conception` (classification et diagrammes absents consignés `a_relancer`, détection déterministe sur la demande et le brouillon ; relance obligatoire au Step 1b de `design-and-decisions`, qui garde la première exécution sans OpenSpec). `security_impact.py` calcule `critique` par impact et le bloc `revue` (`ciblee_requise`, `adr_complete`) ; sous-commande `revue` (requise par défaut : fichier absent ou bloc modifié), `verifier --rapport-revue` (échec sur `a_relancer` ouvert, bloc modifié, revue requise sans rapport), options `--brouillon` et `--sans-adr` ; la demande et le registre sont toujours lus en entier, une autre source tronquée est un doute. Nouveau Step 5 de `openspec-proposal` : revue de sécurité ciblée (Reviewer de sécurité, sur l'issue d'origine, tâche close sans mention, un seul réveil), requise sur impact critique, doute ou tout impact sans ADR ; son rapport est affiché au gate. Revue de sécurité de l'ADR complète aussi sur impact critique ou doute. `design-and-decisions` : Architecte Cybersécurité et Reviewer de cohérence en appui (exclus de la ronde de production). `RULE-WS-001` et le contrôle d'admission des règles nomment le Reviewer de sécurité ; SG-3 précisé (un script peut ajouter ou approfondir une revue, jamais l'alléger) ; exceptions de `stage-definition`. 102 tests de `security_impact.py` (critique par catégorie, doute, service indisponible, avant la conception, relance, bloc modifié à la main) et `scripts/tests/test_core_revues.py`. Gabarit d'architecture d'entreprise : `EA-P-005` renommé « Security First » (plugin `architecture-assistant`). Le guide d'utilisation `core` v2.0 reste à régénérer ; la calibration du seuil Laya reste différée.
- **`core` : aucun README du workflow utilisé comme référence par un agent** (HOM-519, ADR-0128 ; amende ADR-0004, ADR-0011 et ADR-0046). Deux protocoles nouveaux portent les contrats qui vivaient dans des README : `learning-loop.md` (contrat du `## Learn`, couches et précédence de la mémoire de règles, cycle de vie et format d'une règle) et `sensors-execution.md` (verdict `indisponible`, codes retour, hook d'écriture, advisory par décision). Les 20 fiches de stage, le conducteur, `stage-definition`, `stage-protocol`, la fiche de l'Architecte de données et les docstrings de `sensor.py`, `sensorlib` et `post_write.py` renvoient aux protocoles. `core/rules/README.md` et `core/sensors/README.md` ne gardent que l'explication humaine ; les clauses SEC-1..5 et SG-1..6 restent uniquement dans `governance-security.md`. Les README du projet ou du client lus comme données (éligibilité CDAE-IA, branche cible) sont conservés : le conducteur distingue les deux et la phrase d'activation d'OpenSpec est bornée à sa règle. Graphe du workflow inchangé (`workflow_map.py core` identique). Les workflows `homelab` et `matching-cv-ao` font l'objet de demandes séparées.
- **Guide d'utilisation `core` v2.0** (HOM-504, sans ADR : documentation). Guide PDF régénéré depuis le gabarit de la skill `guide-utilisation-workflow-generation` sur l'état de `main` (24 pages, 16 avant). Reflète : Initialization en un stage (verdict CDAE-IA calculé par Laya), OpenSpec actif par défaut et placé phase par phase (nouvelle section 3.8), revues replacées (revue de l'ADR sans gate, contrôle final unique en parallèle, nouvelle section « Les revues : où et quand »), gate granulaire unique en Construction avec la ligne « commit + PR » distincte, rapports à l'humain au format léger (3.6), diagramme d'interactions 5.1 refait, flux ADR précédé de la spécification, section 9 refondue (registre `BA` / `EX`, couverture de la solution, matrice, checklist par couverture, architecture d'entreprise TOGAF par client, impacts de sécurité), annexe des scopes alignée et renumérotée 12. Deux sections nouvelles : 10 « Les sensors et les mécanismes de vérification » (contrôles d'une étape, frontières de phase, catalogue des 14 sensors, sensors par étape, garde-fous) et 11 « Les modèles décisionnels : l'exemple de Laya » (parcours, contrat et règles, usages impacts de sécurité et CDAE-IA, garde-fous, amélioration, calibration à faire). Section 6 : le coordinateur sur Multica est nommé « Tech Lead ». Trame de la skill `guide-utilisation-workflow-generation` : annexe au n° 12. Carte `workflow_map` : 20 stages, aucun écart bloquant (HOM-506).
- **Skill `workflow-modification` : carte de changement dans la fiche** (HOM-516, plugin `general-purpose-assistant`, sans ADR : outil de méthode). Un seul graphe Mermaid en couleurs des seuls éléments touchés (phases, stages, gates, agents, arêtes `requires_stage`) : rouge supprimé, vert nouveau, violet modifié, blanc inchangé. Conventions et exemple dans `references/carte-de-changement.md`.
- **`matching-cv-ao` : graphe des stages sans écart `stage_lint`, voies pour `format-cv`, contrôle strict** (HOM-517, ADR-0126 ; complète ADR-0118). 15 écarts avant, 0 après. `requires_stage` complétés : `classement-profils` et `livraison` requièrent `extraction-cv` (`cv-eligibilite`), `livraison` requiert aussi `remplissage-grille` et consomme `grille-remplie` (facultatif) ; `parse-ao` requiert `reception-ao` (il consomme `ao-pdf-received`) à la place de `chargement-cv`. `chargement-cv` ne requiert plus `reception-ao` ni ne consomme `ao-pdf-received` (aucun Step ne les lit, `reception-ao` est inactif sous `format-cv`). `grille-evaluation`, fournie par l'humain, sort de `consumes` de `remplissage-grille`. Deux voies, `ao` (`standard`, `complex`, `express`) et `cv` (`format-cv`) : `extraction-cv` (`ao-profils-recherches` obligatoire sur `ao` seulement, filtre d'éligibilité limité à `ao`) et `mise-a-jour-cv` (`livraison-finale` sur `ao`, `cv-profils` sur `cv`). Aucun `scopes` de stage ne change. Nouveau `matching-cv-ao/common/stage-lint.json` : `strict`, `route_scopes`, 3 écarts tolérés avec motif (`clients-contextes` lu par `parse-ao`, `ao-expertise-firme`, `cv-mis-a-jour`). Test : `test_matching_cv_ao_conforme_et_strict`. Hors périmètre, relevé : `sensors/gates.md` exige `ao-pdf-received` à la frontière Initialisation → Analyse, absent sous `format-cv`.
- **`core` : conformité des skills et des agents aux changements du workflow** (HOM-505, sans ADR : corrections de références). Skills `openspec-archiving` et `openspec-context-loading` : dossier d'archive `openspec/changes/archive/` (celui des stages et du sensor `openspec-valide`) ; `openspec-archiving` ne pose plus de question à l'humain, il vérifie les préconditions et signale ce qui manque. `deployment-under-validation` Step 5 : renvoi mort vers une section supprimée de la fiche de l'OpenSpec Expert remplacé par la skill `openspec-archiving`. `core/agents/README.md` : sensors déclenchés par le hook d'écriture complétés. Fiche du coordinateur : paragraphe en double retiré. READMEs des plugins `general-purpose-assistant` et `homelab-assistant` : l'Agent de notifications vit dans `common/agents/`.
- **`homelab` : attestation du serveur Home Assistant relue avant chaque appel d'écriture** (HOM-511, ADR-0124 ; complète ADR-0109, applique ADR-0107). Nouvelle primitive « Attestation du serveur d'outils » et section « Serveur d'outils Home Assistant » dans `plateforme.md` (paramètre `BestPracticeKey`, lecture du guide juste avant l'appel, identifiants de sauvegarde). `home-assistant-produce` : attestation indiquée par appel, YAML contrôlé contre le guide. `home-assistant-application` : relecture avant chaque appel concerné, refus avant écriture compté comme échec. Fiche de l'agent Expert Home Assistant : renvoi.
- **`core` : registre des besoins et exigences, couverture de la solution, matrice de traçabilité, checklist par couverture** (HOM-501, ADR-0122 ; amende ADR-0043, ADR-0050 et ADR-0116). `documentation/03-besoins_affaires_exigences.md` devient le registre unique : `BA-nnn` et `EX-nnn` jamais réutilisés, MoSCoW, domaine (`affaires`, `solution`, `technologique`, `securite`), statut (`actif`, `modifié`, `retiré`), issue d'origine ; sa matrice (une ligne par exigence : spécifications liées, solution et ADR liés, chapitres et paragraphes, `EA-…`, couvert) est tenue au dernier step de `detailed-deliverables` (Step 1 de `consolidation-handoff` sous `express` et `poc`). `requirements-analysis` établit l'impact de la demande sur le registre (Step 1c), chaque ajout étant une ligne du premier gate granulaire d'Inception. `design-and-decisions` gagne un Step 1 « Couverture de la solution » (artefact `couverture_solution`, verdicts d'architecture d'entreprise, réutilisation, enfermement, obsolescence) et ses steps sont renumérotés de 2 à 5 ; `design-and-decisions` et `deliverables-breakdown` sont actifs sous les huit scopes (profondeur minimale sous `express` et `poc`), ce qui corrige l'écart sous `security-patch`. La checklist déduit l'avancement des Besoins du décompte « couverts / total » (`Won't` et `retiré` hors dénominateur) ; une entrée non couverte ne bloque que la clôture de l'issue d'origine, sa seule sortie est un reclassement `Won't` par une décision séparée. Sensor `traceability` réécrit sur le registre (identifiants uniques, MoSCoW et domaine, besoin ↔ exigence, lignes complètes, renvois qui se résolvent, comptes par domaine ; `EX-nnn` remplace `FR-` / `NFR-`), nouveau sensor `contexte-solution`, chargeur `registre_charger.py` (index, puis entrées touchées et voisines, preuve `contexte-registre.yaml`). Les fichiers générés (`contexte-charge.yaml`, `contexte-registre.yaml`, `couverture-solution.yaml`) sont écrits dans `<projet>/.a-valider/<issue>/`, jamais livrés ; `ea_charger.py` et `ea-sujets-relus` suivent. Gabarits (plugin `architecture-assistant`) : `03`, `00-checklist-architecture.md`, `02`, `06`, `13`, `001`, `SKILL.md` ; skills `openspec-*` sans matrice dans le `proposal.md`. `stage_lint` sur `core` : 20 constats avant, 16 après (aucun nouveau). Le guide d'utilisation PDF de `core` est à régénérer (HOM-504).
- **`core` : cycle OpenSpec rattaché aux phases, spécification validée avant l'ADR, archivage dans la livraison** (HOM-509, ADR-0121 ; amende ADR-0115 et ADR-0117). Chaque temps OpenSpec a un lieu : verdict d'activation lu à l'Initialization (`project-bootstrap` Step 3b, description du projet seule, le `README.md` n'est plus une source) ; contexte en Ideation, en lecture seule (nouveau stage `openspec-context`, `capacites_touchees` affichées au gate léger avec le verdict « ADR nécessaire : Oui / Non » posé par `scope-definition`) ; proposition en Inception (nouveau stage `openspec-proposal`, actif sous les huit scopes, minimal sous `express` et `poc`) validée ligne par ligne à son propre gate avant l'ADR ; `tasks.md` rangé en groupes de tâches liées d'un même spécialiste, une issue par groupe ; sensor `openspec-valide` (advisory, parsing statique, cohérence avec les specs vivantes) au gate d'Inception et au contrôle final, à la place de l'attestation manuelle ; archivage dans le dernier commit de la livraison quand il n'y a pas de déploiement (`delivery-handoff` Step 1b), après déploiement sinon. Le Step 3.0 de `deliverables-breakdown` et les Steps 2 à 5 de `consolidation-handoff` sont supprimés ; `design-and-decisions` ne pose de gate hors ADR que pour les choix non couverts par la spécification. L'OpenSpec Expert quitte les appuis de `design-and-decisions`, `walking-skeleton`, `detailed-deliverables` et `consolidation-handoff`, et fait tout ce qui touche OpenSpec. Étiquette `OpenSpec` déplacée dans `plateforme.md` (primitive « Étiquette »). Skills `openspec-*` : gabarit `tasks.md` limité aux travaux, archivage sans déploiement, contexte en lecture seule. Le guide d'utilisation PDF de `core` est à régénérer (HOM-504).
- **`core` : contrôle final unique, revues d'ADR sans gate, notes d'implémentation** (HOM-500, ADR-0117 ; amende les ADR-0006, 0008, 0009 et 0050). Plus de revue par livrable en Construction : `walking-skeleton` et `detailed-deliverables` n'ont plus de reviewer, la sous-tâche dynamique à l'Architecte Cybersécurité (Step 1.1) disparaît. `security-consistency-check` devient le contrôle final unique, juste avant le gate unique : revue de cohérence (rôle QA) et revue de sécurité en deux tâches d'une même étape, un seul réveil du coordinateur, un seul lot de correctifs et une seule re-revue ; actif sous les huit scopes, sous `express` et `poc` dès qu'il y a déploiement. L'ADR est relue par le Reviewer de cohérence puis le Reviewer de sécurité, l'une après l'autre dans la même tâche, sans gate (sécurité adaptée, complète sous `security-patch` et `enterprise`) ; leurs notes d'implémentation (`IMP-nnn` `[sécurité]` ou `[cohérence]`) sont reportées dans l'ADR, reprises dans la mission des producteurs (champs `impacts_securite` et `notes_implementation` du message A2A) et vérifiées au contrôle final. Nouveau protocole `plateforme.md` (jointure d'étape). Le guide d'utilisation PDF de `core` reste à régénérer ; l'écart `stage_lint` sous `express` et `poc` se déplace de `consolidation-handoff` vers `security-consistency-check` (21 écarts avant et après).
- **`core` : architecture d'entreprise TOGAF légère par client, chargée à la demande** (HOM-499, ADR-0116 ; amende l'ADR-0050). Fichier `<client>/architecture-entreprise.md`, distinct du DAS : neuf rubriques (vision et objectifs `EA-V`, parties prenantes `EA-H`, principes `EA-P`, standards `EA-C`, sécurité `EA-S`, catalogue des composants et services `EA-K` avec enfermement, stratégie de sortie et projets, cible par couche `EA-T`, plan d'évolution et obsolescence `EA-R`, gouvernance et dérogations `EA-G`). Chargée au stage `feasibility-constraints`, désormais actif sous tous les scopes, par `core/scripts/ea_charger.py` qui écrit la preuve `contexte-charge.yaml` (nouveau champ `contexte_charge` du message A2A). Nouveau sensor `ea-sujets-relus` (lecture par empreintes, structure, diagrammes Archify autoportants), rattaché à la frontière Entrée → Inception. Nouveau protocole `architecture-entreprise.md` (réutilisation, enfermement, conformité, dérogations, changement). Gabarit dans `architecture-solution-gabarits` (`gabarits-entreprise/`, plugin `architecture-assistant` 0.2.0) ; critères « enfermement » et « réutilisation » ajoutés à la matrice de décision du `07` ; `08` cite les `EA-C` ; Archify admis pour l'architecture d'entreprise (`project-defaults`). Lecture confinée au répertoire du client, sans lien symbolique ni fichier trop gros, contenu traité comme donnée non fiable.
- **`core` : OpenSpec actif par défaut, intention validée au gate granulaire d'Inception** (HOM-498, ADR-0115 ; remplace la règle « OpenSpec/BMAD restent conditionnels » de l'ADR-0001). OpenSpec est actif sans déclaration, sans question à l'humain ; `OpenSpec: Non` ou `Méthodologie: <autre>` (description du projet, puis `README.md`) le désactive. Le verdict est tracé sur l'issue et n'est plus inscrit dans la description du projet. Sous `express` et `poc` : proposition minimale (Depth `minimal`). La gate légère d'intention de `deliverables-breakdown` (Step 3.0) disparaît : l'intention OpenSpec est la première ligne du gate granulaire de `design-and-decisions` (Step 4), l'ADR n'est pas acceptée sans Keep sur cette ligne. Conducteur, `intake-framing`, `deliverables-breakdown`, `design-and-decisions`, `openspec-agent.md`, `stage-protocol`, `governance-security`, `deployment-under-validation` (Step 5) et `CONTRIBUTING.md` alignés ; amendement daté dans l'ADR-0001. Placement par phase, skills `openspec-*` et guide PDF : suites prévues.
- **`core` : rapports à l'humain au format léger** (HOM-496). `output-format.md` adopte le modèle du workflow `homelab`, sans script de rendu : `## Résumé`, `## Sensors` (tableau), `## Points bloquants`, `## Décisions à prendre` (tableau `D<n>` avec proposition par défaut, réponse par élément, « Keep sauf … », un silence n'est jamais un Keep) et un exemple complet de gate. La section « Action humaine requise » devient `## Décisions à prendre` ; la règle biconditionnelle, la mention humaine, la notification et Keep / Modify / Redo sont inchangées. Renvois alignés dans `governance-security.md`, `stage-protocol.md`, `conductor.md` et `reviewer.md`. Handoffs A2A (YAML joint) inchangés.
- **ADR `homelab` et hors workflow : liens morts historiques corrigés** (HOM-508). Les liens des ADR-0016, 0019, 0039, 0044, 0056, 0063, 0067, 0072, 0073, 0076 et 0077 visent les fiches, agents et skills actuels (`deploiement/`, `ideation/`, `cadrage/preselection`, `common/agents/`, skill `laya` dans `general-purpose-assistant`) ; les liens vers des fichiers supprimés (`docs/homelab-workflow.md`, `autonomy-mode`, `n8n-absolute-rule`) sont retirés et le nom reste en code. Mention « ex- » quand le nom change, amendement daté dans chaque ADR ; aucune décision ne change. Plus aucun lien `.md` mort dans `decisions/`.
- **ADR `core` : liens morts historiques corrigés** (HOM-507). Les liens vers le sensor `required-sections` (scindé en `required-sections-adr` et `required-sections-architecture`, HOM-285) visent `required-sections-architecture` dans ADR-0025, 0026, 0042, 0043 et 0045 ; les liens vers le gabarit `00-checklist-architecture.md` (ADR-0042, 0043, 0045) visent la skill `architecture-solution-gabarits`. Mention « ex- » de l'ancien nom et amendement daté dans chaque ADR ; aucune décision ne change. Liens morts des ADR `homelab` et hors workflow : HOM-508.
- **`core` : gate granulaire unique en Construction, Initialization en un stage, `maintenance-support` retiré** (HOM-495, ADR-0114 ; remplace la décision 2 d'ADR-0006 et la décision 3 d'ADR-0048, précise ADR-0047). `consolidation-handoff` reste le seul stage `granular` de Construction ; `walking-skeleton`, `detailed-deliverables` et `delivery-handoff` passent à `human_gate: none`. Le choix `gated` / `autonome` et l'artefact `mode_execution_choisi` disparaissent ; le halt-and-ask reste. `consolidation-handoff` produit `autorisation_livraison` (`commit_pr` ou `archivage`), consommée en `required` par `delivery-handoff` ; la question « commit + PR : oui ou non ? » est une ligne distincte du gate unique, et l'autorisation est annulée si un livrable change après la réponse. `checklist-progress` n'est plus rattaché qu'à `consolidation-handoff`, où se donne aussi le +10 % d'acceptation de la checklist. `directory-check`, `git-detection`, `brownfield-greenfield-detection` et `audit-trail-init` fusionnent en `project-bootstrap` (garde d'ambiguïté du répertoire conservée) ; `maintenance-support` (stage vide) est supprimé : 23 stages deviennent 19. Conducteur, `stage-protocol`, `stage-definition` (règle : stage à `none` qui exécute une action à impact ⇒ autorisation en `consumes` requis), `scopes-and-axes`, `architecture-checklist`, `deliverables-breakdown`, manifeste et README du sensor, skill `architecture-solution-gabarits` (nom du stage) alignés. Amendements datés dans ADR-0006, 0042, 0047 et 0048 ; liens vers `directory-check` corrigés dans ADR-0042 et ADR-0047.
- **Guide d'utilisation `homelab` v1.7** (HOM-490). Guide PDF régénéré sur l'état actuel du workflow : six phases, phase Déploiement action par action (dépôt, Vault, push distant, Kestra, clôture), dix scopes avec un diagramme de flux par scope, diagramme de séquence à huit couloirs, agents communs.
- **Agents communs : `common/agents/`** (HOM-490, ADR-0113). L'Agent de notifications et l'Experte d'archivage quittent `core/agents/` pour `common/agents/`, avec un `README.md`. L'Experte d'archivage est réécrite sans renvoi à `core` et couvre la PR/MR et le push seul. Renvois mis à jour (`README.md`, `AGENTS.md`, `CONTRIBUTING.md`, README des agents, protocoles de gouvernance, skill `project-defaults`), amendements des ADR-0008 et ADR-0019, test `scripts/tests/test_validate_agents.py`.
- **Skill `git-delivery` : GitHub et GitLab** (HOM-487, plugin `architecture-assistant`). La forge est détectée depuis `.git/config` (`gh` ou `glab`), avec une référence par forge et un mode « dépôt externe » (clone isolé, push d'une branche sans toucher au checkout partagé, MR facultative). Aucune modification de workflow ni de fiche d'agent. Suite : script `push_files.py` du mode dépôt externe, forge forçable, gabarits de commit et de PR/MR.
- **Version d'image du compose en placeholder `${VERSION}`, clé de version écrite sans question** (HOM-485, ADR-0111 ; complète ADR-0044, ADR-0057, ADR-0092). Le compose porte `${VERSION}` (ou `${VERSION_<NOM_DU_SERVICE>}`), sans défaut ni version réelle (`docker-composer`, `docker-compose-creation`, agent Spécialiste Docker). La version est capturée au Cadrage (`required-parameters-collection` Step 4, `preselection` Step 6) et consignée dans `parametres.json` (seule valeur du fichier ; sensor `required-parameters` : format borné, clé de version seule). Nouveau stage `version-key-write` (Déploiement, création seule, sans autorisation propre) et script `vault-create-version-key.sh` : clé existante jamais écrasée, Vault inaccessible = « à créer par l'humain ». `human-granular-validation` décision 3 et `vault-keys-write` : clé de version exclue de la liste (écriture des autres clés inchangée, défaut « non »). `vault-create-stack-keys.sh` ignore les clés de version (empreinte inchangée). Gate `phase5-cloture` : `cle_version_ecrite` (cible `docker-swarm`). `closure`, `kestra-deployment` : stage ajouté à la voie `standard`. `service-version-update` : `${VERSION}` sans défaut. Plugin `homelab-assistant` 1.2.0 → 1.3.0. Stacks déjà déposées non reprises. Tests : valeur de version dans `parametres.json`, gate `phase5-cloture` selon la cible.
- **ADR : mitigations des impacts négatifs** (HOM-430). La skill `create-architecture-decision-record` demande, si possible, une ou plusieurs sous-puces `Mitigation :` sous chaque `NEG-NNN`.
- **Domaine DNS du homelab fourni par `HOMELAB_DOMAIN`, hors du dépôt** (HOM-434). Le domaine est une valeur secrète : `environnement-homelab` ne porte plus que la clé `homelab_domain` et la règle de FQDN ; `sensorlib.environnement.homelab_domain()` lit la variable (absente ou vide : `None`, donc `⛔`, jamais un vert) et `check_fqdn` n'affiche plus la valeur. Adresse Vault par défaut supprimée : `VAULT_ADDR` obligatoire (`vault-lib.sh`, sensor `vault-placeholder-absent`), erreur explicite si absente. Exemples de FQDN, gabarit `template.yml`, README et `domaine-homelab.md` du plugin `homelab-assistant` sans valeur. Tests sur domaine fictif injecté, cas variable absente couvert. Historique git non réécrit.
- **Domaine à arbitrer : deux présentations dans un seul gate léger** (HOM-468, ADR-0110 ; amende ADR-0108, ADR-0109). Le gate léger présente d'abord la ligne de domaine seule ; après la réponse, `scope-detection` Step 2 puis `n8n-documentation` ou `home-assistant-documentation` s'exécutent, puis les lignes restantes sont présentées dans le même gate. `intent-scope-approval` produit `routage_domaine_decide` sur réponse humaine. Test : `scripts/tests/test_stage_lint_domaine_gate.py`. Exception de graphe documentée (ordre nominal du front-matter, `routage_domaine_decide` à deux producteurs, ALT-003 rejetée).
- **Cadrages Home Assistant et n8n : `intention_perimetre_approuves` facultatif** (HOM-467, amende ADR-0109). `intent-scope-approval` ne produit cet artefact que si le gate léger est posté : `home-assistant-proposal` l'exigeait et le Cadrage `home-assistant-ecriture` ne démarrait pas sans gate. Les deux Cadrages ont les mêmes entrées hors artefact de domaine (`scope_propose` requis ; `intention_perimetre_approuves`, `scope_confirme`, `elements_deduits_ideation` facultatifs) ; `Upstream targets` aligné. Tests : aucun stage Homelab ne consomme cet artefact en `required: true` ; mêmes entrées pour les deux Cadrages.
- **Triage de domaine sans recherche n8n ; documentation officielle après le triage** (HOM-456, amende ADR-0108). `domain-triage` Step 3 ne cherche plus de workflow n8n : seule l'automatisation Home Assistant est recherchée (demande ambiguë), le flux n8n l'est par `n8n-documentation` via le MCP n8n. `domain-existence` : variable `HA_MATCH` seule, cas `home-assistant` / `hors-home-assistant`. `official-documentation` et `deployment-target-preselection` déplacés en Idéation après `domain-triage`, `intent-capture` et `scope-detection`, scopes de stack, condition `routage_domaine_decide` = `stack` ; `lien_documentation_officielle` et `cibles_disponibles` passent de `phase0-sortie` à `phase1-sortie` (scopes de stack). `scope-detection` Step 1 ne fait plus que lire `routage_domaine_decide` ; la pose de l'étiquette Home Assistant passe dans `domain-triage`. Conducteur, matrice des scopes et tests alignés.

### Added
- **Flux Home Assistant standard : triage, documentation, Cadrage, Production, Validation, Déploiement** (HOM-457 à HOM-465, ADR-0109 ; amende ADR-0014, 0079, 0086, 0088, 0091, 0102, 0108). Le scope `home-assistant` devient `home-assistant-ecriture` et `home-assistant-lecture` (dix scopes). `domain-triage` ne délègue plus à l'Expert et ne recherche plus l'automatisation (`domain-existence`, `HA_MATCH` et `cas_triage` supprimés) : sans plateforme nommée, la demande devient une ligne de domaine du gate léger. Nouveaux stages de l'Expert Home Assistant : `home-assistant-documentation` (Idéation, lecture MCP seule, `documentation_home_assistant`), `home-assistant-proposal` (Cadrage, gate `granular`, `cadrage_home_assistant`), `home-assistant-produce` (Production, voies `home-assistant-ecriture` / `home-assistant-lecture`), `home-assistant-application` (Déploiement, exécute la liste autorisée, annulation en ordre inverse au premier échec, `modification_home_assistant_appliquee`). `human-granular-validation` : voie `home-assistant-ecriture` (Keep / Modify / Redo par appel, `autorisation_appels_home_assistant`). `closure` : voies `home-assistant-ecriture` et `home-assistant-lecture`. `home-assistant-branch` et `modification_home_assistant_proposee_ou_appliquee` supprimés ; tolérances `gate-plafond` et `scope-prerequis` retirées. Charte du diagramme rendue générique (`diagramme-charte.md`, remplace `n8n-diagramme-charte.md`) ; `home-assistant-expert-agent` : skill `archify`. Amendements datés et liens `supersedes` / `superseded_by` sur les ADR concernées. Tests : `test_stage_lint_home_assistant.py` (voies et scopes Home Assistant sur fiches synthétiques et sur `homelab`).
- **Flux n8n standard : triage, documentation, Cadrage, Production, Validation, Déploiement** (HOM-448 à HOM-455, ADR-0108 ; amende ADR-0014, 0079, 0086, 0088, 0091, 0102). Le scope `n8n` devient `n8n-ecriture` et `n8n-lecture` (neuf scopes). `domain-triage` passe en `ALWAYS` en tête d'Idéation et reprend le verrou de stack ; `n8n-absolute-rule` et l'artefact `routage_n8n_decide` disparaissent. Nouveaux stages de l'Expert n8n : `n8n-documentation` (Idéation, lecture MCP seule, `documentation_flux_n8n`), `n8n-proposal` (Cadrage, gate `granular`, `cadrage_n8n`), `n8n-produce` (Production, voies `n8n-ecriture` / `n8n-lecture`), `n8n-application` (Déploiement, exécute la liste autorisée, annulation en ordre inverse au premier échec, `flux_n8n_applique`). `human-granular-validation` : voie `n8n-ecriture` (Keep / Modify / Redo par appel, `autorisation_appels_n8n`). `closure` : voies `n8n-ecriture` et `n8n-lecture`. `n8n-branch` et `flux_n8n_propose_ou_applique` supprimés ; tolérance `gate-plafond` retirée. `n8n-expert-agent` : skill `archify` et charte du diagramme n8n. Amendements datés et liens `supersedes` / `superseded_by` sur les six ADR. Tests : `test_stage_lint_n8n.py` (voies et scopes n8n sur fiches synthétiques et sur `homelab`), fixtures de `test_stage_lint_scopes.py` sur `n8n-ecriture`.
- **Neutralité de plateforme hors `plateforme.md`** (HOM-445, ADR-0107). Fiches, protocoles, conducteur et agents emploient des primitives neutres : « mention active », « accusé de déclenchement » (remplace `trigger_outcomes`), « notification » (remplace le nom de l'outil), « étape 1 » (remplace `--stage 1`) et cinq statuts neutres (à faire, en cours, en revue, bloqué, terminé) au lieu de 46 identifiants littéraux. `plateforme.md` : primitives « Accusé de déclenchement » et « Notification » ajoutées, correspondance des statuts et de l'accusé vers la plateforme d'exécution. Aucun changement de comportement.
- **Protocoles et règles de revue : `summary_confirmation`, `human_gate`, `reviewer`, capitalisation** (HOM-442, ADR-0105, ADR-0106). `stage-definition` : `summary_confirmation` défini (confirmation du résumé par le Tech Lead, jamais l'humain), règle `reviewer` amendée (revue portée par `quality-assurance` et `security-delegation`), plafond `granular` admis pour `rules-capitalization`. `stage_lint.py` : valeurs de `summary_confirmation` contrôlées. `stage-protocol` § 6 : gates du Déploiement reformulés (`none`, sauf `kestra-deployment` `explicit` et `rules-capitalization` `granular`). `quality-assurance` et `security-delegation` en `ALWAYS` sous leurs 5 scopes ; `gates.md` : `controle_securite_posture` bloquant sous `config-change` aussi. Nouveau stage `rules-capitalization` extrait de `closure` (Step 3 et rapport Laya), `closure` produit `cloture_effectuee`. ADR-0096 point 5 amendé. Tests : valeurs de `summary_confirmation`, gate sous `config-change`.
- **Voies de Production : `compose-terraform`, `compose`, `terraform`** (HOM-440, ADR-0104). `quality-assurance`, `security-delegation` et `central-quality-control` déclarent des voies exclusives (`requires_stage_any_of`) au lieu de la conjonction `terraform-configuration` ∧ `docker-compose-creation` ; `livrable_tfvars` et `livrable_compose` en `required_on` par voie. Tableau des voies dans `scopes-and-axes.md` (source unique), renvoi depuis les trois fiches, une ligne dans `stage-definition.md`. Aucun changement sous `stack-update`, `new-stack` et `security-patch` ; `stage_lint.py` inchangé.
- **Gates conditionnels : autorisation, cible, frontière manquante** (HOM-441, ADR-0103). `gates.md` : `livrable_compose` conditionné à `cible = docker-swarm` (`phase3-phase4`), `autorisation_ecriture_vault` à `autorisation = vault` (`phase4-phase5`), `cles_vault_ecrites` à `vault` et `deploiement_kestra_si_demande` à `kestra` (`phase5-cloture`) ; chemin sans écriture Vault ni lancement Kestra sans écart. `sensor.py gate` : `--condition` répétable pour une même dimension, rapport des conditions cumulées. `conductor` : conditions à passer par frontière, `phase1-sortie-version-update` ajoutée. Tests : cible Proxmox, autorisations, dimension répétée.
- **Amont du scope : scopes, conditions, ordre et gate `phase0-sortie`** (HOM-439, ADR-0102, ADR-0103). Stages exécutés avant `scope-detection` (`concurrency-lock-read`, `official-documentation`, `deployment-target-preselection`, `domain-triage`, `intent-capture`) : `scopes` liste les 8 scopes, la condition de domaine porte le filtre. `intent-capture` et `n8n-absolute-rule` consomment `verrou_stack_pose` ; `intent-capture` requiert `n8n-absolute-rule`. `intent-scope-approval` passe en `ALWAYS` (gate posté seulement s'il reste une décision). Conditions `preselection`, `required-parameters-collection` et `central-quality-control` : inactifs sous `service-version-update` (matrice ❌). Verdict Laya : `preselection` Step 8 déplacé vers `required-parameters-collection` Step 10. `gates.md` : bloc `conditional_on` (dimensions `domaine`, `cible`, `autorisation`), appliqué à `phase0-sortie` (domaine) ; `intention_capturee` couvre `service-version-update` et `home-assistant`. `sensor.py gate` : option `--condition dim=val`, artefact « sans objet » hors condition, dimension inconnue refusée. Tests : conditions de domaine, dimensions `cible` et `autorisation`, producteurs de `phase0-sortie` actifs sous tous les scopes.
- **Voies complètes de `closure` et `kestra-deployment`, parcours `service-version-update`** (HOM-438, ADR-0101). `closure` couvre `service-version-update` ; `human-granular-validation` passe dans les voies `standard`, `n8n` et `home-assistant`, `version-update-approval` et `version-update-application` dans la voie `version` ; `required_on` par voie pour l'autorisation et les livrables. `kestra-deployment` : `human-granular-validation` dans `standard`, `version-update-approval` dans `version`. Clés attendues de la voie version : `cles-version.json` écrit par `version-update-application`, lu par `vault-placeholder-absent` (`matches`, contrat, tests). `stage_lint.py` : `deploiement-autorisation` accepte `required_on`. Ligne `closure` ajoutée à la matrice des scopes.
- **Cycle de vie de `.a-valider/` : `parametres.json` conservé jusqu'à `closure`** (HOM-437, ADR-0100, amende ADR-0092 NEG-003 et ADR-0095). `file-deposit` supprime tout sauf `parametres.json`, `vault-keys-write` ne supprime plus rien, `closure` supprime le répertoire après le contrôle final. `vault-placeholder-absent` lit les références Vault du compose déposé (`docker/stacks/<domaine>/<stack>.yml`). `review-directory.md` : cycle de vie mis à jour. Gate `phase5-cloture` (`livrables_deposes: true`) : avec `--dir`, le périmètre inclut le compose et les `.tfvars` déposés de la stack (`sensor.py`). Tests : chaîne dépôt → écriture Vault → contrôle des valeurs, périmètre du gate.
- **Gates : noms alignés sur `produces`, `source_stages` par artefact** (HOM-429). `gates.md` : `livrable_tfvars`, `livrable_compose` et `rapport_qa` remplacent `livrable_tfvars_present`, `livrable_compose_present` et `qa_passe` ; bloc `source_stages` par frontière (la clé `source_stage` de `conditional_on_scope` disparaît) ; artefacts conditionnés aux scopes de leur stage producteur ; `phase4-phase5` exige une autorisation par action ; `phase5-cloture` exige les produits de la voie suivie (standard, version, `n8n`, `home-assistant`). `verrou_stack_pose`, `decision_quoi_tracee`, `cible_retenue` et `auth_type_fige_ou_reporte` rejoignent le `produces` de leur stage. `sensor.py` : lecture de `source_stages`, stage source affiché sur chaque écart, artefact conditionnel hors scope actif sans objet (sans scope actif, il reste requis). Test de cohérence gates ↔ `produces`.
- **Voies exclusives : `requires_stage_any_of` et `required_on`** (HOM-427, ADR-0098). Champ optionnel de front-matter : voies nommées dont une seule est suivie, `requires_stage` ne gardant que les prérequis communs. `required_on` d'une entrée de `consumes` rend l'artefact obligatoire sur les voies listées. `stage_lint.py` : `renvoi-invalide`, `consumes-requires`, `consumes-incomplet` et l'ordre couvrent les voies ; nouvelle règle `voie-invalide`. `closure` (voies `standard`, `version`, `n8n`, `home-assistant`) et `kestra-deployment` (`standard`, `version`, `depot_fichiers_confirme` obligatoire sur `standard`) migrés.
- **Parallèles déclarés autorisés en Production** (HOM-428, ADR-0097). `RULE-PH-001` reformulée : étapes sérialisées, seuls les parallèles nommés dans les fiches (Docker ∥ Terraform, QA ∥ sécurité) sont autorisés, tout autre lancement simultané reste interdit. `stage-protocol` renvoie à la règle ; `conductor` marque Docker ∥ Terraform. Fiches de stage inchangées : elles déclaraient déjà les deux parallèles.
- **`closure` sans gate, contrôle final étendu** (HOM-426, ADR-0096). `human_gate: none` : aucune question « clôturer ? », l'autorisation est `validation_humaine_explicite`. Step 1 en trois contrôles bloquants (valeurs Vault, autorisations par stage d'action, livrables conformes via `depot_fichiers_confirme`). Step 2 : récapitulatif publié puis clôture. Rapport de scoring Laya déplacé dans `## Learn` (Step 2 bis supprimé). Renvois de `gates.md`, `vault-placeholder-absent`, `output-format` et `preselection` alignés. `requires_stage` par voie reste à appliquer avec `requires_stage_any_of`.
- **Accord unique de lancement Kestra** (HOM-425, ADR-0095, remplace l'ADR-0058). `kestra-deployment` : contrôle des valeurs, vérification de l'accès Kestra, accord unique (valeurs ajustées et lancement), rejeu du contrôle, lancement. Plus de sollicitation humaine si Kestra est injoignable. RULE-PH-003, scope `service-version-update`, `human-granular-validation`, `version-update-application` et renvois des sensors alignés. ADR-0058 passée en `Superseded`.
- **Parcours version : gate léger sans lancement, accord de lancement distinct** (HOM-424, ADR-0094). `version-update-approval`, scope `service-version-update` et `version-impact-analysis` : le gate léger autorise l'écriture de `VERSION` et consigne l'intention de déployer, pas le lancement Kestra, soumis au contrôle des valeurs et à l'accord de `kestra-deployment`. Renvoi périmé vers `version-update-application` corrigé dans `version-impact-analysis`. ADR-0044 (décision A1) amendée. Forme de l'accord de lancement laissée à une décision distincte.
- **Parcours version : approbation et application scindées** (HOM-423, ADR-0093). `version-update-application` n'écrit que la clé de version : `produces: [version_ecrite_vault]`, Step de chaînage vers Kestra remplacé par une fin de stage. `kestra-deployment` : `depot_fichiers_confirme` en `required: false`, voie standard sans dépôt = aucun lancement (Step 0 bis). ADR-0044, 0084 et 0085 amendées. `gates.md` (`phase5-cloture` exige encore `depot_fichiers_confirme`) reste à D-12.
- **Écriture des clés Vault dans un stage distinct `vault-keys-write`** (HOM-422, ADR-0092). Nouveau stage de Déploiement, conditionnel à `autorisation_ecriture_vault`, `human_gate: none`, après `file-deposit` ; produit `cles_vault_ecrites`. Step 3 bis de `file-deposit` repris sans changement de règle ; `file-deposit` perd les sensors `required-parameters` et `vault-secret-exists`, et conserve `parametres.json` jusqu'à l'écriture quand elle est autorisée. `kestra-deployment` et `closure` requièrent le nouveau stage (`cles_vault_ecrites` facultatif). `human-granular-validation` (décision 3 et Step 5), `conductor` et la référence `ecrire-cles-nouvelle-stack` de `homelab-vault-access` alignés. `stage_lint.py` strict conforme.
- **Phase Déploiement distincte de la Validation** (HOM-431, ADR-0091). Nouvelle phase `deploiement` après `validation` : la Validation valide et produit une autorisation par action (`autorisation_depot`, `autorisation_ecriture_vault`, `intention_deploiement`), le Déploiement exécute. `file-deposit`, `kestra-deployment` et `closure` déplacés dans `stages/deploiement/` ; `closure` dernier stage, après toutes les voies. `version-update-application` scindé : `version-update-approval` (Validation, gate léger unique) et `version-update-application` (Déploiement, `none`, écriture de `VERSION`). `stage-definition` : 6 phases, rôle de chaque phase, règle de cohérence ; `stage_lint.py` : règle `deploiement-autorisation` (config `deployment_phase`), 2 tests. `gates.md` : `phase4-cloture` remplacé par `phase4-phase5` et `phase5-cloture`. `conductor`, `scopes-and-axes`, `stage-protocol` § 6 alignés ; RULE-PH-003 déplacée dans `rules/phases/deploiement.md`. ADR-0086 (décision 6) et ADR-0087 (plafond de phase) amendées. Branches `n8n` et Home Assistant inchangées, traitées par une décision distincte.
- **Contrôle qualité central : synthèse et branchement par gravité absorbés, scopes `stack` seulement** (HOM-418, ADR-0088). `central-quality-control` rend la synthèse unique QA + sécurité et le branchement par gravité (Step 0 bis), porte le gate d'arbitrage `granular` conditionnel, produit `branchement_gravite_securite`, exige `rapport_qa` et `controle_securite_posture`, et ne couvre plus `n8n` / `home-assistant`. `security-delegation` : `human_gate: none`, jugement de posture seul. `reviewer` § 7, `output-format`, `conductor`, `scopes-and-axes` alignés ; `deployment-prereqs-check` et `human-granular-validation` rebranchés. Remplace les décisions 2 et 3 d'ADR-0086 (stage porteur du gate). `stage_lint.py` strict conforme.
- **Production : deux interventions humaines, `mode_execution_choisi` supprimé** (HOM-416, ADR-0086). `terraform-configuration`, `docker-compose-creation`, `quality-assurance` et `central-quality-control` passent à `human_gate: none` ; `security-delegation` garde son gate `granular`, ouvert seulement sur constat critique, majeur ou point à décision humaine. Le choix `gated` / `autonome` disparaît : Cadrage `required-parameters-collection` (Steps renumérotés 6 à 11), sensor `required-parameters` (clé `mode_execution` et test), `gates.md` (`phase2-sortie`), `stage-protocol` § 6 et Halt-and-ask, `conductor`, `reviewer` § 7, `consumes` de Terraform et Docker. Remplace la décision 2 et 3 d'ADR-0082 et la phrase correspondante d'ADR-0053. `stage_lint.py` strict conforme.
- **`human_gate` : sollicitation émise par le stage** (HOM-417, ADR-0087). `stage-definition.md` et `stage-protocol.md` § 6 : le gate décrit la sollicitation que le stage émet, plafond de phase, action autorisée en amont à `none` avec `consumes` requis (règle de cohérence ajoutée). `file-deposit` : `human_gate: none`, la confirmation des chemins et du dépôt étant donnée dans le message de `human-granular-validation`. Autres stages à `explicit` inchangés : décisions propres à chacun.
- **Validation : `review-and-notification` fusionné dans `human-granular-validation`** (HOM-420, ADR-0090). Fiche supprimée. `human-granular-validation` : Steps 1–2 (`in_review` précédé de `workspace-resolved`, notification « revue prête »), soumission au Step 3, retour en Production au Step 4 (reprise aux Steps 1–2), dépôt au Step 5. Reprend `requires_stage: [central-quality-control, security-delegation]`, les `consumes` `controle_qualite_central_go` et `controle_securite_posture`, et l'Agent de notifications. Artefacts `issue_in_review` et `notification_revue_prete` supprimés. Renvois `Step 1` → `Step 3` dans `file-deposit` et `kestra-deployment` ; `conductor.md` mis à jour.
- **Validation : stage `deployment-prereqs-check` supprimé** (HOM-419, ADR-0089). `workspace-resolved` devient sensor de `review-and-notification` et de `file-deposit` ; `required-parameters` devient sensor de `file-deposit`. `review-and-notification` reprend `requires_stage` (`central-quality-control`, `security-delegation`) et les `consumes` de `controle_qualite_central_go` et `controle_securite_posture`. `prerequis_deploiement_verifies` supprimé. `gates.md` : bloc `prerequis_40` et section « Articulation avec les prérequis §4.0 » retirés ; `sensor.py` et `test_sensors.py` : analyse du bloc retirée. `conductor.md` aligné.
- **Allègement du contexte du Tech Lead** (HOM-370). `stage-protocol.md` : nouvelle section § Learn (contrat commun) ; `stage-definition.md` et les 21 fiches concernées y renvoient et ne gardent que l'exception ou l'invariant propre au stage (8 151 → 4 996 octets pour les 27 sections). Conducteur inchangé : tableau des phases, diagramme de séquence et checklist conservés.
- **Recette HOM-380 : `stage_lint.py` sans écart sur Homelab, mode bloquant activé** (HOM-380). `routage_n8n_decide` consommé par `domain-triage` et `scope-detection` ; `branchement_gravite_securite` par `central-quality-control` ; `notification_revue_prete` par `human-granular-validation` ; `version_ecrite_vault` par `kestra-deployment` ; `closure` ne produit plus `issue_close` (sortie terminale). `homelab/common/stage-lint.json` : `"strict": true`.
- **Conducteur : réécriture sur la nouvelle disposition** (HOM-404, ADR-0078, ADR-0079, ADR-0080, ADR-0081, ADR-0083, ADR-0084). `homelab/common/conductor.md` : amorçage réduit au checkout et à `$CORE_HOME`, l'ordre des stages venant de `requires_stage` (liste de onze étapes retirée) ; règle de documentation officielle renvoyée au stage `official-documentation` ; une seule phrase sur « aucune question avant le premier gate » ; tableau des phases avec rôle et gate de chaque phase (colonnes obsolètes N° / Nom retirées), diagramme de flux et diagramme de séquence alignés (gate léger conditionnel, pré-sélections et gate granulaire au Cadrage, notification après chaque gate posté) ; première sollicitation de l'humain et parcours `service-version-update` explicités ; capture des candidats-règles à l'arbitrage, qualification à la clôture ; verrou de stack posé en Initialisation ; frontières `phaseN-sortie` nommées ; étiquettes par phase ; checklist alignée (revue unique, contrôle central). 398 lignes et 27 465 octets avant, 363 lignes et 25 881 octets après ; aucune règle retirée.
- **Initialisation : recette, aucun artefact orphelin** (HOM-381). `stage_lint.py` compte les `artefacts_requis` de `<workflow>/sensors/gates.md` comme consommateurs (test ajouté). `labels-audit-init` ne produit plus que `demande_brute_consignee` et `labels_poses` ; `deployment-target-preselection` consomme `demande_brute_consignee`. `stage_lint.py` sans écart sur la phase `initialisation`.
- **Impact de version : scope confirmé au gate unique et constat de halt contrôlé** (HOM-411, revue HOM-403). `version-update-application` Step 2 présente le scope proposé et l'intention déduite (`consumes` complété de `scope_propose`, `requires_stage` de `scope-detection`) : le scope `service-version-update` n'est plus engagé en silence faute de gate de QUOI ; `intent-scope-approval` et `gates.md` (`decision_quoi_tracee`) le renvoient à ce gate. `analyse-impact-version.json` porte `controles` (motifs de `version-impact-checks`) ; `version-impact-acceptance` refuse `halt: false` quand `controles` contient un motif, test négatif ajouté.
- **Validation : garde-fous en tête de fiche** (HOM-401). `kestra-deployment` : garde-fou absolu (Step 0) et pré-requis selon le scope (Step 0 bis) placés avant le Step 1 ; numérotation des Steps 1 à 5 inchangée, renvois intacts. `closure` : `requires_stage` ajoute `human-granular-validation` et `kestra-deployment` (conditionnel), le contrôle final des valeurs passe après le déploiement. `file-deposit` : `requires_stage` ajoute `deployment-prereqs-check` (producteur de `prerequis_deploiement_verifies`). Aucun garde-fou placé après l'action qu'il protège dans les fiches de Production et de Validation ; `stage_lint.py` ne signale plus `garde-fou-ordre` ni `consumes-requires` sur la Validation.
- **Gates et sensors : une sortie par phase** (HOM-399, ADR-0078, ADR-0083, ADR-0084, ADR-0085). `homelab/sensors/gates.md` : frontières `phase0-sortie`, `phase1-sortie`, `phase1-sortie-version-update` et `phase2-sortie` à la place de `entree-phase0`, `phase0-phase1`, `phase1-phase2`, `phase2-phase3` et `version-update-validation`, chacune limitée aux produits de sa phase ; `cible_retenue` (arbitrée ou déduite) remplace `cibles_disponibles` et `arbitrage_swarm_proxmox` comme exigence bloquante sur `new-stack` / `infra-terraform` ; `phase3-phase4` et `phase4-cloture` inchangées. Sensors `workspace-resolved`, `stack-detection`, `domain-detection` branchés à `phase0-sortie`, `version-impact-checks` et `version-impact-acceptance` à `phase1-sortie-version-update`. Sensor `initial-proposal` renommé `preselection-complete`, rattaché au stage `preselection` et à `phase2-sortie`. Sonde `preselections` (`preselection.json`) à la place de la sonde `cibles_disponibles`.
- **`stage_lint.py` : mode bloquant branché** (HOM-399). La clé `"strict": true` de `<workflow>/common/stage-lint.json` rend les écarts du workflow bloquants dans le hook `pre-commit` et la CI, sans option. Valeur `false` pour `homelab` jusqu'à la recette de HOM-380.
- **Messages de gate alignés sur les phases** (HOM-402, ADR-0083, ADR-0084). `output-format` § 3 limité au gate léger de QUOI ; les blocs « Paramètres déduits », « Valeurs Vault » et « Actions humaines à réaliser » passent au § 4 (Cadrage), dont la première ligne reprend les éléments déduits de l'Idéation quand le gate léger n'a pas été posté. § 5 : notification du gate léger conditionnelle, gate `ouverture` retiré. `gate.py render` : lignes `deduit`, `vault` et `action` (gate `parametres` ; `deduit` aussi au gate léger), `--gate-type light` réservé au gate `proposition-initiale`, décisions et paramètres du gate léger limités au QUOI, décisions de QUOI en tête du message du Cadrage, ni message ni notification sans décision ni point bloquant. Tests de `gate.py` ajoutés.
- **`stage_lint.py` : complétude de `consumes` et `produces`** (HOM-398). Règles `consumes-incomplet` (stage requis sans artefact consommé) et `consumes-en-trop` (doublon, artefact produit par ce seul stage) ; `consumes-requires`, `consumes-producteur` et `artefact-orphelin` nomment l'action (ajouter ou supprimer, stages dépendants à compléter). Règles ajoutées à `stage-definition.md` et `CONTRIBUTING.md`.
- **Production : stage `autonomy-mode` supprimé** (HOM-398, ADR-0082). Le mode d'exécution est choisi au Cadrage (`required-parameters-collection` Step 6, source unique : options, « pas de réponse ⇒ `gated` », question à chaque lot, stages concernés). La règle d'arrêt complète est dans `stage-protocol.md` § Halt-and-ask. `terraform-configuration` et `docker-compose-creation` : `requires_stage: [required-parameters-collection]`, `consumes` `mode_execution_choisi`. Renvois mis à jour (conductor, `scopes-and-axes`, sensor `required-parameters`). Comportement des deux modes inchangé.
- **Cadrage : collecte des paramètres dans l'ordre** (HOM-397, ADR-0083, ADR-0084). `required-parameters-collection` : déduire (authentification, OIDC, stockage et Vault, Terraform, mode d'exécution), dépendances, écriture de `parametres.json`, sensor `required-parameters` rendu avant le message, présentation, capture à la lecture des réponses, mise à jour, gate. Les valeurs Vault inconnues et les sources par champ sont reprises dans le même message. Contrat d'Idéation corrigé : `scope_confirme` n'est plus une entrée obligatoire ; le stage consomme `scope_propose`, `axes_proposes` et `elements_deduits_ideation` quand le gate léger n'est pas posté, et produit `scope_confirme` à la validation du Cadrage. `auth_type_fige` n'est plus un artefact : `auth_type` reste une clé de `parametres.json`, contrôlée par le sensor. Renvois au gate d'ouverture fusionné retirés (stage et sensor).
- **Cadrage : champs requis par source et risques connus dès la sélection** (HOM-359). Nouveau protocole `homelab/common/protocols/sources-integrations.md` (source unique) : après la pré-sélection, tous les champs requis de chaque source ou intégration, lus dans la documentation officielle, sont posés en un seul message ; le risque connu du jeton ou de l'accès réseau (portée, socket proxy, réseaux joints) est signalé avec sa mesure ; les champs non publics deviennent des entrées de la liste Vault (noms seuls). Renvois dans `preselection` (Step 6) et `required-parameters-collection` (message de Cadrage). L'ordre des steps est repris par HOM-397.
- **Cadrage : stage unique de pré-sélection** (HOM-396, ADR-0083). `laya-preselection` passe de l'Initialisation au Cadrage sous le slug `preselection` (fiche unique, une étape par décision) et absorbe `network-preselection` (supprimée), le FQDN, le stockage NFS et la liste Vault (noms, catégories, états) déplacés de `required-parameters-collection`. Il crée `preselection.json` (section `cibles` recopiée du fait `cibles_disponibles`) et contient le cycle de Laya : démarrage, attente, mesure, puis arrêt dès que le script rend la main ; le verdict Laya est consigné à la lecture des réponses du Cadrage (Step 8), le rapport de scoring reste à la clôture. L'Initialisation ne garde que `deployment-target-preselection` (observation). `preselection.json` gagne les sections `fqdn`, `storage` et `vault`, contrôlées par le sensor `initial-proposal` avec les mêmes règles que `parametres.json` (`sensorlib/parametres.py`, source unique). `required-parameters-collection` consomme `preselections`. Renvois mis à jour : `conductor`, contrats `homelab/scripts/decisions/`, tests, sensors. `laya_preselection.py` reçoit `--cible` : la cible choisie par l'humain, obligatoire quand Docker et Proxmox sont tous deux disponibles (code 2 sinon, service non démarré). Le renommage du sensor en `preselection-complete` et son rattachement au gate du Cadrage restent à la tâche des gates.
- **Idéation : gate léger de QUOI, activé si nécessaire** (HOM-395, ADR-0084). `intent-scope-approval` devient `CONDITIONAL` : posté seulement si une ligne est une décision (intention à arbitrer, scope en doute, cible Docker / Proxmox à choisir sur une stack nouvelle, domaine à arbitrer), défaut fermé sur toute détection absente ou en échec. Retirés : lignes de COMMENT (authentification, base, réseau, Kuma, groupes, Valkey, FQDN, valeurs Vault), gate d'ouverture fusionné (Step 1 bis), verdict Laya (Step 2 bis) et arrêt de Laya (Step 4). Sans décision : aucun message, éléments déduits consignés (`elements_deduits_ideation`) et repris en tête du message du Cadrage ; le label de cible suit la validation. Capture des candidats-règles au Step 3, `## Learn` sans « aucune remontée ». `initial-proposal` quitte la fiche. `scope-detection` produit `scope_a_arbitrer` en cas de doute. Renvois mis à jour (`conductor`, `output-format`, `laya-preselection`, `required-parameters-collection`, sensor `required-parameters`, règles d'Idéation). Agnosticité : plus de mention de la plateforme dans le conducteur ; étiquettes (`Homelab`, domaine, cible) et annuaire des agents décrits dans `plateforme.md`.
- **Learn : capture des candidats-règles à l'arbitrage** (HOM-400, ADR-0081). `gate.py parse` renvoie une ligne `[candidat-règle]` datée par Modify ou Redo (signature, stage source, valeur proposée, valeur retenue, identifiant de décision) ; `gate.py render` exige `signature` et `stage` sur chaque décision neuve. Champ secret ou valeur suspecte jamais copié, valeur neutralisée (une ligne, sans balise, 120 caractères). Step de capture dans `human-granular-validation`, `security-delegation`, `intent-scope-approval` et `required-parameters-collection`. Rapport de scoring Laya : `closure` Step 2 bis. Qualification et remontée inchangées à la clôture.
- **Idéation : analyse d'impact de version sans gate propre** (HOM-394, ADR-0085). `version-impact-analysis` passe de l'Initialisation à l'Idéation, après `scope-detection` (`requires_stage: [stack-detection, scope-detection]`, `consumes` complété de `scope_propose`) ; le halt « service introuvable » de `stack-detection` y est repris (issue bloquée, jamais de type deviné). Nouveau sensor `version-impact-checks` : regex `rupture_declaree` lue dans le contrat `version-impact`, suffixe de pré-version, source introuvable, vide ou tronquée ; chaque motif devient un enjeu nommé, un contrôle indisponible reste un halt. Halt, acceptation formelle dédiée et sensor `version-impact-acceptance` inchangés. `version-update-application` : garde-fou absolu en Step 1, précondition et présentation de l'enjeu accepté ; le gate léger unique ne vaut pas l'acceptation dédiée. Learn : plus de remontée propre à ces stages, capture à l'arbitrage (ADR-0081). Renvois mis à jour (`conductor`, `gates.md`, `scopes-and-axes`, scope `service-version-update`, contrats Laya, sensor d'acceptation, skill `homelab-vault-access`).
- **Idéation : `intent-capture` et `scope-detection` sans dépendance de COMMENT** (HOM-393). `intent-capture` : `requires_stage` limité à `labels-audit-init` et `stack-detection` ; Step 3 (valeurs Vault) retiré, repris au Cadrage ; une intention ambiguë produit `intention_a_arbitrer`, ligne du gate léger, sans question hors gate. `scope-detection` : `consumes` complété (`domaine_detecte`, `detection_stack_existante_vs_nouvelle`, `type_service_detecte`, `routage_domaine_decide`, `domaine_a_arbitrer`) ; court-circuit n8n / Home Assistant et cas ambigu avant la détection par mots-clés ; label `Home Assistant` posé ici. Plus aucune dépendance vers `laya-preselection` ni `network-preselection`. Renvois mis à jour (`conductor`, `intent-scope-approval`).
- **Idéation : routage de domaine avant le gate** (HOM-392, ADR-0079). `n8n-absolute-rule` et `domain-triage` passent du Cadrage à l'Idéation, avant `scope-detection` ; ils consomment `domaine_detecte` (le fait ne lève jamais le déclencheur explicite : la lecture de la demande peut l'ajouter). n8n explicite : délégation immédiate, sans autre stage ni gate. `intake-framing` est supprimé ; `home-assistant-branch`, `n8n-branch` et `required-parameters-collection` consomment le routage. Nouveau sensor `domain-existence` (cas `n8n-seul`, `home-assistant-seul`, `deux-cotes`, `nulle-part` ; aucun appel MCP). Les cas « deux côtés » et « inexistant sur vérification ou modification » ne posent plus de question hors gate : `domaine_a_arbitrer` est consommé par `intent-scope-approval`. Renvois mis à jour (`conductor`, `scopes-and-axes`, `scope-detection`).
- **Initialisation : `## Learn` limité au journal d'audit** (HOM-391, ADR-0081). `labels-audit-init`, `concurrency-lock-read` et `deployment-target-preselection` ne capturent ni ne remontent rien ; `stage-definition.md` aligné. Les fiches `laya-preselection`, `network-preselection` et `version-impact-analysis` suivent leur déplacement.
- **Initialisation : découverte des cibles en observation seulement** (HOM-390). `deployment-target-preselection` constate les cibles disponibles et les consigne ; elle ne crée plus `preselection.json` (créé par le stage de pré-sélection du Cadrage) et ne renvoie plus de choix au gate léger. Slug conservé (renvois des ADR-0072 et ADR-0083, `requires_stage` des fiches de pré-sélection). Les cinq sous-étapes déterministes de recherche Proxmox passent dans `homelab/scripts/proxmox_script_lookup.py` (variantes de nom, liste de `ct/`, confirmation du script, ligne `# Source:`, homonymes écartés) : `trouve`, `absent` ou `indisponible` (jamais « absent » si le réseau échoue). Tests : `homelab/scripts/tests/test_proxmox_script_lookup.py`.
- **Initialisation : verrou de stack posé dès l'ouverture** (HOM-389, ADR-0080 `Accepted`). `concurrency-lock-read` lit puis pose le verrou de stack après `stack-detection` (nom validé par le sensor ; aucun verrou pour une demande n8n ou Home Assistant explicite ni pour une stack non identifiée). Stack déjà verrouillée : mise en file consignée, sans question. Pose simultanée : l'issue créée en premier garde le verrou. Règle unique dans `governance-security` § Concurrence (cycle de vie, cas) ; `stage-protocol`, `conductor`, Tech Lead et `RULE-GL-004` renvoient à elle. Le protocole de plateforme décrit le marqueur d'issue (clés `active_step` et `active_step.<artefact>`, sans `:`). Branchement du gate d'ouverture : tâche des gates.
- **Initialisation : détection de stack et du domaine en sensors** (HOM-388). `stack-detection` ne fait plus que constater : sensor `stack-detection` (existence de `terraform/swarm`, `terraform/services` et `docker/stacks/*`, type par localisation, emplacements balayés en preuve de l'absence) et nouveau sensor `domain-detection` (fait `domaine_detecte` : stack, n8n, home-assistant, ambigu ; n8n explicite prioritaire, règle inchangée). Le nom du service est validé avant tout accès au système de fichiers ; le texte de la demande n'est jamais recopié. Fiche en trois steps de constat ; halt « service introuvable » retiré (Idéation, ADR-0085) ; précondition `${WORK_DIRECTORY}` retirée (sensor `workspace-resolved`). Stages de documentation officielle, cibles, Laya et réseau conditionnés par `domaine_detecte` ; `requires_stage` complétés. Non branchés aux gates.
- **Initialisation : journal d'abord, documentation officielle en stage, sensor `workspace-resolved`** (HOM-387). `labels-audit-init` devient le premier stage (journal, règles `global` et `stack`, label `Homelab` seul ; `Home Assistant` passe en Idéation). Nouveau stage `official-documentation` (artefact `lien_documentation_officielle`, qui avait déjà des consommateurs sans producteur) ; étape correspondante retirée de l'amorçage du conducteur. Sensor bloquant `workspace-resolved` (`${WORK_DIRECTORY}` défini et existant ; nouveau champ de manifeste `input: environment`) ; non branché aux gates, la précondition de `stack-detection` reste en place jusqu'à la tâche suivante.
- **Contrôle des fiches de stage, commun à tous les workflows** (HOM-386). `scripts/stage_lint.py` vérifie sans agent les règles de cohérence de `stage-definition.md` pour `core`, `homelab` et `matching-cv-ao` : `consumes` produits en amont et listés dans `requires_stage`, artefacts orphelins, phase d'observation sans gate, question ni remontée Learn (déclarée dans `<workflow>/common/stage-lint.json`), garde-fou avant l'action, renvois valides. L'ordre des phases est lu dans `stage-definition.md`. Hook `pre-commit` et CI `validate-stages`, en mode advisory (`--strict` ou `STAGE_LINT_STRICT=1` pour bloquer, activé à la recette). Tests dans `scripts/tests/`, règles dans `CONTRIBUTING.md`.
- **Pré-sélections en Cadrage, gate léger unique et conditionnel, analyse d'impact de version en Idéation** (ADR-0083 à ADR-0085 `Accepted`). Laya, réseau, FQDN, stockage et liste Vault passent en Cadrage ; gate d'ouverture fusionné retiré (ADR-0083). Un seul gate léger par parcours, posté seulement s'il reste une décision de QUOI ; sinon les éléments déduits ouvrent le message du Cadrage (ADR-0084). `version-impact-analysis` revient en Idéation sans gate propre ; halt, acceptation dédiée et sensor inchangés (ADR-0085). Remplacements cités dans les notes d'implémentation d'ADR-0017, 0062, 0072 et 0076.
- **Rôles de phase : observer, QUOI, COMMENT** (ADR-0078 à ADR-0082 `Accepted`). L'Initialisation observe, verrouille et journalise (aucun choix, aucune question, aucune remontée). L'Idéation décide le QUOI, le Cadrage le COMMENT. Domaine détecté en Initialisation, routé en Idéation, `intake-framing` supprimé (ADR-0079). Verrou de stack posé dès l'Initialisation, affiné par artefact à la délégation (ADR-0080). `gate.py parse` capte un candidat-règle à chaque Modify ou Redo, remontée inchangée à la clôture (ADR-0081). Stage `autonomy-mode` supprimé, mode choisi au Cadrage, règle d'arrêt dans `stage-protocol.md` (ADR-0082). Label `Home Assistant` posé en Idéation. `stage-definition.md` : rôle de chaque phase et règles de cohérence vérifiables. Mise en œuvre par étapes ; les fiches ne sont pas encore alignées.
- **Impact de version : un seul stage en Initialisation, halt sur rupture annoncée** (HOM-369, ADR-0076 `Accepted`). `version-impact-analysis` passe de l'Idéation à l'Initialisation (scope `service-version-update`, sans `requires_stage: intent-capture`) et mesure le `CHANGELOG` et la `Release` de la version cible avec la skill `laya` (contrat `version-impact` v4, preuve « breaking change »). Un signal ou un doute sur la rupture bloque l'issue et alerte l'humain ; seul l'humain débloque, par une acceptation formelle dédiée. Laya ne lève jamais un blocage. Aucun script ni commande de la skill dupliqués. Revue de l'Architecte de sécurité Homelab (HOM-379) : OK après correctifs ; nouveau sensor bloquant `version-impact-acceptance` (gate `version-update-validation`) pour l'acceptation formelle.
- **Évaluation des décisions Laya D9 et D10** (HOM-369). Sous-commande `candidats` de `scripts/laya-evaluation/` (Valkey, impact de version). Refus de Laya pour le routage d'intention (ADR-0077), la forme du healthcheck (ADR-0075) et le type de volume NFS (ADR-0074), tous `Accepted` ou `Rejected` par Sylvain Goubaud : aucun contrat conservé.

### Changed
- **Agnosticité : plus de nom de plateforme hors `plateforme.md`** (HOM-405). Fiches d'agents, `governance-security`, `stage-protocol`, `stage-definition`, `review-and-notification`, `RULE-GL-003` et `labels-audit-init` renvoient aux primitives de `plateforme.md` au lieu de nommer la plateforme ou ses commandes. Le tableau rôle générique → agent du workspace et la résolution d'identifiant y sont centralisés ; les variables d'environnement des agents sont désignées sans nom de plateforme. `versions.py` : un commentaire seulement, comportement inchangé. `core/` non touché.
- **Valkey promue en décision D9 de `laya-preselection`** (HOM-369, ADR-0073 `Accepted`). Contrat `valkey-need-preselection` v4 : `true` si la documentation cite Redis ou Valkey (section ou variables `REDIS_*`, `VALKEY_*`), sinon `false` ; doute : `options`. Section `valkey` de `preselection.json` (Docker Swarm et Proxmox), sensors `initial-proposal` et `required-parameters` mis à jour, `valkey_enabled` validé au gate léger et plus redemandé au Cadrage.
- **Stage unique de pré-sélection Laya** (HOM-368, ADR-0072 `Accepted`, revue sécurité OK). `laya-preselection` (Phase 0) remplace `auth-preselection-laya`, `database-preselection-laya`, `kuma-level-preselection-laya` et `main-group-preselection-laya`. Le script `homelab/scripts/laya_preselection.py` démarre le service une fois, lit les pages une fois, mesure les quatre contrats, journalise et écrit les sections de `preselection.json` ; abstention, erreur ou page absente : ligne sans proposition (`options`) ; service indisponible après 180 s : mode dégradé tracé. `auth` n'est sans objet que pour `infra-terraform`. `network-preselection` ne dépend plus que de `deployment-target-preselection`. Tables des niveaux Uptime Kuma et des groupes Authentik conservées dans le stage (section « Référentiel »). Contrats, seuils, règles et `RULE-GL-011` inchangés. Plus aucune référence au canal ombre hors historique.
- **Workflow Homelab indépendant des skills et des autres stages** (HOM-358). Nouveau protocole `homelab/common/protocols/environnement-homelab.md` : domaine DNS, serveur et chemin NFS, réseaux Traefik, source unique du workflow. Les sensors `required-parameters` et `initial-proposal` le lisent (`sensorlib/environnement.py`), plus `network.md`, `template.yml` ni `domaine-homelab.md` des skills. Renvois vers `authentification.md` retirés. Renvois entre stages retirés dans `required-parameters-collection`, `auth-preselection-laya`, `database-preselection-laya` et `network-preselection`. `network-preselection` requiert maintenant `database-preselection-laya` (slug corrigé).
- **Moteur Laya générique dans la skill `laya`** (HOM-378, ADR-0071 `Accepted`). La skill, déplacée dans `general-purpose-assistant`, porte `laya_measure.py` (extrait ciblé, appel, garde de preuve, échec fermé, artefact) et trois évaluateurs paramétrés par le bloc `regle` du contrat : `premier_oui` (D6), `plus_fort_score` (D7, D8) et `etapes` (D5 : information minimale, exclusion d'édition payante, renvoi à l'humain de SAML et LDAP, défaut `forwardauth`). Scripts et tests par décision de D5, D6, D7 et D8 supprimés ; tests de contrat sur réponses simulées, décisions identiques (240 000 réponses comparées, rejeu des 49 stacks identique pour D5 à D8). Stages `database`, `kuma-level` et `main-group` : « charger la skill `laya`, puis lancer la mesure avec le contrat et les pages ». Journal des passages, rapport de scoring et données privées (`laya_journal.py`, `laya_private.py`) déplacés dans la skill, sans connaissance du workflow (décision nommée librement, clé et valeurs lues dans le contrat) ; outil d'évaluation lu sur le contrat ; artefact inchangé. Contrat D5 v6 inchangé. ADR-0061, ADR-0063 (deux amendements) et ADR-0065 amendés (historique).
- **Paramètres Terraform collectés au Cadrage** (HOM-358, ADR-0069 et ADR-0070 `Accepted`). `required-parameters-collection` et le sensor `required-parameters` ajoutent le bloc `terraform` (`kuma_level`, `icons`, `main_group`, `oauth_additionnal_mapping` facultatif, `publisher`) : plus de gate de Production pour ces valeurs. Laya propose `kuma_level` (D7, huit questions de type de service, « oui » de plus fort score, échec fermé, journal `kuma`) (Docker Swarm et Proxmox) dans un nouveau stage d'Initialisation `kuma-level-preselection-laya`, validé au gate léger (section `kuma` de `preselection.json`, sensor `initial-proposal`). `homelab/scripts/terraform_defaults.py` propose `icons`. Skill `configuration-applications` : guide de criticité par type de service, sans dépendance au workflow. Calibration : sous-commande `kuma` de `scripts/laya-evaluation/` (`kuma_eval.py`). Nouveau stage d'Initialisation `main-group-preselection-laya` (D8) : Laya propose `main_group` parmi les trois groupes Authentik (moindre privilège), Laya propose aussi le groupe additionnel OIDC en mode choix (autres groupes en « oui », défaut `aucun`, différent du groupe principal) : sections `main_group` et `groupe_additionnel` de `preselection.json`. Journal `groupe`. Skill : référence `groupes-authentik.md`.
- **Revue unique QA + sécurité en fin de Production** (HOM-353, ADR-0068 `Accepted`). Aucune revue pendant la Production. L'Analyste QA et l'Architecte de sécurité Homelab reçoivent deux tâches d'une même étape, sur le lot complet. Ils remettent leur rapport sans commentaire ni mention ; le Tech Lead est réveillé une seule fois à la jointure et rend une synthèse unique. Parcours décrit dans `reviewer.md`, mécanisme dans `plateforme.md`. Garde-fous SG-1..6 et plancher SG-3 inchangés.
- **Capitalisation des règles : structurantes ou récurrentes seulement** (HOM-361, ADR-0067 `Accepted`). La clôture ne propose que les candidats qui touchent un invariant ou un contrat, ou dont la signature revient dans au moins 2 workflows. Les autres vont à `homelab/rules/recapitulatif.md`, présenté à 10 lignes ou sur demande. Contrôle de conflit et revue sécurité inchangés.
- **Règle d'authentification Laya v6** (HOM-365, ADR-0065 et ADR-0066 `Accepted`). Contrat D5 en version 6 : question OAuth 2.0 de connexion (preuve étroite, vaut `oidc`), exclusion d'OIDC, SAML et LDAP en édition payante (signal lexical, page des éditions ou tarifs lue en plus), `saml` et `ldap` renvoyés à l'humain par le script, extrait sans information : `forwardauth`. RULE-GL-011 réécrite, une seule règle. ADR-0060 et ADR-0064 passent `Superseded`.
- **Recette du lot fiabilité Laya** (HOM-362). README de `homelab/scripts/decisions/` réécrits (plus de `compare.py`, de canal advisory ni de lien mort). Le Tech Lead Homelab déclare les skills `create-architecture-decision-record`, `homelab-vault-access` et `laya`.
- **Agent de notifications agnostique et à contexte minimal** (HOM-351). Il n'exécute que la consigne reçue
  (`Titre`, `Message`, `Priorité`, `Lien`, `Tags`), ne lit ni issue ni historique, n'écrit un commentaire qu'en
  cas d'échec. Workflow `homelab` : plus de YAML `delegation-notification` ; le Tech Lead publie une consigne de
  quatre lignes après chaque gate.
- **Formes de commentaire A2A explicitées — `matching-cv-ao`** (réf. EXPE-160).
  Le tableau des formes de commentaire distingue désormais l'émetteur et le destinataire (délégation, retour
  A2A, gate humaine) et couvre explicitement le **stage délégué à gate légère** : le spécialiste **déclare** la
  gate (`gate_humaine`) et rend la main ; le Coordinateur **seul** la présente, après réception et contrôle.
  Chaque cas porte un exemple conforme et ses contre-exemples (mission en prose, retour qui reformule le YAML,
  gate postée par un spécialiste, gate sans mention humaine active). La **mention humaine active** est rendue
  obligatoire à la clôture de toute gate. L'interdiction pour un spécialiste d'écrire à l'humain est propagée
  aux fiches `parse-ao` / `extraction-cv`, aux sensors concernés et au scope `format-cv`. Modifs :
  `common/protocols/governance-security.md`, `common/stages/analyse/{parse-ao,extraction-cv}.md`,
  `sensors/{README,gates,localisation,equivalence-mifi}.md`, `scopes/format-cv.md`, `README.md`.
- **Procédure de lancement des sensors explicitée — `matching-cv-ao`** (réf. EXPE-159).
  Les sensors restent **déclaratifs** (aucun script), mais « comment les lancer » est désormais décrit sans
  ambiguïté : qui (agent qui écrit / Coordinateur au gate), quand (après production, avant gate humaine), lecture
  du manifeste, chargement strict, verdicts `ok` / `ecart` / `indisponible`, consignation dans le
  `rapport-verification` YAML joint, puis suite à donner. Lien depuis `stage-protocol` (temps 4/5),
  `stage-definition` et `gates.md`. Modifs : `sensors/README.md`, `sensors/gates.md`,
  `common/protocols/stage-protocol.md`, `common/protocols/stage-definition.md`.
- **Ordre retour A2A → gate humaine corrigé dans `parse-ao` et `extraction-cv` — `matching-cv-ao`** (réf. EXPE-159).
  Le spécialiste termine par son retour A2A (YAML joint + mention active du Coordinateur, sans prose) ; la gate
  humaine légère est présentée par le Coordinateur Matching **après réception**, plus aucun Step exécuté par le
  spécialiste ne la lui confie. Modifs : `common/stages/analyse/parse-ao.md`, `common/stages/analyse/extraction-cv.md`
  (cohérence `stage-protocol` temps 2/3 et `governance-security`).
- **Clarté, concision et agnosticité plateforme de `matching-cv-ao`** (réf. EXPE-159).
  Chaque Step nomme désormais **un acteur unique** (`### Step N — Action · Acteur`) ; la prose est condensée sans
  perte ; les garde-fous sont **consolidés dans `governance-security`** (acteurs, communication, 10 invariants,
  boucle bornée, catégories décisionnelles, notes de génération, entrées non fiables). Nouveau protocole
  **`plateforme.md`** : primitives neutres, puis section **Multica** finale (mentions, `multica attachment`,
  `trigger_outcomes`, statuts) applicable **uniquement** si le workflow tourne sur Multica. Tous les autres
  fichiers deviennent agnostiques et s'y réfèrent. Les **rôles** sont définis une seule fois dans
  `governance-security` (doublon retiré de `conductor`) et les renvois internes (protocols, stages, sensors,
  scopes) sont des **liens Markdown**. Les **règles mandatory** sont réaffirmées et rendues explicites : *lazy
  loading* (charger léger, différer), communication A2A (YAML joint + mention active) et humain (Markdown
  détaillé aux gates), avec une **checklist mandatory** dans `governance-security` et un rappel dans chaque
  protocole/stage. Modifs : `common/conductor.md`, `common/protocols/*`, `common/stages/**`, `scopes/**`,
  `sensors/**`, `README.md`.
- **Candidats-règles en fin de workflow, séparés de la validation du livrable.** Plus de remontée aux gates : les
  candidats sont consignés au fil du workflow et présentés une seule fois, dans un message distinct, au Step 2 de
  `closure` (une décision par règle, défaut proposé, notification courte). Modifs : `conductor`, `closure`, `homelab/rules/README.md`,
  lignes « Learn » de tous les stages.
- **Écriture des clés Vault au choix, indépendante de Kestra.** Le gate final gagne une décision « écriture des clés
  Vault » (défaut « non »), séparée du déploiement Kestra : sur « oui » le Tech Lead crée les clés créables sans valeur
  humaine (secrets générables, variables validées), sans écraser, sans jamais afficher une valeur ; les autres restent à
  l'humain. `homelab-vault-access` : seconde écriture encadrée (Étape 4). Revue de l'Architecte de sécurité : RENVOI corrigé (injection par l'environnement de `jq`, check-and-set KV v2, `trap`, catégories de clés dans `parametres.json`, validation des noms, ADR-0054 `Accepted`, AppRole d'écriture dédié porté par le seul Tech Lead).
- **Question Kestra intégrée au gate final.** `human-granular-validation` pose en un seul message la validation des
  livrables, les chemins de dépôt et le déploiement Kestra (trois décisions séparées ; défaut « non » confirmé pour Kestra ; « oui » exige
  que les clés Vault soient créées au préalable, vérifiées avant lancement ; sinon « non »). `file-deposit` et `kestra-deployment` n'ont plus de
  question propre : un tour de moins.
- **Gate limité à la stack en cours.** `sensor.py gate <frontière> --dir .a-valider/<id-tâche>/<stack>` n'examine que ce
  répertoire (artefacts et sensors) au lieu de balayer tout `${WORK_DIRECTORY}` ; un compose nommé `<stack>.yml` y est
  reconnu. Corrige les écarts hors périmètre (autres stacks, archives, fichiers non Homelab) et le faux `livrable_compose_present`.
- **Script `homelab/scripts/versions.py`.** `record` génère `versions.json` depuis les YAML joints (`sensors_resultats[]`,
  `sensors[]`) en rattachant chaque verdict au livrable de même `sha256`. Le schéma de rapport reviewer gagne `sha256` et
  `origine` (optionnels) par sensor.
- **Contrôles au bon moment : un contrôle, un propriétaire.** Chaque sensor tourne une fois par version (`sha256` du
  livrable) chez son propriétaire (auteur : `yaml-validity`, `plaintext-secret`, `terraform-no-sni` ; QA :
  `swarm-deploy-section`, `traefik-coherence` ; déploiement : `vault-secret-exists`) ; les autres reprennent le verdict
  (`origine: repris`). Sensors retirés de `security-delegation` et `central-quality-control` ; contrôle macro unique ;
  le gate `phase3-phase4` ne relance plus de sensor mais lance le nouveau sensor `version-livrables` (`versions.json`, `sha256`) ; le dépôt le lance aussi avant déplacement et contrôle le
  `sha256`. Modifs : `governance-security`, stages `production` et `validation`, `homelab/sensors/gates.md`, test du gate.
- **Plus d'accusé de réception sur les sous-issues, pour tous les agents.** Un retour sans décision ni action ne reçoit aucun
  commentaire (le silence vaut réception) ; un spécialiste ou reviewer réveillé sans nouvelle mission ne poste rien (fin des
  « mission déjà traitée ») ; une trace d'audit éventuelle va en un seul commentaire sur l'issue parente.
  Modifs : `governance-security`, `stage-protocol`, `conductor`, `tech-lead-homelab-agent`.
- **Notification courte à chaque gate humain.** `output-format.md` § 5 : le Tech Lead demande à l'Agent de
  notifications (handoff A2A YAML) une phrase `<Prénom>, merci de <action> de la phase de <phase> pour la stack
  <stack>`, après le commentaire de gate, sans valeur ni secret. Table des gates et phrases associées.
- **QA et revue sécurité en parallèle, synthèse obligatoire.** Les deux revues portent sur la même version dès que
  tous les livrables sont livrés et rendent leur rapport au Tech Lead seul (fin de la boucle courte QA ↔ spécialiste).
  Le Tech Lead attend les deux rapports, synthétise les écarts, présente un seul message à l'humain si besoin, puis
  délègue un lot de correctifs par livrable et une seule revue partielle (éléments corrigés et effets directs). QA et sécurité
  ne sollicitent jamais l'humain : seul le Tech Lead communique avec lui. Une sous-issue passe à `done` quand QA et sécurité
  sont `OK`. Modifs : `quality-assurance`, `security-delegation`, `central-quality-control`, `governance-security`,
  `stage-protocol`, `reviewer`, `report-format`, `conductor`.
- **Éléments dépendant d'une valeur manquante.** Le Tech Lead les présente avec la valeur à fournir, dans la même
  décision, et ne les valide ni ne les applique sans elle ; sans valeur, l'élément et ses dérivés sont retirés ensemble.
  Modifs : `conductor.md`, `required-parameters-collection`, `output-format`.
- **QA : une passe par version, pas de correctif partiel avant décision.** `quality-assurance` : un rapport par
  livrable et par version, re-contrôle seulement quand tous les livrables renvoyés sont corrigés ; un point
  `arbitrage_requis` suspend toute correction jusqu'à la décision humaine, puis un seul lot de correctifs par livrable.

### Added
- **Laya à la demande** (HOM-364). Skill `laya` (plugin `architecture-assistant`) : démarrage si injoignable (jamais deux fois), appel, arrêt. Stuart (`tech-lead-homelab-agent`) la déclare ; démarrage anticipé en Phase 0, arrêt à l'acceptation du gate léger (`intent-scope-approval` Step 4). Échec : trace, artefacts `humain` / `review`.
- **Stages `auth-preselection-shadow` et `database-preselection-shadow` (HOM-325, ADR-0055 et ADR-0056).** Canaux ombres Laya branchés sur la Phase 0 **en parallèle** de `auth-preselection` et `database-preselection` : même extrait de documentation, scripts advisory, résultat `livrable: false` en commentaire d'issue séparé préfixé `[CANAL OMBRE — ADVISORY]` / `[CANAL OMBRE D6 — ADVISORY]` avec verdict Keep / Modify / Redo. Aucun sensor, aucun gate, aucune écriture dans `preselection.json` ou `.a-valider/`. La règle v5 de D5 (SAML/LDAP, défaut `forwardauth`) ne remplace ni RULE-GL-011 ni l'ADR-0024 ; D6 mesure la règle active sans déviation. Les contrats/schémas/docs sont répartis en `homelab/scripts/decisions/<nom-de-la-decision>/` ; les scripts sont dans `homelab/scripts/decisions/<nom-de-la-decision>/` (`auth-preselection/`, `database-preselection/`).
- **Protocole `homelab/common/protocols/output-format.md`.** Format unique des messages Homelab destinés à l'humain : quatre
  sections (`Résumé`, `Sensors`, `Points bloquants`, `Décisions à prendre`), une fiche par question avec **proposition par
  défaut**, alternatives et impact. Référencé par le conducteur, la gouvernance A2A, `intent-scope-approval` et
  `required-parameters-collection`.
- **Sensor `initial-proposal`.** Vérifie, avant la proposition initiale et au gate `phase0-phase1`, que
  `preselection.json` (écrit par les quatre stages de pré-sélection d'Initialisation) est complet : cibles Docker /
  Proxmox avec variantes testées, auth et base recommandées avec source, statut Kestra, aucune valeur « non
  vérifié ». Bloquant sur `new-stack` / `infra-terraform`.
- **Sensor `required-parameters`.** Vérifie au gate Cadrage → Production que `parametres.json` (écrit par
  `required-parameters-collection` dans `.a-valider/<id-tâche>/<stack>/`) contient tous les paramètres requis,
  avec des valeurs valides (FQDN sous le domaine du Homelab, OIDC Authentik, NFS `truenas`, réseau Traefik connu,
  aucun secret ni espace réservé). Bloquant sur `new-stack` / `infra-terraform`.
- **Répertoire de relecture `.a-valider/<id-tâche>/<stack>/`** (HOM-309). Les spécialistes Terraform et Docker
  déposent tous leurs fichiers générés dans `${WORK_DIRECTORY}/.a-valider/` pour relecture humaine ; après
  validation explicite, `file-deposit.md` les déplace vers `terraform/<type>/<stack>/` et `docker/stacks/`,
  vérifie puis nettoie. `.a-valider/` est exclu de la détection de stack.
- **Sensor `sujets-a-jour`** (HOM-300). Vérifie à l'écriture que le champ `sujets` du front-matter d'un
  document d'architecture reflète ses titres `##`/`###` (présence, titres obsolètes, ordre). Branché sur
  les stages `design-and-decisions` et `detailed-deliverables`.
- **Sensor de conformité des fiches d'agents** (HOM-299). `scripts/validate_agents.py` contrôle le
  front-matter des `<workflow>/agents/*.md` (`name` = nom de fichier, `disallowedTools: Task`, `tier`,
  pas de `model`/`allowedTools`, aucun secret) ; déclenché par le hook `pre-commit` avant tout commit
  touchant un agent et par la CI `validate-agents`.

### Changed
- **Réseau Traefik pré-sélectionné en Initialisation.** Nouveau stage `network-preselection` (après
  `database-preselection`) : réseau choisi dans la liste de la skill `docker-composer` selon la nature de
  l'application (défaut `traefik_frontend`). Proposé au point 7 du gate léger, contrôlé par `initial-proposal`
  (section `reseau`), repris en Cadrage sans redemander.
- **Pré-sélections obligatoires avant le gate léger.** `intent-scope-approval` exige (`required: true`) les quatre
  artefacts de pré-sélection ; ces stages couvrent désormais tous les scopes de stack.
- **Séquence d'amorçage explicite jusqu'au gate léger.** Le conductor nomme chaque stage d'Initialisation et
  d'Idéation (fiche à lire) jusqu'à `intent-scope-approval`, dont les trois pré-sélections obligatoires pour une
  stack ; le renvoi générique au tableau ne vaut plus qu'après le gate.
- **Kestra vérifié au déploiement uniquement.** Le stage `deployment-prereqs-precheck` (Initialisation) est supprimé,
  ainsi que le point 7 de la proposition initiale et la section `kestra` de `preselection.json`. L'accès Kestra
  est vérifié uniquement au déploiement (`kestra-deployment` Step 2, par le Spécialiste Kestra, après le « oui ») :
  il est retiré de `deployment-prereqs-check` et du gate `phase3-phase4`. Un répertoire de travail manquant reste
  bloquant dès `stack-detection`.
- **Gates granulaires de Production liés au mode d'exécution.** Les fiches `terraform-configuration`,
  `docker-compose-creation`, `quality-assurance` et `central-quality-control` précisent que leur validation humaine
  dépend du mode (gated : à chaque stage ; autonome : regroupée). `autonomy-mode` liste les stages concernés.
- **Proposition initiale au gate léger, pré-sélection en Initialisation.** `intent-scope-approval` est la première
  sollicitation de l'humain, au format fixe : intention, scope, cible (Proxmox / Docker si disponibles), FQDN
  complet, authentification recommandée. Le choix de cible y est fait. `feasibility-arbitration` devient
  `deployment-target-preselection` et passe, avec `auth-preselection`, en fin d'Initialisation.
  `swarm-proxmox-arbitration` (Cadrage) est supprimé.
- **Labels de cible posés après validation.** `Docker Swarm` retiré de `labels-audit-init` ; `Docker Swarm` ou
  `Proxmox` posé au gate léger (`intent-scope-approval`, Step 3) selon la cible retenue par l'humain. Contrôlé à la frontière `phase1-phase2`.
- **Entrée brute consignée une seule fois.** `labels-audit-init` est seul à consigner la demande brute
  (`demande_brute_consignee`) ; `intent-capture` la reformule sans la recopier ; `intake-framing` perd ses Steps 1
  (état de l'issue, déjà contrôlé en Phase 0) et 2 (recopie de la demande).
- **Secrets Vault proposés au lieu d'être demandés.** `required-parameters-collection` propose `${vault}` : noms des
  secrets (`services/<stack>`) et variables (`env_variables/<stack>`), construits tous deux selon les besoins de la stack avec
  les noms de l'application, jamais de valeur. `parametres.json` remplace `vault_secrets_required` par
  `vault { secrets, variables }` (entrées `{nom, besoin}`), contrôlé par le sensor sans nom imposé.
- **Base de données pré-sélectionnée en Initialisation.** Nouveau stage `database-preselection` (après
  `auth-preselection`) : PostgreSQL mutualisé si supporté, sinon le moteur exigé par la doc. Proposé au point 6 du
  gate léger et repris en Cadrage sans redemander.
- **Revue sécurité obligatoire avant la revue humaine.** `deployment-prereqs-check` dépend de `security-delegation` ;
  `review-and-notification` ne passe en `in_review` qu'une fois la revue sécurité close ; `controle_securite_posture`
  devient bloquant au gate `phase3-phase4` sur `stack-update` / `new-stack` / `security-patch` / `infra-terraform`.
  Un constat critique / majeur arrête le flux et interroge l'humain tout de suite (Modify / Redo), puis repasse par
  la revue sécurité ; la validation granulaire ne reçoit que des livrables à revue sécurité close.
- **Walking skeleton supprimé** ([ADR-0053](decisions/0053-suppression-walking-skeleton-homelab-mode-execution-au-cadrage.md)).
  La question du mode d'exécution (gated / autonome) rejoint le message unique de `required-parameters-collection` ;
  `autonomy-mode` applique le mode et garde le halt-and-ask. Terraform et Docker démarrent en parallèle sans
  dépendance circulaire. `parametres.json` porte `mode_execution`.
- **Documentation officielle lue une seule fois.** L'étape 3 de l'amorçage produit `lien_documentation_officielle`,
  contrôlé à l'entrée de Phase 0. `intake-framing` ne relit plus la documentation (ancien Step 3 retiré).
- **Cadrage : stages exécutés fiche par fiche, paramètres déduits.** La séquence d'amorçage du conductor impose
  d'enchaîner les stages en chargeant chaque fiche. `required-parameters-collection` ajoute le stockage NFS du
  Homelab comme paramètre déduit, propose le FQDN avec sa valeur complète et fixe Authentik comme IdP OIDC.
- **Méthode de recherche Helper-Scripts fiabilisée.** `feasibility-arbitration` impose une recherche par variantes de nom
  dans le dépôt `community-scripts/ProxmoxVE` (`ct/`), car le site community-scripts.org est rendu côté client et
  ne permet pas de conclure à l'absence d'un script.
- **Recherche Proxmox VE Helper-Scripts obligatoire dès l'Idéation, sans doublon**.
  Source unique dans `feasibility-arbitration` (artefact `recherche_helper_scripts`), rappelée dans la règle
  préalable du conductor, avant toute question de cadrage ; `swarm-proxmox-arbitration` la consomme au lieu
  de la refaire. Gate `phase1-phase2` bloquant sur `new-stack` / `infra-terraform` si l'artefact manque.
- **Chef cuisinier — primauté de la décision humaine, plus aucun interdit** (réf. AUQU-165).
  Les règles de cadrage du chef cuisinier (composition, légumineuses, œufs, quota de viandes rouges,
  historique 30 jours, exclusions) deviennent des **recommandations de proposition** : l'agent ne les
  propose pas de lui-même, mais **applique toujours une décision explicite de l'humain** — journalisation,
  calendrier, agenda et clôture compris — et émet une **alerte `⚠️`** chiffrée sur l'écart, au lieu
  d'opposer un refus catégorique (constat d'échec d'AUQU-164). Seules les pannes techniques et les
  contrôles d'intégrité restent bloquants. Fiche `temporaire/agents/chef-cuisinier-clinique-biboumed.md`
  mise à jour (rôle, règles nutritionnelles, traitement des décisions, clôture, contraintes, description).
- **Guide d'utilisation du workflow `core` v1.6 + gabarit HTML resynchronisé** (ORIG-435).
  - Nouvelle section **3.7 « Le chargement paresseux (lazy loading) »** : ce qui est lu au démarrage
    (inventaires légers) et à la demande, **rôle des front matter** par type de fichier (agent, skill, fiche de
    stage, scope, sensor, documentation d'architecture, ADR), règles conditionnelles (N/A, normes de sécurité)
    et traçabilité sur l'issue. Sources : `core/common/conductor.md` § « Chargement optimisé »,
    `protocols/stage-definition.md`, `scopes/README.md`, `sensors/README.md`, skills
    `architecture-solution-gabarits` / `presentation-targeting`.
  - Le gabarit `assets/gabarit-guide-workflow.html` (resté en v1.0) reprend tout le contenu v1.1 → v1.5
    (3.6 format de retour, flux ADR §8, traçabilité MoSCoW §9, annexe des 8 scopes §10, figures mises à jour)
    et devient la **source de régénération** du PDF core ; le PDF (16 pages, couverture v1.6) est régénéré depuis lui.
  - Skill `guide-utilisation-workflow-generation` : règle « mise à jour dans le gabarit, jamais sur le PDF seul »,
    trame enrichie du chargement paresseux / front matter.
  - Aligné sur HOM-300 : lecture / modification / création ciblées de la documentation d'architecture par
    son front matter (protocole porté par la skill du gabarit) et contrôle par le sensor `sujets-a-jour`.
- **Lazy loading de la documentation d'architecture** (HOM-300). Le conductor et le stage
  `existing-context-loading` imposent de lire d'abord le front-matter pour déterminer les fichiers et
  sections à utiliser, modifier ou créer. Le protocole (champs de routage, lecture, écriture) est porté par
  les skills de gabarits, pas par le workflow `core` (agnosticité).
- **Gabarits** : `11-securite.md` (commentaire non refermé qui masquait un titre) et
  `00-checklist-architecture.md` (`sujets` complété) resynchronisés, révélés par le nouveau sensor.
- **Gabarit ADR aligné sur arc42 §9** (HOM-285). Front matter placé en tête de fichier avec clés
  normalisées (`accepte_par`, `accepte_le`, `parties_prenantes`) — les 53 ADR existants sont migrés
  (changement de forme uniquement). Le sensor `required-sections` contrôle désormais le front matter en
  tête, le statut unique, les puces codées `POS-`/`NEG-`/`ALT-`, la cohérence `supersedes`/`superseded_by`
  et, pour les ADR créés dès le 2026-11-11, la section `Critères de décision`. Le hook d'écriture
  déclenche désormais `required-sections` sur chaque écriture d'un ADR (nouvelle clé de manifeste
  `write_matches` pour les sensors de gate). `auteurs` et `accepte_par` de tous les ADR : Sylvain Goubaud.
- **Sensor `required-sections` scindé en deux** (HOM-285) : `required-sections-adr` (ADR) et
  `required-sections-architecture` (DAS et architecture détaillée, chapitre `architecture-securite/`), avec un
  manifeste et un script chacun. Fiches de stage, gates, protocole de checklist et README des sensors mis à jour.

### Added
- **Sensors de clôture du plugin `medical-assistant`** (réf. AUQU-153). Trois checks déterministes,
  lancés à la clôture du chef cuisinier :
  - `repas-calendrier-agenda` — chaque repas retenu à venir existe dans le calendrier Home Assistant
    (`calendar.repas`) : repas 19h–20h avec ingrédients en puces + créneau du lendemain 12h–13h sans
    description ;
  - `historique-repas-30j` — **bloquant** : aucun repas de `repas-retenus.md` plus ancien que 30 jours
    glissants ;
  - `fichiers-repas-conformes` — `repas-retenus.md`, `repas-exclus.md` et `ingredients-refuses.md` à
    jour et conformes (front matter, `count`, `oldest`/`newest`, tableau 4 colonnes, listes à puces).
  Manifestes sous `plugins/medical-assistant/sensors/`, scripts sous
  `plugins/medical-assistant/scripts/sensors/` (bibliothèque standard), tests :
  `python3 -m unittest discover -s plugins/medical-assistant/sensors/tests`.

### Fixed
- **Créneau du lendemain du calendrier des repas : 12h–13h** (et non 10h–13h) dans la skill
  `home-assistant-calendrier` et dans les instructions de l'agent chef cuisinier.
- **Conformité Agent Skills des `allowed-tools`** : passage en espaces
  (`Bash(curl) Bash(jq)`, `Bash(curl) Bash(multica *)`) au lieu de virgules dans
  `home-assistant-calendrier` et `ntfy-notifications` ; validateur officiel `skills-ref`
  (45/45) et audit structurel des 45 skills sans écart.

### Changed
- Skill `recherche-repas` : la diversification randomisée des sources et les règles métier
  sont portées par l'agent ; la skill se limite au registre `appareils/` et au format des
  fichiers de données.
- **Message A2A du workflow `homelab` porté par un fichier YAML joint, avec transmission des sensors**
  (réf. HOM-294, [ADR-0052](decisions/0052-message-a2a-homelab-fichier-yaml-joint-et-transmission-sensors.md), statut *Accepted* ; transposition de l'[ADR-0050](decisions/0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md) / PR #319 du workflow `core`).
  Transposition sur `homelab` du modèle « fichier YAML joint + commentaire minimal » (`matching-cv-ao` / `core`, [ADR-0033](decisions/0033-format-yaml-compact-message-a2a.md)), enrichi de la transmission des sensors :
  - la **mission et le livrable voyagent dans un fichier YAML joint** (message A2A, enveloppe YAML compacte) ; le commentaire d'un handoff A2A pur (délégation / retour du producteur) est réduit à la **mention active + le nom du fichier joint**, sans prose ; la présentation Markdown détaillée reste réservée aux **gates humaines**, où les **verdicts de sensors du stage sont présentés à l'humain en clair** (section `## Sensors` / ligne « Sensors de gate » du Rapport de vérification, obligatoire, jamais masquée par le YAML) ;
  - deux champs ajoutés au schéma : **`sensors_a_executer`** (délégation — liste des sensors à lancer) et **`sensors_resultats`** (retour / `rapport-verification` — verdicts `sensor.py` : `conforme | ecart | indisponible` + source) ; le champ **`core_home`** (HOM-291) rejoint l'enveloppe `delegation` (propagation `$CORE_HOME` conservée) ;
  - source unique du schéma dans `homelab/common/protocols/governance-security.md` (§ « Règle A2A » réécrite + « Deux formes de commentaire » + « Schéma du message A2A ») ; `stage-protocol.md` (temps 2/3/4), `producer-report.md` (retour producteur = YAML `retour` avec `sensors_resultats`), `report-format.md` (le rapport reviewer **est** l'instance `retour` / `rapport-verification` du message A2A), `conductor.md`, `tech-lead-homelab-agent.md`, `docker-compose-creation.md` et `terraform-configuration.md` alignés ;
  - garde-fous intacts : mention active = seul vecteur de déclenchement, anti-wake parasite, piste d'audit sur l'issue, verdict `sensor.py` jamais réinterprété, `indisponible ≠ conforme`, sensor déclaré absent des résultats = écart, message A2A advisory, exception bloquante `plaintext-secret` / `terraform-no-sni` sur `security-patch` / `new-stack` (ALI-204) ;
  - **périmètre strictement limité à `homelab`** (`core` et `matching-cv-ao` non touchés).

### Changed
  (réf. HOM-291, transposition des mécanismes des PR #319 / #321 du workflow `core`, non portés jusqu'ici).
  Le workflow `homelab` disposait déjà du *principe* de chargement optimisé et, depuis HOM-292 (#322),
  du harnais de sensors exécutable + de l'invocation ancrée `$CORE_HOME` (README + hook `postToolUse`).
  Cette évolution porte les mécanismes d'amorçage et de ciblage restants, sans changer aucune norme de gating :
  - **`homelab/common/conductor.md`** : ajout d'une **séquence d'amorçage numérotée (0→5)** ancrée sur
    `$CORE_HOME` (racine du checkout, deux dépôts distingués : workflow/harnais vs projet), lecture
    d'**AGENTS.md § « Homelab Flow » uniquement** au démarrage, **propagation de `$CORE_HOME`** (`core_home`)
    dans chaque délégation, et une **checklist de tour du coordinateur** ; section lazy loading complétée
    (ne pas charger AGENTS.md hors routage ni les fiches/protocoles hors étape courante) ;
  - **`homelab/agents/tech-lead-homelab-agent.md`** : contrat d'orchestration réécrit — `$CORE_HOME` retenu
    et propagé, AGENTS.md § Homelab Flow *uniquement*, renvoi à la séquence d'amorçage et à la checklist de tour ;
    champ `core_home` ajouté au savoir-faire de délégation A2A ;
  - **`homelab/common/protocols/stage-protocol.md`** : **temps 1** — rechargement ciblé et paresseux de la
    fiche de stage + protocoles cités, avec `core_home` ; **temps 2** — champ `core_home` + fiches/protocoles à
    recharger dans le message de délégation ; **temps 4/5** — commandes sensor/gate **ancrées `$CORE_HOME`**
    (`python3 "$CORE_HOME/homelab/scripts/sensor.py" --root <projet> fire|gate …`) et **retrait du vocabulaire
    « mécanisme déclaratif / sensors encore déclaratifs »**, devenu faux depuis HOM-292 (harnais exécutable) ;
  - **périmètre strictement limité à `homelab`** (`core` et `matching-cv-ao` non touchés) ; tests du harnais
    `homelab/scripts/tests` au vert (38 tests).

### Changed
- **Message A2A du workflow `core` porté par un fichier YAML joint, avec transmission des sensors**
  (réf. ORIG-423, [ADR-0050](decisions/0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md), statut *Proposed*).
  Transposition sur `core` du modèle « fichier YAML joint + commentaire minimal » de `matching-cv-ao` ([ADR-0033](decisions/0033-format-yaml-compact-message-a2a.md)), enrichi de la transmission des sensors :
  - la **mission et le livrable voyagent dans un fichier YAML joint** (message A2A, enveloppe YAML compacte) ; le commentaire d'un handoff A2A pur est réduit à la **mention active + le nom du fichier joint**, sans prose ; la présentation Markdown détaillée reste réservée aux **gates humaines**, où les **verdicts de sensors du stage sont présentés à l'humain en clair** (section `## Sensors`, obligatoire, jamais masquée par le YAML) ;
  - deux champs ajoutés au schéma : **`sensors_a_executer`** (délégation — liste des sensors à lancer) et **`sensors_resultats`** (retour / `rapport-verification` — verdicts `sensor.py` : `conforme | ecart | indisponible` + source) ;
  - source unique du schéma dans `governance-security.md` (§ « Règle A2A » réécrite + « Deux formes de commentaire » + « Schéma du message A2A ») ; `stage-protocol.md` (temps 2/3/4), `output-format.md` (§ `## Sensors` réservée au gate humain), `sensors/gates.md` et `reviewer.md` alignés ;
  - garde-fous intacts : mention active = seul vecteur de déclenchement, piste d'audit sur l'issue, verdict `sensor.py` jamais réinterprété, `indisponible ≠ conforme`, sensor déclaré absent des résultats = écart, message A2A advisory ;
  - **périmètre strictement limité à `core`** (`homelab` et `matching-cv-ao` non touchés).

### Changed
- **Gabarit d'état de la checklist d'architecture porté par la skill, sans couplage `core → plugin`**
  (réf. HOM-286, [ADR-0047](decisions/0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md), statut *Accepted*).
  Le gabarit `00-checklist-architecture.md` est déplacé de `core/common/protocols/gabarits/` vers la skill
  `architecture-solution-gabarits` (son propriétaire) ; `core` ne lit plus **aucun** chemin de plugin :
  - la **présence** du fichier d'état est **vérifiée en Initialization** (stage Phase 0 `directory-check`, Step 3,
    simple existence de fichier) ; **si absent**, l'initialisation (copie du gabarit, 0 %) est **déléguée au
    propriétaire** (la skill / l'Architecte de solution intégrateur), **par propriétaire et non par chemin**
    (`core` ne copie pas le gabarit et ne lit aucun chemin de plugin) ;
  - `conductor.md` et `architecture-checklist.md` renvoient au gabarit **par propriétaire** ; le **protocole
    reste la source unique** du processus (barème 80/10/10) dans `core` ;
  - `SKILL.md` : ligne « gabarit d'état » au tableau des gabarits + règle d'or **3-bis** (fichier d'état de
    processus, init idempotente à part, pas un fichier DAS) ;
  - inverse l'invariant NEG-002 d'ADR-0042 (gabarit jadis self-contained dans `core`).

### Changed
- **Un script Python par sensor** (réf. HOM-283, [ADR-0046](decisions/0046-sensors-executables-python-et-hooks-agnostiques.md)).
  Le fichier global `sensorlib/checks.py` est remplacé par `core/scripts/sensors/<id>.py` (8 scripts, dont le nouveau `style_concision.py`) :
  - chaque script s'exécute seul et expose `ID` et `run(ctx)` ; le champ `command` des manifestes le désigne ;
  - le dispatcher charge le script par son nom ; script absent ou invalide ⇒ `⛔` ;
  - un test vérifie la correspondance 1 manifeste = 1 script, sans orphelin.

### Added
- **Sensors du workflow `core` exécutables en Python** (réf. HOM-283, [ADR-0046](decisions/0046-sensors-executables-python-et-hooks-agnostiques.md), statut *Proposed*).
  Les sept sensors, jusqu'ici déclaratifs, sont exécutés de façon déterministe, comme dans le workflow amont AWS AI-DLC :
  - `core/scripts/sensor.py` : dispatcher (`list`, `describe`, `fire`, `gate`, `hook`), Python standard sans dépendance ;
  - `core/sensors/hooks/post_write.py` : hook d'écriture agnostique du harnais (Claude Code, Kiro CLI…), toujours advisory (code 0) ;
  - `gate <frontière>` produit le « Rapport de vérification » de `gates.md` ; les artefacts non vérifiables par fichier restent `⛔` jusqu'à attestation du coordinateur ;
  - SG-1 à SG-5 appliqués par le code (manifeste sans `origine`, sensor en erreur, périmètre vide ou commit non traçable ⇒ `⛔`, jamais `✅`) ;
  - champ `command` des manifestes aligné, `README.md`, `gates.md`, `stage-protocol`, `output-format` et `conductor` mis à jour ;
  - tests : `python3 -m unittest discover -s core/scripts/tests`.

### Added
- **Conformité Agent Skills imposée et automatisée** (réf. HOM-276). Toutes les skills du dépôt
  respectent désormais la [norme Agent Skills](https://agentskills.io/specification), vérifiée par le
  validateur officiel `skills-ref` :
  - 16 `SKILL.md` mis en conformité : alignement de `name` sur le nom du répertoire
    (`create-architecture-decision-record`, `investissement-analyse-fondamentale`,
    `investissement-liste-titres`), déplacement des champs hors norme sous `metadata:`
    (`user-invocable` ×7, `keywords` ×5, `agent_created`), et raccourcissement de la description
    de `recherche-repas` sous 1024 caractères.
  - Nouvelle skill `skill-authoring` (plugin `general-purpose-assistant`) : procédure de création,
    modification et validation d'une skill conforme.
  - Outillage de garde-fou : `scripts/validate_skills.sh`, hook `pre-commit` versionné
    (`.githooks/pre-commit`, activé via `git config core.hooksPath .githooks`) et workflow GitHub
    Actions `.github/workflows/validate-skills.yml`.
  - `AGENTS.md` et `CONTRIBUTING.md` : la règle de conformité Agent Skills est écrite et liée aux guides.
  - `README.md` (racine) et `plugins/homelab-assistant/README.md` : section Skills alignée sur la norme
    Agent Skills (champs autorisés, validateur `skills-ref`, hook/CI, skill `skill-authoring`).

- **Guide d'utilisation du workflow `core` v1.5 — section « Traçabilité des exigences d'affaires & MoSCoW »**
  (réf. HOM-274 ; évolution **documentaire**). `docs/guide-utilisation-workflow-core.pdf` ajoute la section 9
  (identifiants `BA-…`, priorités MoSCoW, chaîne besoin → exigence → scénario → ADR/livrable, matrice de
  traçabilité MoSCoW, checklist d'architecture, sensor `traceability`, règles « pas d'orphelin » / « ne jamais
  deviner »). L'annexe des scopes devient la section 10. PDF régénéré avec WeasyPrint depuis le gabarit de la skill
  `guide-utilisation-workflow-generation`.
- **Traçabilité MoSCoW des scénarios OpenSpec — chaîne spec ↔ besoin d'affaires ↔ exigence (workflow `core`)**
  (réf. HOM-272 ; évolution **documentaire**, invariants, barème de checklist et contrats de sections préservés).
  Chaque **scénario / cas d'utilisation** d'une spec OpenSpec devient **traçable selon la priorisation MoSCoW**
  (`Must` / `Should` / `Could` / `Won't`) et relié à son **besoin d'affaires amont** et à son **exigence**. Mise
  en œuvre, en discipline source-unique :
  - **Amont** — le stage `core/common/stages/inception/requirements-analysis.md` (Step 1b) **classe les besoins
    d'affaires en MoSCoW** et leur attribue des **identifiants stables `BA-…`** (source amont de la chaîne ;
    `besoins_traces` enrichis). La priorité MoSCoW (priorité de livraison) reste **distincte** du mot-clé EARS
    `SHALL`/`SHOULD`/`MAY`.
  - **Spec** — le gabarit `spec-delta.md` et le template `spec.md` de la skill OpenSpec portent, sur chaque
    exigence, les annotations **Priorité MoSCoW** + **Besoin d'affaires amont** (`BA-…`) + **Exigence amont**, et,
    sur chaque scénario, une ligne **« Tracé vers »** (besoin / exigence).
  - **Élément récapitulatif** — la skill `openspec-proposal-creation` ajoute une **« Matrice de traçabilité
    MoSCoW »** au `proposal.md` (nouveau **Step 6b** + contrôles de structure Step 7) : une ligne par scénario,
    reliant `Besoin d'affaires | Priorité MoSCoW | Exigence | Scénario | Capacité`. Cette matrice est le
    **récapitulatif** qui facilite le suivi de la checklist d'architecture.
  - **Checklist** — le protocole `core/common/protocols/architecture-checklist.md` (sections 2 et 6) et son
    gabarit `gabarits/00-checklist-architecture.md` **rattachent la conformité** de la section **Besoins (MoSCoW)**
    à cette matrice récapitulative (sans redéfinir les quatre éléments ni le barème 80/10/10).
  - **Sensor** — `core/sensors/sensors/traceability.md` **étend la chaîne** vérifiée à
    `besoin (BA-…, MoSCoW) → exigence → scénario → ADR → livrable` (nouveaux `checks` `besoin_vers_exigence` et
    `scenario_vers_besoin`, `BA-…` ajouté aux identifiants stables) ; reste **advisory**, recoupe sans remplacer
    la validation humaine (SG-1..6). `core/sensors/README.md` mis à jour.
- **Invariant « Aucune note de génération / méta-production dans les livrables » — source unique `matching-cv-ao`**
  (réf. EXPE-121, [ADR-0040](decisions/0040-aucune-note-de-generation-dans-les-livrables.md) ; évolution
  **documentaire**, invariants et schéma de données préservés). Un **livrable** du workflow Matching — en premier
  lieu le **CV livrable** produit par le Gestionnaire CV (DOCX par défaut, Markdown sur demande) — ne contient
  **que l'information métier** : interdiction d'y inscrire toute **note de génération / méta-production**
  (mentions « généré par l'agent / l'IA », résumé de ce que l'agent a fait, liens/identifiants de tâche ou
  d'issue `mention://…`, numéros de tickets, SHA de commit, horodatages de génération, descripteurs d'outil,
  lignes de version-process). La **traçabilité** (format, gabarit, version, validation) reste **légitime sur la
  piste d'audit de l'issue et dans la mémoire interne** (fiche d'analyse + YAML de `cv-analyse`), **jamais**
  inscrite dans le livrable. Option **source unique + ADR** retenue par l'humain (sylvain.rodgers) : l'invariant
  est défini **une seule fois** dans `matching-cv-ao/common/protocols/governance-security.md` (nouvelle section
  dédiée + **invariant non contournable n° 7**) ; les compétences `cv-generation` (règle d'or + garde-fou) et
  `cv-analyse` (renvoi, artefact interne hors périmètre) **y renvoient sans dupliquer** la règle. Aligné sur le
  précédent `architecture-assistant` (règle 14 de `client-presentation-generation` ; `architecture-solution-gabarits`),
  ici **remonté en source unique** côté Matching.
- **Type de collaborateur `pigiste` (freelance) + rémunération (taux horaire / salaire annuel) — `matching-cv-ao`**
  (réf. EXPE-104 ; évolution **documentaire**, invariants et poids de scoring préservés). Ajout d'une **5ᵉ valeur**
  `pigiste` à l'`enum` `type_collaborateur` (travailleur autonome / freelance), avec une nouvelle **transition**
  `recrutement → pigiste` (profil **validé comme pigiste au recrutement**) et la sortie `pigiste → non_disponible`
  dans la **machine à états à transitions STRICTES**. Un **pigiste est toujours considéré disponible à 100 %** :
  `disponibilite.taux_utilisation` est **ramené à `0`** (nouvelle règle de sensor `pigiste-utilisation-nulle`,
  advisory). Introduction d'un objet **`remuneration`** **conditionné par le type** : un **pigiste** porte un
  **taux horaire** (`type: taux_horaire`, `taux_horaire_cad`, **$CAD/heure**) ; un **`alithya`** ou une
  **`offre_conditionnelle`** porte un **salaire annuel** (`type: salaire_annuel`, `salaire_annuel_cad`, **$CAD/an**) ;
  `recrutement`/`non_disponible` restent `type: null` tant que l'humain n'a pas tranché. **Ne rien inventer** :
  type / montant non connus ⇒ `null` + mention humaine. Au **matching**, `type_collaborateur` et `remuneration`
  sont **repris tels quels** (passthrough, **non scorés**) et alimentent une nouvelle **colonne « Type »**
  (pigiste / interne / offre conditionnelle) du **tableau de résultats** présenté à l'humain (synthèse +
  tableau de rappel des scores globaux). **Scoring IMMUABLE inchangé** (45/30/10/5/5/5) : un pigiste à
  `taux_utilisation = 0` obtient simplement la composante d'utilisation maximale du critère Disponibilité (5 %),
  sans traitement particulier. **Source unique** dans la compétence `cv-analyse` (`enum`, § Machine à états —
  diagramme + table de transitions, objet `remuneration`, règle « pigiste ⇒ `taux_utilisation = 0` », mots-clés) ;
  propagé au stage `analyse/extraction-cv.md` (consigne d'extraction `type_collaborateur`/`remuneration`, axe
  d'éligibilité `disponibilite`, contrôle du livrable, import du sensor), aux sensors `sensors/disponibilite.md`
  (règles `type-collaborateur-present`, `transition-stricte`, nouvelle `pigiste-utilisation-nulle`, rapport) et
  `sensors/README.md`, à la compétence `matching-scoring` (schéma `resultats` : passthrough `type_collaborateur`/
  `remuneration`, note Disponibilité), aux stages `matching/croisement-profils.md` et `matching/classement-profils.md`
  (propagation vers `matching-resultats` → `classement-final`) et `validation/presentation-resultats.md`
  (colonne « Type » dans la synthèse et le tableau de rappel), à `matching-cv-ao/README.md` (nouvelle section
  « Type de collaborateur & rémunération ») et au guide `docs/guide-utilisation-workflow-matching.md` (section
  « 9 ter »). La **mise à jour de l'état et de la rémunération des collaborateurs existants** relève des données
  de runtime sous `${ROOT_DIRECTORY}/collaborateurs/`, **hors de ce dépôt**.

### Changed
- **Style des documents livrables et allègement du workflow `core`** (réf. HOM-282 ; évolution
  **documentaire**, invariants, gates et sensors advisory préservés) :
  - Nouveau protocole `document-style.md` (information strictement nécessaire, puces multi-niveaux,
    texte aéré, tableaux de gabarit conservés), distinct du format des retours d'agent
    (`output-format.md`), et règle `RULE-WS-007`.
  - Nouveau sensor advisory `style-concision` (huit sensors désormais).
  - Allègement de `conductor.md`, `governance-security.md`, `rules/README.md`,
    `deliverables-breakdown.md` et `design-and-decisions.md` (redondances supprimées, noms d'agents
    remplacés par les fonctions, commandes Multica isolées) ; diagramme A2A mis à jour.
- **Checklist d'architecture — sections requises par livrable et suivi de l'architecture de sécurité**
  (réf. ORIG-387, décision [ADR-0045](decisions/0045-checklist-architecture-sections-requises-securite.md) ;
  évolution **documentaire**, barème 80/10/10, gates et sensors advisory préservés). L'**architecture de sécurité
  détaillée** est désormais décomptée sur **sept sections** : surfaces d'attaque, STRIDE, OWASP (chapitre
  `architecture-securite/`) et sécurité applicative, frontières de confiance **avec diagramme**, sécurité
  infrastructure, gestion des identités et des accès (fichier `11-securite.md`). Le contrat
  `required-sections` porte les quatre sections du fichier `11` et un nouveau volet `securite:` pour les trois
  fichiers du chapitre ; le gabarit d'état de la checklist déploie les **tables de sections requises par
  livrable** (dont les sept sections de sécurité) et le protocole `architecture-checklist` renvoie à la **source
  unique** `required-sections` sans redupliquer la liste. La section « Frontières de confiance » n'est conforme
  que si son diagramme est présent et valide ; le gabarit `11-securite` porte cette section sur le modèle du
  `11-securite.md` de Talent Match (description des frontières et actifs, flux et points de contrôle, diagramme
  obligatoire embarqué via `embed:`). La **checklist présente l'état, jamais le calcul** : plus aucun rappel de formule ou d'opération
  (`Part 80 % = 80 × …` proscrit) — la mécanique du barème reste dans le protocole.
- **Responsabilités, réalisations et biens livrables par expérience dans les données CV — `matching-cv-ao`**
  (réf. EXPE-95 / EXPE-94, décision [ADR-0037](decisions/0037-responsabilites-realisations-livrables-par-experience-cv.md) ;
  évolution **documentaire**, invariants et poids de scoring préservés). La rubrique source
  **« Responsabilités, réalisations et biens livrables »** des CV était partiellement perdue à l'extraction :
  seul `responsabilites` existait au niveau `experience[].projets[]` (réalisations et biens livrables sans
  emplacement). **Sur arbitrage humain au gate (multica.gaston, Modify)** — « responsabilités, réalisations
  et livrables sont un seul et même champ (tableau) ; ils sont sous l'`experience` et non le `projet` » —
  ajout d'**un champ liste unique** **`responsabilites_realisations_livrables: []`** **au niveau de
  l'expérience** (`experience[]`), regroupant les trois axes de la rubrique source (une entrée par bullet).
  Les projets (`experience[].projets[]`) ne portent **plus** de responsabilités/réalisations/livrables
  (champ `responsabilites` du projet retiré et absorbé dans le champ unique de l'expérience ; `projets[]`
  réduit à `nom`/`date_debut`/`date_fin`). **Schéma source-unique** mis à jour dans `cv-analyse` (bloc YAML
  d'exemple, § Champs obligatoires et règles, contenu de la fiche Markdown) ; propagé au stage
  `extraction-cv` (consigne d'extraction du champ unique au Step 1, contrôle du livrable au Step 3) et à la
  compétence `cv-generation` (opération « Mise à jour d'expérience » + section **« Responsabilités,
  réalisations et biens livrables » par mandat** du CV livrable DOCX/Markdown, avec garde-fou de cohérence
  des gabarits `gabarits/cv/` : si aucun emplacement adapté, signalement humain, aucune mise en page
  inventée). **Garde-fou « ne rien inventer » reconduit** : rubrique absente ⇒ `[]` + mention humaine si
  pertinent, jamais fabriqué ; pas de scission ni de déduction d'axe non écrit. **Mêmes règles de validité
  YAML** (ADR-0034 / ADR-0036), aucune règle nouvelle ; bloc de schéma YAML parsé sans erreur.
- **Format exclusivement YAML pour tous les artefacts de données — `matching-cv-ao`**
  (réf. EXPE-85, décision [ADR-0036](decisions/0036-format-yaml-exclusif-workflow-matching.md),
  qui **lève la frontière** laissée par [ADR-0033](decisions/0033-format-yaml-compact-message-a2a.md) et
  [ADR-0034](decisions/0034-format-yaml-donnees-cv.md) ; évolution **documentaire**, invariants et poids de
  scoring préservés). Sur la consigne de multica.gaston (EXPE-84 : « Je veux **exclusivement du YAML** »),
  **tous les artefacts de données restés en JSON** passent au **YAML** : `resume-ao`, `matching-resultats`,
  `classement-final`, `livraison-finale`, `resultats-valides`, `grille-remplie`, `cv-available`,
  `ao-pdf-received`, et le **référentiel des contextes clients** `clients/<nom-client>` (`.json` → **`.yaml`**).
  **Mêmes champs, même sémantique** — seuls changent l'extension et les pointeurs de fichiers ; unique renommage
  de champ `clients_json` → **`clients_yaml`** (preuves d'`expertise_firme`). **Schémas source-unique convertis**
  dans les compétences `rfp-analyse` (`resume-ao`), `matching-scoring` (`matching-resultats`) et `contexte-client`
  (`clients/<nom-client>`) ; propagé dans les fiches de stage `parse-ao`, `croisement-profils`,
  `classement-profils`, `presentation-resultats`, `livraison`, `remplissage-grille`, `chargement-cv`,
  `reception-ao`, `extraction-cv`, le `conductor`, les sensors `expertise-firme`/`gates`/`README`, les scopes
  `README`/`format-cv`, les protocoles `scopes-and-axes`/`reviewer`, les fiches d'agent, `matching-cv-ao/README.md`
  et `docs/guide-utilisation-workflow-matching.md`. **Textes d'invariant réalignés** : « communication
  JSON↔Markdown » / « Agent↔Agent en JSON » → **« YAML↔Markdown »** / **« en YAML »** (cohérents avec ADR-0033,
  l'A2A étant déjà YAML) ; agent↔humain reste **Markdown**. **Règles de validité YAML réutilisées** de 0033/0034
  (quoting en notation *flow*, dates ISO/partielles et numériques-chaînes guillemetées, parse sans erreur avant
  remise). YAML valide vérifié (PyYAML) sur tous les schémas et fences ; aucune référence `.json` résiduelle hors
  périmètre. **Hors périmètre** (inchangé) : présentations Markdown aux gates humaines, flags CLI `--output json`,
  CV livrable DOCX/Markdown (`cv-generation`), `plugin.json`. **Migration runtime** du référentiel `clients/`
  (fichiers déjà écrits en `.json`) : conversion / reconstruction côté runtime à la prochaine capitalisation,
  hors de ce dépôt (même logique que ADR-0034 NEG-002).
- **Nommage daté unifié des artefacts CV + archivage de la dernière analyse seule — `matching-cv-ao`**
  (réf. EXPE-88, décision [ADR-0035](decisions/0035-nommage-date-unifie-archivage-derniere-analyse-cv.md),
  qui **prolonge** [ADR-0034](decisions/0034-format-yaml-donnees-cv.md) ; évolution **documentaire**, invariants
  et poids de scoring préservés). **(1) Nommage daté unifié `<YYYY-mm-dd>-<nom>`** aligné sur le runtime, pour
  les **deux** artefacts d'analyse et le CV livrable : fiche Markdown `<AAAA-MM-JJ>-<nom>-<prenom>.md` →
  **`<YYYY-mm-dd>-<nom>.md`**, données YAML `<nom>-<prenom>-<AAAA-MM-JJ>.yaml` → **`<YYYY-mm-dd>-<nom>.yaml`**,
  CV livrable DOCX `<nom>-<prenom>-<type-gabarit>-<AAAA-MM-JJ>.docx` → **`<YYYY-mm-dd>-<nom>-<type-gabarit>.docx`**,
  CV livrable Markdown `<nom>-<prenom>-cv-<AAAA-MM-JJ>.md` → **`<YYYY-mm-dd>-<nom>-cv.md`**. Préfixe `<YYYY-mm-dd>`
  = date du jour (ISO) ; `<nom>` = slug minuscule cohérent avec le segment `<nom-prenom>` du répertoire ; champs
  `analyse_markdown` / `analyse_yaml` **conservés**. **(2) Seule la dernière analyse à la racine de `cv/`** : avant
  d'écrire la nouvelle analyse, **toutes** les versions antérieures des **deux** artefacts (YAML **et** Markdown)
  sont déplacées dans `cv/archives/` ; la racine ne contient qu'**un seul couple** `<YYYY-mm-dd>-<nom>.{yaml,md}`
  (fin du tri par date/mtime). Remplace la règle « YAML jamais écrasé, toutes versions à la racine » (historique
  conservé dans `archives/`). **(3) Conservation explicite des deux formats d'analyse** actée : **YAML**
  (données reparsables par le Matcher / `cv-generation` / sensors, cf. ADR-0034) **et Markdown** (fiche d'analyse
  humaine) — **aucune suppression de la fiche Markdown**. Justification par **analyse de tokens** (`tiktoken`
  cl100k + o200k, 9 CV, information identique, round-trip PyYAML) : JSON 67 428/64 912 ; YAML 57 183/54 611
  (−15 à −16 %) ; Markdown 38 963/36 331 (−42 à −44 %) — le Markdown est le moins coûteux mais **non reparsable**,
  le YAML reste le format des données. **Source unique** dans la compétence `cv-analyse` (structure `cv/`,
  § Analyse versionnée Markdown, § Versionnage YAML, règle de sélection de la source, champs obligatoires,
  exemple YAML) ; reflété dans `analyse/extraction-cv.md` (outputs, Step 1 archivage des deux, Step 3 contrôle),
  `initialisation/chargement-cv.md` (inventaire racine + `archives/`), `matching/croisement-profils.md`,
  `cloture/mise-a-jour-cv.md`, `common/conductor.md`, `scopes/format-cv.md`, `matching-cv-ao/README.md`,
  les compétences `cv-generation` et `matching-scoring`, et `docs/guide-utilisation-workflow-matching.md`.
  Résidus pré-ADR-0034 corrigés au passage (`conductor.md` : `analyse_json` → `analyse_yaml` ; `mise-a-jour-cv.md`
  : « JSON d'analyse versionné » → YAML du jour). **Hors périmètre** (inchangé) : format de sérialisation (données
  CV YAML / autres artefacts JSON, cf. ADR-0034), champs du schéma, poids du scoring ([ADR-0032](decisions/0032-refonte-ponderation-scoring-matching.md)),
  format de date **valeur** `AAAA-MM-JJ` des champs ISO (distinct du préfixe de nommage). La **migration /
  normalisation des fichiers runtime existants** relève des données de runtime, **hors de ce dépôt** (cf.
  ADR-0034 NEG-002).
- **Format des données CV : JSON → YAML — `matching-cv-ao`** (réf. EXPE-81, décision
  [ADR-0034](decisions/0034-format-yaml-donnees-cv.md) ; évolution **documentaire**, invariants et poids de
  scoring préservés). Les **données CV** (profils `cv-profils`, verdict d'éligibilité `cv-eligibilite`, et le
  **fichier d'analyse versionné** par collaborateur) passent du **JSON au YAML** pour réduire la consommation de
  tokens sur des données volumineuses re-lues plusieurs fois par exécution (extraction, scoring de chaque
  retenu, génération du CV livrable). **Mesure réelle** sur un échantillon représentatif : **−24,3 %** de tokens
  (`cl100k_base`), **−25,5 %** (`o200k_base`), −35,3 % de caractères, YAML valide (parse + round-trip PyYAML) ;
  le JSON minifié (~−33 %) a été **écarté** pour préserver la lisibilité de la piste d'audit. Renommages :
  fichier `<nom>-<prenom>-<AAAA-MM-JJ>.json` → **`.yaml`**, champ `analyse_json` → **`analyse_yaml`** (et
  `sources[].cv_analyse_json` → `cv_analyse_yaml` dans le référentiel clients). **Mêmes champs, même
  sémantique** — rien ajouté/retiré. **Cinq règles de validité YAML** intégrées au schéma (dates ISO complètes,
  dates partielles et valeurs numériques-chaînes entre guillemets, booléens réservés, quoting en notation
  *flow*). **Source unique** dans la compétence `cv-analyse` (§ Format de sortie YAML, § Versionnage YAML,
  § Règles de validité YAML) ; reflété dans `analyse/extraction-cv.md`, `initialisation/chargement-cv.md`,
  `matching/croisement-profils.md`, `cloture/mise-a-jour-cv.md`, `common/conductor.md`, les sensors
  `localisation`/`disponibilite`/`equivalence-mifi`, les scopes `standard`/`complex`/`express`/`format-cv`, la
  fiche `agents/gestionnaire-cv-agent.md`, les compétences `cv-generation` (lecture) et `matching-scoring`
  (lecture par le Matcher), `matching-cv-ao/README.md` et `docs/guide-utilisation-workflow-matching.md`.
  **Périmètre = données CV uniquement** : restent en **JSON** (hors périmètre) le référentiel des contextes
  clients `clients/<nom-client>.json`, `resume-ao`, `classement-final`, `matching-resultats`, `livraison-finale`,
  `resultats-valides`, `cv-available` (inventaire), `ao-pdf-received` et `grille-remplie` ; l'enveloppe A2A est
  déjà YAML ([ADR-0033](decisions/0033-format-yaml-compact-message-a2a.md)). La **migration des fichiers `.json`
  existants** sous `${ROOT_DIRECTORY}/collaborateurs/` relève des données de runtime, **hors de ce dépôt**.

### Added
- **Machine à états du `type_collaborateur` (cycle de vie, transitions strictes) — `matching-cv-ao`**
  (réf. EXPE-93, déclencheur EXPE-92 ; évolution **documentaire**, invariants et poids de scoring préservés).
  Formalisation des **transitions** du champ `type_collaborateur` existant (introduit par EXPE-80) en une
  **machine à états à transitions STRICTES**, ne portant que l'**état courant** (**aucun historique**).
  Transitions autorisées : `recrutement → offre_conditionnelle`, `recrutement → alithya` (embauche directe),
  `offre_conditionnelle → alithya`, et depuis **n'importe quel** état `→ non_disponible` (se retire / démission) ;
  **toute autre transition est interdite** (`non_disponible` sans sortie, pas de retour arrière). Le changement
  d'état est posé par le **Gestionnaire CV** au stage `extraction-cv` à partir d'une **consigne humaine explicite
  ou du contexte de l'issue** (**ne rien inventer** ; type non déterminable ⇒ `null` + mention humaine). Une
  demande de transition **hors graphe** n'est **pas appliquée** : elle est **signalée** à l'humain par le sensor
  advisory `disponibilite-complete` (nouvelle règle `transition-stricte`), qui tranche. Lors d'une transition vers
  **`offre_conditionnelle` ou `recrutement`**, disponibilité par défaut **100 % à la date du jour**
  (`disponibilite.taux_utilisation: 100`, `date_disponibilite` = jour) **sauf avis contraire** de l'humain.
  **Impact éligibilité inchangé** : seul `non_disponible` écarte (`exclu`, axe `disponibilite`) ; les autres
  états n'excluent pas. **Source unique** dans la compétence `cv-analyse` (§ Champs obligatoires et règles —
  nouveau bloc « Machine à états », mots-clés) ; reflété dans `analyse/extraction-cv.md`, le sensor
  `sensors/disponibilite.md` (règle `transition-stricte`, rapport) et `sensors/README.md`. La **mise à jour de
  l'état des collaborateurs existants** relève des données de runtime sous `${ROOT_DIRECTORY}/collaborateurs/`,
  **hors de ce dépôt**.
- **Type de collaborateur (disponibilité) — `matching-cv-ao`** (réf. EXPE-80 ; évolution **documentaire**,
  invariants et poids de scoring préservés). Ajout d'un champ **obligatoire** `type_collaborateur` à chaque
  profil CV (`cv-profils`), à **4 valeurs** (`enum`) qui **qualifient la disponibilité** : `alithya` (interne,
  disponible selon `disponibilite`), `recrutement` (candidat en cours de recrutement, disponible
  conditionnellement à l'embauche), `offre_conditionnelle` (disponible seulement si l'AO est remporté),
  `non_disponible` (**écarté du matching**). Le filtre d'éligibilité gagne un **axe strict `disponibilite`** :
  `type_collaborateur = non_disponible` (tranché) ⇒ **`exclu`** automatique ; type **non tranché** (`null`) ⇒
  **`a_verifier`** + mention humaine (ne rien inventer) ; les autres types n'excluent pas. Le sensor advisory
  `disponibilite-complete` contrôle désormais aussi la présence/validité de `type_collaborateur` (règle
  `type-collaborateur-present`) et **signale** les collaborateurs `non_disponible`. Source unique dans la
  compétence `cv-analyse` (schéma JSON, règles, sélection d'éligibilité) ; reflété dans le stage
  `analyse/extraction-cv.md` (Steps 1–3, 6 axes), le sensor `sensors/disponibilite.md` (+ `sensors/README.md`),
  l'arbre et le tableau des compétences de `matching-cv-ao/README.md`, et l'axe `disponibilite` ajouté à
  l'énumération des axes de raison dans `protocols/governance-security.md`. La **mise à jour des données des
  collaborateurs existants** (attribution d'un `type_collaborateur` par collaborateur) relève des données de
  runtime sous `${ROOT_DIRECTORY}/collaborateurs/`, **hors de ce dépôt**.

### Fixed
- **Cohérence documentaire YAML des données CV finalisée — `matching-cv-ao`** (réf. EXPE-86, décision
  [ADR-0034](decisions/0034-format-yaml-donnees-cv.md) ; évolution **documentaire**, invariants et poids de
  scoring préservés). Correction des **occurrences résiduelles** qui décrivaient encore des **données CV**
  (analyse réutilisée / cache) comme du JSON alors qu'ADR-0034 les a passées en YAML : dans la compétence
  `cv-analyse` (§ Sélection d'éligibilité — « réutilisation d'un JSON déjà extrait » et « cache JSON » →
  **YAML**), dans `protocols/governance-security.md` (axe `fraicheur_cv` — « cache JSON rejoué » →
  **« cache YAML rejoué »**) et dans [ADR-0156](decisions/0156-adaptation-cv-selon-mandat-apres-scoring.md)
  (statut *Proposed* ; DEC-003 « dernière analyse JSON » → **« dernière analyse YAML »**, DEC-004 « données
  d'analyse JSON » → **« données d'analyse YAML »**, POS-003 « JSON d'analyse intacts » → **« YAML d'analyse
  intacts »**). La **frontière ADR-0034** est préservée : restent explicitement en **JSON** le référentiel
  `clients/<nom-client>.json`, `resume-ao` (résumé AO conservé en JSON dans ADR-0156), `classement-final`,
  `matching-resultats`, `livraison-finale`, `resultats-valides`, `cv-available`, `ao-pdf-received`,
  `grille-remplie`, l'enveloppe A2A (déjà YAML, ADR-0033) et les flags CLI `--output json`. Les **entrées
  d'historique** de ce CHANGELOG décrivant l'**état passé** (pré-ADR-0034) en JSON restent **inchangées** (faits
  historiques, pas des instructions). Aucune donnée CV runtime JSON à convertir dans ce dépôt (données de
  runtime sous `${ROOT_DIRECTORY}/collaborateurs/`, hors dépôt ; le JSON éventuel n'est **pas** supprimé —
  conversion additive).
- **Contrôle de fraîcheur du CV JSON réutilisé (cache périmé) — `matching-cv-ao`** (réf. EXPE-77 ; évolution
  **documentaire**, invariants préservés). À la **réutilisation d'un JSON d'analyse déjà extrait** (collaborateur
  sans nouvelle pièce jointe — cas 2 de la règle de sélection de la source CV), le JSON rejoué est un **cache**
  qui n'était soumis à **aucun contrôle de fraîcheur** : le `fraicheur_cv` n'était calculé qu'à l'extraction
  fraîche et la règle « > 10 ans » du Matcher ne porte que sur les compétences *à l'intérieur* d'un CV, pas sur
  l'âge de l'analyse réutilisée (contenu périmé = matching silencieusement dégradé). Ajout d'un **contrôle d'âge
  de l'analyse** (`date_derniere_modification` vs date du jour) contre un **seuil de péremption
  `SEUIL_PEREMPTION_ANALYSE` (12 mois par défaut)** : au-delà ⇒ collaborateur classé **`a_verifier`** (axe
  `fraicheur_cv`) **+ mention humaine** « analyse ancienne, CV à jour ? », au lieu d'un scoring silencieux sur
  données périmées. Le cache reste utilisable en attendant l'arbitrage (repasse `possible` si le CV est confirmé
  à jour, sinon l'humain fournit un CV récent → nouvelle extraction). Contrôle **distinct** de la fraîcheur des
  compétences du Matcher (> 10 ans). Source unique dans la compétence `cv-analyse` (règle de sélection de la
  source CV + sélection d'éligibilité + schéma d'axes `a_verifier`) ; reflété dans les stages
  `initialisation/chargement-cv.md` (Step 2) et `analyse/extraction-cv.md` (bloc conditionnel + Step 2), et note
  d'axe `fraicheur_cv` mise à jour dans `protocols/governance-security.md` (l'axe couvre désormais aussi
  l'`a_verifier` du cache périmé, plus seulement l'`exclu`).
- **Wake parasite A2A du workflow `matching-cv-ao`** (réf. EXPE-54) — évolution **documentaire**, invariants
  préservés. **Règle générale (tous agents)** énoncée dans les seules règles A2A (`protocols/stage-protocol.md`
  temps 3 et `protocols/governance-security.md` « Règle A2A ») : **aucun agent ne se mentionne lui-même** avec un
  lien de mention actif dans une consigne de délégation (il déclencherait un run parasite de lui-même) ;
  l'assigneur **désigne l'agent de retour par son nom, en texte clair**, et l'**agent délégataire** construit
  lui-même le lien de mention actif (UUID résolu via `multica agent list`) qui **déclenche le run de reprise de
  l'assigneur**. La règle n'est plus dupliquée dans `conductor.md` ni `coordinateur-matching-agent.md`.
- **Wake parasite A2A du workflow Homelab** (HOM-206) — propagation de la règle générale au
  workflow `homelab/`, évolution **documentaire**, invariants préservés. Encadré « Anti-wake parasite » ajouté
  dans `homelab/common/protocols/governance-security.md` (§ « Règle A2A ») et puce de retour A2A précisée dans
  `homelab/common/protocols/stage-protocol.md` (temps 2). Fiches d'agent producteur (Bob / Docker, Kevin / QA,
  André / Terraform, Xavier / Sécurité) : le lien de retour vers Stuart n'est plus **pré-rempli** dans la
  consigne de délégation — chaque délégataire **construit lui-même** le lien actif (UUID via
  `multica agent list`) en fin de tâche, Stuart étant nommé en texte clair. Correction portée en parallèle dans
  la config Multica des agents concernés (champ `instructions`).

### Changed
- **Format de l'enveloppe du message A2A `matching-cv-ao` : JSON → YAML compact** (EXPE-79 ; changement de
  **format d'échange validé humain**, invariants préservés). La communication **agent↔agent** (message A2A :
  `delegation` / `retour` / `rapport-verification`, joint à l'issue) passe du **JSON** au **YAML compact** pour
  **réduire le coût en tokens** : **mesure réelle ~25 %** d'économie par handoff (BPE `cl100k_base` −24,6 % :
  793 → 598 tokens ; `o200k_base` −26,9 % ; par type : `delegation` −20,6 %, `retour` −25,0 %,
  `rapport-verification` −28,9 %). **Mêmes champs, même sémantique, auditabilité conservée** (le YAML joint reste
  la piste d'audit). **Périmètre strict = enveloppe A2A** : les schémas et fichiers de **données** des skills
  (`cv-analyse`, `contexte-client`, `matching-scoring` ; `resume-ao.json`, `cv-eligibilite.json`,
  `classement-final`, `clients/*.json`, `livraison-finale`, `resultats-valides`, `cv-available`,
  `ao-pdf-received`) **restent en JSON** (hors périmètre), tout comme les flags CLI `--output json`. Deux **règles
  de validité YAML** intégrées au schéma (guillemeter en notation *flow* toute valeur contenant `${...}`, `,` ou
  `:` ; omettre les champs vides). **Invariants intacts** : lien de mention actif (seul vecteur de déclenchement,
  anti-wake EXPE-54 / `trigger_outcomes` EXPE-58), validation humaine granulaire, présentation Markdown détaillée
  aux gates humaines, aucun secret. Source unique dans `matching-cv-ao/common/protocols/governance-security.md` ;
  reflété dans `stage-protocol.md`, `sensors/gates.md` (bloc `verdicts`), `README.md`, `conductor.md`, les fiches
  de délégation/retour, `reviewer.md` et les fiches d'agent. **Traçabilité ADR** : nouvelle
  **[ADR-0033](decisions/0033-format-yaml-compact-message-a2a.md)** (Accepted).
- **Refonte de la pondération du scoring `matching-cv-ao`** (EXPE-71 ; changement **fonctionnel validé humain**) —
  la pondération immuable passe de **4 critères 50/35/10/5** (Compétences 50 % · Expérience 35 % · Études 10 % ·
  Disponibilité 5 %) à **6 critères 45/30/10/5/5/5** : **Expérience 45 %** · **Compétences 30 %** (compétences +
  technologies + méthodologies, regroupées) · **Études 10 %** · **Certifications 5 %** · **Langues 5 %** ·
  **Disponibilité 5 %**. Deux nouveaux critères apparaissent : **Certifications** (couverture des certifications
  `souhaitée` de l'AO — les certifications `obligatoire` restent un prérequis éliminatoire amont, non re-scoré) et
  **Langues** (couverture des langues exigées). Propagé à la skill `matching-scoring` (table, schéma JSON de sortie,
  garde-fous), `conductor.md`, `matcher-profils-agent.md`, `croisement-profils.md`, `presentation-resultats.md`,
  `livraison.md`, le guide d'utilisation. **Traçabilité ADR** : nouvelle **[ADR-0032](decisions/0032-refonte-ponderation-scoring-matching.md)**
  (Accepted) qui acte la pondération à 6 critères et **supersede [ADR-0030](decisions/0030-scoring-chiffre-par-profil-recherche.md)**
  (désormais `Superseded`, conservée comme historique) ; l'invariant de pondération cité dans ADR-0029 est mis à jour.
  **Déduplication** : les poids répétés dans `matcher-profils-agent.md`, le stage `livraison.md`, le stage
  `croisement-profils.md`, le stage `presentation-resultats.md` (mentions en prose) et la section « Scoring pondéré »
  du `conductor.md` sont **retirés** et renvoient à la compétence `matching-scoring` (source unique), conformément au
  principe « fiches slim, détail dans la compétence » ; aucun impact fonctionnel (la pondération vit dans la skill
  chargée par le Matcher). Les tableaux de pondération à valeur de lecture (guide d'utilisation, `README.md`) et
  l'en-tête du tableau de restitution humaine de `presentation-resultats.md` sont conservés.
- **Réorganisation Phase 3 du workflow Homelab + Analyste QA** (HOM-215 ; évolution **documentaire**,
  invariants préservés) : dans la phase **Production et Contrôle**, la **configuration Terraform passe avant
  le docker-compose** (ordre cible `autonomy-mode → terraform-configuration → docker-compose-creation →
  quality-assurance → central-quality-control`), et l'agent QA — **renommé `QA Docker` → `Analyste QA`** —
  voit son périmètre **élargi à la vérification du Terraform** (skill `terraform-qa`) en plus du compose.
  Sous `infra-terraform`, l'Analyste QA vérifie le seul Terraform. Fiche de stage `docker-compose-qa.md`
  renommée `quality-assurance.md` ; fiche d'agent `qa-docker-agent.md` renommée `analyste-qa-agent.md` ;
  jeton de rôle `qa-docker` → `analyste-qa` dans `report-format.schema.json` ; artefact `qa_docker_passe`
  → `qa_passe` et ordre des artefacts de la frontière `phase3-phase4` ajusté (`.tfvars` produit et vérifié
  en premier) dans `sensors/gates.md`. Renommage propagé au triptyque `homelab/common/`, aux sensors, aux
  scopes, aux règles et au `README` / `CHANGELOG` du plugin. **Invariants préservés** : livrable `.tfvars`
  obligatoire et non abaissable sur `new-stack`/`infra-terraform` (SEC-1, exception bloquante ALI-204
  inchangée), Terraform ne déploie jamais, aucun secret / jamais `${SNI}`, validation humaine granulaire.
  Décision tracée dans `decisions/0027-…`. Les enregistrements ADR historiques (0013…0026) ne sont pas
  réécrits (prose historique immuable).
- **Allègement du workflow `matching-cv-ao` — suppression de la gate humaine de la Phase 2 (Matching)**
  (évolution **documentaire**, invariants préservés) : la **gate humaine advisory de la Phase 2** est
  supprimée (`human_gate: light` → `human_gate: none` dans `croisement-profils.md` et `classement-profils.md`)
  et son **format de rapport** (tableau de synthèse + détail par profil) est **déplacé vers la Phase 3**
  (`presentation-resultats.md`, validation granulaire), qui devient la **seule gate de décision humaine sur
  les profils** (Keep/Modify/Redo). La Phase 2 devient un **handoff A2A pur** vers le classement puis la
  validation. Diagrammes (`flowchart` et `sequenceDiagram`) et tableaux des phases (`conductor.md`,
  `README.md`, `docs/guide-utilisation-workflow-matching.md`) mis en cohérence : plus aucune gate humaine
  annoncée au Matching. **Invariants préservés** : validation humaine granulaire portée par la Phase 3
  (invariant #1), piste d'audit sur l'issue, scoring immuable 50/35/10/5, communication JSON A2A / Markdown
  humain, **sensor advisory de traçabilité à la frontière `matching-validation` inchangé**.
- **Optimisation & cohérence du workflow `matching-cv-ao`** (évolution **documentaire**, aucun changement de
  comportement ; invariants préservés : JSON A2A / Markdown humain, validation humaine granulaire, scoring
  immuable 50/35/10/5, gates advisory non bloquants) :
  - **Cohérence — axes de raison d'éligibilité** : `classement-profils.md` et `livraison.md` alignés sur les
    **7 axes** (`etudes | mifi | experiences | localisation | certifications | coherence | fraicheur_cv`) —
    `localisation` et `certifications` étaient omis dans ces deux gabarits.
  - **Cohérence — gate de la phase Matching** : la colonne « Gate humain » de `README.md` et `conductor.md`
    reporte désormais la valeur réelle `human_gate: light` (présentation *advisory* des scores), avec une note
    distinguant `human_gate` (énum `none|light|granular|explicit`) de la **nature** advisory d'une revue/sensor.
  - **Cohérence — appartenance des scopes** : les dix fiches de stage déclarent explicitement `scopes:
    [standard, complex, express]` (+ `format-cv` pour les trois stages CV seul), conformément au modèle « un
    stage déclare ses scopes ». `complex`/`express` partagent l'appartenance de `standard`, différenciés par
    l'axe Depth et les allègements ➖ de la matrice — clarifié dans `protocols/scopes-and-axes.md`.
  - **Redondances factorisées vers leurs sources uniques** (renvois, sans perte d'information) :
    l'enracinement `${ROOT_DIRECTORY}` (source : `conductor.md`), le retour de délégation A2A + `trigger_outcomes`
    (source : `protocols/stage-protocol.md` temps 3), la règle de sélection de la source CV (source :
    compétence `cv-analyse`), les règles MIFI / localisation / certifications requises (sources : `cv-analyse` /
    `rfp-analyse` / `matching-scoring`), le tableau/encadrés de stockage (source : `conductor.md` + skills) et
    l'invariant de communication JSON↔Markdown (source : `governance-security.md`).
  - **Nouvelle section unique** dans `protocols/governance-security.md` (« Catégories décisionnelles —
    non-retenus & exclus ») définissant une seule fois les non-retenus d'éligibilité amont (`exclu`/`a_verifier`,
    Gestionnaire CV) et les exclus « conformité études » aval (Matcher) ; `classement-profils.md` et
    `livraison.md` y renvoient au lieu de re-décrire la distinction.

### Added
- **Suivi morphologique & composition corporelle** (plugin `medical-assistant`) :
  - **Nouvelle compétence `suivi-morphologie`** (`plugins/medical-assistant/skills/suivi-morphologie/SKILL.md`) —
    **source unique** du suivi de la composition corporelle du patient : poids, masse grasse (%/kg), masse maigre,
    **IMC**, **IMG** (Deurenberg), **IGC** (méthode US Navy), tours (taille/cou/hanches), ratios (RTT/RTH),
    métabolisme de base (Mifflin-St Jeor), poids cible et kilos à perdre. Relevés **horodatés et versionnés** dans
    `${ROOT_DIRECTORY}/<patient>/morphologie/` (un fichier `<date>-morphologie.md` par relevé, jamais écrasé),
    synthèse consolidée `suivi-morphologie.md` tenue à jour (dernières valeurs + évolution), archivage de la
    synthèse avant modification dans `morphologie/archives/`. Objectif : **% graisse cible = 2/3 de la plage
    normale** (sexe/âge), ajustable par le médecin. Même arborescence et conventions que `dossiers-medicaux`,
    `analyse-laboratoire` et `sportif-dossiers`.
  - **`dossiers-medicaux` — suivi de l'IGC** : nouvelle section « Suivi de l'IGC — estimation des kilos à perdre »
    (masse maigre → poids cible → kilos à perdre) et règle de renvoi de la synthèse patient vers
    la skill `suivi-morphologie` (le dossier médical ne conserve que les points de vigilance). Évolution
    **documentaire**, invariant préservé : caractère consultatif, validation médicale requise.
  - **`sportif-dossiers` — ajustement selon la morphologie** : le coach lit `morphologie/suivi-morphologie.md`
    (IGC, IMC, IMG, masse maigre, évolution, objectif) et **adapte le type d'exercices, les efforts, l'intensité,
    le repos et le cardio** en conséquence (nouvelle section « Ajustement selon la morphologie » ; lecture
    intégrée à la constitution du programme et à la revue hebdomadaire). L'objectif de perte de poids reste fixé
    côté médical ; le coach le traduit en charge d'entraînement sans le redéfinir.
- **Contextes clients (sociétés) & expertise de firme** (workflow `matching-cv-ao`, plugin `rh-assistant`) —
  évolution **documentaire**, invariants préservés (JSON A2A / Markdown humain, validation humaine granulaire,
  scoring immuable 50/35/10/5, gates advisory non bloquants) :
  - **Nouvelle compétence dédiée `contexte-client`** (`plugins/rh-assistant/skills/contexte-client/SKILL.md`) —
    **source unique** de la gestion du référentiel des contextes clients : schéma, stockage/nommage (slug),
    règles de maintenance (enrichissement sans écrasement aveugle, dédoublonnage des mandats) et contrat de
    lecture. Rattachée aux agents **Gestionnaire CV** (producteur) et **Analyste RFP** (consommateur lecture
    seule) ; `cv-analyse`, `rfp-analyse` et `cv-generation` la **référencent par leur nom** sans dupliquer le
    schéma.
  - **Nouveau référentiel `${ROOT_DIRECTORY}/clients/<nom-client>.json`** — **un fichier par client** : `client`
    (nom), `slug`, `contexte` (contexte de la société, **complété/enrichi, jamais écrasé aveuglément**),
    `date_derniere_modification`, `sources[]`, et `mandats[]` (par mandat réalisé par un collaborateur :
    `collaborateur`, `role`, `projet` (`null` si absent), `date_debut`/`date_fin`, `jours_personnes`,
    `contexte_projet`, `taches[]`, `technologies[]`).
  - **Producteur — Gestionnaire CV** : la compétence `contexte-client` (chargée par `cv-analyse`) maintient ce
    référentiel lors de l'analyse d'un **CV long contenant un contexte client** (blocs « Contexte de
    l'organisation »/« Contexte du projet »). Nouvel artefact `clients-contextes` produit par le stage
    `extraction-cv`. Le contexte client alimente aussi le bloc « Contexte de l'organisation » du **CV long**
    (lecture seule côté `cv-generation`).
  - **Consommateur — Analyste RFP** : la compétence `rfp-analyse` produit un objet **`expertise_firme`**
    (`exigee`, `criteres_attendus`, `couverture` appuyée sur `clients/*.json` via `contexte-client`, `verdict` ∈
    {`conforme`, `minimums_non_atteints`, `indeterminable`}, `gate_humaine`) lorsqu'un AO exige une
    **expertise/expérience de firme**. Nouvel artefact `ao-expertise-firme` produit par le stage `parse-ao`.
  - **Non bloquant + gate humaine légère** : nouveau sensor advisory `expertise-firme`
    (`matching-cv-ao/sensors/expertise-firme.md`) contrôlant l'objet `expertise_firme` au regard du référentiel
    `clients/*.json` à la frontière Analyse → Matching ; un `verdict` ≠ `conforme` déclenche une **gate humaine
    légère qui n'arrête jamais le workflow**.
  - Documenté dans `plugins/rh-assistant/skills/contexte-client/SKILL.md` (source unique),
    `plugins/rh-assistant/skills/cv-analyse/SKILL.md`, `plugins/rh-assistant/skills/rfp-analyse/SKILL.md`,
    `plugins/rh-assistant/skills/cv-generation/SKILL.md`,
    `matching-cv-ao/common/stages/analyse/extraction-cv.md`, `matching-cv-ao/common/stages/analyse/parse-ao.md`,
    `matching-cv-ao/agents/gestionnaire-cv-agent.md`, `matching-cv-ao/agents/analyste-rfp-agent.md`,
    `matching-cv-ao/sensors/expertise-firme.md`, `matching-cv-ao/sensors/gates.md`,
    `matching-cv-ao/sensors/README.md`, `matching-cv-ao/common/conductor.md`, `matching-cv-ao/README.md`,
    `plugins/rh-assistant/plugin.json` et `docs/guide-utilisation-workflow-matching.md`.
- **Production du CV livrable au format DOCX à partir des gabarits fournis** (workflow `matching-cv-ao`, plugin
  `rh-assistant`) — évolution **documentaire**, invariants préservés (JSON A2A / Markdown humain, validation
  humaine granulaire, scoring immuable 50/35/10/5) :
  - La compétence `cv-generation` (`plugins/rh-assistant/skills/cv-generation/SKILL.md`) produit désormais le
    **CV livrable au format DOCX par défaut**, rempli à partir de **gabarits fournis** — **CV long**, **CV
    court**, **format client spécifique** — rangés dans `${ROOT_DIRECTORY}/gabarits/cv/`. Les gabarits sont
    **fournis par l'humain et jamais inventés** (gabarit absent ⇒ halt-and-ask, pas de repli Markdown
    automatique). Le **format Markdown reste possible uniquement sur demande explicite de l'humain**
    (livrable `<nom>-<prenom>-cv-<AAAA-MM-JJ>.md`, distinct de la fiche d'analyse). Distinction explicite entre la
    **fiche d'analyse Markdown/JSON** (mémoire interne, données) et le **CV livrable** (document présentable).
  - Nommage versionné du CV livrable : `<nom>-<prenom>-<type-gabarit>-<AAAA-MM-JJ>.docx` à la racine de
    `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv`, sans écraser l'historique.
  - Documenté dans `cv-generation/SKILL.md`, `cv-analyse/SKILL.md` (structure `cv/`), `plugin.json`,
    `matching-cv-ao/common/stages/cloture/mise-a-jour-cv.md`, `matching-cv-ao/scopes/format-cv.md`,
    `matching-cv-ao/agents/gestionnaire-cv-agent.md`, `matching-cv-ao/README.md`, `matching-cv-ao/common/conductor.md`
    et `docs/guide-utilisation-workflow-matching.md`.

### Changed
- **Enracinement de tous les chemins relatifs du workflow `matching-cv-ao` sur `${ROOT_DIRECTORY}`** — règle
  explicite ajoutée dans le conductor et le README, et **alignement des chemins CV** sur
  `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv` (auparavant incohérent entre `conductor.md` —
  `collaborateurs/…` — et `README.md`/`docs/guide-utilisation-workflow-matching.md`/`cv-analyse/SKILL.md` —
  `<nom-prenom>/…`). Ajout du répertoire des gabarits `${ROOT_DIRECTORY}/gabarits/cv/`.

- **Équivalence MIFI (contexte gouvernemental Québec) dans le workflow Matching CV ↔ AO** (`matching-cv-ao/`) —
  évolution **documentaire** des fiches d'agent, de stage et des sensors, invariants préservés (JSON A2A /
  Markdown humain, scoring immuable 50/35/10/5, gates advisory) :
  - **Objet `mifi` à 4 états** (`non_requise` | `oui` | `non` | `a_verifier`) ajouté à chaque collaborateur du
    JSON CV, produit par le stage `extraction-cv` (Gestionnaire CV). Pour tout état `a_verifier`, une **mention
    humaine** est posée — **rien n'est inventé**. Documenté dans `agents/gestionnaire-cv-agent.md`,
    `common/stages/analyse/extraction-cv.md`, `scopes/format-cv.md`.
  - **Détection du client gouvernemental et de la politique d'équivalence des diplômes** par l'Analyste RFP :
    champs `ao.client_gouvernemental` et `ao.equivalence_diplomes` (`acceptee` ∈ {`oui`, `non`, `non_precise`},
    `mecanisme`, `compensation_annees_par_annee_manquante`, `reference_ao`) + `etudes_requises` par profil, sans
    rien inventer (`non_precise` sinon). Documenté dans `agents/analyste-rfp-agent.md`,
    `common/stages/analyse/parse-ao.md`.
  - **Conformité du niveau d'études avec exclusion** (Matcher Profils) : pour un AO gouvernemental, croisement
    niveau requis + équivalence MIFI + compensation → bloc `conformite_etudes` ; un collaborateur non conforme
    est **exclu** du classement (`recommandation: "exclu"`, motif explicite), reporté **dans le classement et le
    rapport final de livraison** ; un état `a_verifier` est signalé à l'humain sans exclusion automatique. La
    conformité **n'altère pas** les poids du scoring immuable. Documenté dans `agents/matcher-profils-agent.md`,
    `common/stages/matching/croisement-profils.md`, `common/stages/matching/classement-profils.md`,
    `common/stages/cloture/livraison.md`.
  - **Nouveau sensor advisory `equivalence-mifi`** (`sensors/equivalence-mifi.md`) à la frontière
    Analyse → Matching sur l'artefact `cv-profils` : présence et cohérence de l'objet `mifi`, signalement des
    collaborateurs en `a_verifier` — sans bloquer. Branché dans `sensors/gates.md` (check ajouté à la frontière
    `analyse-matching` + ligne de rapport dédiée) et référencé dans `sensors/README.md`.
  - **Documentation** mise à jour : `matching-cv-ao/README.md` (structure des sensors + section « Équivalence
    MIFI & conformité études ») et `docs/guide-utilisation-workflow-matching.md` (section utilisateur sur le
    statut MIFI et les exclusions gouvernementales).

- **RULE-WS-006 (OBLIGATOIRE) — Documentation finale sans noms techniques**, couche `workspace`
  (`core/rules/workspace.md`), valable pour tout le workspace : aucun nom d'agent, aucune mention de skill,
  aucun nom de fichier dans la documentation finale. Les liens internes utilisent le **titre H2** du document
  cible comme libellé (ex. `11-securite.md` → `Sécurité`) ; tout nom de responsable est le **nom réel** défini
  dans les Arrimages (RACI, colonne « Nom »), jamais un placeholder ni un nom d'agent. Origine : demande
  workspace (multica.gaston).

### Changed
- **Organisation stricte du répertoire `cv/`** et **versionnage des livrables** dans le workflow
  **Matching CV ↔ AO** (`matching-cv-ao/`) — évolution **documentaire** des fiches d'agent et de stage,
  invariants préservés (validation humaine, piste d'audit, communication JSON↔Markdown) :
  - **Règle de sélection de la source CV (explicite)** : si un CV **PDF/DOCX est fourni en pièce jointe de
    l'issue**, il est extrait (nouvelle version) ; si une analyse nécessite un CV (matching AO/CV) et qu'**aucun
    CV n'est fourni**, la **dernière version déjà extraite** est utilisée — **JSON** en flux entre agents (A2A),
    **Markdown** si un fichier doit être téléchargé pour l'humain ; ni pièce jointe ni analyse → CV **manquant**.
    Documentée dans `agents/gestionnaire-cv-agent.md` (§ Règle de sélection de la source CV) et reflétée dans
    `common/stages/initialisation/chargement-cv.md`, `common/stages/analyse/extraction-cv.md`,
    `common/stages/matching/croisement-profils.md`, `scopes/standard.md`, `scopes/complex.md`, `scopes/express.md`.
  - **CV sources fournis en pièces jointes de l'issue et supprimés après extraction** : les CV sources
    (PDF, DOCX) sont **fournis en pièces jointes de l'issue**, récupérés via `multica attachment` pour
    l'analyse puis **supprimés** — **les originaux ne sont pas conservés** ni stockés dans `cv/`. Leur nom est
    journalisé sur l'issue **avant suppression** (piste d'audit) ; le champ JSON `source_cv`
    (`fichier`, `provenance: "issue-attachment"`, `conserve: false`) en garde la trace.
  - **Anciennes fiches Markdown dans `cv/archives/`** : à chaque nouvelle analyse, les fiches d'analyse
    Markdown antérieures sont **déplacées** dans `archives/` ; seule la fiche du jour reste à la racine de `cv/`.
  - **JSON d'analyse versionnés** (`<nom>-<prenom>-<AAAA-MM-JJ>.json`, jamais écrasés) : **seule la dernière
    version JSON** est croisée avec un AO. Règle de sélection explicite (date dans le nom, à défaut mtime) et
    **journalisation d'audit** (fichier retenu + versions écartées) sur l'issue.
  - **Date de dernière modification = date du jour** : la date reportée dans les livrables/analyses est
    toujours la date du jour de l'analyse (ISO `AAAA-MM-JJ`).
  - **CV utilisés par défaut en `standard` / `complex` / `express`** : les CV pris en compte par défaut sont
    issus de la **dernière analyse produite** (jamais des sources supprimés) — **dernière version JSON** pour le
    flux entre agents (seule croisée avec un AO par le Matcher) et **fiche Markdown** courante pour le flux de
    gate avec l'humain. Précisé dans `scopes/standard.md`, `scopes/complex.md`, `scopes/express.md`,
    `agents/gestionnaire-cv-agent.md`, `agents/matcher-profils-agent.md` et
    `common/stages/matching/croisement-profils.md`.
  - Fiches mises à jour : `matching-cv-ao/agents/gestionnaire-cv-agent.md` (structure, versionnage CV/JSON,
    analyse versionnée, format de sortie JSON), `common/stages/initialisation/chargement-cv.md`,
    `common/stages/analyse/extraction-cv.md`, `common/stages/cloture/mise-a-jour-cv.md`,
    `scopes/format-cv.md`, `matching-cv-ao/README.md` et `docs/guide-utilisation-workflow-matching.md`.

### Added
- **Scope `format-cv`** dans le workflow **Matching CV ↔ AO** (`matching-cv-ao/`) — parcours
  **CV seul** : chargement, extraction/formatage/archivage (fiche d'analyse Markdown versionnée)
  et mise à jour des CV, **sans AO ni matching**.
  - `matching-cv-ao/scopes/format-cv.md` — fichier d'identité du scope (front-matter conforme
    au schéma : `name`, `depth: standard`, `keywords`, `description`, `skeleton`).
  - Appartenance déclarée sur **exactement trois stages** : `chargement-cv`, `extraction-cv`,
    `mise-a-jour-cv` (`scopes: [standard, format-cv]`).
  - Prérequis `livraison-finale` de `mise-a-jour-cv` **assoupli pour `format-cv`** (s'appuie
    sur `cv-profils` extraits/validés au lieu de la livraison de matching), sans régression
    sur `standard` / `complex` / `express`.
  - Vue lisible `common/protocols/scopes-and-axes.md` mise à jour : Table des scopes, table
    Depth défaut (`standard`), colonne `format-cv` de la matrice stage × scope, note de
    désambiguïsation.
  - Documentation de structure (`matching-cv-ao/README.md`, `matching-cv-ao/scopes/README.md`)
    mise à jour.
  - Invariants préservés : validation humaine granulaire, piste d'audit, communication
    JSON↔Markdown — le scope n'en désactive aucun.

## [v1.0-homelab] — 2026-09-04

Jalon **Homelab** : le workflow d'orchestration Homelab passe d'une forme narrative unique
(`docs/homelab-workflow.md`) à la **forme déclarative AI-DLC** (*Harness Engineer Guide* —
`awslabs/aidlc-workflows`) — un fichier par élément, front-matter YAML, découverte et
pull-authoring — **sans importer le tooling non applicable** (`bun`, hooks `.ts`,
`dist/<harness>/`). Toutes les divergences assumées sont tracées en décisions structurantes
et validées par l'humain (validation granulaire).

### Added
- **Harness Homelab déclaratif** sous [`homelab/`](homelab/) (modèle conductor / stages / protocols) :
  - `homelab/common/conductor.md` + **26 fiches de stage** sur 5 phases
    (`initialisation`, `ideation`, `cadrage`, `production`, `validation`), corps en
    3 compartiments (`## Steps` / `## Sensors` / `## Learn`) et front-matter normalisé
    (`mode`, `review_class`, `human_gate`, `sensors:`, `scopes:`, `produces`/`consumes`/`requires_stage`).
  - `homelab/scopes/` — **7 scopes** (`new-stack`, `stack-update`, `config-change`,
    `security-patch`, `n8n`, `home-assistant`, `infra-terraform`) ; identité en données
    (`name`, `depth`, `verification`, `keywords`).
  - `homelab/rules/` — mémoire de règles **multi-couches** `global > stack > phase > scope` +
    boucle d'apprentissage ; couche `phase` complétée à 4 fichiers (ajout de `phases/ideation.md`).
  - `homelab/sensors/` — **6 manifestes de sensors** conformes au schéma amont
    (`id`/`kind`/`command`/`default_severity`/`fire_on`/`matches`) : `yaml-validity`,
    `swarm-deploy-section`, `plaintext-secret`, `terraform-no-sni`, `traefik-coherence`,
    `vault-secret-exists`.
  - `homelab/agents/` — **7 définitions d'agents** DevOps Homelab (front-matter
    `disallowedTools: Task`, `tier`, skills) : Tech Lead, Spécialiste Docker, QA Docker,
    Spécialiste Terraform, Expert n8n, Expert Home Assistant, Architecte de sécurité.
- **Décisions structurantes** (toutes *Accepted* sur validation humaine granulaire) :
  - ADR-0013 — cadrage de la refonte du workflow Homelab sur AI-DLC.
  - ADR-0014 — scopes Homelab et axes Depth / Stratégie de vérification.
  - ADR-0015 — learning loop et règles persistantes Homelab.
  - ADR-0016 — verification gates et sensors Homelab.
  - ADR-0017 — passage à 5 phases et mode d'autonomie Homelab.
  - ADR-0018 — adaptation du modèle conductor / stages / protocols au Homelab.
  - ADR-0019 — alignement des définitions d'agents Homelab sur AI-DLC.
  - ADR-0020 — alignement des fiches de stage Homelab sur AI-DLC.
  - ADR-0021 — alignement des scopes Homelab sur AI-DLC.
  - ADR-0022 — alignement des rules Homelab sur AI-DLC.
  - ADR-0023 — alignement des sensors Homelab sur AI-DLC.
  - ADR-0024 — retrait temporaire de SAML / LDAP de la sélection d'authentification (HOM-147).
- **Plugin `homelab-assistant`** complété (Agent Plugins v1.0.0) : skills `docker-composer`,
  `dockerfile-validator`, `traefik-manager-read`, `configuration-applications`,
  `homelab-vault-access` ; `mcp.json` ; `README.md` (mapping skills ↔ fonctions d'agent).

### Changed
- **Documentation d'entrée** (`README.md`, `AGENTS.md`) : ajout de l'arborescence déclarative
  `homelab/` et de la description de ses 5 éléments (agents, stages, scopes, rules, sensors) ;
  index des décisions porté à `0001…0024`.
- `docs/homelab-workflow.md` converti en **stub de redirection** vers la source unique
  `homelab/common/` (compatibilité ascendante préservée).
- **HOM-147** — retrait de **SAML** et **LDAP** de l'ordre de sélection d'authentification
  (ramené à `oidc → forwardauth → local`), cohérence workflow ↔ skills (ADR-0024).

### Fixed (vérification globale finale — ALI-214)
- **Marqueurs de conflit Git résiduels** dans `decisions/0011-alignement-memoire-de-regles-sur-ai-dlc.md`
  supprimés (résolution retenant la version canonique *Accepted* — multica.gaston, 2026-09-03).
- **Collision de numérotation ADR-0020** résolue : l'ADR SAML/LDAP (HOM-147, postérieur) est
  renuméroté **0024** ; l'ADR « alignement des fiches de stage » (ALI-210, antérieur et référencé
  dans la chaîne 0019→0023) conserve **0020**. Références mises à jour
  (`homelab/common/stages/cadrage/required-parameters-collection.md`,
  `plugins/homelab-assistant/CHANGELOG.md`, note de l'ADR-0021).

### Verified (non-régression — garde-fous opérationnels préservés)
- Cohérence d'ensemble des 5 éléments : **0 erreur / 0 avertissement** — toutes les références
  croisées se résolvent (`sensors:` → manifestes, `scopes:` → fichiers de scope,
  `requires_stage` → slugs, `reviewer` → `display_name` d'agent), traçabilité
  `produces`/`consumes` sans arête arrière orpheline, invariant `reviewer: null ⇒ review_class: none`.
- Garde-fous absolus **non surchargeables** intacts : `RULE-GL-004` (un seul traitement par
  stack), `RULE-GL-005` (aucun secret en clair), `RULE-GL-006` (pas de `${SNI}` en Terraform),
  `RULE-GL-007` (Terraform ne déploie jamais — `.tfvars` seulement), `RULE-GL-010` (règle
  absolue n8n) ; clause SEC-1 (érosion sémantique → rejet d'office).
- Validation humaine avant dépôt / Kestra (`human_gate: explicit` sur `file-deposit` et
  `kestra-deployment`) ; documentation officielle d'abord (`conductor.md`).

## [V1.0] — 2026-09-03

Première version publiée du monorepo `homelab-portfolio` : plugins d'agents (Agent Plugins v1.0.0),
workflow d'architecture de solution sous `core/`, workflow Homelab sous forme narrative
(`docs/homelab-workflow.md`) et registre de décisions `0001…0012`.

[v1.0-homelab]: https://github.com/Gsyltc/homelab-portfolio/compare/V1.0...v1.0-homelab
[V1.0]: https://github.com/Gsyltc/homelab-portfolio/releases/tag/V1.0
