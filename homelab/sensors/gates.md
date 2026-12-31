# Verification gates Homelab — contrôle de traçabilité aux frontières de phases

Manifeste déclaratif des **verification gates** du workflow Homelab, référencés par le triptyque `homelab/common/` (source unique — voir `conductor.md`, « Verification gates aux frontières de phases ») et exécutés aux **frontières de phases** par le **Tech Lead Homelab**. **Advisory** : produit un « Rapport de vérification » sur l'issue, **ne bloque jamais** la validation humaine granulaire (sauf exception ci-dessous).

Ce manifeste est déclaratif, avec des **frontières et artefacts spécifiques au Homelab** (documentation officielle, paramètres requis, livrables `.tfvars` + compose, vérification QA (Analyste QA)).

À chaque **frontière de phase**, en amont de la validation humaine, trois contrôles déterministes :

1. **`artefacts-presents`** — les artefacts requis en sortie de phase existent.
2. **`liaison-tracabilite`** — chaque paramètre / décision retenu est relié à la demande, aux paramètres collectés ou à un ADR ; chaque décision structurante est tracée en ADR.
3. **`absence-orphelin`** — aucun livrable (compose, `.tfvars`) ni décision n'est déconnecté (sans paramètre amont ni référence).

## Conditions d'un artefact

Un artefact peut être requis seulement sous une condition, quand le scope n'est pas connu ou ne suffit pas.

- Bloc `conditional_on` de la frontière : une entrée par artefact, une clé par dimension, la liste des valeurs qui le rendent requis.
- Dimensions : `domaine`, `cible` et `autorisation`. Toute autre clé est refusée par `sensor.py`.
  - `domaine` : `domaine_detecte` (`stack`, `n8n`, `home-assistant`, `ambigu`).
  - `cible` : `cible_retenue` (`docker-swarm`, `proxmox`).
  - `autorisation` : réponse « oui » de l'humain à une décision de `human-granular-validation`. `vault` : écriture des clés Vault (décision 3). `kestra` : intention de déployer (décision 4 ; parcours version, Docker Swarm : `intention_deploiement` de `version-update-approval` ; Proxmox sur ce parcours : mise à jour manuelle, sans `kestra`). Aucun « oui » : `aucune`.
- Le gate se lance avec `--condition <dimension>=<valeur>`, répétable, y compris pour une même dimension (`autorisation=vault` et `autorisation=kestra`).
- Artefact requis dès qu'une valeur fournie figure dans sa liste. Aucune valeur dans la liste : artefact sans objet, jamais un écart.
- Dimension non fournie : l'artefact reste requis, jamais masqué (même règle que le scope).
- La condition d'un artefact reprend la condition d'exécution de son stage producteur.

## Nature advisory et exception bloquante par scope

Les gates sont **advisory par défaut** : ils signalent un écart sans bloquer.

**Exceptions bloquantes** sur scope `new-stack` / `infra-terraform` :

- Frontière `phase1-sortie` : l'absence de `cible_retenue` (cible arbitrée au gate léger, ou déduite et consignée) est un **écart bloquant**. Le scope n'est pas connu à `phase0-sortie` : la cible y reste advisory.
- Frontière `phase3-phase4` : l'artefact `livrable_tfvars` est **requis sans condition**.
  - Son absence est un **écart bloquant** : l'avancée s'arrête jusqu'à correction ou levée humaine explicite tracée.
  - Ce durcissement reflète le caractère non abaissable du livrable Terraform sur ces scopes (voir `new-stack.md` et `terraform-configuration.md`) et la sévérité bloquante du sensor `terraform-no-sni` sur `new-stack`.

Un gate **ne remplace pas** la validation humaine granulaire ni le contrôle QA (SG-3).

## Frontières et artefacts requis

Chaque frontière de sortie n'exige que les **produits de sa phase** : aucun artefact d'une autre phase. Rôles : Initialisation observe, Idéation décide du QUOI, Cadrage décide du COMMENT. La frontière `phase3-phase4` est inchangée. `phase4-phase5` (Validation → Déploiement) exige les autorisations produites par la Validation ; `phase5-cloture` exige les produits des actions réelles.

Chaque artefact porte le nom d'un `produces` et son stage producteur dans `source_stages` : un écart indique le stage où revenir. Un artefact en `conditional_on_scope` n'est requis que sur les scopes listés (ceux du stage producteur) ; ailleurs il est sans objet.

> Adossé aux **6 phases** du workflow Homelab (Phase 0 - Initialisation / Phase 1 - Idéation / Phase 2 - Cadrage / Phase 3 - Production / Phase 4 - Validation / Phase 5 - Déploiement).

```yaml
type: verification-gates
nature: advisory
boundaries:
  - id: phase0-sortie
    frontiere: "Sortie de la Phase 0 (Initialisation) : observer, verrouiller, journaliser"
    artefacts_requis:                      # produits de l'Initialisation uniquement ; scope inconnu à cette frontière : conditions de domaine (`conditional_on`)
      - demande_brute_consignee            # entrée brute consignée au journal d'audit
      - labels_poses                       # label Homelab
      - domaine_detecte                    # stack, n8n, home-assistant ou ambigu
      - detection_stack_existante_vs_nouvelle  # constat d'existence (domaine stack)
      - verrou_stack_pose                  # verrou posé, en file ou non posé (stack non identifiée), consigné
    source_stages:
      demande_brute_consignee: labels-audit-init
      labels_poses: labels-audit-init
      domaine_detecte: stack-detection
      detection_stack_existante_vs_nouvelle: stack-detection
      verrou_stack_pose: concurrency-lock-read
    checks: [artefacts-presents]
    conditional_on:                        # domaine = `domaine_detecte` ; lancer le gate avec `--condition domaine=<valeur>`
      - artifact: detection_stack_existante_vs_nouvelle
        domaine: [stack]
      - artifact: verrou_stack_pose
        domaine: [stack, ambigu]
    sensors: [workspace-resolved, stack-detection, domain-detection]  # faits d'environnement ; workspace-resolved bloquant (prérequis absent = issue bloquée)
    # le scope n'est pas connu à cette frontière : l'exigence bloquante de la cible est portée par phase1-sortie (cible_retenue)
    # la documentation officielle et les cibles disponibles suivent le triage de domaine : phase1-sortie

  - id: phase1-sortie
    frontiere: "Sortie de la Phase 1 (Idéation) : le QUOI"
    artefacts_requis:                      # produits de l'Idéation uniquement
      - intention_capturee                 # intention de la demande
      - scope_propose                      # scope détecté (homelab/scopes/)
      - axes_proposes                      # axes Depth / vérification
      - decision_quoi_tracee               # gate léger accepté (intention_perimetre_approuves, scope_confirme) OU, gate non posté, elements_deduits_ideation consignés — jamais engagé en silence ; scope `service-version-update` : voir phase1-sortie-version-update
      - cible_retenue                      # arbitrage_swarm_proxmox (gate posté) OU cible déduite dans elements_deduits_ideation — bloquant sur new-stack / infra-terraform
      - lien_documentation_officielle      # lien ou absence consignée (domaine stack, après le triage) ; artefact requis PROPRE au Homelab
      - cibles_disponibles                 # Docker / Proxmox consignés (domaine stack)
      - documentation_flux_n8n             # existence et documentation du flux (scopes n8n)
      - documentation_home_assistant       # existence et documentation de l'élément (scopes Home Assistant)
    source_stages:
      intention_capturee: intent-capture
      scope_propose: scope-detection
      axes_proposes: scope-detection
      decision_quoi_tracee: intent-scope-approval
      cible_retenue: intent-scope-approval
      lien_documentation_officielle: official-documentation
      cibles_disponibles: deployment-target-preselection
      documentation_flux_n8n: n8n-documentation
      documentation_home_assistant: home-assistant-documentation
    checks: [artefacts-presents]
    sensors: [version-impact-acceptance]  # acceptation d'un halt de version, bloquante, aussi après report vers security-patch
    blocking_on_scope:
      - artifact: cible_retenue
        scopes: [new-stack, infra-terraform]
    conditional_on_scope:                  # scopes du stage producteur
      - artifact: intention_capturee
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
      - artifact: scope_propose
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
      - artifact: axes_proposes
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
      - artifact: decision_quoi_tracee
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
      - artifact: cible_retenue
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: lien_documentation_officielle
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
      - artifact: cibles_disponibles
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
      - artifact: documentation_flux_n8n
        scopes: [n8n-ecriture, n8n-lecture]
      - artifact: documentation_home_assistant
        scopes: [home-assistant-ecriture, home-assistant-lecture]

  - id: phase1-sortie-version-update
    frontiere: "Sortie de la Phase 1 (Idéation), scope service-version-update : analyse d'impact de version"
    artefacts_requis:
      - analyse_impact_version             # analyse consignée
    source_stages:
      analyse_impact_version: version-impact-analysis
    checks: [artefacts-presents]
    conditional_on_scope:
      - artifact: analyse_impact_version
        scopes: [service-version-update]
    sensors: [version-impact-checks, version-impact-acceptance]  # acceptation bloquante, tous scopes : halt levé par l'humain seul, avant tout report vers security-patch ; s'ajoute à phase1-sortie

  - id: phase2-sortie
    frontiere: "Sortie de la Phase 2 (Cadrage) : le COMMENT, contrat de la Production"
    artefacts_requis:                      # produits du Cadrage uniquement
      - preselections                      # preselection.json
      - parametres_requis_complets         # tous les paramètres requis renseignés (${stack_name}, ${traefik_network}, …)
      - auth_type_fige_ou_reporte          # choisi automatiquement ou arbitré par l'humain
      - adr_service                        # ADR de service validée (`Accepted` ou `Rejected`), sinon attestation « sans objet : aucune ADR de service »
    source_stages:
      preselections: preselection
      parametres_requis_complets: required-parameters-collection
      auth_type_fige_ou_reporte: required-parameters-collection
      adr_service: service-adr
    checks: [artefacts-presents, liaison-tracabilite]
    conditional_on_scope:                  # scopes du stage producteur
      - artifact: adr_service
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: preselections
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: parametres_requis_complets
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: auth_type_fige_ou_reporte
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
    sensors: [preselection-complete, required-parameters]  # preselection.json puis parametres.json complets et valides — bloquants sur new-stack / infra-terraform
    # note : le lien de documentation officielle est un artefact requis PROPRE au Homelab (phase1-sortie)

  - id: phase3-phase4
    frontiere: "Phase 3 → Phase 4 (Production → Validation)"
    artefacts_requis:
      - livrable_tfvars                    # config Terraform .tfvars — produit en parallèle du compose — bloquant sur new-stack / infra-terraform (voir blocking_on_scope)
      - livrable_compose                   # docker-compose téléchargeable (produit en parallèle du Terraform)
      - rapport_qa                         # vérification QA (Analyste QA) rendue et contrôlée — compose et / ou Terraform selon la voie suivie
      - controle_qualite_central_go        # aiguillage GO du Tech Lead
      - controle_securite_posture          # jugement de posture de l'Architecte de sécurité Homelab, produit AVANT la Validation
      - proposition_n8n                    # proposition de l'Expert n8n : modifications, diagramme et appels (écriture) ou rapport d'analyse (lecture)
      - proposition_home_assistant         # proposition de l'Expert Home Assistant : modifications, diagramme et appels (écriture) ou rapport d'analyse (lecture)
    source_stages:
      livrable_tfvars: terraform-configuration
      livrable_compose: docker-compose-creation
      rapport_qa: quality-assurance
      controle_qualite_central_go: central-quality-control
      controle_securite_posture: security-delegation
      proposition_n8n: n8n-produce
      proposition_home_assistant: home-assistant-produce
    checks: [artefacts-presents, liaison-tracabilite, absence-orphelin]
    conditional_on:                        # cible = `cible_retenue` ; lancer le gate avec `--condition cible=<valeur>`
      - artifact: livrable_compose         # stack Docker (Swarm) seulement : sans objet sur une cible Proxmox
        cible: [docker-swarm]
    blocking_on_scope:                     # écart bloquant (non advisory) pour ces couples artefact × scope
      - artifact: livrable_tfvars
        scopes: [new-stack, infra-terraform]
      - artifact: controle_securite_posture  # revue sécurité AVANT la revue humaine — `security-delegation` est ALWAYS sur ces scopes
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
    conditional_on_scope:                  # scopes du stage producteur
      - artifact: livrable_tfvars
        scopes: [stack-update, new-stack, security-patch, infra-terraform]
      - artifact: livrable_compose
        scopes: [stack-update, new-stack, config-change, security-patch]
      - artifact: rapport_qa
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: controle_qualite_central_go
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: controle_securite_posture
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: proposition_n8n
        scopes: [n8n-ecriture, n8n-lecture]
      - artifact: proposition_home_assistant
        scopes: [home-assistant-ecriture, home-assistant-lecture]
    sensors: [version-livrables]           # aucun sensor relancé au gate : versions.json (sha256 des livrables + verdicts par sha256) — propriétaires : governance-security.md « Un contrôle, un propriétaire » — bloquant sur new-stack / infra-terraform

  - id: phase4-phase5
    frontiere: "Phase 4 → Phase 5 (Validation → Déploiement)"
    artefacts_requis:
      - validation_humaine_explicite       # chaque élément validé séparément
      - autorisation_depot                 # autorisation du dépôt
      - autorisation_ecriture_vault        # autorisation de l'écriture des clés Vault
      - autorisation_ecriture_version      # autorisation de l'écriture de la clé de version (parcours version)
      - autorisation_appels_n8n            # appels n8n retenus avec leurs annulations et empreinte sha256 (voie n8n-ecriture)
      - autorisation_appels_home_assistant # appels Home Assistant retenus avec leurs annulations et empreinte sha256 (voie home-assistant-ecriture)
    source_stages:
      validation_humaine_explicite: human-granular-validation
      autorisation_depot: human-granular-validation
      autorisation_ecriture_vault: human-granular-validation
      autorisation_ecriture_version: version-update-approval
      autorisation_appels_n8n: human-granular-validation
      autorisation_appels_home_assistant: human-granular-validation
    checks: [artefacts-presents]
    conditional_on:                        # `--condition autorisation=<valeur>` pour chaque « oui » ; `aucune` si aucun « oui »
      - artifact: autorisation_ecriture_vault
        autorisation: [vault]
    conditional_on_scope:                  # scopes du stage producteur
      - artifact: validation_humaine_explicite
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n-ecriture, home-assistant-ecriture]
      - artifact: autorisation_depot
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: autorisation_ecriture_vault
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: autorisation_ecriture_version
        scopes: [service-version-update]
      - artifact: autorisation_appels_n8n
        scopes: [n8n-ecriture]
      - artifact: autorisation_appels_home_assistant
        scopes: [home-assistant-ecriture]

  - id: phase5-cloture
    frontiere: "Phase 5 → Clôture (Déploiement → issue terminée)"
    artefacts_requis:                      # produits de la voie suivie (standard, version, n8n-ecriture, home-assistant-ecriture)
      - depot_fichiers_confirme            # chemins confirmés + fichiers vérifiés (voie standard)
      - cles_vault_ecrites                 # écriture des clés Vault tracée (voie standard)
      - cle_version_ecrite                 # écriture de la clé de version tracée, stack Docker (voie standard)
      - version_ecrite_vault               # statut de la clé de version tracé, `non écrite` comprise (voie version)
      - deploiement_kestra_si_demande      # conditionnel, sur « oui » explicite (voies standard et version)
      - controle_post_deploiement          # rapport du contrôle en lecture seule (voies standard et version)
      - flux_n8n_applique                  # voie n8n-ecriture (appels exécutés, ou issue bloquée)
      - modification_home_assistant_appliquee  # voie home-assistant-ecriture (appels exécutés, ou issue bloquée)
    source_stages:
      depot_fichiers_confirme: file-deposit
      cles_vault_ecrites: vault-keys-write
      cle_version_ecrite: version-key-write
      version_ecrite_vault: version-update-application
      deploiement_kestra_si_demande: kestra-deployment
      controle_post_deploiement: post-deployment-check
      flux_n8n_applique: n8n-application
      modification_home_assistant_appliquee: home-assistant-application
    livrables_deposes: true                # postérieure au dépôt : `--dir` inclut le compose et les `.tfvars` déposés de la stack
    checks: [artefacts-presents]
    conditional_on:                        # mêmes valeurs `autorisation` qu'à phase4-phase5
      - artifact: cles_vault_ecrites
        autorisation: [vault]
      - artifact: deploiement_kestra_si_demande
        autorisation: [kestra]
      - artifact: cle_version_ecrite       # stack Docker (Swarm) seulement : sans objet sur une cible Proxmox
        cible: [docker-swarm]
    conditional_on_scope:                  # scopes du stage producteur
      - artifact: depot_fichiers_confirme
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: cles_vault_ecrites
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
      - artifact: cle_version_ecrite
        scopes: [stack-update, new-stack, config-change, security-patch]
      - artifact: version_ecrite_vault
        scopes: [service-version-update]
      - artifact: deploiement_kestra_si_demande
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
      - artifact: controle_post_deploiement
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
      - artifact: flux_n8n_applique
        scopes: [n8n-ecriture]
      - artifact: modification_home_assistant_appliquee
        scopes: [home-assistant-ecriture]
    sensors: [vault-secret-exists]         # actif, existence seule, jamais la valeur — trace seule : le blocage des valeurs vit dans kestra-deployment Step 2 et closure Step 1.1
```

## Contrôle des valeurs provisoires

Le **contrôle des valeurs provisoires**, (sensor `vault-placeholder-absent`), n'est porté par aucun gate de phase : il vit dans le stage [`kestra-deployment`](../common/stages/deploiement/kestra-deployment.md) Step 2 (bloquant, avant l'appel au flux, rejoué avant le lancement) et, en trace finale, dans [`closure`](../common/stages/deploiement/closure.md) Step 1.1. Le gate `phase5-cloture` ne conserve que la trace d'existence (`vault-secret-exists`).

## En cas d'écart

- Advisory (cas général) : le Tech Lead Homelab **ne bloque pas** ; il **signale l'écart** dans le « Rapport de vérification » et **propose de revenir corriger** avant de présenter le contenu à l'humain.
- Bloquant : un `livrable_tfvars` manquant sur `new-stack` / `infra-terraform` (voir `blocking_on_scope`) **arrête l'avancée** jusqu'à correction ou levée humaine explicite tracée.
- Bloquant : `controle_securite_posture` manquant sur `stack-update` / `new-stack` / `config-change` / `security-patch` / `infra-terraform` **arrête l'avancée** : pas de passage en revue humaine sans revue sécurité close.
- Bloquant : `cible_retenue` manquante sur `new-stack` / `infra-terraform` **arrête l'avancée** jusqu'à correction ou levée humaine explicite tracée.
- L'humain reste seul décideur : demander la correction, ou valider en connaissance de cause en actant l'écart sur l'issue.
- Le gate automatique ne remplace, n'abaisse ni ne court-circuite jamais la validation humaine granulaire, le contrôle QA systématique ni les garde-fous absolus (invariants non négociables — SG-3).

## Rapport de gate (piste d'audit)

Posté en commentaire sur l'issue, avant la validation humaine. Verdicts : `✅` conforme · `⚠️` écart · `⛔` indisponible (non exécuté / en erreur / hors périmètre — **jamais lu comme conforme**, SG-2). Le rapport porte sa **source** (manifeste + commit) pour être non répudiable (SG-5).

```
Rapport de vérification — <frontière>   (source : homelab/sensors/gates.md @ <commit>)
- artefacts-presents : ✅ | ⚠️ <artefact manquant> | ⛔ <indisponible>
- liaison-tracabilite : ✅ | ⚠️ <paramètre / décision sans amont ni ADR> | ⛔ <indisponible>
- absence-orphelin : ✅ | ⚠️ <livrable / décision orphelin> | ⛔ <indisponible>
- cible_retenue (new-stack / infra-terraform) : ✅ présent | ⛔ MANQUANT (écart bloquant)
- livrable_tfvars (new-stack / infra-terraform) : ✅ présent | ⛔ MANQUANT (écart bloquant) | ⚠️ conditionnel hors scope
- controle_securite_posture : ✅ présent (délégation sécurité réalisée) | ⛔ MANQUANT (écart bloquant sur les 5 scopes de Production)
Sensors de gate :   # une ligne par sensor du champ sensors: de la frontière — aucune omission (SG-2)
- `<sensor-id>` : ✅ conforme | ⚠️ écart | ⛔ indisponible — <fait vérifié ou motif>
```

> **Sensors de gate — non contournables.**
>
> - La ligne `Sensors de gate` reprend **chaque** id du champ `sensors:` de la frontière franchie (ex. `version-livrables` à `phase3-phase4` ; `vault-secret-exists` à `phase5-cloture`).
> - Un sensor déclaré non exécuté est `⛔ indisponible`, **jamais omis ni lu comme conforme** (SG-2).
> - Cette ligne montre, au gate, que chaque sensor de gate a été vérifié. C'est le pendant, côté frontière de phase, du rapport de sensor à l'écriture (`protocols/stage-protocol.md` § 4).
