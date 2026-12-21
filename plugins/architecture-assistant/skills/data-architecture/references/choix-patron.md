# Référence — Choisir un ou plusieurs patrons d'architecture de données

Objectif : partir d'un **besoin** et arriver à un ou plusieurs patrons de `patrons/`, avec les combinaisons usuelles et les pièges à éviter. Ensuite seulement, choisir la plateforme (`references/choix-plateforme.md`) et chiffrer l'implémentation (`references/mapping-patrons-plateformes.md`).

## Méthode

1. Formuler le besoin dominant (tableau ci-dessous). Un besoin peut mener à plusieurs patrons.
2. Vérifier les prérequis et les anti-patrons de chaque patron retenu (colonne « Éviter si »).
3. Contrôler la combinaison dans la matrice de compatibilité.
4. Charger uniquement les fiches `patrons/<nom>.md` retenues (détail, pièges, intégrations).
5. Passer au choix de plateforme, puis au mapping patron × plateforme.

## Besoin → patron(s)

| Besoin dominant | Patron(s) | Éviter si |
|-----------------|-----------|-----------|
| Écrire en base et publier un événement sans perte ni doublon (double écriture) | Outbox (producteur) + Inbox (consommateur) | La cohérence à terme avec doublons gérés par ailleurs suffit ; très faible volume |
| Répliquer ou alimenter une cible en quasi temps réel, sans rechargement complet | CDC | Le batch convient ; la source n'expose pas de journal ; très peu de changements |
| Garder l'historique complet, rejouer, requêter l'état à une date | Event sourcing | Seul l'état courant compte ; équipe non formée ; stockage critique |
| Écritures et lectures aux profils très différents, ou à mettre à l'échelle séparément | CQRS | CRUD simple ; cohérence forte exigée entre écriture et lecture |
| Structurer un lakehouse en couches qualité (brut → nettoyé → métier), traçable et rejouable | Medallion | Simple ETL sans couches ; stockage critique |
| Réponse temps réel et résultat précis par lots | Lambda (deux chemins) ou Kappa (un seul chemin, log rejouable) | Latence non critique (le batch suffit) ; pas de log à longue rétention pour Kappa |
| Alimenter l'analytique depuis une base transactionnelle sans toucher au code applicatif | CDC + Medallion | Source sans journal exploitable |
| Publier des événements fiables et projeter des modèles de lecture | Outbox/Inbox + CQRS | Un seul consommateur synchrone suffit |
| Audit complet et analytique des événements | Event sourcing + Medallion (+ CDC pour l'export) | Pas d'exigence d'historique |
| Streaming et analytique sur une seule base de code | Kappa + Medallion | Rejeu long impossible (rétention du log) |

## Matrice de compatibilité

Lecture : ligne × colonne. **++** combinaison courante, **+** possible, **–** redondante ou à justifier.

| | Outbox/Inbox | CDC | Event sourcing | CQRS | Medallion | Lambda/Kappa |
|---|---|---|---|---|---|---|
| **Outbox/Inbox** | | ++ (CDC lit l'outbox) | – (le journal remplace l'outbox) | ++ | + | + |
| **CDC** | ++ | | – (le journal est déjà la source) | + | ++ | ++ |
| **Event sourcing** | – | + (export du journal) | | ++ | + | + (Kappa) |
| **CQRS** | ++ | + | ++ | | + | + (Lambda : serving) |
| **Medallion** | + | ++ | + | + | | ++ |
| **Lambda/Kappa** | + | ++ | + (Kappa) | + | ++ | |

## Pièges de combinaison

- **Empiler sans besoin** : chaque patron ajoute des composants à exploiter. Ne retenir que ceux qui répondent à un besoin nommé.
- **Event sourcing + Outbox** : deux sources de vérité pour la publication. Choisir l'une, sauf besoin d'état courant publié en atomique.
- **CQRS sans plan de cohérence** : définir la latence acceptable du modèle de lecture avant de choisir.
- **Lambda** : deux chemins de code à garder équivalents. Préférer Kappa ou Medallion incrémental si le log est rejouable.
- **Medallion sur CDC** : prévoir la gestion des suppressions et de l'ordre des changements en silver.
- **Patron imposé par la plateforme** : une plateforme ne rend pas un patron utile. Partir du besoin, puis vérifier l'adéquation dans le mapping.

## Raccourci : besoin → fiches à charger

- Fiabilité de messagerie : `patrons/outbox-inbox.md`, `patrons/cdc.md`.
- Alimentation analytique : `patrons/cdc.md`, `patrons/medallion.md`.
- Historique et audit : `patrons/event-sourcing.md`, `patrons/cqrs.md`.
- Temps réel et batch : `patrons/lambda-kappa.md`, `patrons/medallion.md`.

Rappel : le choix final suit `references/aide-a-la-decision.md` (critères pondérés) et se trace dans une ADR.
