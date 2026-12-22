---
name: openspec-workflow
description: "Workflow complet OpenSpec (SDD) : templates d'artefacts, structure d'arborescence, format de specs GIVEN/WHEN/THEN, procédures d'initialisation, proposition, application et archivage. Utiliser pour créer ou gérer une arborescence OpenSpec dans un projet."
---

# OpenSpec Workflow

Skill de référence pour appliquer la méthode OpenSpec (Spec-Driven Development) dans un projet.
OpenSpec est un framework léger de spécifications piloté par l'IA, où les specs vivent dans le code et servent d'alignement entre humains et agents.

## Workflow

- Step 1: `openspec/` présent (initialisé si absent)
- Step 2: Dossier du changement créé, nom en kebab-case
- Step 3: proposal.md, deltas de specs, design.md et tasks.md rédigés
- Step 4: Proposition validée par l'humain avant toute réalisation
- Step 5: Tâches réalisées et cochées, groupe par groupe
- Step 6: Préconditions d'archivage vérifiées
- Step 7: Deltas fusionnés, changement archivé

## Critères de complétion

- [ ] `ls openspec/changes/<nom-du-changement>/` liste `proposal.md`, `design.md`, `tasks.md` et `specs/`, et le nom est en kebab-case
- [ ] La validation humaine explicite de la proposition est consignée (commentaire ou message cité) avant toute réalisation
- [ ] `grep -n '^[[:space:]]*[-*] \[ \]' openspec/changes/<nom-du-changement>/tasks.md` ne renvoie aucune ligne avant l'archivage
- [ ] Après archivage, `ls openspec/changes/archive/` contient le dossier daté du changement et `openspec/changes/<nom-du-changement>` n'existe plus

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Philosophie

- Fluide, pas rigide
- Itératif, pas waterfall
- Simple, pas complexe
- Conçu pour le brownfield (projets existants), pas seulement le greenfield
- Scalable du projet personnel à l'entreprise

## Arborescence OpenSpec

Après initialisation (`openspec init`), la structure suivante est créée à la racine du projet :

```
openspec/
├── config.json              ← Configuration du projet OpenSpec
├── specs/                   ← Spécifications vivantes, organisées par capacité
│   └── <capability-name>/
│       └── spec.md          ← Requirements + scénarios pour cette capacité
└── changes/                 ← Propositions de changements (en cours)
    ├── <change-name>/       ← Un changement = un dossier
    │   ├── proposal.md      ← Pourquoi ce changement, ce qui change
    │   ├── design.md        ← Décisions techniques, approche retenue
    │   ├── tasks.md         ← Checklist d'implémentation par phase
    │   └── specs/           ← Deltas de specs (ajouts/modifications)
    │       └── <capability>/
    │           └── spec.md
    └── archive/             ← Changements terminés et archivés
        └── YYYY-MM-DD-<change-name>/
            └── ...          ← Même structure que le changement actif
```

## Template : config.json

```json
{
  "version": "1.0",
  "language": "fr",
  "spec_dir": "openspec/specs",
  "changes_dir": "openspec/changes"
}
```

## Template : spec.md (spécification d'une capacité)

```markdown
# <capability-name> Specification

## Purpose

<Description concise de la capacité métier couverte par cette spec.>

## Requirements

> Chaque requirement porte sa **priorité MoSCoW** et ses identifiants du registre du projet
> (`documentation/03-besoins_affaires_exigences.md`) : `BA-nnn` du besoin d'affaires amont, `EX-nnn` de l'exigence ;
> chaque scénario renvoie au besoin et à l'exigence tracés. Le registre et sa matrice sont la seule matrice.

### Requirement: <Nom du requirement>

- **Priorité MoSCoW** : <Must | Should | Could | Won't>
- **Besoin d'affaires amont** : <BA-nnn — libellé court du besoin d'affaires couvert>
- **Exigence amont** : <identifiant d'exigence amont le cas échéant, sinon « — »>

The system SHALL <comportement attendu décrit de manière précise>.

#### Scenario: <Nom du scénario>

> Tracé vers : <BA-nnn / EX-nnn>

- **GIVEN** <contexte initial / état du système>
- **WHEN** <action ou événement déclencheur>
- **THEN** <résultat attendu / comportement observable>
- **AND** <condition additionnelle si nécessaire>

### Requirement: <Autre requirement>

- **Priorité MoSCoW** : <Must | Should | Could | Won't>
- **Besoin d'affaires amont** : <BA-nnn — libellé court du besoin d'affaires couvert>
- **Exigence amont** : <identifiant d'exigence amont le cas échéant, sinon « — »>

The system SHALL <autre comportement>.

#### Scenario: <Cas nominal>

> Tracé vers : <BA-nnn / EX-nnn>

- **GIVEN** <contexte>
- **WHEN** <action>
- **THEN** <résultat>

#### Scenario: <Cas d'erreur>

> Tracé vers : <BA-nnn / EX-nnn>

- **GIVEN** <contexte>
- **WHEN** <action invalide>
- **THEN** <gestion d'erreur attendue>
```

## Template : proposal.md

```markdown
# Proposal: <nom-du-changement>

## Summary

<Une phrase décrivant le changement proposé.>

## Motivation

<Pourquoi ce changement est nécessaire. Quel problème résout-il ?>

## Scope

### In scope

- <Ce qui est inclus dans ce changement>

### Out of scope

- <Ce qui est explicitement exclu>

## Impact

### Specs affected

- `openspec/specs/<capability>/spec.md` — <nature de la modification>

### Components affected

- <Fichiers/modules/services impactés>

## Open Questions

- <Questions non résolues à clarifier avant implémentation>
```

## Template : design.md

```markdown
# Design: <nom-du-changement>

## Approach

<Description de l'approche technique retenue.>

## Alternatives Considered

### Alternative 1: <nom>

- **Pros:** <avantages>
- **Cons:** <inconvénients>
- **Why rejected:** <raison du rejet>

## Technical Decisions

### Decision 1: <sujet>

- **Choice:** <option retenue>
- **Rationale:** <justification>

## Dependencies

- <Dépendances techniques nécessaires>

## Risks

- <Risques identifiés et mitigations>
```

## Template : tasks.md

> **Approbation ≠ archivage.** La validation de la proposition n'archive rien. `tasks.md` ne liste que les **travaux nécessaires** : rédiger, valider et archiver la proposition sont des temps du workflow, pas des tâches. L'archivage a lieu à la livraison (sans déploiement) ou après le déploiement validé.
>
> Les tâches sont rangées en **groupes de tâches liées d'un même spécialiste** (même capacité ou même document, tâches qui s'enchaînent). Un groupe donne une unité de travail ; chaque tâche est numérotée et se coche en fin de travail.

```markdown
# Tâches : <nom-du-changement>

## <Nature du spécialiste : ex. Architecte de solution>

- [ ] 1.1 <Tâche concrète et vérifiable> (requirement : <Nom du requirement>)
- [ ] 1.2 <Tâche concrète et vérifiable> (requirement : <Nom du requirement>)

## <Nature du spécialiste : ex. Architecte AWS>

- [ ] 2.1 <Tâche concrète et vérifiable> (requirement : <Nom du requirement>)
```

## Procédures

### Initialiser OpenSpec dans un projet

1. Créer le dossier `openspec/` à la racine du projet
2. Créer `openspec/config.json` avec le template ci-dessus
3. Créer `openspec/specs/` (vide, les specs se créent au fil de l'eau)
4. Créer `openspec/changes/` (vide)
5. Créer `openspec/changes/archive/` (vide)
6. Ajouter un `.gitkeep` dans les dossiers vides si nécessaire

### Proposer un changement

1. Nommer le changement en kebab-case descriptif (ex: `add-dark-mode`, `session-expiration`)
2. Créer `openspec/changes/<nom>/`
3. Rédiger `proposal.md` — décrire le pourquoi et le quoi
4. Identifier les capacités impactées et créer `specs/<capability>/spec.md` dans le dossier du changement
5. Rédiger `design.md` — documenter l'approche technique
6. Rédiger `tasks.md` : les travaux nécessaires, rangés en groupes de tâches liées par spécialiste
7. **Faire relire et valider la proposition avant toute implémentation** : la validation n'archive rien

### Appliquer un changement

1. **Précondition : la proposition est validée.** Rien n'est réalisé avant ce feu vert.
2. Chaque groupe de tâches est réalisé par le spécialiste concerné, dans l'ordre des dépendances
3. Cocher chaque tâche au fur et à mesure (`- [x]`)
4. Mettre à jour les deltas si des ajustements sont nécessaires en cours de route
5. **Ne pas archiver à ce stade** : l'archivage relève de la livraison ou du déploiement

### Archiver un changement terminé

> **L'archivage est découplé de l'approbation.** Approuver une proposition ne déclenche **jamais** l'archivage.

1. **Vérifier les préconditions** : tâches cochées, contrôle final passé ; avec déploiement, le changement est aussi **déployé** effectivement
2. Fusionner les deltas de specs dans les specs principales (`openspec/specs/<capability>/spec.md`)
3. Déplacer le dossier du changement vers `openspec/changes/archive/YYYY-MM-DD-<nom>/`
4. Vérifier la cohérence globale des specs

Moment : **avec déploiement**, après le déploiement validé ; **sans déploiement**, à la livraison, dans le dernier commit.

## Conventions de nommage

- **Capabilities** : kebab-case, nom de la capacité métier (ex: `auth-session`, `checkout-payment`, `user-profile`)
- **Changes** : kebab-case, verbe + objet (ex: `add-remember-me`, `fix-session-timeout`, `migrate-to-postgres`)
- **Requirements** : titre court commençant par un nom (ex: "Session expiration", "Password complexity")
- **Scénarios** : titre descriptif du cas (ex: "Default session timeout", "Invalid password attempt")

## Mots-clés réservés (en anglais)

| Mot-clé | Usage |
|---------|-------|
| SHALL | Exigence obligatoire |
| SHOULD | Recommandation |
| MAY | Option |
| GIVEN | Contexte du scénario |
| WHEN | Action/événement déclencheur |
| THEN | Résultat attendu |
| AND | Condition additionnelle |

## Bonnes pratiques

- Les specs sont des documents vivants : les mettre à jour à chaque changement
- Un changement = un dossier isolé, même s'il impacte plusieurs capabilities
- Les specs restent dans le repo git, aux côtés du code
- Garder les specs simples et concrètes — éviter le sur-engineering documentaire
- Créer les specs au fil de l'eau, pas toutes d'un coup pour un projet existant
