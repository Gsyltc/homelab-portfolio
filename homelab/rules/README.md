# Règles persistantes — mémoire du workflow Homelab

Ce répertoire contient la **mémoire de règles multi-couches** alimentée par la **boucle d'apprentissage** du workflow Homelab.
Les règles capitalisent les **corrections humaines validées** afin qu'un agent (Analyste QA, Spécialiste Docker, Spécialiste Terraform, Expert N8n, Expert Home Assistant) ne répète pas la même erreur d'une stack à l'autre. Elles sont des **fichiers Markdown versionnés**, lisibles au démarrage de chaque workflow (chargement paresseux — voir plus bas).

## Couches (de la plus forte à la plus faible précédence)

| Couche   | Fichier                                                                 | Portée                                                | Chargement                                  |
| -------- | ----------------------------------------------------------------------- | ----------------------------------------------------- | ------------------------------------------- |
| `global` | [`global.md`](global.md)                                                | Invariants et conventions Homelab valables partout    | Au démarrage (toujours actif)               |
| `stack`  | `stacks/<stack>.md`                                                     | Spécifique à une stack (portainer, traefik, gitea, …) | Au démarrage, uniquement la stack courante  |
| `phase`  | `phases/<phase>.md` (`ideation`, `cadrage`, `production`, `validation`, `deploiement`) | Par phase du workflow                                 | À la demande, quand la phase est déclenchée |
| `scope`  | `scopes/<scope>.md` (les 10 scopes Homelab)                             | Par scope                                             | À la demande, quand le scope est confirmé   |

**Précédence** : `global` > `stack` > `phase` > `scope`. Une règle d'une couche **ne peut pas contredire** une règle d'une couche supérieure sans arbitrage humain (contrôle de conflit à l'admission). Cette précédence explicite **préserve et renforce** l'invariant amont « conflit réglé à l'écriture, jamais au runtime ».

## Boucle d'apprentissage (learning loop)

### Cycle de vie d'une règle

1. **Capture** : à l'arbitrage, chaque Modify ou Redo humain est un *candidat-règle* : `gate.py parse` écrit la ligne, tracée sur l'issue avec sa *signature* (identifiant court en minuscules et tirets, stable d'un workflow à l'autre, ex. `healthcheck-placement`) et le contexte de la correction ([`output-format`](../common/protocols/output-format.md) § « Capture des candidats-règles »). L'Analyste QA (via ses `RENVOI`), les spécialistes et le Tech Lead Homelab génèrent des candidats quand un défaut de convention récurrent est signalé ou corrigé (ex. `_FILE` pour secrets, placement d'un healthcheck, réseau Traefik par défaut, `.tfvars` oublié).
2. **Qualification et remontée** : en fin de workflow ([`rules-capitalization`](../common/stages/deploiement/rules-capitalization.md)), le Tech Lead Homelab qualifie chaque candidat ([qualification](#qualification-des-candidats)). Seuls les candidats structurants ou récurrents sont proposés, dans un message séparé de la validation des livrables, formulés en règles courtes, avec couche et portée proposées. Les autres vont au [récapitulatif](#récapitulatif).
3. **Confirmation humaine** : l'humain garde ✅ / rejette ❌ / reformule 💬 chaque candidat séparément. Rien n'est écrit sans validation explicite.
4. **Contrôle de conflit à l'admission** : précédence des couches + invariants non contournables + (pour toute règle `global`) contrôle sécurité systématique par l'**Architecte de sécurité Homelab**.
5. **Écriture** : la règle acceptée est ajoutée au fichier de sa couche, avec un identifiant, la date et le lien vers l'issue d'origine.
6. **Application au prochain workflow** : une règle nouvellement écrite n'altère jamais l'exécution en cours ; elle prend effet au démarrage du **prochain** workflow.

### Déclencheurs de capture

La capture a lieu **à l'arbitrage** (script) ; les autres déclencheurs sont consignés par le Tech Lead. La **qualification et la remontée** ont lieu une seule fois, en fin de workflow : le Tech Lead Homelab propose alors les candidats-règles structurants ou récurrents détectés dans la piste d'audit. L'écriture reste subordonnée à une validation humaine explicite (garde-fou).

Déclencheurs principaux :

- **Renvoi Analyste QA** : l'Analyste QA signale un défaut de convention via un `RENVOI` → candidat (`_FILE` pour secrets, section `deploy` manquante, healthcheck mal placé, réseau Traefik par défaut). La correction est portée par le Spécialiste Docker, pas par le QA.
- **Revue de l'Architecte de sécurité Homelab** : un durcissement ou une correction de sécurité récurrente (exposition, permissions, secrets, TLS Traefik) → candidat de portée sécurité.
- **Arbitrage humain** : un Modify ou un Redo sur un point récurrent → candidat capté par `gate.py parse` (ex. choix Swarm vs Proxmox pour un type de service, convention `.tfvars` pour un type de variable).
- **Correction Spécialiste** : un spécialiste (Docker, Terraform) corrige un pattern récurrent → candidat.
- **Échec de sensor** : un check déterministe échoue de manière récurrente sur le même type d'erreur → candidat de liaison sensor (`SENSOR_PROPOSED`).

### Qualification des candidats

Un candidat est proposé à l'humain seulement s'il est :

- **structurant** : il touche un invariant (liste ci-dessous) ou un contrat (stage, script, sensor, format d'échange). Tout candidat visé par SEC-2 ou SEC-4 est structurant. Un doute sur « structurant » se tranche en proposant le candidat ;
- **récurrent** : sa signature figure déjà au récapitulatif pour un autre workflow (au moins 2 workflows).

Tout autre candidat est ordinaire : il est ajouté au récapitulatif, sans message ni notification.

### Récapitulatif

- **Lieu** : [`recapitulatif.md`](recapitulatif.md). Hors des couches, sans valeur normative (SEC-3).
- **Format** : un tableau `Signature | Règle courte | Couche proposée | Issue | Date`, une ligne par candidat ordinaire et par workflow.
- **Écriture** : le Tech Lead Homelab ajoute les lignes à la clôture. L'ajout est versionné et revu en PR (SEC-5). Une ligne sans issue ni date est invalide.
- **Récurrence** : une ligne de même signature issue d'un autre workflow rend les lignes concernées récurrentes. Elles sont proposées comme un candidat unique, avec les liens des issues.
- **Présentation périodique** : quand le tableau atteint 10 lignes, ou sur demande de l'humain, le Tech Lead Homelab l'ajoute au message de [`rules-capitalization`](../common/stages/deploiement/rules-capitalization.md), une décision par ligne (✅ promouvoir en règle, ❌ retirer, 💬 reformuler). Une ligne sans réponse reste. Une ligne décidée sort du tableau. Une promotion suit le cycle de vie ci-dessus (étapes 3 à 6).

### Portée par défaut

**`stack`** (la plus étroite dans le contexte Homelab). La promotion vers `global` est une **décision structurante** soumise au contrôle sécurité systématique (SEC-4 adapté) — justifié par le fait que `global` porte les invariants non abaissables de tout le Homelab.

## Format d'une règle

Chaque règle est une entrée de liste avec un identifiant stable :

| Couche   | Préfixe       | Exemple       |
| -------- | ------------- | ------------- |
| `global` | `RULE-GL-NNN` | `RULE-GL-001` |
| `stack`  | `RULE-ST-NNN` | `RULE-ST-001` |
| `phase`  | `RULE-PH-NNN` | `RULE-PH-001` |
| `scope`  | `RULE-SC-NNN` | `RULE-SC-001` |

```md
- **RULE-GL-001** — Tout docker-compose Swarm doit inclure une section `deploy` avec contraintes de placement.
  - _portée_ : global · _origine_ : ALI-000 · _ajoutée le_ : AAAA-MM-JJ
```

**Rubriques topicales** : dans un fichier de couche, les règles se rangent sous des rubriques en prose (ex. `## Conventions Docker/Swarm`, `## Conventions Terraform`, `## Sécurité / Hardening`, `## Conventions Traefik`, `## Manière de travailler`).

- Une règle = une puce sous la rubrique idoine.
- Les rubriques sont **indicatives** (à créer selon le besoin).
- Restent **obligatoires** : identifiant `RULE-*`, portée, origine et date (traçabilité, clause SEC-5 adaptée).
- Gabarits : [`stacks/_template.md`](stacks/_template.md) et [`scopes/_template.md`](scopes/_template.md).

## Invariants non contournables

Aucune règle apprise, à aucune couche, ne peut affaiblir :

- la **validation humaine granulaire** (avant toute action à impact : dépôt fichiers, flux Kestra) ;
- l'**ADR** sur chaque décision structurante ;
- la **piste d'audit** sur l'issue ;
- les **garde-fous n8n et Home Assistant** (aucune tâche ni analyse n8n ou Home Assistant par le Tech Lead, aucune écriture hors `n8n-application` et `home-assistant-application`) ;
- la **sélection automatique du type d'authentification** (RULE-GL-011) ;
- les **garde-fous absolus** : Terraform ne déploie jamais, aucun secret en clair, jamais `${SNI}` en Terraform livré, un seul traitement par artefact (verrou `active_step`) ;
- le **halt d'impact de version** : un signal ou une abstention `abstention_laya:rupture_declaree` bloque l'issue ; seule une acceptation formelle humaine dédiée la débloque ; Laya ne lève jamais un blocage (stage `version-impact-analysis`) ;
- les **garde-fous sécurité des scopes** (plancher de vérification, Depth non abaissable sur `security-patch` / `new-stack`, auto-détection = plancher, re-scoping abaissant tracé — voir `homelab/scopes/README.md`).

Un candidat qui contredit l'un de ces invariants est **rejeté d'office**.

## Clauses de sécurité

Ces clauses sont **contraignantes** et ferment les vecteurs de dérive de gouvernance. Le contrôle sécurité est assuré par l'**Architecte de sécurité Homelab** (voir [`../agents/security-architect-homelab-agent.md`](../agents/security-architect-homelab-agent.md)).

> **Périmètre de sécurité — sécurité de base d'un homelab.** Le contrôle porte sur le **hardening et la sécurité de base** (secrets, exposition réseau, permissions, durcissement Docker/Swarm, cohérence Traefik). Le Homelab n'a **aucune notion** de Loi 25, PCI DSS, GDPR/RGPD, LPRPDE ni de protection réglementée des données personnelles — ces normes ne s'appliquent pas ici et ne sont jamais introduites.

- **SEC-1 — érosion sémantique** : un candidat qui restreint la portée, ajoute une exception ou conditionne l'application d'un invariant ou d'un garde-fou est traité comme un affaiblissement et **rejeté d'office**, même sans contradiction littérale.
- **SEC-2 — périmètre fondé sur le risque** : le contrôle sécurité systématique (Architecte de sécurité Homelab) s'applique à toute règle `global` **et** à toute règle `stack` / `phase` / `scope` visant un scope à garde-fous (`security-patch`, `new-stack`), une phase de vérification, ou un contrôle de sécurité existant.
- **SEC-3 — pas d'exploitation d'un candidat dans le run courant** : un candidat capturé n'a aucune valeur normative tant qu'il n'est pas confirmé, contrôlé et écrit ; application différée au prochain workflow, sans exception.
- **SEC-4 — promotion vers `global`** : soumise dans tous les cas au contrôle sécurité systématique de l'Architecte de sécurité Homelab, qu'elle « touche la sécurité » ou non.
- **SEC-5 — intégrité du canal d'écriture** : aucune règle n'est ajoutée / modifiée / supprimée dans `homelab/rules/` hors de la boucle (capture → confirmation humaine → contrôle de conflit). Toute modification est versionnée, revue en PR, et porte `origine` + date ; une entrée sans provenance traçable est invalide et retirée.

## Articulation avec la piste d'audit

- **Capture** → commentaire sur l'issue, ligne `[candidat-règle]` de `gate.py parse` ; couche et portée sont proposées à la qualification.
- **Décision humaine** → commentaire réponse : ✅ garde / ❌ rejette / 💬 reformule.
- **Écriture** → commit dans `homelab/rules/`, lien vers l'issue d'origine, revue en PR. Le récapitulatif suit la même traçabilité.
- **Application** → au prochain workflow, le Tech Lead Homelab charge les couches pertinentes et trace le chargement sur l'issue (piste d'audit).

La piste d'audit reste **sur l'issue** ; seule la **règle acceptée** est écrite sur disque. La règle porte toujours le lien `_origine_ : ALI-NNN` vers l'issue qui l'a fait naître.
