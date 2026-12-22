---
name: data-architecture
description: "Architecture de données : modélisation (7 familles de bases, formes normales, ACID), plateformes (Snowflake, Microsoft Fabric, Databricks, SAP, IBM Guardium, Denodo), patrons d'architecture (Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa), règlementations protection des données (Québec, Canada, Europe, USA), aide à la décision (matrice pondérée, TCO), intégrations inter-plateformes. Utiliser pour : conception et choix d'architecture de données, sélection et comparaison de plateformes data, modélisation, analyse de coûts plateformes, conformité réglementation données, traçabilité et sécurisation des données."
metadata:
  agent-created: "true"
---

# Skill — Architecture de données

Connaissances et outils pour concevoir, choisir et guider l'architecture de données : modélisation, plateformes, patrons d'architecture, règlementation, aide à la décision.

## Workflow

- Step 1: Besoin identifié
- Step 2: Fiches nécessaires chargées via la table de routage
- Step 3: Gabarits appliqués (modèle de données, matrice de décision)
- Step 4: Coûts estimés avec `scripts/cout_plateformes.py --plateforme <p>` → code retour 0, estimation TCO et hypothèses affichées (si plateformes comparées)
- Step 5: Conformité règlementaire vérifiée
- Step 6: Recommandation documentée avec renvoi à l'ADR et à la DAS

## Critères de complétion

- [ ] `scripts/cout_plateformes.py` renvoie le code retour 0 pour chaque plateforme en short-list (si plateformes comparées) et sa sortie est citée.
- [ ] Si le scoring est utilisé : `scripts/scoring_plateformes.py` renvoie un classement ou la recommandation `humain`, et `python3 -m unittest` sur `scripts/tests/test_scoring_plateformes.py` n'a aucun échec.
- [ ] Chaque fiche chargée l'a été via la table de routage (liste des fiches citée dans la recommandation).
- [ ] La recommandation renvoie à une ADR (chemin `decisions/NNNN-*.md`) et à la DAS.
- [ ] La conformité règlementaire applicable est nommée dans la recommandation (norme citée).

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Structure (lazy loading)

Charger **à la demande** selon le besoin identifié ; ne pas charger tout le répertoire d'un coup. Le lazy loading est porté par cette table de routage et l'unité « une fiche par sujet » — pas par du front matter YAML par fichier (la spec Agent Skills n'en définit aucun hors `SKILL.md`, où les champs sont fermés).

| Besoin | Fichier(s) à charger |
|--------|----------------------|
| Modélisation d'une base de données | `references/bases-de-donnees.md` (7 familles, formes normales, ACID) + `gabarits/modele-de-donnees.md` |
| Choix d'une plateforme ou comparaison | `references/choix-plateforme.md` (guide de sélection : cas d'usage, simplicité d'intégration, sécurité, pièges, matrice d'intégrations inter-plateformes) puis, seulement pour la plateforme en short-list, `plateformes/<nom>.md` + `scripts/cout_plateformes.py` (calculateur TCO) + `references/aide-a-la-decision.md` + `gabarits/matrice-decision-donnees.md`. Scoring assisté par Laya : `scripts/scoring_plateformes.py` (contrat `scripts/plateformes/scoring-plateformes.questions.json`, skill `laya` en dépendance) |
| Choisir un ou plusieurs patrons à partir d'un besoin | `references/choix-patron.md` (besoin → patron(s), matrice de compatibilité, pièges de combinaison) puis, seulement pour les patrons retenus, `patrons/<nom>.md` |
| Patrons d'architecture de données | `patrons/<nom>.md` (une fiche par patron : Outbox/Inbox, CDC, Event sourcing, CQRS, Medallion, Lambda/Kappa) |
| Implémenter un patron sur une plateforme (complexité, effort, coût) | `references/mapping-patrons-plateformes.md` (tableau patrons × plateformes) puis `patrons/<nom>.md` pour le détail |
| Règlementation protection des données | `references/protection-donnees.md` (Québec, Canada, Europe, USA) |
| Cycle de vie des données (document projet) | Gabarit existant : skill `architecture-solution-gabarits`, fichier `gabarits/10-cycle_vie_donnees.md` (niveau solution — ne pas dupliquer) |

## Plateformes couvertes

Une fiche par plateforme dans `plateformes/` :

- `snowflake.md`
- `microsoft-fabric.md`
- `databricks.md`
- `sap.md` (HANA / Datasphere / BW)
- `ibm-guardium.md` (+ comparaison des solutions similaires : BigID, Collibra, Immuta, Varonis…)
- `denodo.md` (virtualisation ; alternative : Dremio)

Chaque fiche contient : positionnement, modèle de coût natif, intégration multiplateformes, pièges, renvois vers le calculateur de coût (`scripts/cout_plateformes.py`) et les patrons associés. Modèles de prix **datés et sourcés** (mention « à vérifier à la date d'usage »).

## Patrons d'architecture

Une fiche par patron dans `patrons/` :

- `outbox-inbox.md`
- `cdc.md` (Change Data Capture)
- `event-sourcing.md`
- `cqrs.md`
- `medallion.md` (bronze/silver/gold — Databricks, Fabric)
- `lambda-kappa.md`

Chaque fiche contient : définition, quand utiliser / ne pas utiliser, implémentation par plateforme (Azure, AWS, Databricks, Snowflake), pièges, intégrations possibles (patrons et plateformes avec lesquels il se combine).

## Références transverses

- `references/choix-patron.md` — guide de choix des patrons : besoin dominant → patron(s), matrice de compatibilité, pièges de combinaison ; entrée unique pour choisir un ou plusieurs patrons (lazy loading).
- `references/mapping-patrons-plateformes.md` — mapping patrons × plateformes : pour chaque patron, mise en œuvre sur Fabric, Snowflake, Databricks, SAP, Denodo, Guardium, avec adéquation, complexité (1-5), effort (jours-personne) et coût ($-$$$$) indicatifs.
- `references/choix-plateforme.md` — guide de sélection des plateformes : tableau comparatif (cas d'usage, simplicité d'intégration, sécurité, pièges), matrice d'intégrations inter-plateformes, sélection en trois critères ; entrée unique du comparatif (lazy loading).
- `references/bases-de-donnees.md` — les 7 familles de bases de données (relationnelles, colonne, document, clé-valeur, time series, graphe, vectorielle) : modéliser avec chacune, quand utiliser, hybrides ; formes normales (1NF → BCNF) et dénormalisation assumée ; ACID.
- `references/protection-donnees.md` — règlementations : Québec (loi 25 secteur public, loi 25 / PPL 78 secteur privé), Canada (LPRPDE), Europe (RGPD et dérivés), USA (CCPA/CPRA et lois sectorielles) ; classification, cycle de vie, rétention.
- `references/aide-a-la-decision.md` — méthode : identifier les options, critères et poids (somme = 100 %), analyse de coûts / TCO, recommandation traçable vers l'ADR et le gabarit DAS `07`.

## Gabarits

- `gabarits/matrice-decision-donnees.md` — choix de plateformes data : coût, performance, gouvernance, conformité Québec/Europe/USA, écosystème, enfermement.
- `gabarits/modele-de-donnees.md` — conceptuel / logique / physique + contrôle des formes normales + traçabilité.

## Scripts

- `scripts/cout_plateformes.py` — **calculateur de coût unique multi-plateformes** : entrée CLI cohérente (volumétrie, requêtes, rétention, utilisateurs → estimation TCO + hypothèses affichées) ; modèles de prix datés et sourcés par plateforme.
- `scripts/scoring_plateformes.py` — **scoring Laya des plateformes** : contexte client + fiches plateformes en document, contrat `scripts/plateformes/scoring-plateformes.questions.json` (une question « noul » par critère × plateforme), appel Laya en une passe via la skill `laya` (`--laya-dir` ou `$LAYA_SCRIPTS_DIR`), agrégation pondérée déterministe (poids par critère, défaut 40/30/30, somme 100), classement + recommandation. Échec fermé : doute ou service indisponible → `non_evalue`, recommandation `humain` ; scores indicatifs (calibration du seuil différée), le TCO et la matrice pondérée restent la source de vérité. Tests : `scripts/tests/test_scoring_plateformes.py` (faux service, aucun réseau).

## Déclencheurs

**Français** : architecture de données, modélisation de données, bases de données, Snowflake, Microsoft Fabric, Databricks, SAP HANA, IBM Guardium, Denodo, virtualisation de données, choix de plateforme, comparaison de plateformes data, intégration inter-plateformes, sécurité des données, scoring plateforme, scoring Laya, Outbox, Inbox, CDC, Change Data Capture, event sourcing, CQRS, medallion, lambda architecture, kappa architecture, choix de patron, combinaison de patrons, formes normales, ACID, RGPD, loi 25, LPRPDE, CCPA, protection des données personnelles, classification des données, cycle de vie des données, traçabilité des données, TCO, coût plateforme, matrice de décision.

**Anglais** : data architecture, data modeling, database design, Snowflake, Microsoft Fabric, Databricks, SAP HANA, IBM Guardium, Denodo, data virtualization, platform selection, cross-platform integration, data security, Outbox pattern, Inbox pattern, CDC, event sourcing, CQRS, medallion architecture, lambda architecture, kappa architecture, pattern selection, pattern combination, normal forms, ACID, GDPR, PIPEDA, CCPA, data classification, data lifecycle, data lineage, TCO, cost analysis, decision matrix.
