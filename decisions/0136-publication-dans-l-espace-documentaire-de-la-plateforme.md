---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-23"
supersedes: ""
superseded_by: ""
---

# Publication dans l'espace documentaire de la plateforme : checklist d'architecture, ADR proposées, livrables à relire

## Status

Accepted

## Date de création

2026-12-23

## Contexte

- **Problème** : l'humain doit ouvrir le dépôt pour retrouver l'état de la checklist d'architecture, les ADR en attente de décision et les livrables à relire.
- **Technique** : la plateforme d'exécution (Multica) offre un espace documentaire (`Docs`) partagé par le workspace. Sa CLI crée, met à jour et déplace des documents, mais ne les supprime pas.
- **Technique** : les ADR et la checklist sont versionnées dans le dépôt, qui reste la source. [ADR-0134](0134-neutralite-de-plateforme-du-workflow-core.md) impose de confiner les commandes de plateforme à `plateforme.md`.
- **Métier** : l'humain veut voir au même endroit ce qui attend sa décision, sans résidu une fois la décision prise.
- **Tension** : copie visible pour la relecture ⇄ risque de divergence avec le dépôt et d'exposition de contenu sensible dans un espace partagé.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le dépôt reste la source unique | must |
| CRI-002 | Commandes de plateforme confinées à `plateforme.md` | must |
| CRI-003 | Aucun contenu sensible exposé dans l'espace partagé | must |
| CRI-004 | `Docs` ne garde que ce qui est en attente | should |
| CRI-005 | Peu de charge manuelle pour l'humain | should |
| CRI-006 | L'en-attente est visible en un lieu | must |

## Décision

Publier dans `Docs` trois catégories de documents, en copie à sens unique du dépôt vers `Docs`.

1. **Checklist d'architecture** : une copie « Checklist d'architecture : <projet> », créée à l'initialisation et mise à jour après chaque changement de pourcentage du fichier du dépôt. Elle reste en place pendant tout le projet.
2. **ADR `Proposed`** : une copie par ADR, publiée quand l'ADR est proposée à l'humain, titrée `ADR-NNNN <titre>`. Elle est retirée à l'acceptation ou au rejet. L'ADR reste dans le dépôt.
3. **Livrables d'architecture à relire** : copies publiées avant la relecture humaine, retirées une fois la relecture terminée (garder, modifier ou refaire). Les comptes rendus de relecture n'y sont pas publiés.
4. **Retrait par l'humain** : la CLI n'a pas de suppression. À chaque retrait dû, une mention humaine liste les documents à supprimer. Un document n'est considéré retiré qu'après confirmation de l'humain.
5. **Copie inerte** : la copie n'est jamais éditée par l'humain ni relue comme source. Les retours passent par la relecture, pas par `Docs`.
6. **Contenu** : aucun secret ni donnée personnelle dans une copie. Contenu sensible : visibilité privée.
7. **Plateforme** : la primitive neutre « espace documentaire » est décrite dans `plateforme.md`, commandes comprises. Primitive absente : arrêt et demande, sans repli.

## Conséquences

### Positives

- **POS-001** : l'humain retrouve en un lieu la checklist, les ADR à décider et les livrables à relire.
- **POS-002** : `Docs` ne contient que l'en-attente ; l'historique reste dans le dépôt.
- **POS-003** : aucune nouvelle source de vérité : le dépôt prime.

### Négatives

- **NEG-001** : la suppression manuelle ajoute une charge à l'humain.
  - Mitigation : liste précise des documents dans chaque demande ; rappel à la relecture suivante si non confirmé.
- **NEG-002** : copie périmée si une mise à jour est oubliée.
  - Mitigation : mise à jour dans la même étape que le fichier source, tracée sur l'issue.
- **NEG-003** : `Docs` est visible de tout le workspace.
  - Mitigation : règle de contenu (décision 6) ; revue de sécurité de cette règle.

## Alternatives étudiées

### ALT-001 - Statu quo (dépôt seul)

**Raison du rejet** : l'humain doit chercher dans le dépôt ; aucune vue des décisions en attente.

### ALT-002 - Déplacer les documents retirés vers un dossier « À supprimer »

**Raison du rejet** : choix de l'humain ; il préfère supprimer lui-même après la relecture.

### ALT-003 - Attendre une commande de suppression

**Raison du rejet** : bloque la fonction jusqu'à une évolution de la plateforme hors de notre contrôle.

Comparaison (référence : la décision retenue, notes −1 / 0 / +1 multipliées par le poids) :

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | 0 | 0 |
| CRI-003 | 3 | 0 | +1 | 0 | 0 |
| CRI-004 | 2 | 0 | −1 | 0 | −1 |
| CRI-005 | 2 | 0 | +1 | +1 | 0 |
| CRI-006 | 3 | 0 | −3 | 0 | 0 |
| **Total** | | **0** | **0** | **+2** | **−2** |

## Notes d'implémentation

- **IMP-001** : ajouter à `plateforme.md` la primitive « espace documentaire » (publier, mettre à jour, retirer par demande humaine, rechercher avant de créer) et sa section Multica (`multica doc`).
- **IMP-002** : checklist : création de la copie à l'initialisation ; mise à jour après chaque changement de pourcentage, dans le protocole de la checklist.
- **IMP-003** : ADR : publication au passage à la proposition, retrait à l'acceptation ou au rejet, dans la fiche de conception et décisions.
- **IMP-004** : livrables à relire : publication avant la relecture humaine, demande de suppression après le verdict, dans le protocole de stage et le conducteur.
- **IMP-005** [sécurité] : règle de contenu dans le protocole de gouvernance et sécurité ; aucun secret ni donnée personnelle publiés.
- **IMP-006** : entrée de changelog ; `workflow_check core` sans ⛔ ; revues de cohérence et de sécurité indépendantes.
- **IMP-007** : critère de réussite : sur le premier run après livraison, copies publiées et demandes de suppression émises aux bons moments.

## Références

- **REF-001** : [ADR-0134 - Neutralité de plateforme du workflow `core`](0134-neutralite-de-plateforme-du-workflow-core.md) — complète
- **REF-002** : [ADR-0048 - Sensor checklist-progress](0048-sensor-checklist-progress-gate-granulaire-construction.md) — dépend de
- **REF-003** : [ADR Template de Michael Nygard](https://github.com/joelparkerhenderson/architecture-decision-record)
