---
doc_id: das-02-objectifs
theme: Objectifs, piliers Well-Architected
domaine: [affaires]
sujets:
  - Objectifs
  - Objectifs de la solution
  - Exigences non-fonctionnelles (NFRs)
  - Framework d'architecture
  - Matrice de suivi
  - Critères de qualification
  - Non-objectifs
types_presentation: [executive, entreprise]
sensibilite: interne
togaf_layer: business
ordre_presentation: 2
---
## Objectifs

<!--
Cette section liste les objectifs d'affaires et d'architecture, les patrons d'architecture selon les piliers du Well-Architected Framework, la matrice de suivi et les critères de qualification. Les exigences, dont les exigences non-fonctionnelles mesurables et testables, ne sont pas listées ici : elles vivent dans le registre du `03-besoins_affaires_exigences.md` (`EX-nnn`) ; les citer par identifiant.
**Chaque section décrit les BESOINS, et non les solutions préconisées** (les solutions sont décrites dans `06-architecture-solutions.md` et tracées dans des ADR).
-->

### Objectifs de la solution

<!-- Objectifs tels qu'exprimés par le client (avant-vente, mandat) et objectifs d'architecture qui en découlent. Priorité : élevée / moyenne / faible. -->

| ID          | Type         | Objectif | Priorité | Critère de succès | Responsable |
| ----------- | ------------ | -------- | -------- | ----------------- | ----------- |
| OBJ-001     | Affaires     |          |          |                   |             |
| OBJ-ARC-001 | Architecture |          |          |                   |             |

**Tableau 11. Objectifs**

### Framework d'architecture

<!--
Cette section identifie, pour chaque pilier du Well-Architected Framework, les **besoins** du projet et les **patrons d'architecture** recommandés pour y répondre.
**Le Well-Architected Framework se base sur les piliers Azure et AWS** : 
  - [Azure Well-Architected Framework](https://learn.microsoft.com/en-us/azure/well-architected/)
  - [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/).
Chaque pilier est évalué selon les deux référentiels.
Chaque section n'est remplie que si le pilier est pertinent pour le projet. 
Chaque patron retenu fait l'objet d'une fiche dans le répertoire `patron-architecture/` de la skill `architecture-solution-gabarits`, est décrit dans `06-architecture-solutions.md` et tracé dans un ADR.
-->

#### Excellence opérationnelle

<!-- 
Cette section permet d'identifier et de décrire les besoins en termes d'excellence opérationnelle.
Exemple : **Patron** : besoin couvert, lien avec le pilier.
-->

#### Fiabilité

<!-- 
Cette section permet d'identifier et de décrire les besoins en termes de fiabilité.
Exemple : **Patron** : besoin couvert, lien avec le pilier.
-->

#### Efficacité des performances

<!-- 
Cette section permet d'identifier et de décrire les besoins en termes d'efficacité des performances.
Exemple : **Patron** : besoin couvert, lien avec le pilier.
-->

#### Sécurité

<!-- 
Exemples de besoins fréquents : l'application contient des données sensibles (affaires, renseignements personnels) → chiffrement au repos, en transit et en mémoire ; rotation des clés de chiffrement ; limitation des accès selon le **moindre privilège** ; classification des données.
Exemple : **Patron** : besoin couvert, lien avec le pilier.
-->

#### Optimisation des coûts

<!-- 
Cette section permet d'identifier et de décrire les besoins en termes d'optimisation des coûts.
Exemple : **Patron** : besoin couvert, lien avec le pilier.
-->

#### Développement durable

<!-- 
> Cette section permet d'identifier et de décrire les besoins en termes de développement durable.
Exemple : **Patron** : besoin couvert, lien avec le pilier.
-->

### Matrice de suivi

<!-- 
Matrice de **traçabilité** : lie chaque patron d'architecture aux piliers du Well-Architected Framework (Azure et AWS), aux exigences couvertes, aux ADR et aux tests de vérification. Une ligne par patron. Les fiches des patrons sont disponibles dans le répertoire `patron-architecture/` de la skill `architecture-solution-gabarits`.
-->

| Patron | Piliers (WAF) | Exigences / besoins couverts (`EX-nnn` / `BA-nnn`) | ADR | Test de vérification |
| ------ | ------------- | ---------------------------- | --- | -------------------- |
|        |               |                              |     |                      |

**Tableau 12. Matrice de suivi (traçabilité patrons ↔ piliers ↔ exigences)**

### Critères de qualification

<!-- 
Les critères de qualification valident la réussite de l'initiative. **Les critères d'acceptation doivent être mesurés avec des métriques** (méthode de mesure et cible requises).
-->

| ID        | Nom | Description | Priorité | Métriques de l'existant | Métriques souhaitées (cible) | Méthode de mesure | Responsable affaires | Statut |
| --------- | --- | ----------- | -------- | ----------------------- | ---------------------------- | ----------------- | -------------------- | ------ |
| QUALIF_01 |     |             |          |                         |                              |                   |                      |        |

**Tableau 13. Critères de qualification**

### Non-objectifs

<!-- 
Ce que la solution ne doit **pas** faire (explicite les limites du mandat et évite la dérive du périmètre).
Expliciter les non-objectifs du projet.
-->