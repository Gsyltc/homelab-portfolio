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
| ----------------- | ----------- | ----------- |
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
| Alimenter un entrepôt ou un lac par lots depuis plusieurs sources | ETL / ELT | Faible latence requise (CDC) ; sources lisibles sans copie (Data virtualization) |
| Interroger des sources hétérogènes sans les copier | Data virtualization | Requêtes lourdes et répétées sur de gros volumes ; sources fragiles |
| Renvoyer des résultats analytiques vers un CRM, un ERP ou une application | Reverse ETL | Écriture transactionnelle ou faible latence (Outbox/Inbox, publication-abonnement) |
| Donner un accès en lecture à un partenaire ou à un autre domaine sans copie | Data sharing | Le consommateur doit modifier les données ; contrat de partage non défini |
| Décentraliser la responsabilité des données vers les domaines métier | Data mesh (+ Data sharing) | Petite organisation ; domaines sans compétences données |
| Intégrer des sources changeantes avec historique complet, puis servir la BI | Data Vault et modélisation dimensionnelle (+ Medallion) | Entrepôt simple à source unique |

## Matrice de compatibilité

Lecture : ligne × colonne. **++** combinaison courante, **+** possible, **–** redondante ou à justifier.

| | Outbox/Inbox | CDC | Event sourcing | CQRS | Medallion | Lambda/Kappa |
| --- | --- | --- | --- | --- | --- | --- |
| **Outbox/Inbox** | | ++ (CDC lit l'outbox) | – (le journal remplace l'outbox) | ++ | + | + |
| **CDC** | ++ | | – (le journal est déjà la source) | + | ++ | ++ |
| **Event sourcing** | – | + (export du journal) | | ++ | + | + (Kappa) |
| **CQRS** | ++ | + | ++ | | + | + (Lambda : serving) |
| **Medallion** | + | ++ | + | + | | ++ |
| **Lambda/Kappa** | + | ++ | + (Kappa) | + | ++ | |

Patrons d'intégration et de modélisation (colonnes : patrons de la matrice ci-dessus).

| | Outbox/Inbox | CDC | Event sourcing | CQRS | Medallion | Lambda/Kappa |
| --- | --- | --- | --- | --- | --- | --- |
| **ETL / ELT** | – | + (CDC pour la faible latence, ELT pour le reste) | – | + | ++ | + (chemin batch de Lambda) |
| **Data virtualization** | – | + (alternative à la copie) | – | ++ (modèle de lecture virtuel) | + | + (serving) |
| **Reverse ETL** | – | + | – | + | ++ (depuis gold) | – |
| **Data sharing** | – | + | – | + | ++ (partage de gold) | – |
| **Data mesh** | + | + | + | + | + (par domaine) | + |
| **Data Vault et modélisation dimensionnelle** | – | ++ (alimentation) | + | + | ++ (silver / gold) | – |

Entre eux : ETL/ELT + Data Vault et dimensionnel (++) ; Data mesh + Data sharing (++) ; Data virtualization + Data mesh (+, vues par domaine) ; ETL/ELT + Reverse ETL (+, boucle entrepôt ↔ applications).

## Pièges de combinaison

- **Empiler sans besoin** : chaque patron ajoute des composants à exploiter. Ne retenir que ceux qui répondent à un besoin nommé.
- **Event sourcing + Outbox** : deux sources de vérité pour la publication. Choisir l'une, sauf besoin d'état courant publié en atomique.
- **CQRS sans plan de cohérence** : définir la latence acceptable du modèle de lecture avant de choisir.
- **Lambda** : deux chemins de code à garder équivalents. Préférer Kappa ou Medallion incrémental si le log est rejouable.
- **Medallion sur CDC** : prévoir la gestion des suppressions et de l'ordre des changements en silver.
- **Data virtualization à la place d'un entrepôt** : les requêtes analytiques lourdes retombent sur les sources. Matérialiser ce qui est lu souvent.
- **Reverse ETL sans règle de priorité** : définir quelle donnée fait foi (entrepôt ou application) avant de synchroniser.
- **Data mesh sans gouvernance fédérée** : les silos reviennent. Commencer par un ou deux domaines.
- **Patron imposé par la plateforme** : une plateforme ne rend pas un patron utile. Partir du besoin, puis vérifier l'adéquation dans le mapping.

## Patrons applicatifs à associer

Patrons applicatifs et d'intégration de services usuels, hors de cette skill, à associer aux patrons de données :

| Patron de données | Patrons applicatifs usuels |
| ------------------- | ---------------------------- |
| Outbox / Inbox | Publisher-Subscriber, Competing Consumers, Retry |
| CDC | Publisher-Subscriber, Anti-Corruption Layer (isoler le modèle source) |
| Event sourcing | Compensating Transaction, Saga |
| CQRS | Materialized View, Index Table, Cache-Aside |
| Medallion, ETL / ELT | Pipes and Filters, Claim Check (gros messages) |
| Data sharing, Reverse ETL | Valet Key (accès délégué), Gatekeeper |
| Data mesh | Choreography, Strangler Fig (migration progressive) |
| Mise à l'échelle des données | Sharding, Queue-Based Load Leveling |

## Raccourci : besoin → fiches à charger

- Fiabilité de messagerie : `patrons/outbox-inbox.md`, `patrons/cdc.md`.
- Alimentation analytique : `patrons/cdc.md`, `patrons/medallion.md`.
- Historique et audit : `patrons/event-sourcing.md`, `patrons/cqrs.md`.
- Temps réel et batch : `patrons/lambda-kappa.md`, `patrons/medallion.md`.
- Intégration par lots : `patrons/etl-elt.md`, `patrons/data-virtualization.md`.
- Diffusion des données : `patrons/reverse-etl.md`, `patrons/data-sharing.md`.
- Organisation et modélisation : `patrons/data-mesh.md`, `patrons/data-vault-dimensionnel.md`.

Rappel : le choix final suit `references/aide-a-la-decision.md` (critères pondérés) et se trace dans une ADR.
