---
name: service-version-update
depth: standard
verification: standard
keywords: [nouvelle version, mise à jour version, montée de version, bump, bump de version, release, nouvelle release, update version, version update, upgrade, mise à niveau, nouvelle version disponible, passage en version]
description: "Mise à jour d'un service existant sur une nouvelle version disponible (stack Docker Swarm ou service Proxmox) — analyse d'impact de version, écriture VERSION dans Vault sous gate léger unique, déploiement Kestra sous accord de lancement distinct (Swarm) ou mise à jour manuelle (Proxmox)"
---

# Scope `service-version-update`

Mise à jour d'un **service existant** (stack Docker Swarm ou service Proxmox) vers une **nouvelle
version disponible** — montée de version d'image, bump déclenché par une release amont.

C'est une **spécialisation ciblée** de `stack-update` : là où `stack-update` couvre toute
modification structurante d'une stack existante, `service-version-update` couvre le cas précis
« un service tourne déjà, une nouvelle version est sortie, on veut y passer ». Il porte un parcours
en **trois temps** :

1. **Analyse d'impact de version** (Idéation, sans gate propre) — type de service (Docker Swarm vs Proxmox), lecture de la
   version actuelle dans Vault (clé `VERSION` ou `VERSION_<NOM_DU_SERVICE>`, lecture seule), analyse de la page Release GitHub,
   détection des breaking changes et des enjeux de configuration (skill `laya`, contrat `version-impact`). Un enjeu détecté (breaking
   change, version non stable, migration de configuration) **bloque** le parcours (seul l'humain débloque, par une acceptation formelle dédiée) : l'issue passe
   bloquée, aucune suite n'est engagée sans arbitrage humain. Un refus écrit à ce moment informe n8n (`refusée`) et annule la demande.

2. **Écriture de la version dans Vault** (Docker Swarm : si le déploiement est possible ; Proxmox : après la mise à jour confirmée) — mise à jour de la/des seule(s) clé(s) de version (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`) du montage
   `env_variables/data/<service>` via la skill `homelab-vault-access` (exception d'écriture
   étroite, voir ci-dessous).

3. **Mise à jour du service** :
   - **Docker Swarm** — après contrôle des valeurs, vérification de l'accès Kestra et accord unique de lancement, lancement du flux `configure_services` à partir de `terraform/swarm/<service>`. Un abandon écrit remet l'ancien numéro de version ; un échec d'exécution garde le nouveau, pour relancer.
   - **Proxmox** — mise à jour manuelle par l'humain, sans flux Kestra. Sa confirmation ouvre l'écriture de la clé.

Le [contrôle post-déploiement](../common/stages/deploiement/post-deployment-check.md), en lecture seule, suit le déploiement et précède la clôture.

n8n apprend le sort de la mise à jour (`refusée`, `terminée`, `échec`) : l'Expert n8n exécute le flux de confirmation selon [`version-update-approval`](../common/stages/validation/version-update-approval.md) Step 3.

```mermaid
flowchart TD
    IA[version-impact-analysis - IDEATION] -->|enjeu : breaking change / version non stable / migration| BL[Issue bloquee - arbitrage humain]
    IA -->|impact securite sans halt| SP[Report de priorite - scope security-patch]
    BL -->|acceptation dediee, impact securite| SP
    BL -->|refus ecrit, refusee| N8N
    IA -->|analyse OK| VA[version-update-approval - VALIDATION]
    VA -->|gate leger unique - une seule acceptation| GATE{Humain accepte ?}
    GATE -->|non| NO[Aucune ecriture - aucun deploiement]
    NO -->|refusee| N8N[Expert n8n - retour vers n8n]
    GATE -->|oui| TYPE{Type de service}
    TYPE -->|Docker Swarm, acces Kestra verifie| VW[version-update-application - DEPLOIEMENT - ecriture Vault VERSION]
    VW --> KD[kestra-deployment - controle des valeurs, acces Kestra puis accord unique de lancement - configure_services sur Terraform existant]
    KD --> PC[post-deployment-check - lecture seule]
    TYPE -->|Proxmox| MAN[Mise a jour manuelle confirmee]
    MAN --> VWP[version-update-application - ecriture Vault VERSION]
    VWP --> PC
    PC -->|abandon ecrit, Swarm| RS[version-update-application - ancien numero remis]
    PC -->|terminee / echec / refusee| N8N
    PC --> DONE[Service deploye en nouvelle version]
```

## Convention des clés de version dans Vault

- **Stack à un seul service, ou services partageant la même version** : clé unique `VERSION`
  (`${VERSION}` dans le compose, sans valeur par défaut).

- **Stack docker compose à plusieurs services avec des versions distinctes** : **une clé
  `VERSION_<NOM_DU_SERVICE>` par service** (nom en majuscules, ex. `VERSION_PROMETHEUS`,
  `VERSION_ALERTMANAGER`), référencée dans le compose par `${VERSION_<NOM_DU_SERVICE>}` (sans valeur par défaut).
  Ce sont ces clés qui sont lues (Idéation), autorisées à l'écriture en Validation (`autorisation_ecriture_version`) et écrites en Déploiement ([`version-update-application`](../common/stages/deploiement/version-update-application.md)). Les anciens noms
  spécifiques (`DOCKER_<X>_IMAGE`…) ne sont plus utilisés.

- Si certains services d'une stack partagent la même version, ils partagent `VERSION` ; seuls les
  services à version distincte reçoivent une clé `VERSION_<NOM_DU_SERVICE>`.

- Une mise à jour ne cible que la/les clé(s) du ou des services concernés ; les autres clés de
  version sont préservées.

## Gate humain léger unique

Après une analyse d'impact **OK** (aucun breaking change, aucun enjeu de configuration), un **seul**
point de validation **léger** gouverne les temps 2 et 3. Sur acceptation, l'écriture Vault de
`VERSION` est autorisée et l'intention de mettre à jour est consignée, en une seule étape. Le lancement Kestra n'est pas couvert : il exige un accord distinct, recueilli après contrôle des valeurs. Ce gate `light` est porté par le stage
[`version-update-approval`](../common/stages/validation/version-update-approval.md) ; l'écriture puis le lancement sont exécutés ensuite en phase Déploiement ([`version-update-application`](../common/stages/deploiement/version-update-application.md)) ; il reste
**non supprimable** (aucune action à impact sans accord humain explicite — invariant du conductor).

## Exception d'écriture Vault étroite

La skill `homelab-vault-access` reste en **lecture seule** pour tous les autres parcours, hors la création de clés d'une nouvelle stack sur « oui » explicite à la validation humaine. Pour **ce scope**, la seule écriture autorisée est celle des clés de version (`VERSION` / `VERSION_<NOM_DU_SERVICE>`) du montage
`env_variables/data/<service>`. **Jamais** un secret du montage `services/` ni une autre clé qu'une clé de version.
La même exception couvre la remise de l'ancien numéro sur abandon écrit.
L'écriture suit un pattern read-modify-write qui préserve toutes les autres clés ; la valeur
n'est **jamais** affichée, loggée ni transmise ; l'écriture est tracée sur l'issue (nom de clé
`VERSION` + statut seulement). Détail : `homelab-vault-access`.

## Report de priorité — `security-patch` l'emporte

Si la montée de version a un **impact sécurité** (correctif de CVE, durcissement, changement
d'authentification / d'exposition / de secrets), `security-patch` **l'emporte** sur ce scope dans
l'ordre de désambiguïsation : le plancher `comprehensive` / `renforcé` et les sensors sécurité
bloquants s'appliquent alors. Un halt en cours précède ce report : il reste à lever par l'acceptation dédiée. `service-version-update` ne vaut que pour une montée de version
**sans** enjeu sécurité propre.

Axes par défaut : Depth `standard`, vérification `standard` (analyse d'impact de version,
cohérence du déploiement). Overridable à la hausse à la confirmation de scope — jamais abaissable
sans trace.

Appartenance : matrice stage × scope de [`scopes-and-axes.md`](../common/protocols/scopes-and-axes.md).
