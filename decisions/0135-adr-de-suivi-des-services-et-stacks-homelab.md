---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-22"
supersedes: ""
superseded_by: ""
---

# ADR de suivi des services et stacks : une ADR par demande d'ajout ou de retrait

## Status

Accepted

## Date de création

2026-12-22

## Contexte

- **Problème** : aucune trace ne relie une demande d'ajout ou de retrait d'un service ou d'une stack à une décision. Les raisons d'un refus et d'un remplacement se perdent.
- **Technique** : le répertoire d'architecture du Homelab (`architecture/decisions/<domaine>/<service>/`) contient des ADR de gabarit court, sans statut `Rejected`, avec des remplacements notés en texte libre sans lien retour.
- **Technique** : le workflow `homelab` n'a aucun stage qui produit une ADR. Les phases ont un rôle unique : l'Idéation décide le QUOI, le Cadrage le COMMENT ([ADR-0078](0078-roles-de-phase-observer-quoi-comment.md)).
- **Technique** : le workflow `homelab` n'a pas de parcours de retrait. Un retrait est une demande traitée par les scopes existants.
- **Métier** : conserver pourquoi un service a été refusé, remplacé ou retiré, et comparer un nouveau service aux services en place avant de décider.
- **Organisation / humain** : les agents du Homelab écrivent déjà dans le répertoire de travail `gaston`. Le choix d'ajouter ou de retirer un service reste une décision humaine.
- **Tension** : traçabilité complète de chaque demande ⇄ un gate de plus sur le flux d'une nouvelle stack.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque ajout, retrait et refus est tracé, et chaque remplacement est lié dans les deux sens | must (3) |
| CRI-002 | Le rôle de chaque phase est respecté (QUOI en Idéation, COMMENT en Cadrage) | must (3) |
| CRI-003 | Le workflow `homelab` ne dépend pas d'un autre workflow, et la skill partagée de rédaction d'ADR reste inchangée | must (3) |
| CRI-004 | Coût de mise en œuvre limité | should (2) |

## Décision

Toute demande d'ajout ou de retrait d'un service ou d'une stack produit une ADR, rédigée selon le modèle standard et validée par l'humain **en Idéation**, avant tout paramétrage. Le stage `service-adr` conduit cette ADR.

1. **Déclenchement** : `intent-capture` produit `type_demande_service` (ajout, retrait ou aucun). Le stage s'exécute quand le type est ajout ou retrait. Le parcours `service-version-update` en est exclu.
2. **Rédaction** : le Tech Lead Homelab rédige l'ADR en `Proposed` avec la skill `create-architecture-decision-record`, non modifiée. Chemin : `<répertoire d'architecture>/<domaine>/<service>/NNNN-slug.md`, numéro unique dans le dossier du service, auteur par défaut Sylvain Goubaud.
3. **Remplacement** : le stage cherche d'abord dans les ADR `Accepted` non remplacées, du même domaine puis des autres, un service que le candidat remplacerait, ou qui remplacerait le service retiré.
   - Candidat trouvé : pour / contre du remplacement dans `Critères de décision` et `Alternatives étudiées`, avec une recommandation.
   - Aucun candidat : constat « aucun service comparable » dans `Alternatives étudiées`.
4. **Revues** : deux revues distinctes de l'auteur, l'une après l'autre, sans gate. Cohérence : Analyste QA. Sécurité : Architecte de sécurité Homelab. Leurs notes sont reportées en `IMP-NNN`.
5. **Gate** : validation granulaire humaine, une ligne par choix. Keep : `Accepted`. Refus : `Rejected` ; l'ADR est conservée avec ses raisons, aucune production ni déploiement, la demande s'arrête avant le Cadrage.
6. **Statuts** : `Proposed`, `Accepted`, `Rejected`, `Superseded`, `Deprecated`. L'inventaire des services en place est l'ensemble des ADR `Accepted` non remplacées.
7. **Remplacement effectif** : l'ADR du nouveau service porte `supersedes` vers l'ancienne. L'ancienne passe `Superseded` avec `superseded_by` à la clôture, une fois le retrait exécuté. Un retrait sans remplaçant a sa propre ADR.
8. **Contrôle** : un sensor `homelab` vérifie les sections requises, le statut unique en anglais, l'unicité du numéro par dossier de service et la réciprocité `supersedes` / `superseded_by`. Il ne contrôle que les ADR créées par ce stage.

Hors décision : la mise en conformité des ADR existantes (tâche séparée) et le parcours technique de retrait (tâche séparée).

## Conséquences

### Positives

- **POS-001** : chaque ajout, retrait ou refus laisse une trace datée, avec ses raisons.
- **POS-002** : le choix d'un service se fait face aux services déjà en place, pour / contre à l'appui.
- **POS-003** : un remplacement se lit dans les deux ADR concernées.
- **POS-004** : l'inventaire des services se déduit des statuts d'ADR.

### Négatives

- **NEG-001** : un stage et un gate de plus sur le flux d'une nouvelle stack.
  - Mitigation : le gate n'existe que si une ADR est requise.
- **NEG-002** : un sensor et son script `homelab` à maintenir.
  - Mitigation : périmètre limité aux sections, au statut, au numéro et aux liens.
- **NEG-003** : le répertoire d'architecture est dans un autre dépôt git.
  - Mitigation : écriture sur branche dédiée, aucun commit sans accord de livraison.
- **NEG-004** : la skill de rédaction cite le répertoire `decisions/` et un sensor d'un autre workflow.
  - Mitigation : le stage fixe le chemin et le sensor à employer.
- **NEG-005** : les ADR existantes restent hors modèle jusqu'à leur mise en conformité.

## Alternatives étudiées

### ALT-001 - Stage en Cadrage

Placer le stage en tête du Cadrage, avant la présélection.

**Raison du rejet** : choisir d'ajouter ou de retirer un service est une décision de QUOI ; le Cadrage décide le COMMENT.

### ALT-002 - Scope `stack-removal` dans ce changement

Créer le scope et son parcours de retrait avec l'ADR.

**Raison du rejet** : le scope exige un parcours de retrait inexistant (compose, `.tfvars`, Vault, Traefik, Swarm, supervision, Kestra) et l'ajout du scope à une vingtaine de stages. Traité séparément.

### ALT-003 - Modifier la skill de rédaction d'ADR

Rendre le chemin, la numérotation et le sensor paramétrables dans la skill.

**Raison du rejet** : la skill est partagée avec des projets sans ces conventions ; la fiche de stage porte les paramètres du Homelab.

### ALT-004 - Statu quo

Conserver des ADR rédigées à la main, sans stage.

**Raison du rejet** : aucune obligation ni contrôle ; les refus et les remplacements ne sont pas tracés de façon fiable.

Comparaison (référence : la décision retenue, notes −1 / 0 / +1 multipliées par le poids) :

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 | ALT-004 |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 | 0 | −3 |
| CRI-002 | 3 | 0 | −3 | 0 | 0 | 0 |
| CRI-003 | 3 | 0 | 0 | 0 | −3 | 0 |
| CRI-004 | 2 | 0 | 0 | −2 | 0 | +2 |
| **Total** | | **0** | **−3** | **−2** | **−3** | **−1** |

## Notes d'implémentation

- **IMP-001** : créer `homelab/common/stages/ideation/service-adr.md` (après `intent-scope-approval`, gate granulaire, mode mob, reviewers Analyste QA puis Architecte de sécurité), déclenché par `type_demande_service`.
- **IMP-002** : `intent-capture` produit `type_demande_service` ; `preselection` et `required-parameters-collection` requièrent `service-adr` ; la frontière de sortie de l'Idéation attend `adr_service`.
- **IMP-003** : `closure` passe l'ancienne ADR à `Superseded` avec `superseded_by` après un retrait effectif.
- **IMP-004** : sensor `adr-service-sections` et son script dans `homelab/scripts/`, avec tests.
- **IMP-005** : fiches de l'Analyste QA et de l'Architecte de sécurité : consigne de revue d'ADR. `new-stack`, `conductor.md` et les README des scopes et des agents mis à jour.
- **IMP-006** : mécanisme de plateforme éventuel confiné à `plateforme.md`.
- **IMP-007** : critère de réussite : `workflow_check.py homelab`, `stage_lint.py`, `validate_agents.py` et `adr_index.py check` sans erreur.

## Historique des amendements

- 2026-12-22 — IMP-001 : le stage est en mode `pipeline` (et non `mob`), car les deux revues se font l'une après l'autre. Le gate granulaire, au-dessus du plafond de l'Idéation, est déclaré en exception de plafond dans la configuration du contrôle des fiches.
- 2026-12-22 — NEG-003 : l'ADR est écrite dans le répertoire d'architecture sans commit ; la branche dédiée et le commit sont demandés à l'humain, jamais effectués par le stage. Un refus laisse l'issue bloquée jusqu'au commit de l'ADR ou au renoncement explicite de l'humain.
- 2026-12-22 — Décision 8 : le contrôle ajoute l'emplacement sous `architecture/decisions/<domaine>/<service>/` et l'absence de secret dans l'ADR ; il ne lit pas une cible de remplacement hors de ce répertoire. Toute modification du contenu d'une ADR en cours de validation rejoue les deux revues.
- 2026-12-22 — Décision 7 : aucun parcours ne retire encore un service ; la confirmation que le service remplacé est retiré vient de l'humain, après la clôture, et déclenche seulement alors le passage de l'ancienne ADR à `Superseded`.
- 2026-12-27 — Remplacé en partie par [ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md) : les ADR de service sont contrôlées avec la même règle que toute ADR, et non par un sensor de `homelab` (décision 8, IMP-004).
- `2026-12-27` — Remplacée en partie par [ADR-0155](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) : les réponses à la validation d'une ADR de service et les conditions de son refus.
- `2026-12-28` — Remplacée en partie par [ADR-0157](0157-adr-de-service-apres-les-decisions-de-cadrage.md) : moment de l'ADR (après les paramètres de cadrage) et demandes concernées (points 1 et 5).

## Références

- **REF-001** : [ADR-0078 - Rôles de phase : observer, décider le QUOI, décider le COMMENT](0078-roles-de-phase-observer-quoi-comment.md) — dépend de
- **REF-002** : [ADR-0083 - Pré-sélections en Cadrage](0083-preselections-en-cadrage.md) — dépend de
- **REF-003** : [ADR-0039 - Alignement du flux A2A du scope `new-stack`](0039-alignement-flux-a2a-new-stack-homelab.md) — complète
- **REF-004** : [ADR-0062 - Gate d'ouverture fusionné et réponse « Keep sauf … »](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md) — dépend de
- **REF-005** : [ADR-0107 - Neutralité de plateforme](0107-neutralite-de-plateforme-hors-plateforme-md.md) — dépend de
- **REF-006** : [ADR-0132 - Qualification des relations entre ADR](0132-qualification-des-relations-entre-adr-remplacement-amendement-complement.md) — complète
- **REF-007** : [ADR-0044 - Parcours `service-version-update`](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) — dépend de
- **REF-008** : [ADR Template de Michael Nygard](https://github.com/joelparkerhenderson/architecture-decision-record)
