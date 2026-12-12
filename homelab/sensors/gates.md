# Verification gates Homelab — contrôle de traçabilité aux frontières de phases

Manifeste déclaratif des **verification gates** du workflow Homelab, référencés par le triptyque `homelab/common/` (source unique — voir `conductor.md`, « Verification gates aux frontières de phases ») et exécutés aux **frontières de phases** par le **Tech Lead Homelab**. **Advisory** : produit un « Rapport de vérification » sur l'issue, **ne bloque jamais** la validation humaine granulaire (sauf exception ci-dessous). Vue narrative historique (stub) : `docs/homelab-workflow.md`.

Pendant Homelab de `core/sensors/gates.md` : même forme déclarative, **frontières et artefacts spécifiques au Homelab** (documentation officielle, paramètres requis §2.4, livrables `.tfvars` + compose, vérification QA (Analyste QA), prérequis de déploiement §4.0).

À chaque **frontière de phase**, en amont de la validation humaine, trois contrôles déterministes :

1. **`artefacts-presents`** — les artefacts requis en sortie de phase existent.
2. **`liaison-tracabilite`** — chaque paramètre / décision retenu est relié à la demande, aux paramètres collectés (§2.4) ou à un ADR ; chaque décision structurante est tracée en ADR.
3. **`absence-orphelin`** — aucun livrable (compose, `.tfvars`) ni décision n'est déconnecté (sans paramètre amont ni référence).

## Nature advisory et exception bloquante par scope

Les gates sont **advisory par défaut** : ils signalent un écart sans bloquer.

**Exceptions bloquantes** sur scope `new-stack` / `infra-terraform` :

- Frontière `phase1-phase2` : l'omission de `cibles_disponibles` ou de `arbitrage_swarm_proxmox` est un **écart bloquant**.
- Frontière `phase3-phase4` : l'artefact `livrable_tfvars_present` est **requis sans condition**.
  - Son absence est un **écart bloquant** : l'avancée s'arrête jusqu'à correction ou levée humaine explicite tracée.
  - Ce durcissement reflète le caractère non abaissable du livrable Terraform sur ces scopes (voir `new-stack.md` et `terraform-configuration.md`) et la sévérité bloquante du sensor `terraform-no-sni` sur `new-stack`.

Un gate **ne remplace pas** la validation humaine granulaire ni le contrôle QA (SG-3).

## Frontières et artefacts requis

> Adossé aux **5 phases** du workflow Homelab (Phase 0 - Initialisation / Phase 1 - Idéation / Phase 2 - Cadrage / Phase 3 - Production / Phase 4 - Validation).

```yaml
type: verification-gates
nature: advisory
boundaries:
  - id: entree-phase0
    frontiere: "Demande → Phase 0 (Initialisation)"
    artefacts_requis:
      - demande_brute_consignee            # entrée brute sur l'issue — labels-audit-init, seule consignation
      - label_homelab_pose                 # label Homelab (le label de cible est posé au gate léger)
      - detection_stack                    # stack existante vs nouvelle consignée (§0.1)
      - verrou_concurrence_lu              # active_step lu (§0.2)
      - lien_documentation_officielle      # règle préalable (amorçage, étape 3) — lue une seule fois ; artefact requis PROPRE au Homelab
    checks: [artefacts-presents]

  - id: phase0-phase1
    frontiere: "Phase 0 → Phase 1 (Initialisation → Idéation)"
    artefacts_requis:
      - intention_capturee                 # intention consignée (§1.1)
      - scope_propose                      # scope auto-détecté (§1.2, homelab/scopes/)
    checks: [artefacts-presents]
    sensors: [initial-proposal]            # preselection.json complet avant la proposition initiale — bloquant sur new-stack / infra-terraform

  - id: phase1-phase2
    frontiere: "Phase 1 → Phase 2 (Idéation → Cadrage)"
    artefacts_requis:
      - scope_confirme                     # scope confirmé au gate léger (§1.3)
      - intention_perimetre_approuves      # gate humain léger (§1.3)
      - cibles_disponibles                 # deployment-target-preselection : Docker / Proxmox consignés — bloquant sur new-stack / infra-terraform
      - arbitrage_swarm_proxmox            # cible choisie au gate léger — bloquant sur new-stack / infra-terraform
      - label_cible_pose                   # label Docker Swarm ou Proxmox posé après validation de la cible
    checks: [artefacts-presents]
    blocking_on_scope:
      - artifact: cibles_disponibles
        scopes: [new-stack, infra-terraform]
      - artifact: arbitrage_swarm_proxmox
        scopes: [new-stack, infra-terraform]

  - id: phase2-phase3
    frontiere: "Phase 2 → Phase 3 (Cadrage → Production)"
    artefacts_requis:
      - parametres_requis_complets         # tous les paramètres §2.4 renseignés (${stack_name}, ${traefik_network}, …)
      - auth_type_fige_ou_reporte          # §2.4 : choisi automatiquement ou arbitré par l'humain
    checks: [artefacts-presents, liaison-tracabilite]
    sensors: [required-parameters]         # parametres.json complet et valide — bloquant sur new-stack / infra-terraform
    # note : le lien de documentation officielle est un artefact requis PROPRE au Homelab

  - id: phase3-phase4
    frontiere: "Phase 3 → Phase 4 (Production → Validation)"
    artefacts_requis:
      - livrable_tfvars_present            # config Terraform .tfvars (§3.2) — produit en parallèle du compose — bloquant sur new-stack / infra-terraform (voir blocking_on_scope) ; conditionnel sinon
      - livrable_compose_present           # docker-compose téléchargeable (§3.3, produit en parallèle du Terraform)
      - qa_passe                           # vérification QA (Analyste QA) rendue et contrôlée — Terraform ET compose (§3.4)
      - controle_qualite_central_go        # aiguillage GO du Tech Lead (§3.6)
      - controle_securite_posture          # jugement de posture de l'Architecte de sécurité Homelab (stage security-delegation) — trace la délégation sécurité réalisée AVANT la Validation ; conditionnel : requis dès qu'un livrable touche une surface de sécurité (voir conditional_on_scope)
    checks: [artefacts-presents, liaison-tracabilite, absence-orphelin]
    blocking_on_scope:                     # écart bloquant (non advisory) pour ces couples artefact × scope
      - artifact: livrable_tfvars_present
        scopes: [new-stack, infra-terraform]
      - artifact: controle_securite_posture  # revue sécurité AVANT la revue humaine — toujours une surface de sécurité sur ces scopes
        scopes: [stack-update, new-stack, security-patch, infra-terraform]
    conditional_on_scope:                  # artefact requis sur ces scopes (surface de sécurité) ; sans objet si aucun livrable ne touche la sécurité
      - artifact: controle_securite_posture
        scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
        source_stage: security-delegation  # produit par homelab/common/stages/production/security-delegation.md
    sensors: [version-livrables]           # aucun sensor relancé au gate : versions.json (sha256 des livrables + verdicts par sha256) — propriétaires : governance-security.md « Un contrôle, un propriétaire » — bloquant sur new-stack / infra-terraform
    prerequis_40:                          # prérequis de déploiement anticipés (§4.0)
      - repertoire_travail_defini          # variable [répertoire de travail] définie et non vide
    # l'accès Kestra n'est pas contrôlé ici : prérequis du déploiement (kestra-deployment Step 2)

  - id: version-update-validation
    frontiere: "Initialisation → Phase 4 (scope service-version-update : analyse d'impact → Validation)"
    artefacts_requis:
      - analyse_impact_version             # version-impact-analysis : analyse consignée
    checks: [artefacts-presents]
    sensors: [version-impact-acceptance]   # halt levé par une acceptation formelle dédiée de l'humain — bloquant

  - id: phase4-cloture
    frontiere: "Phase 4 → Clôture (Validation → Done)"
    artefacts_requis:
      - validation_humaine_explicite       # §4.2 — chaque élément validé séparément
      - depot_fichiers_confirme            # §4.3 — chemins confirmés + fichiers vérifiés
      - deploiement_kestra_si_demande      # §4.4 — conditionnel, sur « oui » explicite
    checks: [artefacts-presents]
    sensors: [vault-secret-exists]         # actif, existence seule, jamais la valeur — trace seule : le blocage des valeurs vit dans kestra-deployment Step 2 et closure Step 1
```

## Articulation avec les prérequis §4.0

Le contrôle `phase3-phase4` **anticipe** le prérequis de dépôt du §4.0 (`[répertoire de travail]` défini) : il le vérifie **avant** d'entrer en Phase 4, pour éviter qu'il ne fasse échouer silencieusement le dépôt (§4.3). L'accès Kestra n'est pas anticipé : c'est un prérequis du déploiement, vérifié par le Spécialiste Kestra dans `kestra-deployment`. C'est le pendant automatisé et anticipé du garde-fou §4.0, qui reste par ailleurs le contrôle bloquant de référence exécuté par le Tech Lead en entrée de Phase 4.

Le **contrôle des valeurs provisoires**, (sensor `vault-placeholder-absent`), n'est porté par aucun gate de phase : il vit dans le stage [`kestra-deployment`](../common/stages/validation/kestra-deployment.md) Step 2 (bloquant, avant l'appel au flux, rejoué avant le lancement) et, en trace finale, dans [`closure`](../common/stages/validation/closure.md) Step 1. Le gate `phase4-cloture` ne conserve que la trace d'existence (`vault-secret-exists`).

## En cas d'écart

- Advisory (cas général) : le Tech Lead Homelab **ne bloque pas** ; il **signale l'écart** dans le « Rapport de vérification » et **propose de revenir corriger** avant de présenter le contenu à l'humain.
- Bloquant : un `livrable_tfvars_present` manquant sur `new-stack` / `infra-terraform` (voir `blocking_on_scope`) **arrête l'avancée** jusqu'à correction ou levée humaine explicite tracée.
- Bloquant : `controle_securite_posture` manquant sur `stack-update` / `new-stack` / `security-patch` / `infra-terraform` **arrête l'avancée** : pas de passage en revue humaine sans revue sécurité close.
- Bloquant : `cibles_disponibles` ou `arbitrage_swarm_proxmox` manquant sur `new-stack` / `infra-terraform` **arrête l'avancée** jusqu'à correction ou levée humaine explicite tracée.
- Trace sécurité (`config-change`) : un `controle_securite_posture` manquant sur surface de sécurité est un écart **advisory** ; le Tech Lead le signale et propose de revenir le consigner avant de présenter à l'humain.
- L'humain reste seul décideur : demander la correction, ou valider en connaissance de cause en actant l'écart sur l'issue.
- Le gate automatique ne remplace, n'abaisse ni ne court-circuite jamais la validation humaine granulaire, le contrôle QA systématique ni les garde-fous absolus (invariants non négociables — SG-3).

## Rapport de gate (piste d'audit)

Posté en commentaire sur l'issue, avant la validation humaine. Verdicts : `✅` conforme · `⚠️` écart · `⛔` indisponible (non exécuté / en erreur / hors périmètre — **jamais lu comme conforme**, SG-2). Le rapport porte sa **source** (manifeste + commit) pour être non répudiable (SG-5).

```
Rapport de vérification — <frontière>   (source : homelab/sensors/gates.md @ <commit>)
- artefacts-presents : ✅ | ⚠️ <artefact manquant> | ⛔ <indisponible>
- liaison-tracabilite : ✅ | ⚠️ <paramètre / décision sans amont ni ADR> | ⛔ <indisponible>
- absence-orphelin : ✅ | ⚠️ <livrable / décision orphelin> | ⛔ <indisponible>
- cibles_disponibles (new-stack / infra-terraform) : ✅ présent | ⛔ MANQUANT (écart bloquant)
- arbitrage_swarm_proxmox (new-stack / infra-terraform) : ✅ présent | ⛔ MANQUANT (écart bloquant)
- livrable_tfvars (new-stack / infra-terraform) : ✅ présent | ⛔ MANQUANT (écart bloquant) | ⚠️ conditionnel hors scope
- controle_securite_posture (surface de sécurité) : ✅ présent (délégation sécurité réalisée) | ⛔ MANQUANT (écart bloquant sur stack-update / new-stack / security-patch / infra-terraform) | ⚠️ MANQUANT (config-change, advisory) | ⚠️ sans objet (aucune surface de sécurité)
- prérequis §4.0 (frontière Phase 3 → Phase 4) : ✅ | ⚠️ <[répertoire de travail]> | ⛔ <indisponible>
Sensors de gate :   # une ligne par sensor du champ sensors: de la frontière — aucune omission (SG-2)
- `<sensor-id>` : ✅ conforme | ⚠️ écart | ⛔ indisponible — <fait vérifié ou motif>
```

> **Sensors de gate — non contournables.**
>
> - La ligne `Sensors de gate` reprend **chaque** id du champ `sensors:` de la frontière franchie (ex. `yaml-validity`, `swarm-deploy-section`, `plaintext-secret`, `terraform-no-sni`, `traefik-coherence` à `phase3-phase4` ; `vault-secret-exists` à `phase4-cloture`).
> - Un sensor déclaré non exécuté est `⛔ indisponible`, **jamais omis ni lu comme conforme** (SG-2).
> - Cette ligne montre, au gate, que chaque sensor de gate a été vérifié. C'est le pendant, côté frontière de phase, du rapport de sensor à l'écriture (`protocols/stage-protocol.md` § 4).
