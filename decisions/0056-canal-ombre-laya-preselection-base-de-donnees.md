---
auteurs: Mika (agent), sur demande de Sylvain Goubaud
parties_prenantes: Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-11-21"
supersedes: ""
superseded_by: "0061-preselection-laya-base-de-donnees-obligatoire.md"
---

# Canal ombre Laya — pré-sélection advisory de la base de données (D6)

## Status

Superseded

## Date de création

2026-11-21

## Contexte

[ADR-0055](0055-canal-ombre-laya-preselection-advisory-parallele.md) a cadré le canal ombre Laya pour D5 (authentification). La demande HOM-324 porte aussi sur D6 (base de données) : le stage actif `database-preselection` recommande PostgreSQL si le service le supporte, sinon le moteur externe déclaré, sinon `none` lorsqu'aucun moteur n'est nécessaire. L'analyse HOM-325 a retenu D6 comme meilleur candidat suivant pour une mesure ombre, avec un appel Laya par extrait de documentation plutôt qu'un appel global.

Les deux décisions doivent pouvoir évoluer séparément : leurs contrats, règles et résultats ne partagent pas de cycle de validation.

## Critères de décision

Non consigné à la rédaction.

## Décision

1. **Séparation des répertoires** : les contrats, schémas et documentation sont organisés en `homelab/decisions/<nom-de-la-decision>/` (D5 : `auth-preselection/`, D6 : `database-preselection/`). Les scripts (règle, comparaison, tests) sont dans `homelab/scripts/decisions/<nom-de-la-decision>/`. Le registre des ADR numérotés à la racine `decisions/` reste inchangé dans son format.
2. **Nouveau stage de Phase 0** `database-preselection-shadow`, enregistré dans `homelab/common/conductor.md`. Il s'exécute **en parallèle** de `database-preselection`, avec les mêmes entrées (`detection_stack_existante_vs_nouvelle`, `lien_documentation_officielle`) et la même dépendance `deployment-target-preselection` — donc sans créer de chaîne sérielle.
3. **Canal advisory** : il produit `database_type_preselectionne_shadow` avec `livrable: false`, consigné dans un commentaire d'issue séparé préfixé `[CANAL OMBRE D6 — ADVISORY]`, avec le verdict Keep / Modify / Redo. Aucune écriture dans `database_service_preselectionne`, `preselection.json` ou `.a-valider/`.
4. **Aucun effet de bord** : `sensors: []`, `human_gate: none`, aucun message A2A, aucun gate, aucune modification des fiches actives à l'exécution.
5. **Règle mesurée = règle active** : le contrat D6 v1 pose cinq questions ordonnées (PostgreSQL, MySQL, MariaDB, MongoDB, stockage intégré) et reproduit la chaîne de priorité du stage `database-preselection`. Contrairement à D5, il n'y a pas de déviation expérimentale. Un doute, un contrat dérivé ou un service indisponible donnent `humain` / `review` : **aucun défaut implicite** (`none` n'est renvoyé que si un stockage intégré est effectivement annoncé).
6. **Promotion exclue** : toute modification de la règle active passerait par un ADR dédié et un gate humain.

## Conséquences

### Positives

- **POS-001** : D6 est mesuré dans les conditions réelles du workflow, sans toucher au chemin actif ; l'organisation en répertoires séparés permet de faire évoluer D5 et D6 sans interférence.
- **POS-002** : **Invariant préservé** : la règle de `database-preselection` reste la source de vérité ; RULE-GL-011 et l'ADR-0024 restent la règle active pour l'authentification.

### Négatives

- **NEG-001** : deux pré-sélections de base de données coexistent sur l'issue pendant la phase de test ; le Tech Lead ne présente jamais la valeur ombre au gate humain. Le test réel D6 n'est pas encore branché : il nécessite un extrait de la documentation de stockage de la stack visée.

## Alternatives étudiées

Sans Object

Non consigné à la rédaction.

## Notes d'implémentation

Non consigné à la rédaction.

## Historique des amendements

- 2026-12-16 : le lien vers le stage `database-preselection` (fusionné dans `preselection`, Cadrage, [ADR-0072](0072-stage-unique-de-preselection-laya.md) et [ADR-0083](0083-preselections-en-cadrage.md)) vise la fiche actuelle. Sans changement de décision (HOM-508).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `Status` réduit à sa valeur, note d'origine déplacée ci-dessous ; conséquences réparties en `Positives` et `Négatives` avec des puces codées, texte inchangé ; rubriques « Critères de décision », « Alternatives étudiées », « Notes d'implémentation » ajoutées avec la mention « Non consigné à la rédaction ».

  > Statut **Accepted** : demande explicite sur HOM-325 (commentaire du 2026-11-21, « Fait les modif pour D6 […] et modifie (en shadow) le workflow pour ajouter D6 »). Cette décision n'approuve ni la promotion d'une règle, ni la modification de la règle active de pré-sélection de base de données. Aucun secret, aucun sensor bloquant, aucune surface de déploiement.

## Références

- [ADR-0055](0055-canal-ombre-laya-preselection-advisory-parallele.md) — canal ombre D5
- [`README.md`](../homelab/scripts/decisions/README.md) — vue d'ensemble du harnais
- [`preselection.md`](../homelab/common/stages/cadrage/preselection.md) (ex-`database-preselection`) — règle active D6
- HOM-324 (décisions D1–D7) et HOM-325 (évaluation Laya)
