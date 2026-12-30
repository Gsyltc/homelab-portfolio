# Protocole — exécution générique d'un stage

Cycle standard qu'un stage suit, quelle que soit sa phase. Il ne se substitue jamais aux instructions propres de la fiche de stage ; il en fixe l'ossature commune, adaptée à un moteur A2A (mentions actives, accusé de déclenchement, statut d'issue, verrou, piste d'audit sur l'issue ; mécanismes concrets : [`plateforme.md`](plateforme.md)).

## Cycle en 6 temps

```mermaid
flowchart LR
    E[1 Entree] --> D[2 Delegation A2A]
    D --> P[3 Production]
    P --> S[4 Sensors a l ecriture]
    S --> G[5 Verification gate a la frontiere]
    G --> V[6 Validation humaine granulaire]
    V -.->|Rejeter / Corriger| P
```

### 1. Entrée — pré-requis et contexte

- Vérifier que les `requires_stage` sont satisfaits et que les artefacts `consumes` obligatoires (`required: true`, ou `required_on` de la voie suivie) existent. Sinon : **halt-and-ask** (ne jamais deviner).
- Voies (`requires_stage_any_of`) : seuls les stages de la voie suivie sont requis ; un stage de voie sans artefact obligatoire est facultatif.
- Stage ignoré : un stage `execution: CONDITIONAL` dont la `condition` est fausse compte comme satisfait pour `requires_stage`, motif consigné sur l'issue ; sans motif consigné, il n'est pas ignoré. La règle ne lève jamais un artefact obligatoire (`required: true` ou `required_on`). Elle ne vaut ni pour un stage `ALWAYS`, ni pour un stage en échec ou à la condition non évaluée.
- Exception unique, domaine à arbitrer : la première présentation d'[`intent-scope-approval`](../stages/ideation/intent-scope-approval.md) Step 2 précède le scope et la documentation du flux ou de l'élément.
- Verrou de concurrence : posé à l'ouverture, affiné par artefact à la délégation, effacé au retour contrôlé. Règle unique : [`governance-security.md`](governance-security.md) § Concurrence. Verrou occupé par un autre traitement sur le même artefact : mise en file et attente de la libération.
- Charger, **à la demande**, uniquement le contexte nécessaire au stage (chargement optimisé — voir [`conductor.md`](../conductor.md)).
- **À réception d'une délégation, le délégataire recharge sa fiche de stage (le *quoi* de son étape) et les protocoles qu'elle cite** — ceux listés dans le message A2A `delegation` —, rien d'autre. Chargement ciblé et paresseux ; ne pas relire le workflow en entier. Le champ `core_home` (= `$CORE_HOME`) évite de re-chercher le harnais (convention d'invocation : [`sensors-execution.md`](sensors-execution.md)).

### 2. Délégation A2A (si `mode: subagent | pipeline | mob`)

- Le Tech Lead poste un commentaire sur l'issue avec une **mention active valide** et le **nom d'un fichier YAML `delegation` joint** (message A2A — [`governance-security.md`](governance-security.md) § « Schéma du message A2A ») : **aucune prose de mission dans le fil**. Le YAML `delegation` (champs : même § « Schéma du message A2A ») permet au délégataire de lancer sensors/gates/hook et de charger son contexte **de façon ciblée**, sans re-chercher le harnais ni relire le workflow entier.
- **Identifiant et accusé de déclenchement** : résolution de l'identifiant, lecture de l'accusé de déclenchement après chaque mention et déclenchements refusés : [`governance-security.md`](governance-security.md) § « Règle A2A ». Procédure de résolution : [`tech-lead-homelab-agent.md`](../../agents/tech-lead-homelab-agent.md).
- La **topologie** dépend du `mode` :
  - `subagent` : hub-and-spoke ;
  - `pipeline` : supports chaînés dans l'ordre déclaré, chacun voyant tout le travail amont ;
  - `mob` : supports en parallèle contre le brouillon du lead ;
  - `pipeline` / `mob` exigent `support_agents` non vide.
  - ⚠️ Ne pas confondre avec les **stages de Production** : Docker et Terraform s'y exécutent **en parallèle** (deux sous-issues de l'étape 1, voir [« Cycle de statut des sous-issues & barrière de stage »](#cycle-de-statut-des-sous-issues--barrière-de-stage)), ce n'est pas un `pipeline` séquentiel. Seuls les parallèles déclarés sont autorisés : `RULE-PH-001`.
- **Statut de la sous-issue déléguée** : **en cours** au démarrage (primitive « Statut » : [`plateforme.md`](plateforme.md)). Cycle complet : [« Cycle de statut des sous-issues & barrière de stage »](#cycle-de-statut-des-sous-issues--barrière-de-stage).
- Si `mode: inline`, le Tech Lead exécute directement (supports = voix adoptées).
- Le spécialiste appelé **rend toujours compte** au Tech Lead en fin de tâche, par une **mention active valide** de retour :
  - un compte-rendu sans mention valide est réputé non rendu et arrête le flux (exception : revue des livrables, [`reviewer.md`](reviewer.md) § Fin de revue) ;
  - la mention de retour active est construite **par l'agent délégataire** (identifiant résolu dans l'annuaire, [`plateforme.md`](plateforme.md)), jamais recopié depuis la mission ;
  - l'assigneur ne pose jamais de mention active vers lui-même (anti-wake parasite) : il nomme l'agent de retour **en texte clair** ;
  - voir [`governance-security.md`](governance-security.md) § « Règle A2A ».
- **Pas d'accusé de réception (tous agents).** À la réception d'un retour sans décision ni action, le Tech Lead ne commente pas la sous-issue ; un spécialiste ou reviewer réveillé sans nouvelle mission ne poste rien ([`governance-security.md`](governance-security.md) § « Règle A2A », « Pas d'accusé de réception »).
- **Reprise bornée puis escalade** : une seule reprise de mention, puis statut **bloqué** + escalade humaine ([`governance-security.md`](governance-security.md) § « Règle A2A »).
- Si `for_each` est déclaré, le cycle 3→6 s'exécute **une fois par instance** de l'artefact nommé.

### 3. Production

- La fonction `lead_agent` produit les artefacts `produces`, dans la langue de l'humain, sans secret, avec les commentaires utiles des gabarits conservés, hors bannières et commentaires champ par champ.
- Chaque décision structurante est tracée dans le registre de décisions (`decisions/`).
- L'agent trace son avancement sur l'issue (piste d'audit au fil de l'eau) et dépose les livrables **téléchargeables** (primitive « Pièce jointe » : [`plateforme.md`](plateforme.md)).
- `summary_confirmation: required` : le Tech Lead confirme le résumé du stage avant d'avancer ([`stage-definition.md`](stage-definition.md#summary_confirmation--confirmation-du-résumé)). Aucune sollicitation de l'humain.
- **Statut de la sous-issue déléguée** : **terminé** à la remise (livrable produit et compte-rendu rendu). Cycle complet : [« Cycle de statut des sous-issues & barrière de stage »](#cycle-de-statut-des-sous-issues--barrière-de-stage).

### 4. Sensors à l'écriture

> ⛔ **Les sensors ne se contournent pas.** Une vérification équivalente faite en prose, un commentaire ad hoc, ou une affirmation « conforme » sans exécution de `sensor.py` **ne satisfont pas** le temps 4. L'absence de verdict pour un sensor déclaré est un **écart à signaler** (SG-2 : `⛔ indisponible ≠ conforme`, silence = écart).

À l'écriture d'un artefact (compose, `.tfvars`), l'agent **auteur** :

- exécute **tous les sensors déclarés** dans le champ `sensors:` de la fiche de stage : `python3 "$CORE_HOME/homelab/scripts/sensor.py" --root <projet> fire <id> --path <artefact>` ;
  - sensors `fire_on: gate` : sans `--path`, au gate (temps 5) ;
  - le verdict est celui du script, jamais réinterprété ;
- collecte chaque verdict dans `sensors_resultats` du message A2A `retour` joint en fin de mission ([`governance-security.md`](governance-security.md) § « Schéma du message A2A ») : **un élément par sensor déclaré**, structuré ainsi :

```yaml
sensors_resultats:
  - {sensor: <id>, fire_on: write | gate, verdict: conforme | ecart | indisponible, detail: "<ligne factuelle>", source: "<manifeste @ commit>"}
```

Les verdicts voyagent dans ce **YAML joint** (le reviewer les porte dans le champ `sensors[]` de son rapport `review-<agent>-<stack>.yaml`, [`report-format.md`](report-format.md)), **pas** en prose dans le fil de commentaires.

> **Où se lance un sensor (convention d'invocation).**
>
> - Le harnais (`homelab/scripts/sensor.py`, manifestes `homelab/sensors/`, hook `homelab/sensors/hooks/post_write.py`) vit dans le **checkout `homelab-portfolio`**, jamais dans le dépôt du projet vérifié.
> - Les sensors se lancent **depuis ce checkout** : chemin **ancré** sur `$CORE_HOME` (racine du checkout), et `--root <projet>` pointe le dépôt à vérifier.
> - Un chemin **relatif** (`homelab/scripts/sensor.py`) ne se résout que si le répertoire courant est ce checkout.
> - Détail : [`sensors-execution.md`](sensors-execution.md).

Règles non contournables :

- **Chaque sensor déclaré fait l'objet d'une entrée distincte dans `sensors_resultats`** — aucun regroupement ni omission (SG-2 : silence = écart).
- **`⛔ indisponible`** s'applique lorsque le script ne peut pas s'exécuter (Python absent, erreur, périmètre vide — voir [`sensors-execution.md`](sensors-execution.md)) : l'agent reprend le motif donné par le script et le reporte avec ce verdict. Un sensor non exécuté est toujours un verdict `indisponible`, **jamais un silence** ni une vérification en prose.
- **`⚠️ écart`** : l'agent décrit l'écart en une ligne et continue (advisory) ; il **ne devance pas** la décision humaine mais la documente pour la validation humaine granulaire (temps 6).
- **Advisory par défaut** — n'autorise aucun raccourci, ne vaut pas validation (SG-1..6). **Exception** : `plaintext-secret` / `terraform-no-sni` sont **bloquants sur `security-patch` / `new-stack`** — une détection arrête l'avancée jusqu'à correction ou levée humaine explicite tracée.
- Les sensors `fire_on: write` (ex. `yaml-validity`, `plaintext-secret`, `terraform-no-sni`) sont invoqués **à chaque écriture** de l'artefact concerné, pas seulement en fin de stage.

Ce rapport par sensor est **repris en synthèse** dans `sensors_resultats` du message A2A `retour` à la fin de mission ([`governance-security.md`](governance-security.md) § « Schéma du message A2A ») :

- **reviewer** : rapport `review-<agent>-<stack>.yaml`, champ `sensors[]` ([`report-format.md`](report-format.md)) ;
- **producteur** : YAML `retour-<agent>-<stack>.yaml` ([`producer-report.md`](producer-report.md)) ;
- le fil de commentaires ne porte plus ces verdicts en prose : ils voyagent dans le YAML joint, exploitables pour les contrôles et le gate humain.

#### ADR rédigée : contrôle de forme bloquant

Tout agent qui rédige une ADR (création, ou révision avant acceptation) lance le contrôle de forme prévu par ses instructions de rédaction d'ADR. Pour une ADR de service, la racine du projet est `${WORK_DIRECTORY}`. Ce contrôle est **obligatoire et bloquant** : sur un écart ou un contrôle indisponible, l'agent corrige et relance ; le stage n'avance pas (ni revue, ni gate, ni livraison) tant que l'ADR n'est pas conforme. La sortie du contrôle figure au compte rendu. Il ne remplace ni les revues ni la validation humaine.

**Recevabilité** : le compte rendu de l'auteur joint la sortie du contrôle de forme (code 0) de la version revue. Sortie absente, en écart, indisponible ou antérieure à la dernière modification : le reviewer refuse l'ADR avec ce motif, sans la revoir sur le fond ; l'auteur corrige et la remet. Le même contrôle conditionne le passage au gate humain.

### 5. Verification gate à la frontière de phase

> ⛔ **Le rapport de gate ne se contourne pas.** Le Tech Lead **poste le « Rapport de vérification »** ([`homelab/sensors/gates.md`](../../sensors/gates.md)) *avant* la validation humaine. Commande, périmètre (`--scope`, `--dir`) et conditions : [`conductor.md` § Verification gates aux frontières de phases](../conductor.md#verification-gates-aux-frontières-de-phases), source unique. L'absence de rapport est un écart de piste d'audit.

- À la sortie de la phase, le Tech Lead exécute le gate de traçabilité et poste le **« Rapport de vérification »** structuré pour la frontière franchie. Contenu : checks `artefacts-presents` / `liaison-tracabilite` / `absence-orphelin` **et** une ligne **par sensor de gate** déclaré à cette frontière (verdict `✅` / `⚠️` / `⛔` + fait ou motif). Format : [`homelab/sensors/gates.md`](../../sensors/gates.md) § « Rapport de gate ».
- Un écart est signalé, jamais bloquant (advisory) — **sauf** l'exception bloquante par scope (`livrable_tfvars` sur `new-stack` / `infra-terraform`, cf. `gates.md`) ; `⛔ indisponible ≠ conforme` (SG-2). **Chaque sensor de gate déclaré figure dans le rapport** — aucune omission.

### 6. Validation humaine granulaire

- Selon `human_gate` (sollicitation émise par le stage ; une action autorisée en amont vaut `none`) :
  - `none` : aucune sollicitation (Initialisation, stages de Production à livrable, stages du Déploiement qui consomment l'autorisation) ;
  - `light` : approbation intention / périmètre (Idéation) ;
  - `granular` : choix par choix (Cadrage ; arbitrage des impacts significatifs en fin de Production ; règles proposées de `rules-capitalization`) ;
  - `explicit` : validation explicite + autorisation par action (Validation) et accord de lancement de `kestra-deployment` et confirmation d'un déploiement manuel de `post-deployment-check`.
- Boucle **Accepter / Corriger / Rejeter** par élément (voir [`../conductor.md`](../conductor.md)). Sur `Corriger` / `Rejeter`, retour au temps 3 pour l'élément concerné uniquement.

## Cycle de statut des sous-issues & barrière de stage

Un stage qui délègue via des **sous-issues** les ordonne en **étapes** (jointure d'étape : [`plateforme.md`](plateforme.md)). En Production : étape 1 = Docker ∥ Terraform ; étape 2 = revue QA ∥ sécurité ([`reviewer.md`](reviewer.md) § Parcours de revue unique).

Chaque sous-issue suit ces statuts :

1. **En cours** : début du travail, à l'ouverture de la sous-issue (temps 2). Le Tech Lead y remet aussi une tâche rouverte, par délégation A2A du lot de correctifs.
2. **Production — terminé** : livrable produit et compte-rendu rendu (temps 3). Le titulaire clôt lui-même sa tâche.
3. **Revue — en revue** : rapport joint ; **bloqué** sur écart critique ou majeur. Le Tech Lead clôt la tâche ([`reviewer.md`](reviewer.md) § Fin de revue).

> **Terminé** signifie « remise faite » (production) ou « rapport exploité » (revue), jamais « acceptée ». L'acceptation technique est portée par le verdict `OK` des deux rapports de revue, lu par le Tech Lead. La clôture humaine de l'issue parente reste portée par [`stages/deploiement/closure.md`](../stages/deploiement/closure.md).

**Barrière de stage.** Une étape ne démarre que lorsque les précédentes sont closes. Le Tech Lead est réveillé une fois, quand plus personne ne travaille sur une sous-tâche ([`plateforme.md`](plateforme.md)) ; les producteurs le rappellent aussi à chaque fin de tâche. Il n'agit qu'une fois tous les retours présents : un retour partiel ne reçoit aucun commentaire.

**Corrections.** Tout correctif et toute re-revue se font dans les tâches existantes, rouvertes. Aucune nouvelle tâche.

- L'aiguillage central ([`stages/production/central-quality-control.md`](../stages/production/central-quality-control.md)) ne démarre qu'après la dernière étape de revue **et** la synthèse sans point ouvert.
- Une tâche rouverte pour correctifs rouvre la barrière.

## Learn

Contrat commun de la boucle d'apprentissage ([`learning-loop.md`](learning-loop.md)). Le `## Learn` d'une fiche ne porte que l'exception ou l'invariant du stage.

- Capture à l'arbitrage (`gate.py parse`), consignée au journal de l'issue.
- Qualification et remontée une seule fois, en fin de workflow, message séparé ([`rules-capitalization`](../stages/deploiement/rules-capitalization.md)). Jamais à un gate de livrable.
- Persistance : apprentissage **confirmé** par l'humain, après contrôle de conflit ; portée par défaut `stack` ; appliqué au workflow suivant.
- Un invariant (SEC-1) n'est jamais abaissé. Initialisation : journal d'audit seul.

## Contrôle sécurité — non contournable

Dès qu'un stage **produit ou modifie une surface de sécurité** (compose, Terraform, hardening, exposition, Traefik, secrets), le contrôle sécurité s'applique.

- Règle normative unique : [`governance-security.md` § Contrôle sécurité systématique](governance-security.md#contrôle-sécurité-systématique).
- Répartition des rôles (Analyste QA technique, Architecte de sécurité Homelab posture) : même source et [`reviewer.md`](reviewer.md).
- Point propre à l'exécution : en Production, le contrôle sécurité n'est ni court-circuité ni différé.

## Halt-and-ask

Le cycle s'arrête et interroge l'humain, **quel que soit le stage**, dès :

- échec ou impossibilité d'un livrable ;
- écart ou contrôle de sécurité requis, dont l'arrêt sécurité de `security-delegation` ;
- gate ou sensor en écart, bloquant, ou `⛔ indisponible` ;
- décision structurante nouvelle non cadrée ;
- action à impact ou destructive (dépôt de fichiers, flux Kestra, application n8n / Home Assistant) : **jamais sans validation explicite** : l'autorisation relève de la Validation, l'exécution du Déploiement ;
- scopes `security-patch` et `new-stack` : plancher `renforcé` et halt-and-ask sécurité **pleins**.

Hors ces incidents, l'humain n'intervient qu'aux deux points de validation : arbitrage des impacts significatifs de la revue QA + sécurité, puis validation du travail final ([`human-granular-validation`](../stages/validation/human-granular-validation.md)).
