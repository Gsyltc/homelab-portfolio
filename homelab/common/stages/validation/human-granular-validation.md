---
slug: human-granular-validation
phase: validation
execution: ALWAYS
condition: "Always executes — passage en revue, notification, validation humaine granulaire (voies de stack, `n8n-ecriture` et `home-assistant-ecriture`)"
lead_agent: Tech Lead Homelab
support_agents: [Agent de notifications]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: explicit
produces: [validation_humaine_explicite, autorisation_depot, autorisation_ecriture_vault, intention_deploiement, autorisation_appels_n8n, autorisation_appels_home_assistant]
consumes: [{artifact: controle_qualite_central_go, required: false, required_on: [compose-terraform, compose, terraform]}, {artifact: controle_securite_posture, required: false, required_on: [compose-terraform, compose, terraform]}, {artifact: branchement_gravite_securite, required: false}, {artifact: livrable_compose, required: false, required_on: [compose-terraform, compose]}, {artifact: livrable_tfvars, required: false, required_on: [compose-terraform, terraform]}, {artifact: parametres_requis_complets, required: false, required_on: [compose-terraform, compose, terraform]}, {artifact: proposition_n8n, required: false, required_on: [n8n-ecriture]}, {artifact: proposition_home_assistant, required: false, required_on: [home-assistant-ecriture]}]
requires_stage: []
requires_stage_any_of: {compose-terraform: [central-quality-control, security-delegation, required-parameters-collection, terraform-configuration, docker-compose-creation], compose: [central-quality-control, security-delegation, required-parameters-collection, docker-compose-creation], terraform: [central-quality-control, security-delegation, required-parameters-collection, terraform-configuration], n8n-ecriture: [n8n-produce], home-assistant-ecriture: [home-assistant-produce]}
sensors: [workspace-resolved]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n-ecriture, home-assistant-ecriture]
inputs: "Voies de stack : livrables contrôlés et conformes, fichiers téléchargeables. Voies n8n-ecriture et home-assistant-ecriture : proposition (modifications, diagramme, appels)"
outputs: "Issue en revue, notification « revue prête », validation humaine explicite et autorisations par action (ou demande de modifications → retour en Production)"
---

# Validation humaine granulaire

## Objectif

Signaler que la configuration contrôlée est prête, puis obtenir la validation explicite, choix par choix, avant toute action à impact.

L'escalade sécurité critique/majeure est levée en amont : [`central-quality-control`](../production/central-quality-control.md) Step 0 bis.

## Voies

- Voies de stack (`compose-terraform`, `compose`, `terraform`) : Steps 1 à 5.
- `n8n-ecriture` : section [« Voie n8n-ecriture »](#voie-n8n-ecriture), à la place des Steps 3 à 5. Les Steps 1 et 2 s'appliquent avec les adaptations de cette section.
- `home-assistant-ecriture` : section [« Voie home-assistant-ecriture »](#voie-home-assistant-ecriture), même principe.

## Steps

### Step 1 — Passer l'issue en revue

Avant, le Tech Lead lance `workspace-resolved` : sur écart, l'humain n'est pas sollicité et l'issue est bloquée (statut bloqué).

Quand chaque livrable de la [voie suivie](../../protocols/scopes-and-axes.md) (compose, Terraform ou les deux) est contrôlé et conforme **et** que la revue sécurité ([`security-delegation`](../production/security-delegation.md)) est close, le Tech Lead passe l'issue **en revue** (primitive « Statut » : [`plateforme.md`](../../protocols/plateforme.md)). **« En revue » signifie « prêt à être revu par l'humain »** et l'issue y demeure jusqu'à ce que l'humain statue.

### Step 2 — Demander la notification (Tech Lead uniquement)

Le Tech Lead demande à l'**Agent de notifications** (mention valide) une notification « revue par un humain prête », au format de [`output-format.md`](../../protocols/output-format.md) § 5 (prénom, phase, stack : `<Prénom>, merci de valider les livrables de la phase de <phase> pour la stack <stack>`). Les gates des phases précédentes déclenchent la même notification, chacune par le Tech Lead. **Les spécialistes n'appellent jamais l'Agent de notifications directement.**

### Step 3 — Soumettre la configuration complète

Le Tech Lead soumet à l'humain la **configuration complète** (chaque livrable de la voie suivie), fichiers téléchargeables à l'appui, et demande une **validation explicite** en **un seul message** ([`output-format`](../../protocols/output-format.md)). Ce message porte **quatre groupes de décisions**, chacune validée séparément (Accepter / Corriger / Rejeter) :

1. **Livrables** : une décision par fichier (compose, `.tfvars`), avec leurs points d'information.
2. **Dépôt et mise à disposition par Git** ([`file-deposit`](../deploiement/file-deposit.md) Step 1, puis [`remote-push`](../deploiement/remote-push.md)) : chemins de destination proposés, dépôt distant, branche dédiée à créer et **branche cible**, avec **proposition par défaut : ✅ `Commit + Push + PR/MR`** (branche dédiée, commit, push sans force, ouverture de la PR GitHub / MR GitLab et remontée du lien). **Alternative : `Commit seul`** (commit sur la branche dédiée, sans push ni PR / MR). **`Rejeter` : rien n'est livré**, ni dépôt ni commit. **Réponse libre : l'humain peut décider autre chose** (ex. commit + push sans PR / MR), à confirmer en re-présentant la ligne. Un seul accord couvre exactement le niveau de livraison retenu, les chemins, le dépôt et la branche ; toute modification après l'accord l'annule. **Cet accord n'autorise jamais la fusion** : la fusion demande toujours une seconde approbation humaine explicite, distincte et postérieure.
3. **Écriture des clés Vault** ([`vault-keys-write`](../deploiement/vault-keys-write.md)) :
   - **Proposition par défaut : oui**, sans alternative : `Accepter` vaut « oui », `Rejeter` vaut « non ».
   - Le message montre la liste des clés avec **nom, catégorie et état** (`generable` / `variable` / `humain`) — jamais une valeur.
   - **La clé de version est exclue de cette liste** : sa version est validée au Cadrage et écrite sans question par [`version-key-write`](../deploiement/version-key-write.md). Le message la rappelle en information (nom, version, statut attendu).
   - Sur « oui » : `generable` écrite avec une valeur générée préfixée `to_change-` ; `variable` écrite telle quelle ; `humain` écrite telle quelle **seulement** si une valeur déduite a été validée par l'humain à l'Idéation ou au Cadrage.
   - Une clé `humain` inconnue **n'est pas écrite** ; elle bloque par absence jusqu'à saisie humaine. `to_change` est réservé aux `generable` ; `-` et le vide ne sont jamais écrits.
   - **Absence de réponse = non.**
   - **Une liste modifiée après le « oui » annule l'accord.**
   - Aucune valeur n'est affichée ni transmise.
4. **Déploiement Kestra** ([`kestra-deployment`](../deploiement/kestra-deployment.md) Step 1) : **intention** de déployer, distincte de l'autorisation et du lancement.
   - **Proposition par défaut : oui**, sans alternative : `Accepter` vaut « oui », `Rejeter` vaut « non » (déploiement manuel).
   - **Absence de réponse = non** : une action à impact ne se déclenche jamais sans réponse.
   - **Le « oui » ne vaut ni confirmation des valeurs, ni autorisation, ni lancement** : le contrôle bloquant ([`kestra-deployment`](../deploiement/kestra-deployment.md) Step 2) puis l'accord unique (valeurs ajustées et lancement, Step 4) se font après le dépôt, sur contrôle conforme.
   - Le message liste les clés (nom, catégorie, état) et rappelle les autres prérequis humains (secrets Swarm, dossiers NFS).
   - Clés absentes : l'intention peut être « oui » ; le contrôle bloque jusqu'à correction et aucun lancement n'a lieu.
   - Le message demande aussi l'environnement (production ou développement).

**Autorisations produites** : chaque réponse positive produit l'artefact consommé par la phase Déploiement : `autorisation_depot` (décision 2, niveau de livraison retenu, chemins, dépôt et branche — jamais la fusion), `autorisation_ecriture_vault` (décision 3, sur « oui » seulement), `intention_deploiement` (décision 4, sur « oui » seulement). Aucune action réelle n'est exécutée ici ([`rules/phases/deploiement.md`](../../../rules/phases/deploiement.md)). Une liste modifiée après l'accord annule l'autorisation correspondante.

Ce gate revalide l'ensemble des livrables, y compris les valeurs déjà validées au gate léger.

Un « oui » aux livrables ou au dépôt ne vaut **jamais** « oui » à l'écriture des clés Vault, au déploiement ni à la fusion : les décisions 3 et 4 sont répondues à part, et la fusion demande une seconde approbation humaine explicite après la remontée du lien PR/MR ou du commit. Il n'y a plus de question Kestra posée après le dépôt ; le contrôle et l'accord unique de [`kestra-deployment`](../deploiement/kestra-deployment.md) s'appliquent. **L'issue reste en revue** pendant toute cette phase ; rien n'avance sur un élément non validé (boucle Accepter / Corriger / Rejeter, chaque choix séparément).

### Step 3 bis — Lire les réponses et capter les candidats

Les décisions 3 et 4 portent les signatures `vault-ecriture` et `kestra-deploiement` : « Accepter sauf … » ne les accepte pas.

Une ligne rejetée nécessaire à la suite (livrable, chemins, livraison) : solliciter l'humain ([`conductor`](../../conductor.md), « La boucle aux gates »).

Lire la réponse par `gate.py parse`, puis consigner chaque ligne `candidats` (Corriger ou Rejeter) sur l'issue. Signatures déclarées à l'émission : une par décision (`livrable-<fichier>`, `depot-chemins`, `vault-ecriture`, `kestra-deploiement` ; `secret: true` pour toute valeur de clé). Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

### Step 4 — Modifications demandées → retour en Production

Si l'humain **demande des modifications** (ligne `a_representer`, ou alternative retenue qui change un livrable), le Tech Lead :

1. repasse l'issue en cours ;
2. intègre les modifications (nouvelle itération des stages de Production concernés, dans les tâches existantes rouvertes, + re-contrôle central) ;
3. reprend aux Steps 1 et 2 (en revue, puis nouvelle notification) une fois la nouvelle version prête, avant de la soumettre à nouveau.

### Step 5 — Validation → Déploiement

Si l'humain **valide** → produire `validation_humaine_explicite`, puis poursuivre en Déploiement : [`file-deposit.md`](../deploiement/file-deposit.md), puis, si la décision 3 est un « oui », en [`vault-keys-write.md`](../deploiement/vault-keys-write.md), puis en [`remote-push.md`](../deploiement/remote-push.md) (niveau de livraison autorisé par la décision 2, après les écritures Vault), puis, si la décision 4 est un « oui », en [`kestra-deployment.md`](../deploiement/kestra-deployment.md) : contrôle bloquant des valeurs, puis accord unique (valeurs ajustées et lancement).

## Voie n8n-ecriture

Le Tech Lead relaie la proposition sans l'analyser. Aucun contrôle central ni revue sécurité : ces stages n'existent pas sur cette voie.

1. **Step 1** : `workspace-resolved` est sans objet. L'issue passe en revue quand `proposition_n8n` est produite.
2. **Step 2** : notification du gate `validation-n8n` (message adapté au flux : « pour le flux <flux> »).
3. **Présentation** : un seul message, gate `validation-n8n`, type `explicit`, format [`output-format`](../../protocols/output-format.md). Livrables à relire : `proposition_n8n` et le diagramme. Décisions, chacune validée séparément (Accepter / Corriger / Rejeter) :
   - **Un appel prévu** : une décision par appel, son appel d'annulation compris. Signature `n8n-appel-<n>`. Les modifications et le diagramme sont présentés en contexte.
   - **Publication du flux** : décision à part, signature `n8n-publication`. **Proposition par défaut : non. Absence de réponse = non.** Sur « non », l'appel de publication est retiré de la liste autorisée.
4. **Réponses** : lecture par `gate.py parse`, candidats consignés comme au Step 3 bis.
5. **Corriger** sur une ligne `n8n-appel-<n>` (alternative retenue comprise) : retour à [`n8n-produce`](../production/n8n-produce.md), puis reprise au Step 1 de cette voie avec de nouvelles lignes ; aucune autorisation avant leur réponse. Sur la ligne `n8n-publication`, « oui » retenu vaut accord, sans reproduction. **Rejeter** : l'appel (avec son annulation) ou la publication sort de la liste ; s'il est nécessaire à la suite, solliciter l'humain.
6. **Toutes les lignes tranchées et au moins un appel retenu** (sinon aucune autorisation) : produire `validation_humaine_explicite` et `autorisation_appels_n8n` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<flux>/` :
   - les appels retenus, dans l'ordre, chacun avec son appel d'annulation ;
   - l'empreinte `sha256` de cette liste.
   Une liste modifiée après l'accord annule l'autorisation. Aucun appel n'est exécuté ici : le Déploiement exécute exactement cette liste.

## Voie home-assistant-ecriture

Même principe que la voie `n8n-ecriture` : le Tech Lead relaie la proposition sans l'analyser ; ni contrôle central ni revue sécurité.

1. **Step 1** : `workspace-resolved` est sans objet. L'issue passe en revue quand `proposition_home_assistant` est produite.
2. **Step 2** : notification du gate `validation-home-assistant` (message adapté : « pour l'élément <élément> »).
3. **Présentation** : un seul message, gate `validation-home-assistant`, type `explicit`, format [`output-format`](../../protocols/output-format.md). Livrables à relire : `proposition_home_assistant` et le diagramme. Décisions, chacune validée séparément (Accepter / Corriger / Rejeter) :
   - **Un appel prévu** : une décision par appel, son appel d'annulation compris. Signature `home-assistant-appel-<n>`. Les modifications et le diagramme sont présentés en contexte.
   - **Activation d'une automatisation créée ou modifiée** : décision à part, signature `home-assistant-activation`. **Proposition par défaut : non. Absence de réponse = non.** Sur « non », l'appel d'activation est retiré de la liste autorisée.
4. **Réponses** : lecture par `gate.py parse`, candidats consignés comme au Step 3 bis.
5. **Corriger** sur une ligne `home-assistant-appel-<n>` (alternative retenue comprise) : retour à [`home-assistant-produce`](../production/home-assistant-produce.md), puis reprise au Step 1 de cette voie avec de nouvelles lignes ; aucune autorisation avant leur réponse. Sur la ligne `home-assistant-activation`, « oui » retenu vaut accord, sans reproduction. **Rejeter** : l'appel (avec son annulation) ou l'activation sort de la liste ; s'il est nécessaire à la suite, solliciter l'humain.
6. **Toutes les lignes tranchées et au moins un appel retenu** (sinon aucune autorisation) : produire `validation_humaine_explicite` et `autorisation_appels_home_assistant` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<élément>/` :
   - les appels retenus, dans l'ordre, chacun avec son appel d'annulation (la pose de `IA Optimized` comprise) ;
   - l'empreinte `sha256` de cette liste.
   Une liste modifiée après l'accord annule l'autorisation. Aucun appel n'est exécuté ici : le Déploiement exécute exactement cette liste.

Le scope `home-assistant-lecture` ne passe pas par ce stage : le rapport d'analyse ne porte aucune décision à impact.

## Sensors

Outputs: issue en revue, notification envoyée, validation humaine explicite et autorisations par action consignées. C'est le gate décisionnel **explicite** du workflow — l'unique gate contraignant (invariant).
Imports: `workspace-resolved` (gate — Step 1 : répertoire de travail défini et existant ; bloquant ; voies de stack seulement).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le gate explicite : le Tech Lead n'y remonte aucun candidat-règle. Ceux captés à l'arbitrage (Step 3 bis) vont à la clôture, sans mélange avec la validation des livrables.
