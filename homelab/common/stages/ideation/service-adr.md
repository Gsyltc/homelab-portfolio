---
slug: service-adr
phase: ideation
execution: CONDITIONAL
condition: "`domaine_detecte` = stack ET `type_demande_service` = ajout ou retrait (hors scope `service-version-update`)"
lead_agent: Tech Lead Homelab
support_agents: [Analyste QA, Architecte de sécurité Homelab]
mode: pipeline
summary_confirmation: required
reviewer: Architecte de sécurité Homelab
review_class: adversarial
review_artifact: adr_service
human_gate: granular
produces: [adr_service]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: type_demande_service, required: true}, {artifact: intention_capturee, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}, {artifact: scope_confirme, required: false}, {artifact: intention_perimetre_approuves, required: false}]
requires_stage: [stack-detection, intent-capture, intent-scope-approval]
sensors: [workspace-resolved]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Intention capturée, type de demande (ajout ou retrait), domaine et stack détectés, scope confirmé, répertoire d'architecture du Homelab"
outputs: "ADR de service (`Accepted` ou `Rejected`) dans le répertoire d'architecture, avec recherche de remplacement ; un refus arrête la demande avant le Cadrage"
---

# ADR de service : ajout ou retrait d'un service ou d'une stack

## Objectif

Tracer par une ADR toute demande d'ajout ou de retrait d'un service ou d'une stack, la faire valider par l'humain avant tout paramétrage, et conserver un refus. Décision de QUOI : aucun paramètre ni livrable de COMMENT.

## Steps

### Step 1 — Activer le stage

Le stage s'exécute si `type_demande_service` vaut `ajout` ou `retrait` ([`intent-capture`](intent-capture.md) Step 3). Valeur `aucun` : ne rien faire, aucune ADR. `adr_service` n'est alors pas produit (attestation « sans objet : aucune ADR de service » au gate `phase1-sortie`).

Le stage suit `intent-scope-approval` : le scope est confirmé ou déduit avant la rédaction.

### Step 2 — Situer l'ADR

0. **Prérequis** : `${WORK_DIRECTORY}` résolu (sensor `workspace-resolved`) ; sinon ne rien écrire et bloquer l'issue. Ne jamais changer de branche du dépôt d'architecture ni toucher à un fichier sans rapport : seuls les fichiers de l'ADR sont écrits.
1. **Répertoire** : `${WORK_DIRECTORY}/architecture/decisions/<domaine>/<service>/`. Le `<domaine>` est un dossier existant. Un domaine absent est une ligne de décision du gate (Step 6), jamais créé en silence. `<domaine>` et `<service>` : minuscules, chiffres et tirets seulement (`[a-z0-9-]+`), jamais de séparateur de chemin ni de `..` ; le chemin résolu reste sous `architecture/decisions/`.
2. **Numéro** : `NNNN` suivant dans le dossier du service, à partir de `0001`. L'unicité est par dossier de service.
3. **Nom de fichier** : `NNNN-<slug>.md`, slug en minuscules, sans accent (`0001-installation.md`, `0002-retrait.md`).

### Step 3 — Chercher un remplacement

Aucune supposition : lire les ADR du répertoire d'architecture.

1. Retenir les ADR `Accepted` non remplacées (sans `superseded_by`) : celles du même domaine d'abord, puis des autres domaines. Les ADR antérieures au modèle se lisent par leur `## Status` et leur contexte.
2. **Ajout** : un service en place remplirait-il la même fonction que le candidat, ou le candidat le rendrait-il inutile ?
3. **Retrait** : un autre service en place remplace-t-il le service retiré, ou un nouveau service est-il demandé en remplacement ?
4. Candidat trouvé : pour chaque candidat, un tableau pour / contre du remplacement (fonctions, ressources, maintenance, sécurité, migration des données, risques) et une recommandation, dans `Critères de décision` et `Alternatives étudiées`. Aucune décision à la place de l'humain.
5. Aucun candidat : l'écrire dans `Alternatives étudiées` (« aucun service comparable parmi les ADR actives », avec la liste des ADR lues).
6. Remplacement confirmé : l'ADR du nouveau service porte `supersedes` vers l'ADR de l'ancien (chemin relatif au dossier de l'ADR). L'ancienne reste inchangée jusqu'à la confirmation humaine du retrait ([`closure`](../deploiement/closure.md) Step 2).

### Step 4 — Rédiger l'ADR (Tech Lead Homelab)

1. Rédiger avec les instructions de rédaction d'ADR de l'agent, statut `Proposed`. Ce stage fixe le chemin (Step 2) et l'auteur par défaut **Sylvain Goubaud**.
2. Le contenu décrit le service et la décision, jamais le workflow (aucun stage, agent, gate, scope ni statut d'issue).
3. Aucun secret dans l'ADR : ni mot de passe, jeton, clé, ni valeur Vault (noms de clés seulement). Chaque lien vers une ADR active est qualifié : `remplace`, `complète` ou `dépend de`. Un lien non qualifié n'est pas livré.
4. Lancer sur le fichier le contrôle de forme prévu par les instructions de rédaction d'ADR, avec `${WORK_DIRECTORY}` comme racine du projet : **obligatoire et bloquant**. Tout écart ou contrôle indisponible arrête le stage : corriger et relancer. Joindre la sortie au compte rendu ; les revues et la suite n'ont pas lieu sans elle.

### Step 5 — Revues de l'ADR (sans gate)

Deux revues, l'une après l'autre, chacune par une tâche de revue distincte, jamais par l'auteur ([`reviewer`](../../protocols/reviewer.md) § 3).

1. **Analyste QA** : cohérence avec les ADR existantes, absence de conflit, complétude de la recherche de remplacement, conformité au modèle.
2. **Architecte de sécurité Homelab** : exposition, authentification, secrets, données, impacts de sécurité du service ajouté ou retiré. Revue adversariale (plancher SG-3).

Chaque reviewer joint son rapport et clôt sa tâche. Aucun renvoi, aucune boucle de correction, aucune nouvelle revue, sauf après un `Corriger` ou un `Rejeter` de l'humain (Step 6). Ses notes sont reportées **telles quelles** par l'auteur dans `## Notes d'implémentation` (`IMP-NNN`, marquées `[cohérence]` ou `[sécurité]`). Un désaccord avec une note est signalé au reviewer, pas tranché seul.

### Step 6 — Gate granulaire de QUOI

Un seul message, au format [`output-format`](../../protocols/output-format.md) §2 et §3, une ligne par choix, chacune validée séparément (Accepter / Corriger / Rejeter, réponse « Accepter sauf … » admise) :

- le service et son domaine (domaine absent : création demandée) ;
- la décision (ajout ou retrait) et sa justification ;
- chaque candidat de remplacement, avec son pour / contre ;
- chaque lien vers une ADR active, avec son verdict ;
- le passage de l'ancienne ADR à `Superseded` (remplacement seulement) : décidé ici, appliqué après la confirmation humaine du retrait ([`closure`](../deploiement/closure.md) Step 2) ;
- les notes d'implémentation de sécurité, avec le rapport joint ;
- les notes d'implémentation de cohérence, avec le rapport joint.

`Rejeter` refuse l'ADR sur trois lignes : le service et son domaine, la décision et sa justification, les notes de sécurité. Chacune l'annonce dans la colonne `Impact` (« Rejeter refuse l'ADR »). Sur les autres lignes, une autre proposition est présentée.

L'humain décide :

- **`Accepter` sur toutes les lignes** : `## Status` passe à `Accepted` ; renseigner `accepte_par` et `accepte_le`. Le workflow continue au Cadrage.
- **`Rejeter` sur une ligne qui refuse l'ADR** (prime sur les autres réponses) : `## Status` passe à `Rejected` ; les raisons du refus et ce qui pourrait changer l'avis sont ajoutés à `Contexte` / `Alternatives étudiées` avant le passage au statut. Aucune production, aucun déploiement ; le Cadrage ne s'exécute pas. L'issue n'est pas terminée avant le Step 7 : la trace d'un refus n'est durable qu'une fois l'ADR commitée.
- **`Corriger`, ou `Rejeter` sur une autre ligne** : reprendre à l'étape concernée, avec une autre proposition après `Rejeter`. Toute modification du contenu de l'ADR, sans exception, rejoue les deux revues du Step 5, la revue de sécurité comprise (plancher SG-3).

Une ADR `Accepted` est immuable : toute évolution passe par `## Historique des amendements` ou par une nouvelle ADR.

### Step 7 — Conserver l'ADR

Ce stage n'effectue ni commit ni push. Consigner sur l'issue le chemin du fichier et son statut, et demander à l'humain de commiter l'ADR sur une branche dédiée du dépôt d'architecture (jamais la branche par défaut) : seul son accord explicite l'autorise.

- **Accepted** : le workflow continue au Cadrage sans attendre.
- **Rejected** : mettre l'issue au statut **bloqué** avec la demande de commit, puis, au commit confirmé par l'humain (ou à son renoncement explicite, consigné), la passer au statut **terminé** et libérer le verrou de stack ([`concurrency-lock-read`](../initialisation/concurrency-lock-read.md)).

### Step 8 — Capter les candidats

À la lecture de la réponse (`gate.py parse`), consigner chaque ligne `candidats` sur l'issue : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ». `stage: service-adr` ; signatures : `adr-service`, `remplacement`, `lien-adr`.

## Contrôle avant le Cadrage

Exécuté par [`preselection`](../cadrage/preselection.md) et [`required-parameters-collection`](../cadrage/required-parameters-collection.md) quand `adr_service` existe. Avant l'appel, le chemin de l'ADR respecte `^[A-Za-z0-9/._-]+$` ; sinon halt-and-ask, sans lancer la commande :

```bash
python3 "$CORE_HOME/homelab/scripts/adr_status.py" --root "${WORK_DIRECTORY}" --adr "<chemin de l'ADR consigné au Step 7>"
```

Code 0 (`Accepted`) : continuer. Autre code : ne rien engager, consigner le message sur l'issue.

## Sensors

Outputs: `adr_service` : ADR de service au statut `Accepted` ou `Rejected`, validée au gate granulaire. Sortie de l'Idéation : gate `phase1-sortie` (`adr_service` sous les scopes de stack) — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: `workspace-resolved`.
Upstream targets: `type_demande_service` (`intent-capture`), `domaine_detecte` (`stack-detection`), `scope_confirme` (`intent-scope-approval`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Corrections Corriger et Rejeter captées au Step 8.
