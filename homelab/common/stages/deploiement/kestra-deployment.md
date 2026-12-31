---
slug: kestra-deployment
phase: deploiement
execution: CONDITIONAL
condition: "Uniquement sur approbation humaine explicite du lancement, postérieure à un contrôle des valeurs conforme et à la confirmation des actions humaines ; hors service Proxmox sous service-version-update"
lead_agent: Tech Lead Homelab
support_agents: [Spécialiste Déploiement Kestra]
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: explicit
produces: [deploiement_kestra_si_demande]
consumes: [{artifact: intention_deploiement, required: true}, {artifact: push_distant_confirme, required: false}, {artifact: parametres_requis_complets, required: false, required_on: [standard]}, {artifact: depot_fichiers_confirme, required: false, required_on: [standard]}, {artifact: cles_vault_ecrites, required: false}, {artifact: cle_version_ecrite, required: false}, {artifact: version_ecrite_vault, required: false, required_on: [version]}]
requires_stage: []
requires_stage_any_of: {standard: [required-parameters-collection, human-granular-validation, file-deposit, vault-keys-write, version-key-write, remote-push], version: [version-update-approval, version-update-application]}
sensors: [vault-placeholder-absent]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
inputs: "Fichiers déposés et vérifiés (parcours standard) ou autorisation du gate léger unique + Terraform existant (service-version-update)"
outputs: "Déploiement Kestra lancé après un accord humain unique, postérieur au contrôle des valeurs et à la confirmation des actions humaines ; état final de l'exécution"
---

# Déploiement Kestra (autorisation puis lancement)

## Objectif

Contrôler les valeurs Vault, vérifier l'accès Kestra, faire confirmer les actions humaines, puis recueillir un accord humain unique (valeurs ajustées et lancement), jamais antérieur au contrôle.

## Steps

### Step 0 — Garde-fou absolu

**Aucun lancement du flux `configure_services` sans approbation humaine explicite postérieure à un contrôle conforme.** Action à impact → jamais sans accord humain explicite (invariant). Un « oui » antérieur au contrôle ne peut jamais déclencher un lancement.

### Step 0 bis — Pré-requis selon le scope (exclusifs)

Le pré-requis amont de ce stage dépend du scope. Les deux voies, `standard` et `version`, sont **mutuellement exclusives** et déclarées dans `requires_stage_any_of`, avec leur autorisation :

- **Parcours standard** (`stack-update`, `new-stack`, `config-change`, `security-patch`, `infra-terraform`) → autorisation de [`human-granular-validation`](../validation/human-granular-validation.md), puis pré-requis [`file-deposit`](file-deposit.md), qui produit `depot_fichiers_confirme` après la validation humaine granulaire explicite, puis, si l'écriture des clés Vault est autorisée, [`vault-keys-write`](vault-keys-write.md), qui produit `cles_vault_ecrites`, et, pour une stack Docker, [`version-key-write`](version-key-write.md), qui produit `cle_version_ecrite`, puis [`remote-push`](remote-push.md), qui produit `push_distant_confirme`. Une mise à disposition en échec avertit l'humain sans bloquer le lancement. Sans `depot_fichiers_confirme` sur cette voie, ne rien lancer.
- **Parcours `service-version-update`**, service Docker Swarm (un service Proxmox est mis à jour à la main : stage non exécuté) → pré-requis [`version-update-application`](version-update-application.md), qui écrit `VERSION` (artefact `version_ecrite_vault`) après le **gate léger unique** de [`version-update-approval`](../validation/version-update-approval.md), lequel consigne l'intention de déploiement. Aucun dépôt de fichiers, donc aucun `depot_fichiers_confirme` ; `human-granular-validation` n'est pas exécuté sur cette voie. Le flux `configure_services` réutilise le **fichier Terraform existant** du service. Sans clé écrite (statut `écrite`), ne rien lancer. Le lancement reste soumis aux Steps 2 à 6 : aucun consentement antérieur au contrôle ne peut le déclencher.

Dans tous les cas d'arrêt, les fichiers déposés restent en place.

### Step 1 — Lire l'intention de déploiement

L'intention (artefact `intention_deploiement`) est recueillie **dans le message de validation finale** ([`human-granular-validation`](../validation/human-granular-validation.md) Step 3, décision 4), avec l'environnement à préciser. Aucune question séparée après le dépôt.

- **« Oui »** : consigne une **intention** de déployer, rien de plus. Ce « oui » ne vaut ni confirmation des valeurs, ni autorisation, ni lancement.
- **« Non » ou absence de réponse** : ne rien lancer ; les fichiers déposés restent en place.
- Réponse ambiguë (environnement manquant, par exemple) : seul cas où le Tech Lead repose la question.
- Les fichiers restent téléchargeables pour vérification.

> **Inputs MCP sur stack Docker Swarm (`deploy_stack` / `configure_services`).** Laisser `middleware` et `service_url` à leur valeur par défaut — ne jamais les renseigner ni les modifier. Le routage et le middleware d'authentification sont déjà portés par les labels Traefik du docker-compose (convention `docker-composer`, provider Swarm). Voir `RULE-GL-013` ([`../../../rules/global.md`](../../../rules/global.md)).

### Step 2 — Contrôle bloquant des valeurs (avant tout appel au flux)

Le Tech Lead lance le sensor `vault-placeholder-absent` sur l'ensemble des clés **attendues**, jamais sur l'inventaire des clés trouvées dans Vault :

- **Voie standard** : `vault.secrets` et `vault.variables` de `.a-valider/<id-tâche>/<stack>/parametres.json` (conservé par `file-deposit` jusqu'à `closure`), plus les références Vault du compose déposé (`${WORK_DIRECTORY}/docker/stacks/<domaine>/<stack>.yml`).
- **Voie version** : les clés de `.a-valider/<id-tâche>/<stack>/cles-version.json` (écrit par [`version-update-application`](version-update-application.md)), montage `env_variables`.

Le contrôle lit les valeurs pour les comparer sur place et n'émet que le **nom** de la clé et un **motif**. Les montages portant une clé attendue sont lus (`services/<stack>`, `env_variables/<stack>`), sans repli de l'un vers l'autre.

**Non conforme** — clé absente, `null`, non-chaîne, vide ou espaces seuls, `-`, `to_change` (casse ignorée) ; ensemble attendu vide ou illisible ; 403, timeout ou lecture partielle ; 404 sur un montage portant au moins une clé attendue (un montage sans clé attendue n'a pas d'objet et ne bloque pas) :

- **aucun appel au flux** ; l'issue passe au statut bloqué ;
- message limité à `⛔ <nom de clé> — <motif>`, motifs énumérés (`absente`, `vide`, `tiret`, `to_change`, `indisponible`) ;
- aucune valeur, aucune longueur, aucun hash, aucun extrait, aucune empreinte ;
- correction par l'humain dans Vault, puis retour à ce Step.

**Conforme** : relever la `metadata.version` KV v2 des deux chemins. Cette empreinte sert uniquement au rejeu du Step 5 ; elle ne vaut jamais contrôle.

### Step 3 — Vérifier l'accès Kestra (avant toute sollicitation)

Uniquement après un Step 2 conforme. Le Tech Lead délègue au **Spécialiste Déploiement Kestra** (seul agent ayant l'accès Kestra) la vérification de l'accès au flux `configure_services`, en lecture seule. Le Spécialiste rend compte au Tech Lead.

- Injoignable : ne rien lancer, ne pas solliciter l'humain pour un accord, le signaler (dépôt manuel possible).

### Step 3 bis — Confirmer les actions humaines (bloquant)

Uniquement après un Step 3 réussi, quand le lancement est demandé. Liste : `actions-humaines.json` du répertoire de relecture. Le Tech Lead y ajoute d'abord les actions signalées en Production et en revue.

- **Une question par action**, au gate `actions-humaines` (`gate.py render`, une ligne `decision` par action, signature `action-humaine`, `stage: kestra-deployment`, `contexte` : l'action, `proposition` : « action réalisée »), avec notification.
- `Accepter` = action réalisée. `Rejeter` = pas encore réalisée. Une action rejetée est reposée avec son identifiant quand l'humain la signale faite. « Accepter sauf … » ne confirme aucune action ; un `Rejeter` d'action ne produit pas de candidat-règle.
- **Tant que toutes les actions ne sont pas confirmées, le déploiement est bloqué** : issue au statut bloqué, aucun accord demandé, aucun lancement. Absence de réponse = non réalisée.
- La parole d'un agent ne confirme jamais. La confirmation ne remplace ni le contrôle des valeurs ni l'accord du Step 4.
- Parcours standard : liste absente ou illisible = déploiement bloqué.
- Aucune action requise, ou déploiement manuel : aucune question.
- Parcours `service-version-update` : aucune liste au cadrage. Une action signalée sur ce parcours est inscrite dans la liste et confirmée de même ; sans action signalée, aucune question.

### Step 4 — Accord unique (valeurs ajustées et lancement)

Uniquement après un Step 2 conforme, un Step 3 réussi et un Step 3 bis conforme (toutes les actions confirmées, ou aucune requise). Le Tech Lead demande **un seul accord** qui couvre la confirmation que les valeurs sont ajustées et l'approbation du lancement. Le message nomme ces deux engagements, montre les clés par **nom, catégorie et état** (jamais une valeur) et l'environnement visé.

- **« Oui »** : accord donné, lancement pas encore effectué.
- **« Non » ou absence de réponse** : ne rien lancer ; les fichiers restent en place.
- La parole d'un agent n'autorise jamais ; le « oui » du Step 1 (intention) ne compte pas.

### Step 5 — Rejouer le contrôle

Aucun contrôle antérieur n'est réutilisé.

1. **Rejouer** le Step 2. Tout écart → issue bloquée, accord annulé, retour au Step 2.
2. Relire la `metadata.version` des deux chemins : une version différente de celle relevée au dernier contrôle conforme **annule l'accord** ; retour au Step 2, puis nouvel accord (Step 4).

### Step 6 — Lancer le flux

Juste avant l'appel, relire les versions : une différence annule l'accord ; retour au Step 2. Le lancement n'a lieu qu'avec le Step 2 conforme, l'accès du Step 3, les actions confirmées au Step 3 bis, l'accord du Step 4 et le rejeu du Step 5 conforme. Le Tech Lead ordonne alors au **Spécialiste Déploiement Kestra** de lancer `configure_services` ; sans cet ordre, le Spécialiste ne lance rien.

Le Spécialiste attend la fin de l'exécution, en lecture seule, et rend son identifiant et son état final (réussie, en échec, interrompue). `deploiement_kestra_si_demande` porte cet état, consommé par [`post-deployment-check`](post-deployment-check.md). Une exécution dont l'état ne peut être lu n'est jamais rendue réussie.

## Sensors

Outputs: contrôle bloquant des Steps 2 et 5 : nom de clé et motif seuls, jamais une valeur. Gate humain **explicite** (accord unique de lancement, action à impact).
Imports: `vault-placeholder-absent` (Steps 2 et 5, lancé par le Tech Lead).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : patterns de déploiement Kestra.
