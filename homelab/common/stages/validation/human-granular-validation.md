---
slug: human-granular-validation
phase: validation
execution: ALWAYS
condition: "Always executes — passage in_review, notification, validation humaine granulaire"
lead_agent: Tech Lead Homelab
support_agents: [Agent de notifications]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: explicit
produces: [validation_humaine_explicite, autorisation_depot, autorisation_ecriture_vault, intention_deploiement]
consumes: [{artifact: controle_qualite_central_go, required: true}, {artifact: controle_securite_posture, required: false}, {artifact: branchement_gravite_securite, required: false}]
requires_stage: [central-quality-control, security-delegation]
sensors: [workspace-resolved]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n, home-assistant]
inputs: "Livrables contrôlés et conformes, fichiers téléchargeables"
outputs: "Issue en in_review, notification « revue prête », validation humaine explicite et autorisations par action (ou demande de modifications → retour en Production)"
---

# Validation humaine granulaire

## Objectif

Signaler que la configuration contrôlée est prête, puis obtenir la validation explicite, choix par choix, avant toute action à impact.

> **Validation humaine granulaire.** L'escalade sécurité critique/majeure
> est levée par le **contrôle qualité central** ([`../production/central-quality-control.md`](../production/central-quality-control.md) Step 0 bis).
> Sur un constat critique/majeur, le Tech Lead présente l'élément à l'humain, qui tranche choix par choix :
>
> - **Modify** → le Tech Lead mentionne les spécialistes concernés ;
> - **Redo / refus** → téléchargement du fichier pour validation granulaire élément par élément.

## Steps

### Step 1 — Passer l'issue en revue

Avant, le Tech Lead lance `workspace-resolved` : sur écart, l'humain n'est pas sollicité et l'issue passe en `blocked`.

Quand Docker et Terraform sont contrôlés et conformes **et** que la revue sécurité ([`security-delegation`](../production/security-delegation.md)) est close, le Tech Lead passe l'issue en `in_review` (primitive « Statut » : [`plateforme.md`](../../protocols/plateforme.md)). **`in_review` signifie « prêt à être revu par l'humain »** et l'issue y demeure jusqu'à ce que l'humain statue.

### Step 2 — Demander la notification (Tech Lead uniquement)

Le Tech Lead demande à l'**Agent de notifications** (mention valide) une notification « revue par un humain prête », au format de [`output-format.md`](../../protocols/output-format.md) § 5 (prénom, phase, stack : `<Prénom>, merci de valider les livrables de la phase de <phase> pour la stack <stack>`). Les gates des phases précédentes déclenchent la même notification, chacune par le Tech Lead. **Les spécialistes n'appellent jamais l'Agent de notifications directement.**

### Step 3 — Soumettre la configuration complète

Le Tech Lead soumet à l'humain la **configuration complète** (Docker + Terraform), fichiers téléchargeables à l'appui, et demande une **validation explicite** en **un seul message** ([`output-format`](../../protocols/output-format.md)). Ce message porte **quatre groupes de décisions**, chacune validée séparément (Keep / Modify / Redo) :

1. **Livrables** : une décision par fichier (compose, `.tfvars`), avec leurs points d'information.
2. **Dépôt** : les chemins de destination proposés ([`file-deposit`](../deploiement/file-deposit.md) Step 1). **Proposition par défaut : les chemins conventionnels.**
3. **Écriture des clés Vault** ([`vault-keys-write`](../deploiement/vault-keys-write.md)) :
   - **Proposition par défaut : non.**
   - Le message montre la liste des clés avec **nom, catégorie et état** (`generable` / `variable` / `humain`) — jamais une valeur.
   - Sur « oui » : `generable` écrite avec une valeur générée préfixée `to_change-` ; `variable` écrite telle quelle ; `humain` écrite telle quelle **seulement** si une valeur déduite a été validée par l'humain à l'Idéation ou au Cadrage.
   - Une clé `humain` inconnue **n'est pas écrite** ; elle bloque par absence jusqu'à saisie humaine. `to_change` est réservé aux `generable` ; `-` et le vide ne sont jamais écrits.
   - **Absence de réponse = non.**
   - **Une liste modifiée après le « oui » annule l'accord.**
   - Aucune valeur n'est affichée ni transmise.
4. **Déploiement Kestra** ([`kestra-deployment`](../deploiement/kestra-deployment.md) Step 1) : **intention** de déployer, distincte de l'autorisation et du lancement.
   - Réponses possibles : **oui** ou **non** (déploiement manuel).
   - **Proposition par défaut : non**, confirmée par l'humain : une action à impact ne se déclenche jamais par défaut.
   - **Le « oui » ne vaut ni confirmation des valeurs, ni autorisation, ni lancement** : le contrôle bloquant ([`kestra-deployment`](../deploiement/kestra-deployment.md) Step 2), la confirmation des valeurs ajustées (Step 3) et l'approbation explicite du lancement (Step 4) se font après le dépôt, sur contrôle conforme.
   - Le message liste les clés (nom, catégorie, état) et rappelle les autres prérequis humains (secrets Swarm, dossiers NFS).
   - Clés absentes : l'intention peut être « oui » ; le contrôle bloque jusqu'à correction et aucun lancement n'a lieu.
   - Le message demande aussi l'environnement (production ou développement).

**Autorisations produites** : chaque réponse positive produit l'artefact consommé par la phase Déploiement : `autorisation_depot` (décision 2), `autorisation_ecriture_vault` (décision 3, sur « oui » seulement), `intention_deploiement` (décision 4, sur « oui » seulement). Aucune action réelle n'est exécutée ici ([`rules/phases/deploiement.md`](../../../rules/phases/deploiement.md)). Une liste modifiée après l'accord annule l'autorisation correspondante.

Ce gate revalide l'ensemble des livrables, y compris les valeurs déjà validées au gate léger ou d'ouverture.

Un « oui » aux livrables ou au dépôt ne vaut **jamais** « oui » à l'écriture des clés Vault ni au déploiement : les décisions 3 et 4 sont répondues à part. Il n'y a plus de question Kestra posée après le dépôt ; le contrôle et les deux accords de [`kestra-deployment`](../deploiement/kestra-deployment.md) s'appliquent. **L'issue reste en `in_review`** pendant toute cette phase ; rien n'avance sur un élément non validé (boucle Keep / Modify / Redo, chaque choix séparément).

### Step 3 bis — Lire les réponses et capter les candidats

Lire la réponse par `gate.py parse`, puis consigner chaque ligne `candidats` (Modify ou Redo) sur l'issue. Signatures déclarées à l'émission : une par décision (`livrable-<fichier>`, `depot-chemins`, `vault-ecriture`, `kestra-deploiement` ; `secret: true` pour toute valeur de clé). Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

### Step 4 — Modifications demandées → retour en Production

Si l'humain **demande des modifications** (rejet total ou partiel), le Tech Lead :

1. repasse l'issue en `in_progress` ;
2. intègre les modifications (nouvelle itération des stages de Production concernés + re-contrôle central) ;
3. reprend aux Steps 1 et 2 (`in_review`, puis nouvelle notification) une fois la nouvelle version prête, avant de la soumettre à nouveau.

### Step 5 — Validation → Déploiement

Si l'humain **valide** → poursuivre en Déploiement : [`file-deposit.md`](../deploiement/file-deposit.md), puis, si la décision 3 est un « oui », en [`vault-keys-write.md`](../deploiement/vault-keys-write.md), puis, si la décision 4 est un « oui », en [`kestra-deployment.md`](../deploiement/kestra-deployment.md) : contrôle bloquant des valeurs, puis confirmation des valeurs ajustées et approbation explicite du lancement — deux actes humains distincts.

## Sensors

Outputs: issue `in_review`, notification envoyée, validation humaine explicite et autorisations par action consignées. C'est le gate décisionnel **explicite** d'Operation — l'unique gate contraignant (invariant).
Imports: `workspace-resolved` (gate — Step 1 : répertoire de travail défini et existant ; bloquant).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le gate explicite : le Tech Lead n'y remonte aucun candidat-règle. Ceux captés à l'arbitrage (Step 3 bis) vont à la clôture, sans mélange avec la validation des livrables.
