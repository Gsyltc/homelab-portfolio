---
doc_id: das-03-besoins-affaires
theme: Besoins d'affaires, BAE, cas d'usage
domaine: [affaires]
sujets:
  - Besoins d'affaires et exigences
  - Registre des besoins et exigences
  - Matrice de traçabilité
  - Processus d'affaires
  - Cas d'utilisation
types_presentation: [entreprise]
sensibilite: interne
togaf_layer: business
ordre_presentation: 3
---
## Besoins d'affaires et exigences

<!-- 
Cette section porte le **registre unique** des besoins d'affaires et des exigences du projet, la **matrice de traçabilité**, les **processus d'affaires significatifs pour la solution** et les **cas d'utilisation au niveau de la solution**. Les cas d'utilisation détaillés sont à renseigner dans la partie « Architecture logicielle » (`06-architecture-solutions.md`).
-->

### Registre des besoins et exigences

<!--
Seul lieu des énoncés de besoins et d'exigences du projet : aucun autre document ne les recopie (renvoyer par identifiant).

- Une ligne par entrée. Identifiants `BA-nnn` (besoin d'affaires) et `EX-nnn` (exigence, rattachée à son `BA-nnn` parent), 3 chiffres, **jamais réutilisés**. Les exigences non fonctionnelles (performance, sécurité, disponibilité…) sont des `EX` à cible mesurable dans l'énoncé.
- `Type` : `BA` ou `EX`. `Parent` : `BA-nnn` d'une exigence (vide pour un besoin).
- `MoSCoW` : `Must`, `Should`, `Could` ou `Won't`. À défaut de priorité claire, la demander à l'humain, ne jamais l'inventer.
- `Domaine` : `affaires`, `solution`, `technologique` ou `securite`.
- `Statut` : `actif`, `modifié` ou `retiré`. Une entrée n'est jamais supprimée : `retiré`. `modifié` compte comme actif.
- `Issue d'origine` : la demande qui a introduit l'entrée.
- `Won't` et `retiré` sortent du décompte « couverts / total » de la checklist. Une entrée non couverte n'a qu'une sortie : un reclassement `Won't`, par une décision séparée, validée et tracée.
- Les scénarios (EARS) vivent dans les spécifications OpenSpec ; ils citent `BA-nnn` / `EX-nnn`.
- Chargement à la demande : l'index (`ID`, `Type`, `Intitulé`, `MoSCoW`, `Domaine`, `Statut`), puis les entrées touchées et leurs voisines. Ne pas recharger tout le tableau.
-->

| ID | Type | Intitulé | Énoncé | Parent | MoSCoW | Domaine | Statut | Issue d'origine |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BA-nnn | BA | <intitulé du besoin> | <énoncé> | | Must | affaires | actif | <issue> |
| EX-nnn | EX | <intitulé de l'exigence> | <énoncé, cible mesurable si non fonctionnelle> | BA-nnn | Must | solution | actif | <issue> |

### Matrice de traçabilité

<!--
Une ligne par exigence (`EX-nnn`), complétée à la production des livrables. Le besoin parent est lisible par la colonne `Parent` du registre ; citer `BA-nnn / EX-nnn` en première colonne.

- `Spécifications liées` : chemins des spécifications OpenSpec (`openspec/specs/…`, ou le change de la proposition) ; `Sans objet` si OpenSpec est désactivé.
- `Solution (une ligne) et ADR liés` : résumé de la solution en une ligne et ADR `Accepted` (`ADR-nnnn`).
- `Chapitres et paragraphes` : liens vers les sections de la documentation qui traitent l'exigence, au format du `SKILL.md` (fichier `NN-….md#ancre`, ancre Structurizr `documentation/<Software System>#<ancre>` pour le détaillé ; composants `SYS-xxx` et vues). Vide si sans objet.
- `Architecture d'entreprise (EA-…)` : `EA-…` applicables (principes, standards, composants du catalogue) ; vide si sans objet.
- `Couvert` : `oui` seulement si la ligne est complète : besoin ↔ exigence, solution reliée à un ADR `Accepted` ou à une section validée de la documentation, spécification liée, `EA-…` si applicable.
-->

| Besoin / exigence | Spécifications liées | Solution (une ligne) et ADR liés | Chapitres et paragraphes | Architecture d'entreprise (EA-…) | Couvert |
| --- | --- | --- | --- | --- | --- |
| BA-nnn / EX-nnn | `openspec/specs/<capacité>/spec.md` | <solution en une ligne> ; ADR-nnnn | [<section>](NN-<fichier>.md#<ancre>) | EA-C-nnn | non |

### Processus d'affaires

<!-- Décrire les processus d'affaires significatifs pour la solution, leur criticité et l'arrimage avec les objectifs et les exigences du `02-objectifs.md`. -->

#### Liste des processus de la solution

| ID       | Nom du processus | Secteur d'affaires | Criticité du processus | Description du processus |
| -------- | ---------------- | ------------------ | ---------------------- | ------------------------ |
| PROC-001 |                  |                    | MAJEURE                |                          |

**Tableau 14. Liste des processus d'affaires**

<!-- Criticité : MAJEURE / MOYENNE / MINEURE. Un processus critique pour l'atteinte des objectifs d'affaires (OBJ du `02`) est détaillé dans une sous-section. -->

#### PROC-001 — Processus 1

<!-- Fournir une description détaillée du processus : objectif métier, déclencheurs, étapes, acteurs, systèmes touchés, liens avec les cas d'utilisation et les exigences. -->

![Exemple de processus](embed:bpmn)

### Cas d'utilisation

<!-- Fournir les cas d'utilisation **au niveau de la solution** (diagramme ci-dessous). Les cas d'utilisation détaillés sont à renseigner dans la partie « Architecture logicielle » (`06-architecture-solutions.md`). -->

![Exemple de cas d'utilisation](embed:usecase)

#### Liste des cas d'utilisation

<!-- Détailler l'ensemble des cas d'utilisation du diagramme ci-dessus. -->

| ID     | Unité d'affaires | Responsables | Nom | Description | Acteurs cibles |
| ------ | ---------------- | ------------ | --- | ----------- | -------------- |
| UC-001 |                  |              |     |             |                |

**Tableau 15. Liste des cas d'utilisation**

##### Critères d'acceptation

<!-- Décrire chaque cas d'utilisation selon le modèle ci-dessous (une sous-section par cas d'utilisation). -->

###### UC-001 — Voir le site web

| Cas d'utilisation :    | Voir le site web                                  |
| ---------------------- | ------------------------------------------------- |
| Description            | En tant que ...<br>Je veux que ...<br>Afin de ... |
| Règles métiers         | Règle 1<br>Règle 2                                |
| Évènement déclencheur  |                                                   |
| Scénario de base       |                                                   |
| Variantes              |                                                   |
| Conditions préalables  |                                                   |
| Post-conditions        |                                                   |
| Contraintes            |                                                   |
| Critères d'acceptation |                                                   |

**Tableau 16. Détail du cas d'utilisation (UC-001)**
