# Protocole — exécution générique d'un stage

Cycle standard qu'un stage suit, quel que soit sa phase. Il ne se substitue jamais aux instructions propres de la fiche de stage ; il en fixe l'ossature commune, adaptée au moteur A2A de la plateforme d'exécution (mentions actives, statut d'issue, piste d'audit sur l'issue ; mécanismes concrets : [`plateforme.md`](plateforme.md)).

## Cycle de livrable d'un spécialiste (cadre macro)

Tout livrable confié à un spécialiste (architecte ou expert de domaine) suit **deux stages**, plus un stage de revue **réservé à l'ADR**. Le **spécialiste est le pivot unique** qui fait avancer son artefact par mention A2A. Ce cadre macro structure la production d'un livrable ; le « Cycle en 6 temps » ci-dessous reste la mécanique interne d'exécution d'un stage délégué.

```mermaid
flowchart TB
    subgraph S1["Stage 1 - Production"]
        SP["Step 1 - Spécialiste produit le livrable"]
    end
    subgraph S2["Stage 2 - Revues de l'ADR seulement (sans gate)"]
        RC["Step 1 - Revue de cohérence"] --> RS["Step 2 - Revue de sécurité"]
    end
    subgraph S3["Stage 3 - Finalisation par le spécialiste"]
        CR["Step 1 - Compte rendu<br/>prose réduite - sections fixes"] --> FI["Step 2 - Finalisation de l'issue, gate si requis"]
    end
    SP -->|"livrable de Construction"| CR
    SP -->|"ADR : mention"| RC
    RC -->|"rapport à l'auteur"| SP
    RS -->|"rapport à l'auteur"| SP
    SP -->|"revues closes"| CR
    FI -->|"mention"| CO["Coordinateur"]
```

- **Stage 1 — Production.**
  - *Step 1* : le **spécialiste** produit le livrable. L'expert de méthodologie (OpenSpec Expert) n'intervient pas ici : il a rédigé la spécification au stage de proposition, et son rangement des tâches désigne le travail du spécialiste. Pour un livrable de Construction : aucune revue, il passe au Stage 3. Pour une ADR : il mentionne le **Reviewer de cohérence** puis **termine son tour** (il n'attend pas la revue dans son run) ; aucun lien actif vers le coordinateur (encadré « Fenêtre de pose » ci-dessous).
- **Stage 2 — Revues de l'ADR (successives, sans gate).** Les deux revues transitent par l'auteur de l'ADR (voir [`reviewer.md`](reviewer.md), encadré « Le reviewer d'ADR retourne toujours à l'auteur »).
  - *Step 1 — Revue de cohérence* : le reviewer mentionne l'auteur, qui sollicite le Step 2.
  - *Step 2 — Revue de sécurité* : le reviewer mentionne l'auteur, qui passe au Stage 3.
  - Aucun RENVOI : les notes d'implémentation sont reportées dans l'ADR, sans nouvelle revue.
  - La revue de sécurité **ciblée de la proposition** (conditionnelle, avant le gate de la proposition) ne passe pas par ce cycle : elle suit le parcours du contrôle final (tâche passée en revue sans mention, un seul réveil du coordinateur) — [`reviewer.md`](reviewer.md), § 2, et [`openspec-proposal`](../stages/inception/openspec-proposal.md), Step 5.
  - Les livrables de Construction sont contrôlés une seule fois par le contrôle final ([`security-consistency-check`](../stages/construction/security-consistency-check.md)).
- **Stage 3 — Finalisation (par le spécialiste).**
  - *Step 1* : compte rendu en **prose réduite et sections fixes** (`## Résumé` · `## Sensors` *(si sensors déclarés dans le stage)* · `## Points bloquants` *(si blocage)* · `## Décisions à prendre` *(uniquement si l'humain doit intervenir, avec mention humaine active — jamais sur un retour A2A vers un agent)*) — forme imposée par [`output-format.md`](output-format.md), source unique.
  - *Step 2* : finalisation de l'issue (gate humain si requis), puis mention du coordinateur (lien de retour actif).

> **Fenêtre de pose du lien de retour vers le coordinateur (invariant, durcissement anti-wake parasite).** Un spécialiste (auteur du livrable) ne pose une **mention active** vers le coordinateur qu'au **Stage 3**, une fois les revues requises closes — pour une ADR, les deux revues du Stage 2 ; pour un livrable de Construction, dès la production achevée. Pendant les **Stages 1 et 2**, le coordinateur est désigné **en texte clair uniquement** (« reviens vers moi, Architecture Solution & Intégration »), **jamais par un lien actif**. Un lien actif vers le coordinateur posé **avant** la clôture des revues d'une ADR est un **réveil parasite** et constitue un **écart de flux A2A**. Cette fenêtre **prolonge** la règle « anti-wake parasite » (aucune auto-mention active ; lien de retour posé par l'agent délégataire, UUID résolu dynamiquement — voir [`governance-security.md`](governance-security.md), « Règle A2A ») : elle fixe le ***quand*** du lien de retour, sans en relâcher aucune autre condition.

> **Décision structurante : ADR d'abord (garde-fou inchangé).** Sur impact **structurant**, le flux **ADR d'abord** s'applique en premier (ADR produite → revue de cohérence → revue de sécurité → `ADR Proposée` → gate humaine — voir [`../stages/inception/design-and-decisions.md`](../stages/inception/design-and-decisions.md), « Flux ADR — impact structurant = Oui », et l'orchestration des issues dans [`../stages/inception/deliverables-breakdown.md`](../stages/inception/deliverables-breakdown.md)). Les livrables aval ne suivent le présent cycle qu'**après acceptation de l'ADR**.

## Cycle en 6 temps

```mermaid
flowchart LR
    E[1 Entree] --> D[2 Delegation A2A]
    D --> P[3 Production]
    P --> S[4 Sensors a l ecriture]
    S --> G[5 Verification gate a la frontiere]
    G --> V[6 Validation humaine granulaire]
    V -.->|Corriger / texte libre| P
```

### 1. Entrée — pré-requis et contexte
- Vérifier que les `requires_stage` sont satisfaits et que les artefacts `consumes` (marqués `required: true`) existent. Sinon : **halt-and-ask** (ne jamais deviner).
- Charger, **à la demande**, uniquement le contexte nécessaire au stage (chargement optimisé — voir `conductor.md`).
- **À réception d'une délégation, le délégataire recharge sa fiche de stage (le *quoi* de son étape) et les protocoles qu'elle cite** — ceux listés dans le message A2A `delegation` —, rien d'autre. Chargement ciblé et paresseux ; ne pas relire le workflow en entier. Le message porte aussi `core_home` (racine du checkout `homelab-portfolio`) pour lancer sensors, gates et hook sans re-chercher le harnais.

### 2. Délégation A2A (si `mode: subagent | pipeline | mob`)
- Le coordinateur **téléverse un fichier YAML (message A2A, type `delegation`)** en pièce jointe, puis poste un **commentaire minimal** : une **mention active** de l'agent + le **nom du fichier joint**, sans prose de mission. Le YAML joint porte la **mission claire** : objectif, périmètre, critères d'acceptation et **`sensors_a_executer`** (la liste des sensors que l'agent délégataire devra lancer, reprise du champ `sensors:` de la fiche de stage), ainsi que **`core_home`** (racine du checkout du harnais) et la **fiche de stage + protocoles à recharger** (temps 1, dont [`plateforme.md`](plateforme.md)). La mission est **autosuffisante** : l'agent délégataire démarre sans le contexte du coordinateur, le YAML **reporte donc explicitement les décisions amont** qui cadrent le livrable (option retenue, contraintes, exclusions, dépendances) — en particulier, sur impact structurant, les directives tirées de l'**ADR acceptée** (voir [`../stages/inception/deliverables-breakdown.md`](../stages/inception/deliverables-breakdown.md), « Mission déléguée — contenu obligatoire »). Le coordinateur **nomme en texte clair** l'agent vers qui revenir en fin de tâche (lui-même, « reviens vers moi, Architecture Solution & Intégration ») **sans poser de lien de mention actif vers lui-même** (anti-wake parasite — voir [`governance-security.md`](governance-security.md), « Règle A2A »). La **pose du lien de retour actif revient à l'agent délégataire** (temps 3 + checklist de sortie). Schéma du message A2A : source unique dans [`governance-security.md`](governance-security.md), « Schéma du message A2A ».
- **Étiquette de méthodologie** : l'issue confiée à l'**OpenSpec Expert** porte l'étiquette `OpenSpec` si la plateforme fournit la primitive « Étiquette » ([`plateforme.md`](plateforme.md)). Posée par le premier des deux qui agit (le coordinateur ou l'OpenSpec Expert), de façon idempotente.
- **Ne jamais deviner un identifiant** : le résoudre par l'annuaire d'agents ([`plateforme.md`](plateforme.md)). Vérifier l'accusé de déclenchement après chaque mention.
- La **topologie** dépend du `mode` (voir [`stage-definition.md`](stage-definition.md)) : `subagent` = hub-and-spoke (chaque support en rayon aveugle) ; `pipeline` = supports chaînés dans l'ordre déclaré ; `mob` = supports en parallèle contre le brouillon du lead, une ronde d'objection bornée. `pipeline` / `mob` exigent `support_agents` non vide.
- Si `mode: inline`, le coordinateur (ou l'agent porteur) exécute directement (supports = voix adoptées).
- Si `for_each` est déclaré, le cycle 3→6 s'exécute **une fois par instance** de l'artefact nommé.

### 3. Production
- La fonction `lead_agent` produit les artefacts `produces`, dans la langue de l'humain, sans secret, diagrammes en code à syntaxe validée.
- Chaque décision structurante est tracée dans le registre de décisions du projet.
- L'agent trace son avancement sur l'issue (piste d'audit au fil de l'eau).

> ⛔ **UN STAGE DÉLÉGUÉ N'EST JAMAIS TERMINÉ SANS LIEN DE RETOUR ACTIF.** Produire le livrable ne suffit pas : tant que le lien de mention actif vers l'assigneur n'est pas posé, le coordinateur n'est pas prévenu et la chaîne A2A reste rompue (c'est l'écart constaté sur ORIG-62 / ORIG-63 : le travail livré, mais le coordinateur jamais réveillé).

- **Retour de délégation (obligatoire, à la charge de l'agent délégataire)** : en fin de production, l'agent `lead_agent` passe l'issue au statut en revue, **téléverse un fichier YAML (message A2A, type `retour`)** portant `resultat` + **`sensors_resultats`** (les verdicts rendus par `sensor.py` pour chaque sensor de `sensors_a_executer`) + la liste des `artefacts` produits, puis poste un **commentaire minimal** clos par la **mention active** de **l'agent qui l'a délégué** (le coordinateur) + le **nom du fichier YAML de retour joint** — sans prose de livrable ni rapport de sensors dans le fil. L'identifiant est **résolu à chaque fois** par l'annuaire d'agents (à partir du **nom** de l'assigneur donné en texte clair dans la mission), **jamais copié depuis la consigne de délégation ni codé en dur**. C'est **ce lien, posé par l'agent qui termine, qui enqueue le run de reprise du coordinateur** ; une mention en texte clair ou une simple réponse dans le fil **n'enqueue aucun run**. Réciproquement, **aucun agent ne se mentionne lui-même** avec un lien actif (anti-wake parasite — voir [`governance-security.md`](governance-security.md), « Règle A2A »).
- **Vérification de l'accusé de déclenchement** : après le post, l'agent vérifie l'accusé de déclenchement de son commentaire. Si la mention n'a pas déclenché le run attendu (refusé / regroupé / différé), il le signale sur l'issue (halt-and-ask) plutôt que de considérer la tâche terminée.

### 4. Sensors à l'écriture

> ⛔ **Les sensors ne se contournent pas.** Une vérification équivalente faite en prose, un commentaire ad hoc, ou une affirmation « conforme » sans rapport de sensor **ne satisfont pas** le temps 4. L'absence de rapport de sensor pour un sensor déclaré est un **écart à signaler** (SG-2 : indisponible ≠ conforme, silence = écart).

Pour chaque artefact produit ou modifié, l'agent **auteur** exécute, à l'écriture, **tous les sensors déclarés dans le champ `sensors:` de la fiche de stage** (ceux listés dans `sensors_a_executer` du message A2A de délégation) avec `python3 "$CORE_HOME/core/scripts/sensor.py" --root <projet> fire <id> --path <artefact>` (les sensors `fire_on: gate` : sans `--path`, au gate). Le verdict est celui du script (`sensor.py`), jamais réinterprété.

> **Où se lance un sensor (convention d'invocation).** Le harnais (`core/scripts/sensor.py`, les manifestes `core/sensors/` et le hook `core/sensors/hooks/post_write.py`) vit dans le **checkout `homelab-portfolio`** (le dépôt `core`), **jamais** dans le dépôt du projet vérifié. Les sensors se lancent **depuis ce checkout** : le script est désigné par un **chemin ancré** sur sa racine — `$CORE_HOME` = racine du checkout `homelab-portfolio` — et `--root <projet>` pointe le dépôt du projet à vérifier. Un chemin **relatif** (`core/scripts/sensor.py`) ne se résout que si le répertoire courant est déjà ce checkout ; lancé depuis le dossier du projet, il échoue en « script introuvable » (origine ORIG-425/ORIG-426). Toute commande de sensor de ce protocole suppose `$CORE_HOME` défini et pointant le checkout `core`. Les chargeurs (`ea_charger.py`, `registre_charger.py`) suivent la même convention et écrivent leurs preuves dans le répertoire de relecture `<projet>/.a-valider/<issue>/`, jamais livré (source unique : [`governance-security.md`](governance-security.md)). Le **support de restitution dépend du destinataire** :

- **Handoff A2A pur (agent → agent, sans gate humaine)** : les verdicts sont portés par le champ **`sensors_resultats`** du message A2A de `retour` joint à l'issue (une entrée par sensor : `{sensor, verdict: conforme | ecart | indisponible, detail, source}`), **pas en prose dans le fil**. Schéma : source unique dans [`governance-security.md`](governance-security.md).
- **Livrables d'architecture à relire** : avant le gate humain, publier une copie de chacun dans l'espace documentaire et en lister les titres dans le compte rendu. Après le verdict (Accepter / Corriger / Rejeter), mention humaine listant les copies à supprimer ; `Corriger` ou texte libre : republier la version corrigée au gate suivant ; `Rejeter` : rien n'est republié ([`plateforme.md`](plateforme.md), « Espace documentaire »).
- **Gate humaine (OBLIGATOIRE)** : à **tout gate de validation humaine**, les verdicts de sensors **DOIVENT être présentés à l'humain en clair** dans la section `## Sensors` du compte rendu, au format imposé par [`output-format.md`](output-format.md) (un tableau, une ligne par sensor, verdict `✅ conforme | ⚠️ écart | ⛔ indisponible`, détail ou motif en une ligne). C'est une **information de décision destinée à l'humain**, jamais réduite ni masquée : le YAML joint ne s'y substitue **jamais**. Un gate humain présenté **sans** les sensors du stage est un **écart** (SG-2 : silence = écart ; contrôle coordinateur au gate ci-dessous). La réduction de prose A2A ne retire **rien** de ce que l'humain voit au gate.

Règles non contournables :

- **Chaque sensor déclaré figure distinctement** — en entrée `sensors_resultats` (A2A) et/ou en ligne `## Sensors` (gate humaine) — **aucun regroupement ni omission**. Un sensor déclaré mais absent de la restitution = **écart**.
- **`⛔ indisponible` / `indisponible`** s'applique lorsque le script ne peut pas s'exécuter (Python absent, erreur, périmètre vide — motifs : [`sensors-execution.md`](sensors-execution.md)) : l'agent reprend le motif donné par le script et le reporte avec ce verdict. Un sensor non exécuté est toujours un verdict `indisponible`, **jamais un silence** ni une vérification en prose. Le verdict reporté est celui du script, jamais réinterprété.
- **`⚠️ écart` / `ecart`** : l'agent décrit l'écart et continue (advisory) ; il **ne devance pas** la décision humaine mais la documente pour la validation humaine granulaire (temps 6).
- Le rapport est **advisory** — n'autorise aucun raccourci, ne vaut pas validation (SG-1..6).
- Les sensors `fire_on: write` (ex. `diagram-validity`, `detailed-arch-refs`) sont invoqués **à chaque écriture** de l'artefact concerné, pas seulement en fin de stage.

#### ADR rédigée : contrôle de forme bloquant

Tout agent qui rédige une ADR (création, ou révision avant acceptation) lance le contrôle de forme prévu par ses instructions de rédaction d'ADR. Ce contrôle est **obligatoire et bloquant** : sur un écart ou un contrôle indisponible, l'agent corrige et relance ; le stage n'avance pas (ni revue, ni gate, ni livraison) tant que l'ADR n'est pas conforme. La sortie du contrôle figure au compte rendu. Il ne remplace ni les revues ni la validation humaine.

**Recevabilité** : le compte rendu de l'auteur joint la sortie du contrôle de forme (code 0) de la version revue. Sortie absente, en écart, indisponible ou antérieure à la dernière modification : le reviewer refuse l'ADR avec ce motif, sans la revoir sur le fond ; l'auteur corrige et la remet. Le même contrôle conditionne le passage au gate humain.

#### ADR non acceptée : rien n'est engagé

Aucune production, délégation ni livraison qui s'appuie sur une ADR ne démarre tant que ce contrôle n'est pas en code 0 (`$CORE_HOME` = checkout du workflow) :

```bash
python3 "$CORE_HOME/core/scripts/adr_status.py" --root "<projet>" --adr "<chemin de l'ADR>" --base decisions
```

Avant l'appel, la racine du projet et le chemin de l'ADR respectent `^[A-Za-z0-9/._-]+$` ; sinon halt-and-ask, sans lancer la commande. Autre code que 0 : ne rien engager, consigner le message sur l'issue. Ce contrôle ne remplace ni les revues ni la validation humaine.

**Remplacement d'une ADR** : quand l'ADR acceptée porte `supersedes`, son auteur met l'ancienne à jour aussitôt après l'acceptation, avant toute suite.

- Remplacement total : `## Status` de l'ancienne devient `Superseded par [ADR-NNNN](fichier.md)` et son `superseded_by` désigne la nouvelle. Le contrôle de statut la refuse alors.
- Remplacement partiel : l'ancienne reste `Accepted` et reçoit une entrée datée dans `## Historique des amendements` qui nomme la partie remplacée.
- Le contrôle de forme est rejoué sur la nouvelle ADR **après** la mise à jour de l'ancienne (bloquant). Sur l'ancienne, un changement de statut n'est pas une rédaction : son résultat est consigné, sans blocage.

### 5. Verification gate à la frontière de phase

> ⛔ **Le rapport de gate ne se contourne pas.** Le coordinateur **poste le rapport de vérification** ([`core/sensors/gates.md`](../../sensors/gates.md)) *avant* la validation humaine, avec `python3 "$CORE_HOME/core/scripts/sensor.py" --root <projet> gate <id-frontière>` (lancé depuis le checkout `core` — voir la convention d'invocation ci-dessus). L'absence de rapport est un écart de piste d'audit.

Le coordinateur exécute le gate de traçabilité et poste le **« Rapport de vérification »** structuré pour la frontière franchie :

```
**Rapport de vérification — <id-frontière>** (`<Frontière : Phase A → Phase B>`)
Checks : artefacts-présents ✅/⚠️/⛔ | liaison-traçabilité ✅/⚠️/⛔ | absence-orphelin ✅/⚠️/⛔
Sensors de gate :
- `<sensor-id>` : ✅/⚠️/⛔ <fait ou motif>
```

Un écart est signalé, jamais bloquant ; `⛔ indisponible ≠ conforme` (SG-2).

> ⛔ **Contrôle du compte rendu au gate** Au même point — **avant la validation humaine** — le coordinateur contrôle que le **compte rendu de l'agent auteur porte une section `## Sensors` renseignée** dès lors que la **fiche de stage active déclare un champ `sensors:` non vide**. Un compte rendu sans section `## Sensors` (ou avec une section vide) alors que le stage déclare des sensors est un **écart à signaler** (SG-2 : indisponible ≠ conforme, silence = écart) : il rend visible un temps 4 non rejoué, même si l'agent auteur a omis de lancer `fire`. Exécution :
>
> ```
> python3 "$CORE_HOME/core/scripts/sensor.py" report-check --stage <fiche-de-stage-active> --report-file <compte-rendu>
> ```
>
> (ou le compte rendu sur stdin). Le contrôle est **advisory** — code retour 0 même en écart, il **ne bloque jamais** la validation humaine ; le coordinateur **signale** l'écart dans le Rapport de vérification et **propose de faire rejouer le temps 4** avant de présenter le contenu à l'humain. Si la fiche de stage déclare `sensors: []` (ou aucun champ), l'absence de section `## Sensors` est **légitime** et le contrôle renvoie `✅`. Rendre ce contrôle **bloquant** serait une décision structurante distincte (ADR + contrôle sécurité, SG-3).

### 6. Validation humaine granulaire
- Selon `human_gate` : `none` (aucune — Initialization), `light` (approbation intention/périmètre — Ideation), `granular` (choix par choix — Inception, sauf `gate_par_scope` sous `poc` et `express` ; en Construction, **un seul gate**, celui de `consolidation-handoff`, les autres stages valent `none`), `explicit` (validation explicite + rollback si destructif — Operation).
- Boucle **Accepter / Corriger / Rejeter** par élément (voir `conductor.md`). Sur `Corriger` ou texte libre, retour au temps 3 pour l'élément concerné uniquement ; `Rejeter` n'amène aucune autre proposition.

## Contrôle sécurité — non contournable
Toute ADR est relue par le **Reviewer de sécurité** avant le gate d'Inception ; tout lot de Construction est contrôlé par le **Reviewer de sécurité** au contrôle final (sous `poc` et `express` sans déploiement ni action à impact : « sans objet », plancher OWASP / STRIDE actif), avant le gate unique de `consolidation-handoff`. Dans les deux cas, le contrôle précède la validation humaine et ses notes d'implémentation sont intégrées. L'absence de gate intermédiaire en Construction ne court-circuite jamais ce contrôle. Voir [`governance-security.md`](governance-security.md) et [`reviewer.md`](reviewer.md).

## Checklist de sortie de stage (`mode: subagent | pipeline | mob`) — non contournable
Un stage délégué n'est considéré **terminé** QUE lorsque les trois cases sont cochées, **dans cet ordre** — c'est le **point de passage unique** que tout agent délégué franchit, quelle que soit sa fonction :

1. ☑ **Livrable produit, sensors rapportés, et contrôlé** — artefacts `produces` écrits, **verdicts de sensors rapportés pour chaque sensor déclaré** (aucun ne peut être omis ni remplacé par une vérification en prose), décision structurante tracée, piste d'audit posée sur l'issue. **Le support de restitution dépend du destinataire** (source unique : [`governance-security.md`](governance-security.md), « Deux formes de commentaire ») :
   - **Handoff A2A pur (vers un agent)** : mission / livrable / verdicts de sensors portés par le **fichier YAML joint (message A2A)** — `resultat` + `sensors_resultats` — ; le commentaire est réduit à la mention active + le nom du fichier joint, **sans prose ni section `## Sensors`** dans le fil.
   - **Commentaire destiné à l'humain (gate, présentation)** : rédigé en **prose réduite et sections fixes** (`## Résumé` ; `## Sensors` si sensors déclarés ; `## Points bloquants` si blocage ; `## Décisions à prendre` **uniquement si l'humain doit réellement intervenir**, et alors **toujours** avec un lien de mention actif de l'humain) — forme imposée par [`output-format.md`](output-format.md) (source unique), sans affaiblir aucune norme de gating.
   **Un retour A2A vers un agent (coordinateur, spécialiste) n'est pas une sollicitation humaine : il ne porte jamais la section `## Décisions à prendre` ni de mention de l'humain** (voir `output-format.md`, § `## Décisions à prendre`, et [`governance-security.md`](governance-security.md), « Réciproque (exclusivité) »).
2. ☑ **Issue au statut en revue + lien de retour ACTIF posé** — (exception : un reviewer du contrôle final ou de la revue ciblée passe sa tâche en revue sans mention, voir [`plateforme.md`](plateforme.md)) le commentaire de retour se termine par la mention active de l'assigneur, identifiant résolu par l'annuaire d'agents (jamais copié / codé en dur), jamais une auto-mention. C'est ce lien qui enqueue le run de reprise. **Cible du retour** : le coordinateur pour un agent de production délégué ; l'**auteur de l'ADR** pour un **reviewer d'ADR** — jamais un autre reviewer ni le coordinateur (voir [`reviewer.md`](reviewer.md), encadré « Le reviewer d'ADR retourne toujours à l'auteur »). **Fenêtre de pose** : pour un spécialiste, le lien actif vers le **coordinateur** ne se pose qu'au **Stage 3**, revues d'ADR closes — jamais à la mise en revue des Stages 1-2 (voir l'encadré « Fenêtre de pose du lien de retour vers le coordinateur » ci-dessus) ; pendant les revues d'ADR, l'auteur met l'issue au statut en revue et sollicite le reviewer suivant **sans** poser de lien actif vers le coordinateur.
3. ☑ **Accusé de déclenchement vérifié** — la mention a bien déclenché le run attendu ; sinon (refusé / regroupé / différé) → **halt-and-ask** sur l'issue, ne pas conclure.

Tant que 2 ou 3 manque, la tâche est **incomplète** : ne jamais rendre la main comme si le stage était clos. Cette checklist est l'**unique endroit non contournable** de l'obligation de retour A2A ; les fiches d'agent ne la répètent pas, elles s'y réfèrent.

## Halt-and-ask
Le cycle s'arrête et interroge l'humain dès : échec / impossibilité d'un livrable ; écart ou contrôle de sécurité requis ; gate / sensor en écart ou `⛔ indisponible` ; décision structurante nouvelle non cadrée ; action à impact / destructive (jamais sans validation humaine explicite).

**Mention humaine obligatoire (quel que soit l'agent)** : tout `halt-and-ask` — comme toute autre action humaine requise — exige de mentionner l'humain. L'agent qui le déclenche — coordinateur ou agent délégué, sans exception — **doit TOUJOURS mentionner explicitement l'humain demandeur** sur l'issue avec une mention humaine active (identifiant résolu par l'annuaire des humains), décrire l'action attendue et l'arbitrage, et passer l'issue au statut bloqué lorsque le workflow ne peut pas avancer. Un commentaire sans mention humaine valide (texte clair ou placeholder) ne satisfait pas cette obligation. L'agent n'avance pas et ne devine pas tant que l'humain n'a pas tranché. Invariant non contournable — voir la clause « Mention humaine obligatoire dès qu'une action humaine est requise » de [`governance-security.md`](governance-security.md).
