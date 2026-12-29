# Protocole — revue (reviewer) Homelab

Trois natures de revue coexistent dans le workflow Homelab, distinctes et non substituables (contrôle qualité central, contrôle sécurité, revue d'ADR de service). Ce protocole est adapté à l'équipe DevOps Homelab (pas d'Architecte cybersécurité dédié ; la sécurité technique est portée par l'**Analyste QA**, le jugement de posture par l'**Architecte de sécurité Homelab**).

## 1. Contrôle qualité central (Tech Lead — advisory)

Portée : aiguillage **GO / RENVOI** au niveau macro. Le Tech Lead vérifie uniquement : (a) le livrable répond-il à la demande et aux paramètres collectés ? (b) est-il du bon type et présent (fichier compose / `.tfvars` contenant les sections attendues, pas un rapport vide) ? (c) un secret en clair saute-t-il aux yeux ? (d) le compte-rendu du spécialiste signale-t-il un blocage ?

- **Jamais** la validité syntaxique, la compatibilité applicative, le hardening ou la cohérence Traefik : ces analyses appartiennent au Spécialiste Docker / Spécialiste Terraform (production / correctif) et à l'Analyste QA (vérification technique).
- **Ordre imposé** : **tout livrable** de la [voie suivie](scopes-and-axes.md) (compose, Terraform ou les deux) passe par l'Analyste QA **avant** l'aiguillage du Tech Lead.
- Doute technique → renvoyer au spécialiste en décrivant le **symptôme** observé (« l'authentification risque d'échouer »), **sans** fournir de diagnostic ni de solution.
- **Classe** `review_class: advisory`. Le contrôle qualité central **ne remplace jamais** le contrôle sécurité ni la validation humaine.

## 2. Contrôle sécurité (Analyste QA + Architecte de sécurité Homelab) — obligatoire, non substituable

Portée : sécurité de base d'un homelab (secrets, exposition réseau, permissions, durcissement Docker/Swarm, cohérence Traefik, absence de `${SNI}`). **Aucune notion de Loi 25 / PCI DSS / GDPR / LPRPDE.**

- **Analyste QA** : contrôle sécurité **technique** (revue adversariale) sur **chaque livrable** de la voie suivie (docker-compose, configuration Terraform ou les deux).
  - Docker : hardening, secrets `_FILE`, exposition, permissions, cohérence Traefik via `traefik-manager-read`.
  - Terraform : structure HCL, cohérence des variables, absence de `${SNI}` (skill `terraform-qa`).
  - Il **contrôle et classifie** (critical / major / warning / info) : tout défaut est consigné dans son rapport YAML (`verdict = RENVOI`, points autosuffisants), jamais adressé au spécialiste.
- **Architecte de sécurité Homelab** : **jugement** de posture (voix adoptée / sollicité pour les décisions structurantes de sécurité et la couche `global` des règles).
- **Déclenché systématiquement** dès qu'un stage produit ou modifie une surface de sécurité (compose, Terraform, hardening, exposition, Traefik, secrets). Le Tech Lead intègre les recommandations **avant** la validation humaine.
- **Plancher SG-3** : aucun contrôle qualité central, aucun gate / sensor advisory ne peut porter, remplacer, conditionner ni court-circuiter ce contrôle. Un « vert » de gate ne dispense jamais du contrôle sécurité.

## 3. Revue d'ADR de service (Analyste QA puis Architecte de sécurité Homelab)

Portée : l'ADR d'un service ou d'une stack (ajout, modification, suppression ou remplacement), produite par [`service-adr`](../stages/cadrage/service-adr.md). Distincte du parcours de revue unique ci-dessous, qui porte sur les livrables de la Production.

- **Deux revues, l'une après l'autre**, chacune par une tâche de revue distincte, jamais par l'auteur de l'ADR (le Tech Lead Homelab). Pas de jointure : le Tech Lead lance la seconde à la remise de la première.
- **Analyste QA** : cohérence avec les ADR existantes, absence de conflit, complétude de la recherche de remplacement, conformité au modèle, présence du tableau des valeurs retenues et concordance avec `parametres.json`.
- **Architecte de sécurité Homelab** : impacts de sécurité de la demande sur le service (exposition, authentification, secrets, données). Revue adversariale, plancher SG-3.
- **Jamais bloquantes** : la tâche passe en revue quelle que soit la gravité ; le Tech Lead lit le rapport, puis la clôt ; les constats sont présentés au gate de l'ADR.
- **Prérequis** : avant d'ouvrir ces revues, le Tech Lead vérifie le prérequis du réveil à la livraison ([`plateforme.md`](plateforme.md)) et s'arrête (halt-and-ask) s'il manque.
- **Sans gate** : aucun renvoi, aucune boucle de correction, aucune nouvelle revue, sauf après un `Corriger` ou un `Rejeter` de l'humain au gate de l'ADR ([`service-adr`](../stages/cadrage/service-adr.md) Step 6). Chaque rapport suit [`report-format.md`](report-format.md) (`review-<agent>-<service>.yaml`) et porte ses notes d'implémentation, que l'auteur reporte telles quelles dans l'ADR.
- **Recevabilité** : le compte rendu de l'auteur joint la sortie du contrôle de forme (code 0) de la version revue. Sortie absente, en écart, indisponible ou antérieure à la dernière modification : le reviewer refuse l'ADR avec ce motif, sans la revoir sur le fond ; l'auteur corrige et la remet. Le même contrôle conditionne le passage au gate humain.
- La revue précède toujours le gate granulaire de l'ADR, qui reste la seule validation de fond.

## Parcours de revue unique (source unique)

Une seule passe QA + sécurité, en fin de Production, sur le lot complet. Les autres textes renvoient ici sans le redécrire.

1. **Production** : aucun reviewer. Les producteurs lancent leurs sensors déterministes ([`stage-protocol.md`](stage-protocol.md) § 4), joignent leur retour, closent leur tâche (étape 1) et rappellent le Tech Lead.
2. **Ouverture** : toutes les tâches de production closes, le Tech Lead vérifie les `sha256` des retours et le prérequis du réveil à la livraison ([`plateforme.md`](plateforme.md) ; absent : halt-and-ask), puis ouvre, **dans le même tour**, les deux tâches de revue (étape 2) : Analyste QA et Architecte de sécurité Homelab, **même version**, lot complet, un message A2A `delegation` chacune. Réveillé à nouveau, il ne recrée jamais des tâches de revue existantes.
3. **Revue** : chaque reviewer analyse le lot **une seule fois**, rédige tous ses points d'un coup (numérotation `P1…` stable, un rapport par livrable et par version) et joint son rapport ([`report-format.md`](report-format.md)). Gravités : `critical`, `major`, `warning`, `info`.
   - Statut de fin et clôture : § Fin de revue.
   - Un retour partiel (une seule des deux revues remise) ne déclenche rien et ne reçoit aucun commentaire.
4. **Jointure** : la livraison des deux revues réveille le Tech Lead ([`plateforme.md`](plateforme.md)). Il attend les deux rapports, les lit et rend **une synthèse unique** : écarts dédoublonnés, classés, points à décision humaine isolés. Il clôt ensuite les tâches de revue (§ Fin de revue).
5. **Suite** :
   - Aucun point ouvert : contrôle qualité central ([`central-quality-control.md`](../stages/production/central-quality-control.md)).
   - Constat critique / majeur ou décision humaine : branchement par gravité et arbitrage humain ([`central-quality-control.md`](../stages/production/central-quality-control.md) Step 0 bis).
   - Constats non critiques seulement : un seul lot de correctifs par livrable.
6. **Après correctifs** : **aucune nouvelle tâche**. Le Tech Lead rouvre la tâche du producteur par une délégation A2A (mention + YAML `delegation` avec le lot et `points_corriges`). À la remise, il rouvre de la même façon les deux tâches de revue existantes, **une seule fois** :
   - Chaque reviewer vérifie les éléments listés et leurs **effets directs** (ex. variable renommée, cohérence Traefik, cohérence compose ↔ tfvars), sans refaire la revue complète.
   - Effet de bord nouveau : ajouté comme **nouveau point**. Modification hors liste : signalée dans son rapport.
7. **Interventions humaines** : deux points, aucun autre hors halt-and-ask. D'abord l'arbitrage des impacts significatifs (étape 5, `central-quality-control` Step 0 bis), puis la validation granulaire du travail final, seul gate de validation contraignant (invariant).

Garde-fous inchangés : deux reviewers, deux rapports, SG-1..6 et plancher SG-3. Aucun reviewer ne s'adresse à l'humain : le Tech Lead présente seul la synthèse ([`output-format.md`](output-format.md)).

```mermaid
flowchart LR
    P[Production - sensors seuls] --> O[Ouverture - sha256 verifies]
    O --> QA[Revue QA technique]
    O --> DS[Revue securite - posture]
    QA --> J[Jointure - deux rapports remis]
    DS --> J
    J --> SY[Synthese unique Tech Lead]
    SY --> CQ[Controle qualite central]
    CQ --> VH[Validation humaine granulaire]
    SY -.->|lot de correctifs| P
```

- Le contrôle qualité central **prépare** le gate humain ; il ne remplace ni la QA ni la revue sécurité.
- Un constat sécurité critique / majeur déclenche un arrêt avec question à l'humain, **avant** la validation granulaire.

## Fin de revue

Le reviewer joint son rapport YAML `review-<agent>-<stack>.yaml` à sa tâche de revue, puis pose le statut selon ses points. Il ne mentionne personne et ne commente rien de plus.

| Cas | Statut de sa tâche |
| --- | --- |
| Aucun écart `critical` ni `major` | en revue |
| Au moins un écart `critical` ou `major` | bloqué |
| Revue d'ADR de service (§ 3), quelle que soit la gravité | en revue |

- Le reviewer pose ce statut à chaque passe (revue, re-contrôle, revue d'ADR), même si la tâche paraît déjà close.
- **Clôture par le Tech Lead.** Il clôt chaque tâche de revue après avoir lu son rapport, même quand une consigne générique réserve le statut terminé à l'humain. Une tâche bloquée est close par lui quand l'écart est levé (re-revue conforme, ou décision humaine tracée qui l'accepte).
- **Écart critique ou majeur : halt-and-ask.** Le Tech Lead bloque l'issue parente, interroge l'humain (synthèse) et le **notifie**.
- **Revue impossible à remettre** (aucun rapport exploitable) : le reviewer écrit le motif en une ligne sur sa tâche, sans mention, et la passe en bloqué (revue d'ADR : en revue).
- **Revue arrêtée sans rapport** (motif ci-dessus, run en échec ou terminé sans statut) : au réveil, le Tech Lead la relance une fois, dans la même tâche (délégation A2A, puis en cours). Second arrêt sans rapport : halt-and-ask.
- Corps, nom du fichier et reprise : [`report-format.md`](report-format.md) § « Geste de fin de mission ».
- Rapport absent : la revue reste **ouverte**.
