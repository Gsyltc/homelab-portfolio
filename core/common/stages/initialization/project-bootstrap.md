---
slug: project-bootstrap
phase: initialization
execution: ALWAYS
condition: "Always executes — le répertoire n'est sollicité auprès de l'humain que s'il est introuvable ou ambigu"
lead_agent: null
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [repertoire_projet_confirme, checklist_architecture_verifiee, contexte_brownfield_greenfield_consigne, verdict_methodologie, verdict_cdae_ai, estimation_credit_cdae_ai, piste_audit_ouverte, regles_toujours_actives_chargees]
consumes: []
requires_stage: []
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Demande brute, contexte du workspace, description du projet"
outputs: "Répertoire projet confirmé, checklist d'architecture présente, contexte Git et brownfield / greenfield consignés, verdict de découverte de la méthodologie (`connue`, `inconnue` ou `a_confirmer`) tracé, verdict d'éligibilité CDAE-IA (`oui` ou `non`) tracé, piste d'audit ouverte, règles toujours actives chargées"
---

# Amorçage du projet

## Objectif

Préparer, sans question à l'humain et sans gate, le répertoire, le contexte Git, la nature du travail (brownfield / greenfield), le verdict d'éligibilité CDAE-IA et la piste d'audit.

## Steps

### Step 1 — Vérifier le répertoire projet

Vérifier le répertoire officiel du projet et les emplacements conventionnels (`decisions/`, documentation d'architecture, `core/rules/`, `core/sensors/`).

Répertoire introuvable ou ambigu → **halt-and-ask** : demander confirmation à l'humain (mention humaine active, issue au statut bloqué) et **ne pas lancer les travaux** sans elle. Ce n'est **pas** un gate de validation : c'est une garde déterministe, le seul cas de sollicitation humaine à cette phase.

### Step 2 — Vérifier la présence de la checklist d'architecture (initialiser si absente)

**Vérifier que le fichier d'état `documentation/00-checklist-architecture.md` est présent** dans le répertoire projet confirmé. La **vérification de présence** est une **simple vérification d'existence de fichier**, déterministe : elle ne connaît **aucun** gabarit et ne lit **aucun** chemin de plugin.

- **Présent** ⇒ ne rien faire : la vérification est **idempotente**, on ne **réinitialise jamais** un fichier d'état existant.
- **Absent** ⇒ **l'initialiser tel que défini dans le gabarit** (tous les éléments à **0 %**). L'initialisation est **déléguée à son propriétaire** (Architecte de solution intégrateur).
- **Copie dans l'espace documentaire** : publier (ou mettre à jour si elle existe) la copie de la checklist ([`plateforme.md`](../../protocols/plateforme.md), « Espace documentaire »). Primitive absente : halt-and-ask.

### Step 3 — Détecter Git

Lire la description du projet (description du projet, [`plateforme.md`](../../protocols/plateforme.md)).

- Elle contient `Git : Oui` (variante tolérée : `Git: Oui`) → **projet Git** → consigner le fait.
- Elle contient `Git : Non` (variante tolérée : `Git: Non`) → **pas de gestion Git** → ne créer aucune branche ; consigner le fait.
- L'information est **absente** → vérifier la présence d'un répertoire `.git/` à la racine du répertoire projet :
  - `.git/` présent → **ajouter `Git: Oui`** à la description du projet ([`plateforme.md`](../../protocols/plateforme.md)) et consigner le fait ;
  - `.git/` absent → **ajouter `Git: Non`** à la description du projet, ne créer aucune branche, et consigner le fait.

L'écriture dans la description est un simple enrichissement de fait détecté ; elle n'écrase pas la description existante et n'appelle pas de gate humain.

### Step 3b — Découvrir la méthodologie

Appliquer la règle « Activation d'une méthodologie » de [`conductor.md`](../../conductor.md) par le script, sans interprétation :

- Avec la primitive « Description de projet » ([`plateforme.md`](../../protocols/plateforme.md)) : déposer la description lue au Step 3 dans `<projet>/.a-valider/<issue>/description-projet.md` (même fichier qu'au Step 3c), puis lancer `python3 "$CORE_HOME/core/scripts/methodology_verdict.py" evaluer --projet <répertoire du projet> --issue <id de l'issue> --description .a-valider/<issue>/description-projet.md`.
- Sans cette primitive : lancer la même commande sans `--description` ; le script lit alors le `README.md` du projet, puis `decisions/`.
- Sortie : `.a-valider/<issue>/verdict_methodologie.json` (artefact `verdict_methodologie`) : état `connue`, `inconnue` ou `a_confirmer`, méthodologie, source retenue, déclarations constatées.
- Tracer sur l'issue l'état, la méthodologie ou la proposition, et la source avec son fichier et sa ligne (piste d'audit). Code retour 2 : tracer l'erreur et l'état `a_confirmer` (sources non lues), sans bloquer Initialization.
- Aucune question à l'humain, aucune écriture dans la description, le README ni `decisions/` : la proposition et la trace ont lieu au gate d'[`intent-scope-approval`](../ideation/intent-scope-approval.md).

### Step 3c — Calculer le verdict d'éligibilité CDAE-IA

Déposer la description du projet lue au Step 3 dans `<projet>/.a-valider/<issue>/description-projet.md` (s'il n'y est pas déjà), puis lancer `python3 "$CORE_HOME/core/scripts/cdae_eligibility.py" evaluer --projet <répertoire du projet> --issue <id de l'issue> --description .a-valider/<issue>/description-projet.md --laya-dir <scripts/ de la skill laya>` (`--description` : chemin relatif au projet). Arrêter ensuite le service : `python3 <scripts/ de la skill laya>/laya_ensure.py stop`.

- Une déclaration `CDAE-AI: Oui` ou `CDAE-AI: Non` dans la description prime : verdict déclaré, Laya n'est pas appelé.
- Sinon Laya lit la description, le `README.md` du projet et celui du client, et répond au contrat `core/scripts/cdae/cdae-ia.questions.json` (une question par critère société, employés et activités de la skill `cdae-ai-eligibilite`, source unique). `oui` seulement si toutes les questions sont « oui » sans doute ; sinon `non`.
- Tracer sur l'issue le verdict, le motif et les questions en cause. Un doute donne `non`, à confirmer par l'humain. Un verdict `non_evalue` (service indisponible, échec, sources absentes, déclaration contradictoire) n'est jamais `oui` et ne bloque pas Initialization.
- Aucune question à l'humain, aucune écriture dans la description : l'écriture de `CDAE-AI` est proposée au gate d'`intent-scope-approval`.
- L'estimation du crédit n'est jamais calculée ici. Sur demande explicite de l'humain, par la skill `cdae-ai-eligibilite`, seulement si la description porte `CDAE-AI: Oui` et sous `standard`, `feature`, `infra`, `mvp` ou `enterprise` ; elle est alors consignée dans `documentation/05-planification.md`.

### Step 4 — Détecter brownfield / greenfield

- **Brownfield** : documentation d'architecture, décisions structurantes, diagrammes ou infrastructure préexistants → l'Inception activera `existing-context-loading` et le contrôle d'orphelins s'appuie sur l'existant.
- **Greenfield** : aucun existant pertinent → `existing-context-loading` marqué **N/A**, conception partant d'une page blanche.

Le résultat est **consigné sur l'issue** ; il n'appelle pas de validation humaine (fait détecté).

### Step 5 — Ouvrir la piste d'audit sur l'issue

Consigner le contexte détecté (répertoire, Git, brownfield / greenfield). Aucun secret consigné.

### Step 6 — Charger les règles toujours actives

`core/rules/workspace.md` + `project` courant, et l'**index** (titres) des autres couches (chargement paresseux). Chargement optimisé pour le contexte : métadonnées légères uniquement (descriptions d'agents / skills, index du registre de décisions, sommaire de la doc). Voir [`conductor.md`](../../conductor.md).

## Sensors

Outputs:

- répertoire confirmé, contexte Git, verdict de méthodologie (`verdict_methodologie.json`), verdict CDAE-IA (`verdict_cdae_ai.json`) et brownfield / greenfield consignés sur l'issue ;
- présence de la checklist d'architecture (`documentation/00-checklist-architecture.md`) vérifiée et, **si absente**, initialisée par délégation ;
- piste d'audit ouverte, règles actives chargées.

Aucun gate humain (bootstrap sans question ; Initialization reste sous les invariants : piste d'audit, aucun secret).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : ce stage **ouvre** le journal des candidats-règles sur l'issue et charge les règles persistantes (chargement paresseux). Stage d'Initialization (bootstrap déterministe) → **saute** l'interaction liée au gate humain ; l'écriture de règles reste réservée au cycle capture → confirmation humaine → contrôle de conflit. Divergence assumée vs le journal `memory.md` d'AI-DLC : le journal vit sur l'issue.
