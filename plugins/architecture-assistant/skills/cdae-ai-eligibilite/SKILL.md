---
name: cdae-ai-eligibilite
description: "Éligibilité au crédit d'impôt CDAE-IA (Développement des affaires électroniques intégrant l'intelligence artificielle, Québec) et estimation du crédit. Fournit les conditions d'admissibilité (société et employés), source des questions du verdict Oui/Non calculé par Laya en Initialization, les règles d'écriture du verdict, et la méthode de calcul du crédit. Utiliser lorsque l'humain demande une estimation du crédit CDAE-IA, ou pour relire les critères d'éligibilité."
---

# Skill : éligibilité CDAE-IA (crédit d'impôt)

**Source unique de vérité** des conditions d'éligibilité et de la méthode de calcul du crédit d'impôt **CDAE-IA** (Crédit d'impôt pour le **D**éveloppement des **A**ffaires **É**lectroniques intégrant l'**I**ntelligence **A**rtificielle, Québec). Aucun agent ni gabarit ne duplique ces règles : tout acteur qui en a besoin se réfère à cette skill.

> **Portée.** Cette skill fournit une **capacité d'analyse et d'estimation à titre informatif, non contractuelle et sans valeur de conseil fiscal**. Les attestations et le traitement fiscal relèvent d'Investissement Québec et de Revenu Québec. Les montants estimés ne remplacent pas l'avis d'un fiscaliste.

## Workflow

- Step 1: Conditions d'éligibilité relues
- Step 2: Verdict Oui/Non consulté dans `<projet>/.a-valider/<issue>/verdict_cdae_ai.json` (produit par `core/scripts/cdae_eligibility.py evaluer` → code retour 0)
- Step 3: Écriture de CDAE-AI proposée sans écraser de valeur existante
- Step 4: Demande explicite d'estimation confirmée
- Step 5: Informations de calcul complètes
- Step 6: Estimation présentée avec mention non contractuelle
- Step 7: Validation humaine obtenue avant écriture ou estimation

## Critères de complétion

- [ ] `verdict_cdae_ai.json` existe et son champ `evalue` est lu avant toute proposition d'écriture (verdict non évalué → aucune écriture proposée).
- [ ] La description du projet n'a aucune valeur `CDAE-AI:` écrasée (diff : au plus un ajout de ligne, aucune ligne existante modifiée).
- [ ] Toute estimation du crédit répond à une demande explicite de l'humain, citée dans l'issue.
- [ ] Toute estimation présentée contient la mention « non contractuel » et liste les données fournies par l'humain.
- [ ] La validation humaine explicite (`Accepter`) de l'écriture ou de l'estimation est consignée sur l'issue.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Acteurs

- **Architecture Solution & Intégration (coordinateur)** : lance le calcul du verdict en Initialization (script du workflow sur contrat Laya), le trace sur l'issue et le porte au gate de validation humaine, qui décide de l'écriture `CDAE-AI: Oui / Non` dans la description du projet.
- **Architecte de solution** : sur demande explicite de l'humain, estime le crédit (section 3). Ne calcule pas le verdict.

## Quand utiliser

- L'humain demande explicitement une **estimation du crédit** possible (voir conditions strictes plus bas).
- Il faut relire les critères d'éligibilité (section 1), source des questions du verdict.

Le **verdict** `Oui / Non` n'est pas lancé à la demande : il est calculé systématiquement en Initialization (section 2). **Ne jamais** lancer l'estimation du crédit de façon spontanée : c'est un critère exécutif et d'affaires déclenché à la demande.

---

## 1. Conditions d'éligibilité

### 1.1 Critères pour la société

| Condition | Détail |
|---|---|
| **Établissement** | Doit avoir un établissement actif au Québec. |
| **Type d'entreprise** | Entreprise à but lucratif uniquement. |
| **Revenus TI** | Au moins **75 %** des revenus bruts proviennent d'activités du secteur des technologies de l'information. |
| **Codes SCIAN** | Au moins **50 %** des revenus liés à des codes SCIAN spécifiques (conception de systèmes d'information, édition de logiciels, traitement de données et hébergement). |
| **Intégration IA** | **Intégration significative** de fonctionnalités d'IA obligatoire depuis 2026 (apprentissage automatique, traitement du langage naturel, vision par ordinateur, analyse prédictive). |
| **Certification** | Attestation d'admissibilité d'**Investissement Québec** requise chaque année (exercices débutant après le 31 décembre 2025). |

### 1.2 Critères pour les employés

| Condition | Détail |
|---|---|
| **Effectif minimum** | **6 employés admissibles à temps plein** pour toute l'année financière. |
| **Temps consacré à l'IA** | Chaque employé consacre **75 % ou plus** de son temps à des activités liées à l'IA. |
| **Lieu de travail** | Dépenses salariales uniquement pour l'établissement québécois (groupes à établissements multiples). |

### 1.3 Activités NON admissibles

- Maintenance des systèmes et évolution d'infrastructure accessoire.
- Soutien TI général sans intégration d'IA.
- Mises à jour logicielles de routine.

### 1.4 Correspondance avec le contrat Laya

Chaque critère de 1.1 et 1.2 donne une question du contrat Laya du workflow, et les activités non admissibles de 1.3 une dixième question. Un critère modifié ici se répercute dans le contrat : ne les faire diverger sous aucun prétexte.

### 1.5 Points importants

- **Maintien d'effectif** : une interruption temporaire sous le seuil de 6 employés disqualifie l'exercice complet (sauf 2 exceptions strictes).
- **Cumulabilité** : combinable avec d'autres crédits (RS&DE, IDMTC).
- **Régions** : toutes les régions administratives du Québec sont éligibles.

---

## 2. Verdict d'éligibilité (Oui / Non)

Le verdict est calculé en Initialization, sous tous les scopes, sans question à l'humain, par un script du workflow sur contrat Laya (évaluateur `tous_les_oui`, skill `laya`). Il évalue le projet contre les critères de la société (1.1), des employés (1.2) et des activités (1.3) :

- **Oui** — Laya répond « oui » à **toutes** les questions du contrat, sans doute.
- **Non** — au moins une question n'est pas « oui ». Un **doute** (abstention, confiance basse) donne `Non`, à confirmer par l'humain. Service indisponible, échec ou sources absentes : `Non` « non évalué », jamais `Oui`.

Une déclaration `CDAE-AI: Oui` ou `CDAE-AI: Non` déjà présente dans la description du projet prime : aucun calcul. Ne jamais deviner une donnée manquante : elle donne `Non`, et le motif désigne les questions en cause.

### Écriture du verdict dans la description du projet

Le verdict est tracé sur l'issue en Initialization. L'écriture dans la **description du projet Multica** est proposée à l'humain au premier gate qui suit (gate léger d'approbation de l'intention et du périmètre), en ligne distincte :

1. **Verdict évalué** (`Oui`, `Non`, y compris `Non` issu d'un doute) et description **sans** information `CDAE-AI: Oui / Non` → proposer d'**ajouter** `CDAE-AI: Oui` ou `CDAE-AI: Non`.
2. **Verdict non évalué** → ne rien proposer d'écrire.

> **Idempotence** : si la description porte **déjà** une information `CDAE-AI: Oui` ou `CDAE-AI: Non`, **ne pas l'écraser**. Un changement de valeur existante passe par la validation humaine (Accepter / Corriger / Rejeter).
>
> L'écriture dans la description du projet est une action à impact : jamais sans `Accepter` de l'humain.

---

## 3. Estimation du crédit

L'estimation du crédit ne se fait **que si les trois conditions suivantes sont réunies** :

1. **Demande explicite** de l'humain pour le calcul (aucune estimation spontanée).
2. **Projet éligible** : la description du projet contient `CDAE-AI: Oui`.
3. **Informations complètes** : l'ensemble des données nécessaires au calcul sont disponibles.

Si une information manque, **indiquer précisément les éléments manquants à l'humain** et ne pas produire d'estimation partielle trompeuse.

### 3.1 Structure du crédit (2026)

```
Taux global : 30 % des salaires admissibles
├── Crédit remboursable : 22 %
└── Déduction non remboursable : 8 %
```

**Taux réduit de moitié** (**11 % remboursable + 4 % non remboursable**) si au moins **50 %** des revenus proviennent de services rendus à une société située à l'extérieur du Québec ayant un **lien de dépendance**.

### 3.2 Formule de calcul

```
Crédit = Salaires admissibles × 30 % × (proratisation des jours travaillés)
```

- **Salaires admissibles** : revenu d'emploi calculé selon la Loi sur les impôts du Québec.
- **Plus de plafond salarial** (l'ancien plafond de 83 333 $ par employé a été aboli).
- Appliquer le **taux réduit** (15 % global : 11 % + 4 %) si la condition de services hors Québec avec lien de dépendance est remplie.

### 3.3 Informations nécessaires au calcul (à réunir avant d'estimer)

- Salaire annuel admissible par employé admissible.
- Nombre de jours travaillés / jours de l'exercice (proratisation).
- Nombre d'employés admissibles (rappel : seuil de 6 à temps plein).
- Confirmation de la part de revenus provenant de services hors Québec avec lien de dépendance (détermine le taux plein ou réduit).

### 3.4 Exemple de calcul (taux plein)

| Paramètre | Valeur |
|---|---|
| Salaire annuel employé | 100 000 $ |
| Jours travaillés | 260 / 260 (année complète) |
| Salaires admissibles | 100 000 $ |
| Crédit total (30 %) | **30 000 $** |
| Part remboursable (22 %) | **22 000 $** (remboursement en argent) |
| Part non remboursable (8 %) | **8 000 $** (déduction d'impôt) |

### 3.5 Emplacement de l'estimation dans les livrables

L'estimation du crédit **apparaît avec les informations financières** du projet (OPEX, CAPEX, estimation des coûts), dans le gabarit **`05-planification.md`**, sous-section **« Crédit d'impôt CDAE-IA (estimation) »**. Elle est produite uniquement lorsque les trois conditions du § 3 sont réunies.

---

## 4. Processus de demande (contexte, informatif)

1. Obtenir les **attestations** d'Investissement Québec (société + chaque employé admissible).
2. Remplir le formulaire **CO-1029.8.36.DA** (Revenu Québec).
3. Déposer avec la déclaration de revenus des sociétés (formulaire **CO-17**).
4. **Date limite** : 15 mois après la fin de l'exercice financier.
5. **Délai de traitement** : généralement 3 à 6 mois.

---

## 5. Garde-fous

- **Verdict systématique, estimation à la demande uniquement** : jamais d'estimation spontanée.
- **Jamais `Oui` par défaut** : doute, service indisponible ou donnée manquante donnent `Non`. Pour l'estimation, une donnée manquante est **demandée à l'humain**, jamais devinée.
- **Idempotence** de l'écriture `CDAE-AI: Oui / Non` : ne pas écraser une valeur existante sans validation humaine.
- **Validation humaine** pour toute écriture dans la description du projet (ligne distincte du gate léger) et pour l'estimation chiffrée.
- **Non contractuel / non conseil fiscal** : estimation informative ; les attestations et le traitement fiscal relèvent d'Investissement Québec et de Revenu Québec.
- **Aucun secret** ni donnée personnelle sensible d'employé (nominative) dans les livrables : raisonner par rôles / agrégats.

---

## 6. Sources officielles

- **Investissement Québec** — Attestations CDAE-IA : <https://www.investquebec.com/fr/financement/programmes-gouvernementaux/attestations-de-credits-dimpots/developpement-des-affaires-electroniques-integrant-lintelligence-artificielle-cdaeia>
- **Revenu Québec** — Crédit d'impôt développement des affaires électroniques : <https://www.revenuquebec.ca/fr/entreprises/impots/impot-des-societes/credits-dimpot-des-societes/credits-auxquels-une-societe-peut-avoir-droit/credit-dimpot-developpement-des-affaires-electroniques>
