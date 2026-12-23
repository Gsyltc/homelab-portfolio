# Références — Protection des données personnelles

## Vue d'ensemble

La protection des données personnelles est réglementée par plusieurs lois selon la juridiction. Les principales : **Québec** (Loi 25, qui modifie la loi du secteur public et celle du secteur privé), **Canada** (LPRPDE / PIPEDA), **Europe** (RGPD et dérivés nationaux), **USA** (CCPA/CPRA et lois sectorielles).

## Québec

**Loi 25** : *Loi modernisant des dispositions législatives en matière de protection des renseignements personnels*. Elle modifie **les deux lois québécoises** :

- secteur public : *Loi sur l'accès aux documents des organismes publics et sur la protection des renseignements personnels* ;
- secteur privé : *Loi sur la protection des renseignements personnels dans le secteur privé*.

### Obligations communes (secteur public et secteur privé)

- **Consentement manifeste, libre, éclairé et donné à des fins spécifiques**, sous réserve des exceptions prévues par chaque loi.
- **Responsable de la protection des renseignements personnels** désigné (par défaut la personne ayant la plus haute autorité) ; politique de gouvernance publiée.
- **Évaluation des facteurs relatifs à la vie privée (EFVP)** avant un projet de système d'information ou de prestation électronique impliquant des renseignements personnels, et **avant toute communication hors Québec** (évaluation de la protection équivalente et entente écrite).
- **Mesures de sécurité** propres à assurer la protection des renseignements personnels (publique et privée), proportionnées à leur sensibilité ; **destruction ou anonymisation** lorsque la finalité est accomplie, sous réserve des délais de conservation prévus par la loi.
- **Incident de confidentialité** présentant un risque de préjudice sérieux : avis à la CAI et aux personnes concernées, et tenue d'un registre des incidents.
- **Droits des personnes** : accès, rectification et portabilité ; information sur les décisions fondées exclusivement sur un traitement automatisé.
- **Portée** : le secteur privé s'applique à toute entreprise qui exploite des renseignements personnels au Québec.

### Sanctions (ordres de grandeur, à vérifier à la source)

- **Secteur privé** : amendes pénales jusqu'à **25 M$ ou 4 % du chiffre d'affaires mondial** (le plus élevé) ; sanctions administratives pécuniaires jusqu'à **10 M$ ou 2 %**.
- **Secteur public** : amendes d'un ordre de grandeur nettement plus faible (de l'ordre de 150 000 $ maximum selon l'infraction). Ne pas appliquer les plafonds du secteur privé.

## Canada (fédéral)

### LPRPDE / PIPEDA — Loi sur la protection des renseignements personnels et les documents électroniques (*Personal Information Protection and Electronic Documents Act*)

S'applique aux organisations du secteur privé dans leurs activités commerciales, et aux entreprises fédérales (banques, télécommunications, transport interprovincial, territoires), ainsi qu'aux transferts interprovinciaux ou internationaux. Le Québec, l'Alberta et la Colombie-Britannique ont une loi provinciale jugée essentiellement similaire : elle s'applique à leurs activités intraprovinciales à la place de la LPRPDE. Vérifier la loi applicable selon la province et le secteur (source : Commissariat à la protection de la vie privée du Canada).

**Principes fondamentaux** :

- **Responsabilité** : un responsable est désigné (personne responsable de la conformité).
- **Consentement** pour la collecte, l'utilisation ou la communication.
- **Limitation de la collecte** : uniquement les renseignements nécessaires aux fins déterminées.
- **Transparence** : politiques et pratiques accessibles.
- **Accès** : droit d'accès et de rectification pour les personnes physiques.
- **Transfert à un tiers (y compris hors Canada)** : pas de régime d'« adéquation » ; l'organisation reste responsable des renseignements transférés et doit assurer, notamment par contrat, un niveau de protection comparable. Informer les personnes que les données peuvent être traitées à l'étranger.
- **Atteintes aux mesures de sécurité** : signalement au Commissariat et avis aux personnes en cas de risque réel de préjudice grave, avec tenue d'un registre.

## Europe

### RGPD — Règlement général sur la protection des données

**Principes fondamentaux** :

- **Base légale** pour le traitement (consentement, contrat, obligation légale, intérêt légitime, etc.).
- **Minimisation des données** : collecte uniquement les données nécessaires.
- **Limitation de la finalité** : les données ne sont utilisées que pour la finalité déclarée.
- **Droits des personnes** : accès, rectification, effacement (« droit à l'oubli »), portabilité, opposition.
- **Privacy by design et by default** : protection intégrée dès la conception.
- **Transfert hors UE** : autorisé vers pays avec adequacy decision, ou via clauses contractuelles types (CCT) ou règles d'entreprise contraignantes (BCR).

**Sanctions** : jusqu'à 20 M€ ou 4 % du chiffre d'affaires mondial (le plus élevé des deux).

### Dérivés nationaux

Chaque État membre peut compléter le RGPD par des lois nationales (ex. **Loi Informatique et Libertés** en France, **BDSG** en Allemagne). Vérifier la loi nationale applicable au pays d'implantation.

## USA

### CCPA / CPRA — California Consumer Privacy Act / California Privacy Rights Act

**Principaux effets** :

- **Droit de savoir** quelles données personnelles sont collectées et utilisées.
- **Droit de supprimer** les données personnelles.
- **Droit de refuser la vente** des données personnelles à des tiers.
- **S'applique aux entreprises** remplissant l'un de ces seuils (à vérifier, indexés) : chiffre d'affaires annuel supérieur à environ 25 M$, données de plus de 100 000 consommateurs ou foyers californiens par an, ou plus de 50 % du chiffre d'affaires tiré de la vente ou du partage de données personnelles.

### Lois sectorielles

- **HIPAA** (santé) : protection des renseignements de santé (PHI).
- **GLBA** (finance) : protection des renseignements financiers.
- **COPPA** (enfants) : protection des données des enfants de moins de 13 ans.

## Classification des données

La classification dépend de la sensibilité et de la réglementation applicable :

| Niveau | Description | Exemples | Réglementation applicable |
| -------- | ------------- | ---------- | --------------------------- |
| **Public** | Donnée accessible au public sans restriction | Informations générales, catalogue produits | Aucune restriction particulière |
| **Interne** | Donnée interne à l'organisation | Organigramme, processus métier | Confidentialité interne (politique d'entreprise) |
| **Confidentiel** | Donnée sensible mais non personnelle | Contrats commerciaux, stratégie | Contrats de confidentialité, NDA |
| **Personnel** | Donnée personnelle identifiante | Nom, adresse, email, téléphone | RGPD, LPRPDE / PIPEDA, CCPA, loi 25 |
| **Sensible** | Donnée personnelle sensible ou catégorie particulière | Santé, biométrie, opinions politiques, religion | RGPD (article 9), HIPAA, lois sectorielles |

## Cycle de vie des données

Le cycle de vie comprend les étapes : **collecte → stockage → utilisation → archivage → suppression**. Chaque étape a des implications réglementaires :

- **Collecte** : base légale requise (consentement, contrat, etc.), minimisation.
- **Stockage** : sécurité (chiffrement, contrôle d'accès), localisation (transfert hors juridiction).
- **Utilisation** : limitation de la finalité, transparence.
- **Archivage** : rétention légale (durée de conservation obligatoire), archivage à froid.
- **Suppression** : droit à l'effacement (RGPD), destruction sécurisée.

## Renvois

- Plateformes associées : toutes (chaque plateforme doit respecter la réglementation applicable).
- Patrons liés : Outbox/Inbox (pour tracer les accès aux données personnelles), CDC (pour auditer les modifications de données sensibles).
