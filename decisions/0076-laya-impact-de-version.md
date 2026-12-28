---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire avant promotion)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Conditions de la mise à jour de version : halt sur rupture annoncée

## Status

Accepted

## Date de création

2026-12-11

## Contexte

- **Problème** : `version-impact-analysis` lit les notes de version pour y trouver rupture, migration, variable d'environnement modifiée ou version non stable. Une rupture non vue passe en production.
- **Contrat** : `version-impact` v4 (`homelab/scripts/decisions/version-impact/`), règle `premier_oui`. Quatre questions, la rupture d'abord : `rupture_declaree` → `rupture`, `version_non_stable`, `migration_requise`, `variable_modifiee`. Aucun signal : `humain`. Laya **ne conclut jamais « aucun impact »**.
- **Sources** : toutes les preuves sont dans le `CHANGELOG` et dans les notes de la `Release` de la **version cible**, lus ensemble. Les notes d'une autre version ne comptent pas.
- **Preuve de rupture** : le terme `breaking change` (ou `breaking changes`, `breaking-change`, mise en forme tolérée : espaces, `*`, `_`, `-`), à la demande du Responsable de la plateforme. `breaking` seul, `removed`, `no longer`, `deprecat` et `incompatib` (v1, trop larges : environ 9 faux « rupture » sur 13) sont retirés.
- **Mesure** (66 notes, 3 dernières versions des dépôts du corpus ; 5 dépôts ont un `CHANGELOG.md`, 10 versions y ont une section) : le terme `breaking change` figure dans 2 notes, deux versions d'un outil PDF, toutes deux de vraies ruptures. Laya répond `rupture` pour l'une et s'abstient pour l'autre, renvoyée à l'humain. Aucun faux « rupture ».
- **Limite connue** : une rupture annoncée par « Breaking: » seul (2 versions d'un outil de sauvegarde dans le corpus) n'est pas retenue par la preuve ; elle reste à la lecture du Tech Lead. Relecture faite par l'agent, sans étiquettes humaines.

## Critères de décision

Non consigné à la rédaction.

## Décision

Accepter `version-impact` v4 et le **déplacer en Initialisation** : un seul stage, [`version-impact-analysis`](../homelab/common/stages/ideation/version-impact-analysis.md), fait le check avant toute idéation (il quitte la phase Idéation décrite par l'[ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md), dont le reste est inchangé). Il s'assure que les conditions sont réunies pour mettre à jour un service existant ; il ne s'applique pas à une nouvelle stack. Ce n'est pas une pré-sélection : aucun paramètre n'est choisi, rien n'est écrit dans `preselection.json`.

- **Skill `laya`** : le stage s'appuie sur les sections de la skill (démarrer, mesurer, consigner, arrêter) sans en recopier les commandes ni écrire de script. Résultat : `analyse_impact_version` (artefact `version_impact_laya`).
- **Halt** : `rupture`, `non_stable`, `migration`, `variable_env`, ou `humain` avec le motif `abstention_laya:rupture_declaree` (le terme figure, Laya doute). L'issue passe en `blocked`, l'analyse est postée, l'humain est alerté (gate `blocage` et notification).
- **Déblocage** : seul l'humain peut débloquer l'issue, par une **acceptation formelle dédiée** (message nommant la version et l'enjeu accepté), tracée sur l'issue. Un commentaire ordinaire, un Keep d'un autre gate ou le silence ne valent pas acceptation. Aucun agent, script ni règle apprise ne lève le halt. L'auteur de l'acceptation est un humain, son message suit le blocage, et chaque enjeu est nommé.
- **Sensor** : `version-impact-acceptance` (bloquant, gate `version-update-validation`) contrôle `analyse-impact-version.json` : acceptation d'auteur de type humain, postérieure au blocage, nommant la version et chaque enjeu relevé.
- **Pas de halt par Laya** : autre `humain` (aucun signal, doute sur un autre signal, échec, service indisponible). Laya ne lève jamais un blocage : le Tech Lead lit toujours les notes. Il cherche d'abord la preuve de rupture par une regex déterministe, sans Laya : service indisponible, échec ou doute ne masquent pas un « breaking change » annoncé. Source introuvable, vide, tronquée ou hors du dépôt du service : halt-and-ask.
- **Revue sécurité** : HOM-379, `NEEDS_CHANGES` appliqué (invariant, échec fermé, sources, acceptation). Le terme de preuve reste `breaking change` ; seule la mise en forme est tolérée (`**Breaking** changes`, espaces, retour à la ligne). Les marqueurs `feat!:` / `fix!:` attendent l'accord du Responsable de la plateforme.

## Conséquences

### Positives

- **POS-001** : un breaking change annoncé bloque l'issue sans attendre une lecture humaine ; aucun faux « rupture » mesuré.
- **POS-002** : un seul stage, vérification avant l'idéation, sans script ni commande dupliquée : la skill `laya` et son journal suffisent.
- **POS-003** : le contrat n'ajoute que des signaux, jamais de levée de blocage.
- **POS-004** : le halt est un invariant non abaissable ([`rules/README.md`](../homelab/rules/README.md), `RULE-GL-014`) : la boucle d'apprentissage ne peut pas l'affaiblir (SEC-1).

### Négatives

- **NEG-001** : une rupture sans le terme `breaking change` (« Breaking: », clé dépréciée) n'est pas détectée par Laya.
- **NEG-002** : échantillon réduit (2 notes), étiquettes humaines absentes.
- **NEG-003** : le halt et l'identité de l'auteur reposent sur le Tech Lead (type d'auteur lu sur l'issue). Garde-fou en aval : le sensor déterministe `version-impact-acceptance` contrôle la cohérence de l'acceptation (auteur de type humain, postérieure au blocage, version et enjeux nommés) ; la Validation (`version-update-application`) ne démarre pas sans lui.

## Notes d'implémentation

- **IMP-001** : stage `version-impact-analysis` déplacé en Initialisation (liens, conductor, scope `service-version-update`, `scopes-and-axes`), contrat `homelab/scripts/decisions/version-impact/`.
- **IMP-002** : tests `test_contracts.py` (D10).

## Alternatives étudiées

### ALT-001 - Lecture seule par le Tech Lead

**Raison du rejet** : la rupture annoncée n'alerte pas automatiquement l'humain.

### ALT-002 - Décision de `laya-preselection`, script dédié ou second stage

**Raison du rejet** : décisions du Responsable de la plateforme : ce n'est pas une pré-sélection, l'analyse et la vérification sont redondantes, et la skill couvre déjà les scripts.

### ALT-003 - Marqueurs `feat!:` et `fix!:` comme preuve de rupture

**Raison du rejet** : décision du Responsable de la plateforme : le terme de preuve reste « breaking change ».

### ALT-004 - Filtrer les négations (« No breaking changes »)

**Raison du rejet** : décision du Responsable de la plateforme. Un faux halt reste dans le sens sûr ; aucun agent ni règle apprise ne filtre la négation.

## Historique des amendements

- 2026-12-16 : les liens vers `version-impact-analysis` visent la fiche actuelle, en Idéation ([ADR-0085](0085-analyse-d-impact-de-version-en-ideation.md)). Le texte décrit le déplacement en Initialisation tel qu'il était décidé. Sans changement de décision (HOM-508).
- 2026-12-27 : l'invariant du halt d'impact de version est dans `homelab/common/protocols/governance-security.md`, § Invariants non contournables. Sans changement de décision (HOM-602).
- 2026-12-27 : remplacement partiel par l'[ADR-0146](0146-controles-deterministes-de-l-analyse-d-impact-de-version.md). La ligne « Sources » qui limite les preuves à la version cible ne s'applique plus : les notes de toutes les versions traversées comptent. Le reste est inchangé.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : rubrique « Critères de décision » ajoutée avec la mention « Non consigné à la rédaction ».

## Références

- **REF-001** : HOM-369, analyse HOM-348
- **REF-002** : [ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md), [ADR-0072](0072-stage-unique-de-preselection-laya.md)
- **REF-003** : [`version-impact-analysis`](../homelab/common/stages/ideation/version-impact-analysis.md), skill `laya`
