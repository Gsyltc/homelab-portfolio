# Références — Protection des données personnelles

## Vue d'ensemble

La protection des données personnelles est réglementée par plusieurs lois selon la juridiction. Les principales : **Québec** (loi 25 secteur public, loi 25 / PPL 78 secteur privé), **Canada** (LPRPDE), **Europe** (RGPD et dérivés nationaux), **USA** (CCPA/CPRA et lois sectorielles).

## Québec

### Loi 25 — secteur public (2021)

**Loi modernisant les dispositions en matière de protection des renseignements personnels dans le secteur public** (2021, en vigueur 2023).

**Principaux effets** :
- **Consentement explicite** pour la collecte, l'utilisation ou la communication de renseignements personnels.
- **Portée territoriale étendue** : s'applique aux renseignements personnels collectés à l'extérieur du Québec si utilisés au Québec.
- **Analyse comparative obligatoire** avant de communiquer des renseignements vers un pays hors Québec (évaluation de la protection assurée).
- **Sanctions pénales** pour les dirigeants en cas d'infraction (amendes pénales, jusqu'à 25 M$ ou 4 % du chiffre d'affaires mondial).

### Loi 25 / PPL 78 — secteur privé (1993, amendée 2022)

**Loi sur la protection des renseignements personnels** (PPL 78), amendée par la loi 25 (2022, en vigueur 2024).

**Principaux effets** :
- **Consentement** pour la collecte, l'utilisation ou la communication de renseignements personnels.
- **Droit d'accès** et **droit de rectification** pour les personnes physiques.
- **Sécurité obligatoire** : mesures de sécurité raisonnables pour protéger les renseignements personnels.
- **Divulgation obligatoire** en cas de perte, vol ou accès non autorisé (à la Commission d'accès à l'information — CAI).

## Canada (fédéral)

### LPRPDE — Loi sur la protection des renseignements personnels et documents électroniques (2000)

**Principes fondamentaux** :
- **Responsabilité** : un responsable est désigné (officier de protection des renseignements personnels).
- **Consentement explicif** pour la collecte, l'utilisation ou la communication.
- **Limitation de la collecte** : uniquement les renseignements nécessaires à la finalité identifiée.
- **Transparence** : politique de protection des renseignements personnels accessible au public.
- **Accès** : droit d'accès et de rectification pour les personnes physiques.
- **Safe third country** : transfert de données hors Canada autorisé si le pays assure une protection équivalente (OCDE, UE avec adequacy decision).

## Europe

### RGPD — Règlement général sur la protection des données (2016, en vigueur 2018)

**Principes fondamentaux** :
- **Base légale** pour le traitement (consentement, contrat, obligation légale, intérêt légitime, etc.).
- **Minimisation des données** : collecte uniquement les données nécessaires.
- **Limitation de la finalité** : les données ne sont utilisées que pour la finalité déclarée.
- **Droits des personnes** : accès, rectification, effacement (« droit à l'oubli »), portabilité, opposition.
- **Privacy by design et by default** : protection intégrée dès la conception.
- **Transfert hors UE** : autorisé vers pays avec adequacy decision, ou via clauses contractuelles types (CCT) ou BC (Binding Corporate Rules).

**Sanctions** : jusqu'à 20 M€ ou 4 % du chiffre d'affaires mondial (le plus élevé des deux).

### Dérivés nationaux

Chaque État membre peut compléter le RGPD par des lois nationales (ex. **Loi Informatique et Libertés** en France, ** BDSG** en Allemagne). Vérifier la loi nationale applicable au pays d'implantation.

## USA

### CCPA / CPRA — California Consumer Privacy Act / California Privacy Rights Act (2018 / 2020)

**Principaux effets** :
- **Droit de savoir** quelles données personnelles sont collectées et utilisées.
- **Droit de supprimer** les données personnelles.
- **Droit de refuser la vente** des données personnelles à des tiers.
- **S'applique aux entreprises** ayant un chiffre d'affaires > 25 M$, ou traitant les données de > 50 000 consommateurs/californiens/an.

### Lois sectorielles

- **HIPAA** (santé) : protection des renseignements de santé (PHI).
- **GLBA** (finance) : protection des renseignements financiers.
- **COPPA** (enfants) : protection des données des enfants de moins de 13 ans.

## Classification des données

La classification dépend de la sensibilité et de la réglementation applicable :

| Niveau | Description | Exemples | Réglementation applicable |
|--------|-------------|----------|---------------------------|
| **Public** | Donnée accessible au public sans restriction | Informations générales, catalogue produits | Aucune restriction particulière |
| **Interne** | Donnée interne à l'organisation | Organigramme, processus métier | Confidentialité interne (politique d'entreprise) |
| **Confidentiel** | Donnée sensible mais non personnelle | Contrats commerciaux, stratégie | Contrats de confidentialité, NDA |
| **Personnel** | Donnée personnelle identifiante | Nom, adresse, email, téléphone | RGPD, LPRPDE, CCPA, loi 25 |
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
