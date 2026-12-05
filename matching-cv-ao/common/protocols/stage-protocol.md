# Protocole — exécution d'un stage

Ossature commune à toute fiche de stage. La fiche dit **quoi** et **qui** ; ce protocole dit **comment** se déroule un stage. Les mécanismes concrets (mentions, pièces jointes, statuts) sont définis dans [plateforme](plateforme.md).

> **RÈGLES MANDATORY.** Un stage ne se conclut pas si le **lazy loading**, la **communication** (YAML joint + mention active pour l'A2A ; Markdown détaillé pour l'humain) ou le **retour actif** est manquant. Ces règles ne sont **jamais** optionnelles : un doute ⇒ **halt-and-ask**. Source unique : [governance-security](governance-security.md) (§ Communication, § Garde-fous, § Checklist mandatory).

## Cycle en 6 temps

```mermaid
flowchart LR
    E[1 Entrée] --> D[2 Délégation]
    D --> P[3 Production]
    P --> S[4 Sensors]
    S --> G[5 Gate de phase]
    G --> V[6 Validation humaine]
    V -.->|Modify / Redo| P
```

| Temps | Acteur | Action |
| --- | --- | --- |
| **1. Entrée** | agent lead | Vérifier `requires_stage` et les `consumes` requis ; charger le contexte **en lazy loading** — uniquement ce qui est nécessaire au stage, jamais les contenus complets par anticipation ([governance-security](governance-security.md) invariant #11). Prérequis manquant ⇒ **halt-and-ask**. |
| **2. Délégation** (si `mode: subagent`) | Coordinateur | Produire le **YAML de mission**, le joindre, poster la **mention active** du lead + le nom du YAML. `mode: inline` ⇒ aucun YAML, le coordinateur exécute. **Pas de prose** |
| **3. Production** | agent lead (+ supports) | Produire les artefacts `produces`, dans la langue de l'humain, et tracer l'avancement sur l'issue. |
| **4. Sensors** | agent qui écrit | **Lancer chaque sensor déclaré** en appliquant son manifeste — procédure unique : [sensors/README](../../sensors/README.md#lancer-un-sensor--procédure-unique). Verdict par règle (`ok` / `ecart` / `indisponible`) consigné. **Advisory** : n'autorise aucun raccourci. |
| **5. Gate de phase** | Coordinateur | **Lancer les verification gates** ([gates.md](../../sensors/gates.md)) et joindre le **rapport de vérification** YAML *avant* la gate humaine. Un écart est signalé, jamais bloquant. |
| **6. Validation humaine** | Coordinateur + Humain | Selon `human_gate` : `none`, `light`, `granular`, `explicit`. Gate **focalisée sur la décision** (décision en tête, faits-clés bornés, options, renvoi au YAML joint) ; **jamais** de recopie/reformulation intégrale du YAML. Clôture par **mention humaine active** + vérification du déclenchement et des `trigger_outcomes`. Boucle **Keep / Modify / Redo bornée** (voir [governance-security](governance-security.md)). |

## Règles de passage entre agents

- **Mission (Coordinateur → lead)** : type `delegation` du `message A2A` ([governance-security](governance-security.md)). Objectif, périmètre et critères d'acceptation vivent **dans le YAML joint**, jamais en prose dans le fil.
- **Livrable** : agent ↔ agent = **YAML joint** ; agent ↔ humain = **Markdown focalisé sur la décision** (faits-clés, options, renvoi au YAML) — **jamais** de recopie/reformulation intégrale du YAML, jamais l'enveloppe brute.
- **Retour (lead → assigneur), obligatoire et dernière action** : joindre le YAML `retour` (résultat + artefacts), puis poster la **mention active de l'assigneur** + le nom du YAML. C'est ce lien qui déclenche le run de reprise.
- **Identité** : UUID/identifiant **résolu à chaque fois**, jamais copié d'une consigne ni codé en dur. Jamais d'auto-mention.
- **`for_each`** : le cycle 3→6 s'exécute une fois par instance de l'artefact nommé.

## Checklist de sortie — `mode: subagent`

Un stage délégué n'est **terminé** que si les quatre cases sont cochées, dans cet ordre :

1. ☑ **Contexte chargé en lazy loading** — aucun contenu complet (CV, AO, grille) chargé avant le stage qui en a besoin ; le différé est tracé.
2. ☑ **Livrable produit et vérifié** — artefacts `produces` écrits sous `${ROOT_DIRECTORY}`, YAML de retour joint, contrôle passé, piste d'audit posée.
3. ☑ **Lien de retour actif posé** — mention de l'assigneur + nom du YAML, identifiant résolu, pas d'auto-mention.
4. ☑ **Déclenchement vérifié** — le run de reprise a bien été déclenché ; sinon **halt-and-ask**, ne pas conclure.

Tant qu'une case manque, la tâche est **incomplète** : ne jamais considérer une règle comme optionnelle ni rendre la main comme si le stage était clos.

## Halt-and-ask

Le cycle s'arrête et interroge l'humain dès : livrable impossible ; écart ou contrôle requis ; gate/sensor en écart ; décision structurante non cadrée ; action à impact ou destructive.
