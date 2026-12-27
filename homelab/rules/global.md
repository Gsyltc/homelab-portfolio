# Règles — couche `global`

Règles valables pour **tout le Homelab**, chargées au démarrage de chaque workflow. Couche de plus forte précédence. Toute règle ajoutée ici passe par un **contrôle sécurité systématique** de l'**Architecte de sécurité Homelab** à l'admission (voir [`learning-loop.md`](../common/protocols/learning-loop.md)).

Pendant Homelab de [`../../core/rules/workspace.md`](../../core/rules/workspace.md).

Ces règles reprennent les **invariants non négociables** du workflow Homelab — elles ne peuvent pas être affaiblies par une couche inférieure ni par un override :

## Gouvernance et validation

- **RULE-GL-001** — Validation humaine granulaire avant toute action à impact (dépôt de fichiers dans les répertoires de travail, déclenchement de flux Kestra) — NON négociable.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-002** — Chaque décision structurante est tracée dans un ADR ; aucune décision acceptée sans validation humaine.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-003** — La piste d'audit vit sur l'issue ; on ajoute des commentaires, on n'écrase jamais l'historique.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-004** — Un seul traitement en cours par artefact (verrou `active_step`) ; toute tentative de traitement concurrent est mise en file, consignée sur l'issue, sans question.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03

## Sécurité / Hardening

- **RULE-GL-005** — Aucun secret en clair dans un livrable (docker-compose, Terraform, config). Utiliser systématiquement `_FILE` ou Docker secrets.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-006** — Jamais `${SNI}` dans un fichier Terraform livré — interpolation locale interdite dans les livrables.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-007** — Terraform ne déploie JAMAIS : `terraform init`, `apply`, `destroy` sont interdits. Seul le `.tfvars` est livré.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03

## Conventions Docker/Swarm

- **RULE-GL-008** — Tout docker-compose Swarm doit inclure une section `deploy` avec contraintes de placement et ressources.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-009** — Les réseaux doivent être déclarés `external: true` pour les réseaux partagés (ex. `traefik-public`).
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03

## Invariants de blocage

- **RULE-GL-014** — Halt d'impact de version : un signal ou une abstention `abstention_laya:rupture_declaree` bloque l'issue ; seule une acceptation formelle humaine dédiée (auteur humain, version et enjeu nommés) la débloque. Laya, un agent, un script ou une règle apprise ne lèvent jamais un blocage — NON négociable.
  - _portée_ : global · _origine_ : HOM-369 · _ajoutée le_ : 2026-12-12

## Règles métier Homelab

- **RULE-GL-010** — Garde-fous n8n : le Tech Lead n'exécute aucune tâche n8n et ne lit ni n'analyse aucun contenu n8n ; la demande suit le flux standard sous un scope `n8n-ecriture` ou `n8n-lecture`.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03 · _modifiée le_ : 2026-12-13
- **RULE-GL-011** — Sélection automatique du type d'authentification : `oidc` (OIDC ou OAuth 2.0 de connexion, hors édition payante), sinon `forwardauth` si l'auth locale est désactivable, sinon `local` ; défaut `forwardauth` ; `saml`, `ldap` et doute → humain. Source unique : contrat D5.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03
- **RULE-GL-012** — Règle préalable universelle de documentation officielle : avant toute modification, la documentation officielle du composant est consultée et le lien est consigné sur l'issue.
  - _portée_ : global · _origine_ : socle Homelab · _ajoutée le_ : 2026-09-03

## Conventions déploiement Kestra

- **RULE-GL-013** — Déploiement d'une stack Docker Swarm via le flux Kestra (`deploy_stack` / `configure_service`) : les inputs MCP `middleware` et `service_url` sont laissés à leur valeur par défaut et ne sont jamais renseignés ni modifiés. Le routage et le middleware d'authentification sont déjà portés par les labels Traefik du docker-compose (convention `docker-composer`, provider Swarm) ; les repasser en inputs Kestra est redondant et proscrit.
  - _portée_ : global · _origine_ : HOM-269 · _ajoutée le_ : 2026-11-02

> Les nouvelles règles apprises de portée `global` sont ajoutées ci-dessous, après confirmation humaine **et** contrôle sécurité.

## Sécurité / Hardening (règles apprises)

- **RULE-GL-015** — Dans un compose Docker Swarm, ne pas déclarer `security_opt: no-new-privileges` : Swarm l'ignore dans `docker stack deploy`, la déclaration donne une fausse impression de durcissement.
  - _portée_ : global · _origine_ : HOM-478 · _ajoutée le_ : 2026-12-14
