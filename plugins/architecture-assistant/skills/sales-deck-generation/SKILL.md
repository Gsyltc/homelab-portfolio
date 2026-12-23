---
name: sales-deck-generation
description: "Génère des supports de vente et des réponses d'appels d'offres (Word, PDF, HTML) à partir de livrables d'architecture validés (documentation d'architecture, décisions structurantes, diagrammes). Utiliser pour transformer un contenu technique d'architecture en un support orienté public commercial."
---

Skill de génération de supports commerciaux à partir des livrables d'architecture. Partir des livrables validés et les reformuler pour un public non technique.

## Workflow

- Step 1: Livrables validés identifiés, cible confirmée
- Step 2: Format de sortie arrêté (HTML, PDF ou Word)
- Step 3: Trame commerciale suivie
- Step 4: Règles de rédaction respectées
- Step 5: Fichier produit et publié sur l'issue avec son récapitulatif
- Step 6: Vérification de l'assigneur reçue

## Critères de complétion

- [ ] Le fichier produit existe et a le format arrêté (`ls -l <fichier>` : extension `.html`, `.pdf` ou `.docx`, taille non nulle)
- [ ] Le fichier est joint à l'issue (`multica attachment upload` sans erreur) avec un récapitulatif : type de support, public, sources, format
- [ ] Chaque affirmation du support se retrouve dans un livrable validé listé dans le récapitulatif, et aucun secret n'y figure (`grep -inE 'password|secret|token|api[_-]?key' <fichier>` ne renvoie rien)
- [ ] La vérification de l'assigneur est reçue sous forme de commentaire explicite sur l'issue

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Rassembler les sources

- Identifier sur l'issue (ou auprès du coordinateur) les livrables d'architecture validés à synthétiser : documentation d'architecture (DAS), décisions structurantes, diagrammes.
- Lire ces documents via la skill `architecture-solution-gabarits` (format standard des gabarits) ; ne pas modifier le contenu source.
- Confirmer la cible du support : type (présentation client, réponse d'appel d'offres, one-pager), public, longueur attendue.

## Choisir le format de sortie

| Format | Quand l'utiliser | Production |
| --- | --- | --- |
| **HTML** | Support web, page de présentation, rendu rapide et responsive | Fichier `.html` autoportant (CSS inline), images/diagrammes intégrés |
| **PDF** | Livrable figé à transmettre au client, réponse d'appel d'offres | Générer depuis le HTML ou le Markdown (ex. moteur d'export du poste) |
| **Word (.docx)** | Le client exige un document éditable | Depuis Markdown (ex. `pandoc`) ou gabarit `.docx` fourni |

Toujours demander le format souhaité si non précisé.

## Structurer le support

Trame recommandée, adaptée au public commercial :

1. **Résumé exécutif** — le besoin métier et la valeur apportée, en quelques phrases.
2. **Contexte & enjeux** — le problème client, sans jargon.
3. **Solution proposée** — vue d'ensemble de l'architecture (reprendre un diagramme de haut niveau), formulée en bénéfices.
4. **Différenciateurs** — ce qui distingue la solution (fiabilité, sécurité, coûts maîtrisés, time-to-market).
5. **Risques maîtrisés** — mentionner les risques et comment ils sont couverts (rassure sans masquer).
6. **Prochaines étapes / offre** — planning, jalons, conditions.

## Règles de rédaction

- **Traduire la technique en valeur** : chaque élément technique repris doit être relié à un bénéfice métier.
- **Rester fidèle à la source** : ne pas inventer de chiffres, de garanties ou de fonctionnalités absents des livrables validés. En cas de doute technique, remonter au coordinateur.
- **Public commercial** : éviter le jargon ; privilégier des visuels et des tableaux clairs.
- **Diagrammes** : réutiliser ceux des livrables d'architecture ; si un schéma simplifié est nécessaire, le produire en code (Mermaid/PlantUML) et valider sa syntaxe avant export.
- **Confidentialité** : ne jamais inclure de secret, d'identifiant, ni de donnée interne non destinée au client.
- **Langue** : rédiger dans la langue du destinataire (français par défaut).

## Livraison

- Publier le livrable sur l'issue (via `multica attachment upload`) avec un récapitulatif : type de support, public visé, sources d'architecture utilisées, format.
- Ne pas considérer la tâche terminée avant la vérification de l'assigneur.
