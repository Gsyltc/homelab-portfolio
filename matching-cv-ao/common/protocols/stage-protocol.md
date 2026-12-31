# Protocole — exécution d'un stage

Ossature commune à toute fiche de stage. La fiche dit **quoi** et **qui** ; ce protocole dit **comment** se déroule un stage. Les mécanismes concrets (mentions, pièces jointes, statuts) sont définis dans [plateforme](plateforme.md).

> **RÈGLES MANDATORY.** Un stage ne se conclut pas si le **lazy loading**, la **communication** (YAML joint + mention active pour l'A2A ; Markdown focalisé sur la décision pour l'humain) ou le **retour actif** est manquant. Ces règles ne sont **jamais** optionnelles : un doute ⇒ **halt-and-ask**. Source unique : [governance-security](governance-security.md) (§ Communication, § Garde-fous, § Checklist mandatory).

## Cycle en 6 temps

```mermaid
flowchart LR
    E[1 Entrée] --> D[2 Délégation]
    D --> P[3 Production]
    P --> S[4 Sensors]
    S --> G[5 Gate de phase]
    G --> V[6 Validation humaine]
    V -.->|Correction demandée| P
```

| Temps | Acteur | Action |
| --- | --- | --- |
| **1. Entrée** | agent lead | Vérifier `requires_stage` et les `consumes` requis ; charger le contexte **en lazy loading** — uniquement ce qui est nécessaire au stage, jamais les contenus complets par anticipation ([governance-security](governance-security.md) invariant #11). Prérequis manquant ⇒ **halt-and-ask**. |
| **2. Délégation** (si `mode: subagent`) | Coordinateur | Produire le **YAML de mission**, le joindre, poster la **mention active** du lead + le nom du YAML. `mode: inline` ⇒ aucun YAML, le coordinateur exécute. **Pas de prose** |
| **3. Production** | agent lead (+ supports) | Produire les artefacts `produces`, dans la langue de l'humain, et tracer l'avancement sur l'issue. |
| **4. Sensors** | agent qui écrit | **Lancer chaque sensor déclaré** en appliquant son manifeste — procédure unique : [sensors-execution](sensors-execution.md#lancer-un-sensor--procédure-unique). Verdict par règle (`ok` / `ecart` / `indisponible`) consigné. **Advisory** : n'autorise aucun raccourci. |
| **5. Gate de phase** | Coordinateur | **Lancer les verification gates** ([gates.md](../../sensors/gates.md)) et joindre le **rapport de vérification** YAML *avant* la gate humaine. Un écart est signalé, jamais bloquant. |
| **6. Validation humaine** | Coordinateur + Humain | Selon `human_gate` : `none`, `light`, `granular`, `explicit`. Gate **focalisée sur la décision** (décision en tête, faits-clés bornés, options, renvoi au YAML joint) ; **jamais** de recopie/reformulation intégrale du YAML. Clôture par **mention humaine active** + vérification du déclenchement et des `trigger_outcomes`. Boucle **Accepter / Corriger / Rejeter bornée** (voir [governance-security](governance-security.md)). |

## ADR rédigée : contrôle de forme bloquant

Tout agent qui rédige une ADR (création, ou révision avant acceptation) lance le contrôle de forme prévu par ses instructions de rédaction d'ADR. Ce contrôle est **obligatoire et bloquant** : sur un écart ou un contrôle indisponible, l'agent corrige et relance ; le stage n'avance pas (ni revue, ni gate, ni livraison) tant que l'ADR n'est pas conforme. Un agent sans instructions de rédaction d'ADR n'en rédige pas : il le signale.

**Recevabilité** : le compte rendu de l'auteur joint la sortie du contrôle de forme (code 0) de la version revue. Sortie absente, en écart, indisponible ou antérieure à la dernière modification : le reviewer refuse l'ADR avec ce motif, sans la revoir sur le fond ; l'auteur corrige et la remet. Le même contrôle conditionne le passage au gate humain.

## ADR non acceptée : rien n'est engagé

Aucune production, délégation ni livraison qui s'appuie sur une ADR ne démarre tant que ce contrôle n'est pas en code 0 (`$CORE_HOME` = checkout du workflow) :

```bash
python3 "$CORE_HOME/matching-cv-ao/scripts/adr_status.py" --root "<projet>" --adr "<chemin de l'ADR>" --base decisions
```

Avant l'appel, la racine du projet et le chemin de l'ADR respectent `^[A-Za-z0-9/._-]+$` ; sinon halt-and-ask, sans lancer la commande. Autre code que 0 : ne rien engager, consigner le message sur l'issue. Ce contrôle ne remplace ni les revues ni la validation humaine.

**Validation d'une ADR** : `Accepter` / `Corriger : <alternative>` / `Rejeter`. `Rejeter` sur la décision, un choix ou un impact de sécurité refuse l'ADR, qui passe `Rejected` sans rien engager ; sur une autre ligne, il rejette cette ligne seule, sans autre proposition ; si elle est nécessaire à la suite, l'humain est sollicité.

**Remplacement d'une ADR** : quand l'ADR acceptée porte `supersedes`, son auteur met l'ancienne à jour aussitôt après l'acceptation, avant toute suite.

- Remplacement total : `## Status` de l'ancienne devient `Superseded par [ADR-NNNN](fichier.md)` et son `superseded_by` désigne la nouvelle. Le contrôle de statut la refuse alors.
- Remplacement partiel : l'ancienne reste `Accepted` et reçoit une entrée datée dans `## Historique des amendements` qui nomme la partie remplacée.
- Le contrôle de forme est rejoué sur la nouvelle ADR **après** la mise à jour de l'ancienne (bloquant). Sur l'ancienne, un changement de statut n'est pas une rédaction : son résultat est consigné, sans blocage.

## Règles de passage entre agents

- **Mission (Coordinateur → lead)** : type `delegation` du `message A2A` ([governance-security](governance-security.md)). Objectif, périmètre et critères d'acceptation vivent **dans le YAML joint**, jamais en prose dans le fil.
- **Livrable** : agent ↔ agent = **YAML joint** ; agent ↔ humain = **Markdown focalisé sur la décision** (faits-clés, options, renvoi au YAML) — **jamais** de recopie/reformulation intégrale du YAML, jamais l'enveloppe brute.
- **Retour (lead → assigneur), obligatoire et dernière action** : joindre le YAML `retour` (résultat + artefacts), puis poster la **mention active de l'assigneur** + le nom du YAML. C'est ce lien qui déclenche le run de reprise. À la réception, le Coordinateur applique le **contrôle de forme** avant toute reprise (voir § Contrôle de réception).
- **Identité** : UUID/identifiant **résolu à chaque fois**, jamais copié d'une consigne ni codé en dur. Jamais d'auto-mention.
- **`for_each`** : le cycle 3→6 s'exécute une fois par instance de l'artefact nommé.

## Contrôle de réception — retour A2A (Coordinateur)

À la réception d'un retour de délégation, **avant** de reprendre le travail ou de présenter la gate, le Coordinateur vérifie la **forme du commentaire** (pas le fond du livrable, qui relève des artefacts / sensors / gates) :

1. ☑ **Forme conforme** — le commentaire ne contient que la mention active de l'assigneur + le nom du fichier YAML joint. Aucune prose de livrable, aucun résumé, aucun verdict narratif, aucune gate annoncée par le spécialiste.
2. ☑ **YAML de retour joint et exploitable** — l'artefact YAML nommé est bien joint et lisible.

**Retour non conforme** (prose, reformulation du YAML, gate/mention humaine émise par le spécialiste, contenu manquant) :
- **Ne pas propager** : ne pas recopier le contenu non conforme, ne pas le prendre comme source à la place du YAML.
- **Signaler l'écart sur l'issue** (trace admise : signalement d'écart / `halt-and-ask`) en précisant l'écart observé et la forme attendue (mention active + nom du YAML joint, sans prose).
- **Demander un renvoi conforme** au spécialiste par un commentaire A2A minimal (mention active du spécialiste + nom du YAML attendu), sans reformuler le livrable à sa place.
- **Sans boucle infinie** : si le spécialiste renvoie un retour non conforme une **seconde fois**, ou si l'écart bloque la décision, ⇒ **halt-and-ask** à l'humain avec le constat ; ne jamais enchaîner les relances silencieuses.

Ce contrôle est **obligatoire**. Un retour non conforme n'est pas « accepté quand même » : il est corrigé ou escaladé.

## Checklist de sortie / réception A2A — `mode: subagent`

**Côté spécialiste (sortie)** — un stage délégué n'est **terminé** que si les quatre cases sont cochées, dans cet ordre :

1. ☑ **Contexte chargé en lazy loading** — aucun contenu complet (CV, AO, grille) chargé avant le stage qui en a besoin ; le différé est tracé.
2. ☑ **Livrable produit et vérifié** — artefacts `produces` écrits sous `${ROOT_DIRECTORY}`, YAML de retour joint, contrôle passé, piste d'audit posée.
3. ☑ **Retour A2A conforme** — commentaire = **mention active de l'assigneur + nom du YAML joint uniquement** (aucune prose, aucun résumé, aucun verdict narratif) ; identifiant résolu, pas d'auto-mention.
4. ☑ **Déclenchement vérifié** — le run de reprise a bien été déclenché ; sinon **halt-and-ask**, ne pas conclure.

**Côté Coordinateur (réception)** — avant toute reprise / gate : appliquer le § **Contrôle de réception** (forme du commentaire + YAML exploitable) ; retour non conforme ⇒ signaler l'écart, demander un renvoi conforme, escalader en `halt-and-ask` au second échec ou si la décision est bloquée.

Tant qu'une case manque, la tâche est **incomplète** : ne jamais considérer une règle comme optionnelle ni rendre la main comme si le stage était clos.

## Halt-and-ask

Le cycle s'arrête et interroge l'humain dès : livrable impossible ; écart ou contrôle requis ; gate/sensor en écart ; décision structurante non cadrée ; action à impact ou destructive.
