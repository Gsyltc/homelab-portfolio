# Références — Aide à la décision

## Vue d'ensemble

L'aide à la décision en architecture de données consiste à **identifier les options**, **définir les critères et poids**, **analyser les coûts / bénéfices**, et **recommander une solution traçable**. Cette méthode est utilisée pour choisir entre plateformes (Snowflake vs Fabric vs Databricks), patrons d'architecture, ou familles de bases de données.

## Méthode : matrice de décision pondérée

### Étape 1 : identifier les options

Lister toutes les options envisageables (plateformes, patrons, architectures). Ne pas écarter d'options a priori ; l'évaluation objective éliminera les moins adaptées.

**Exemple** : choix d'une plateforme de data warehouse → Snowflake, Microsoft Fabric, Databricks, SAP HANA, Denodo.

### Étape 2 : définir les critères et poids

Définir les critères de décision (ce qui compte pour l'organisation) et leur **poids relatif** (somme des poids = 100 %). Les critères dépendent du contexte :

| Critère | Description | Poids typique |
|---------|-------------|---------------|
| **Coût total (TCO)** | Coût de possession sur 3-5 ans (licences, infrastructure, maintenance) | 20-30 % |
| **Performance** | Latence des requêtes, débit, scalabilité | 15-25 % |
| **Facilité d'intégration** | Intégration avec l'écosystème existant (cloud, ERP, BI) | 10-20 % |
| **Gouvernance et conformité** | Support RGPD, LPRPDE / PIPEDA, CCPA, classification des données | 10-20 % |
| **Sécurité** | Sécurité native de la plateforme : contrôle d'accès granulaire (RBAC/ABAC), chiffrement, détection d'anomalies, cloisonnement des accès | 10-20 % |
| **Écosystème et communauté** | Maturité, documentation, communauté, support éditeur | 5-15 % |
| **Vendor lock-in** | Facilité de migration vers une autre plateforme | 5-15 % |
| **Skills internes** | Compétences disponibles en interne ou facilité de recrutement | 5-15 % |

**Adapter les poids au contexte** : une startup privilégiera le coût et la rapidité ; une grande entreprise privilégiera la gouvernance et l'intégration.

### Étape 3 : noter chaque option

Pour chaque critère, noter chaque option sur une échelle cohérente (ex. 1 à 5, où 1 = très défavorable, 5 = très favorable). Documenter les justifications (pas de notation opaque).

**Exemple** :

| Critère | Poids | Snowflake | Fabric | Databricks |
|---------|-------|-----------|--------|------------|
| Coût total (TCO) | 20 % | 3 | 4 | 3 |
| Performance | 15 % | 5 | 4 | 5 |
| Facilité d'intégration | 15 % | 3 | 5 | 3 |
| Gouvernance et conformité | 10 % | 4 | 4 | 4 |
| Sécurité | 10 % | 4 | 4 | 4 |
| Écosystème et communauté | 10 % | 4 | 3 | 5 |
| Vendor lock-in | 10 % | 3 | 2 | 4 |
| Skills internes | 5 % | 3 | 4 | 3 |

### Étape 4 : calculer le total pondéré

Pour chaque option, calculer le **total pondéré** = somme(poids × note). L'option avec le total le plus élevé est recommandée, **sous réserve d'analyse critique** (voir pièges).

**Exemple** : Snowflake = (0.20×3) + (0.15×5) + ... = 3.65 ; Fabric = 3.90 ; Databricks = 3.75 → **Fabric recommandée**.

### Étape 5 : analyser les coûts / TCO

Pour chaque option, estimer le **coût total de possession (TCO)** sur 3-5 ans : licences, infrastructure, maintenance, formation, migration. Utiliser le calculateur `scripts/cout_plateformes.py` pour les plateformes supportées.

**Attention** : le TCO inclut les coûts cachés (formation, migration, lock-in). Une option apparemment moins chère peut coûter plus cher sur 5 ans si elle génère un lock-in fort.

### Étape 6 : recommander et tracer

Recommander une option avec justification traçable : matrice de décision, TCO, critères écartés ou pondérés différemment selon le contexte. Tracer la décision dans un **ADR (Architecture Decision Record)** et dans la documentation du choix de solution du projet.

## Pièges

- **Poids arbitraires** : ne pas inventer des poids sans justification ; les discuter avec les parties prenantes.
- **Notation opaque** : documenter les justifications de chaque note (pas de « 4 parce que oui »).
- **TCO sous-estimé** : inclure tous les coûts (licences, infrastructure, formation, migration, lock-in).
- **Recommandation sans alternative** : toujours présenter au moins une alternative (même écartée) pour montrer que le choix est mûrement réfléchi.

## Renvois

- Gabarit associé : `gabarits/matrice-decision-donnees.md` (matrice de décision prête à remplir).
- Plateformes associées : toutes (chaque plateforme a un modèle de coût dans `scripts/cout_plateformes.py`).
- Patrons associés : tous (la méthode s'applique aussi au choix d'un patron d'architecture).
