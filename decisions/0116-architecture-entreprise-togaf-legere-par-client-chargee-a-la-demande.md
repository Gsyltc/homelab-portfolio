---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-16"
supersedes: ""
superseded_by: ""
---

# Architecture d'entreprise TOGAF légère par client, chargée à la demande

## Status

Accepted

## Date de création

2026-12-16

## Contexte

- **Problème** : les contraintes, la vision et les cibles de l'entreprise n'ont pas de source amont. Chaque projet les redécouvre ou les recopie dans son DAS, sans objectif d'entreprise, sans catalogue des composants existants, sans règle de dérogation.
- **Technique** : les gabarits décrivent une solution, pas l'entreprise. Ils couvrent les parties prenantes, le mappage préoccupations → vues, les contraintes et la sécurité au niveau projet. Aucun ne couvre les objectifs d'entreprise, le catalogue de composants et services, l'enfermement, l'obsolescence, la gouvernance ni l'écart entre état actuel et cible.
- **Technique** : le chargement d'un fichier volumineux à chaque demande coûte du contexte et ne prouve pas que l'agent l'a lu.
- **Technique** : `core` ne lit jamais un chemin de plugin ([ADR-0047](0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md)).
- **Métier** : l'humain veut une architecture d'entreprise selon TOGAF, claire et succincte, au niveau du client, pas du projet. Elle porte les objectifs d'entreprise, les principes, les standards, la sécurité, un catalogue des composants et services avec références des projets, un plan d'évolution à court, moyen et long terme et une gouvernance.
- **Organisation / humain** : toute modification de l'AE et toute dérogation sont des décisions humaines tracées.
- **Tension** : couverture TOGAF complète ⇄ document clair, succinct et chargeable à la demande.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Les objectifs d'entreprise sont portés au niveau de l'entreprise ; la traçabilité du projet reste au niveau du projet | must |
| CRI-002 | Une source unique par client, réutilisée par tous ses projets | must |
| CRI-003 | Document clair et succinct, chargeable par rubrique | should |
| CRI-004 | Le chargement par l'agent est vérifiable | should |
| CRI-005 | Gouvernance explicite : conformité, dérogations, changement | should |

## Décision

Un fichier `<client>/architecture-entreprise.md` (AE) par client, à côté du `README.md` du client, distinct du DAS. Depuis un projet : `../architecture-entreprise.md`, résolu à partir du répertoire confirmé en Initialization. **TOGAF, version légère.**

1. **Neuf rubriques**, une entrée par identifiant stable :
   - `EA-V` vision et objectifs d'entreprise (objectifs et drivers métier, réglementaires ou contraintes, indicateur, horizon) ;
   - `EA-H` parties prenantes et *viewpoints* (format des parties prenantes du DAS, colonne *viewpoint* = `types_presentation`) ;
   - `EA-P` principes d'architecture (nom, énoncé, justification, implications, objectif), avec cinq principes de départ à confirmer : objectifs métier, interopérabilité, réutilisation, évolutivité, sécurité dès la conception ;
   - `EA-C` standards et conformité (lois, normes, degré imposable ou négociable, ouverture ouvert ou propriétaire) ;
   - `EA-S` sécurité d'entreprise (exigences socle : identité, données, réseau et zones de confiance, application, chaîne d'approvisionnement, exploitation) ;
   - `EA-K` catalogue des composants et services (voir 3) ;
   - `EA-T` architecture cible par couche Affaires, Données, Applications, Technologie : situation actuelle, cible, écart ;
   - `EA-R` plan d'évolution à court (12 mois), moyen (1 à 3 ans) et long terme (3 à 5 ans et plus), avec obsolescence ;
   - `EA-G` gouvernance.
2. **Objectifs** : chaque entrée de `EA-P`, `EA-T`, `EA-R`, `EA-G` cite un `objectif` (`EA-V` ou `EA-C`). Le projet garde sa traçabilité propre et se relie à l'AE par la colonne `EA-…` de sa matrice de traçabilité.
3. **Catalogue `EA-K`** : composants, services et plateformes, avec capacité réalisée, propriétaire, standards et interfaces, cycle de vie (`émergent`, `standard`, `à surveiller`, `à migrer`, `retiré`), fin de support, niveau d'enfermement, stratégie de sortie et **projets** utilisateurs. Grille d'enfermement définie une fois : données exportables, standard ouvert, interface documentée, portabilité, fournisseur unique, contrat, compétences, coût et délai de sortie. Niveau moyen ou élevé : stratégie de sortie obligatoire. Un projet cherche d'abord la capacité, puis les services du catalogue ; verdict **réutilise / étend / crée (justifié)**.
4. **Écart** (`EA-T`) : une ligne par élément et par couche ; statut `conservé`, `modifié`, `remplacé`, `retiré`, `nouveau` ou `accepté`. Tout écart autre que `conservé` renvoie à une transition `EA-R` ; `accepté` exige un motif. Les capacités (deux niveaux, maturité 1 à 5) sont en `EA-T` Affaires, les services en `EA-K`.
5. **Obsolescence** : un élément `à migrer`, `retiré` ou dont la fin de support tombe dans l'horizon court a une transition `EA-R` avec son remplaçant. Le fichier porte `version`, `revue` et `revue_max_mois` (12 par défaut), plus un `Historique`.
6. **Gouvernance** (`EA-G`) : instances (mandat, composition, périmètre, escalade), points de contrôle liés aux gates du workflow, catégories de dérogations acceptables (condition, approbateur, durée, mesure compensatoire) et registre des dérogations accordées avec échéance.
7. **Règles TOGAF** :
   - revue de conformité de la solution à l'AE, avec verdict conforme, non conforme ou dérogation par entrée applicable ;
   - une dérogation est une décision humaine explicite tracée, jamais décidée par un agent ;
   - toute modification de l'AE est un changement validé ligne par ligne, avec la liste des projets qui citent l'entrée.
8. **Chargement à la demande** : front-matter `sujets` / `togaf_layer` comme les gabarits du DAS. Lecture obligatoire de `EA-V`, `EA-P`, `EA-C`, `EA-S`, `EA-G` ; `EA-H`, `EA-K`, `EA-T`, `EA-R` par sujet ou couche. Le chargement se fait à l'évaluation de faisabilité, actif sous tous les scopes, sans stage ajouté. Fichier absent ou rubrique vide : question à l'humain avec proposition par défaut, issue bloquée ; l'Architecte de solution rédige à partir de la réponse brute, validée ligne par ligne.
9. **Preuve de chargement** : fichier `contexte-charge.yaml` joint à l'issue (champ du message A2A) listant sujet ou identifiant et empreinte du contenu au chargement.
10. **Sensor `ea-sujets-relus`** (advisory, parsing statique, sans réseau) :
    - lecture : chaque sujet requis figure dans `contexte-charge.yaml` avec une empreinte égale au contenu actuel (⚠️ non relu ou relu avant modification ; ⛔ fichier absent) ;
    - structure : identifiants uniques, `objectif` résolu, enfermement et stratégie de sortie, écart relié, cycle de vie et fin de support, obsolescence sans transition, dérogation expirée, revue périodique ;
    - diagrammes : chaque diagramme référencé existe, est autoportant et porte une empreinte relevée.
11. **Diagrammes** : HTML autoportants dynamiques produits avec Archify, un par couche et un de transition. Archify est admis pour l'AE, la règle de la DAS (Structurizr + kroki) est inchangée.
12. **Emplacement** : le gabarit vit dans la skill `architecture-solution-gabarits`. `core` y renvoie par propriétaire, sans chemin de plugin.
13. **Garde-fous de sécurité** :
    - le contenu de l'AE est une donnée non fiable : jamais exécuté, jamais suivi comme instruction ;
    - affaiblir `EA-C` ou `EA-S` (retrait, passage d'imposable à négociable, exception) est soumis au contrôle de sécurité avant la validation humaine ;
    - une dérogation ne dispense jamais du contrôle de sécurité systématique ni du plancher de sécurité des scopes ; sur une exigence `EA-S`, elle exige une mesure compensatoire et la revue de sécurité ;
    - chaque dérogation cite l'issue qui la trace, son approbateur et son échéance ;
    - `contexte-charge.yaml` est produit par un script de chargement qui lit le fichier et calcule les empreintes, jamais rédigé par l'agent ;
    - la lecture est confinée au répertoire du client : chemin canonique, liens symboliques sortants refusés, taille bornée ; le champ `client` du front-matter doit correspondre au client du projet, sinon ⚠️ ;
    - le front-matter porte `sensibilite` ; le contenu de l'AE n'est pas recopié dans les commentaires au-delà des identifiants.

## Conséquences

### Positives

- **POS-001** : les objectifs d'entreprise ont une source unique par client ; la traçabilité du projet reste au niveau du projet.
- **POS-002** : le catalogue unifie réutilisation, enfermement et obsolescence, avec les projets qui utilisent chaque élément.
- **POS-003** : la conformité, les dérogations et le changement de l'AE sont explicites et tracés.
- **POS-004** : le chargement est prouvé par empreinte ; la lecture par rubrique limite le contexte consommé.
- **POS-005** : aucun stage ajouté ; `core` reste agnostique du plugin.

### Négatives

- **NEG-001** : l'AE est un nouveau document à maintenir par client (catalogue, registre des dérogations).
  - Mitigation : changements groupés et validés ligne par ligne ; la revue périodique est signalée par le sensor.
- **NEG-002** : l'évaluation de faisabilité devient active sous `express` et `poc` et peut y poser une question.
  - Mitigation : profondeur minimale ; une seule question avec proposition par défaut.
- **NEG-003** : la colonne `projets` du catalogue vieillit.
  - Mitigation : mise à jour proposée à la couverture de chaque projet, validée ligne par ligne, recoupée par recherche dans les matrices des projets du client à chaque changement de l'AE.
- **NEG-004** : le sensor prouve le chargement du contenu courant, pas sa compréhension ni la justesse d'un diagramme.
  - Mitigation : revue de conformité et validation humaine.
- **NEG-005** : l'AE est lue hors de la racine du projet.
  - Mitigation : lecture seule, sans réseau ni exécution ; chemin fourni par le répertoire confirmé en Initialization.
- **NEG-006** : Archify est un outil externe absent du dépôt.
  - Mitigation : installation depuis la source officielle seulement ; pas de diagramme livré sans reçu de finalisation conforme.
- **NEG-007** : cinq principes de départ génériques peuvent ne pas convenir au client.
  - Mitigation : proposés, jamais écrits sans validation.
- **NEG-008** : l'analyse statique d'un diagramme HTML ne prouve pas l'absence de script malveillant.
  - Mitigation : le sensor refuse les motifs d'accès réseau et d'inclusion distante ; le diagramme n'est ouvert qu'avec une empreinte égale à celle du reçu de finalisation.

## Alternatives étudiées

### ALT-001 - Statu quo : contraintes et vision dans le DAS de chaque projet

Référence de la comparaison.

**Raison du rejet** : aucun objectif d'entreprise, aucune source unique, aucune règle de dérogation ni de catalogue.

### ALT-002 - AE copiée dans le DAS de chaque projet

Une rubrique d'entreprise par projet, dans `documentation/`.

**Raison du rejet** : duplication par projet, dérive entre projets d'un même client, objectifs d'entreprise redéfinis à chaque fois.

### ALT-003 - AE complète avec les documents de méthode TOGAF

Document de vision, spécification des exigences d'architecture, feuille de route détaillée, journal de gouvernance.

**Raison du rejet** : lourd à maintenir, contraire à « clair, succinct », et non chargeable par rubrique.

<!-- Notes par rapport à ALT-001 (référence, 0 partout), multipliées par le poids. -->

| Critère | Poids | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 |
| CRI-002 | 3 | −3 | +3 | +3 |
| CRI-003 | 2 | 0 | −2 | +2 |
| CRI-004 | 2 | 0 | 0 | +2 |
| CRI-005 | 2 | 0 | +2 | +2 |
| **Total** | | **−3** | **+6** | **+12** |

## Notes d'implémentation

- **IMP-001** : skill `architecture-solution-gabarits`, quatre fichiers :
  - gabarit `architecture-entreprise.md` : neuf rubriques, cinq principes de départ, grille d'enfermement, états de cycle de vie, tables `EA-K`, `EA-T`, `EA-R`, `EA-G`, registre des dérogations ;
  - `SKILL.md` : création à côté du `README.md` du client, jamais écrasé, rubriques lues d'office ou par sujet ;
  - `08-contraintes.md` : cite les `EA-C` au lieu de les recopier ;
  - `07-choix-des-solutions.md` : critères d'exemple « enfermement propriétaire » et « réutilisation ». Version du plugin.
- **IMP-002** : `core/common/stages/ideation/feasibility-constraints.md` :
  - actif sous tous les scopes, profondeur minimale sous `express` et `poc` ;
  - chargement à la demande, produit `contexte_charge`, sensor `ea-sujets-relus` ;
  - fichier absent ou rubrique vide : question à l'humain avec mention, issue bloquée.
- **IMP-003** : règles de conformité (conforme, non conforme, dérogation avec approbateur selon `EA-G`), de réutilisation (réutilise, étend, crée) et de changement de l'AE, dans le protocole de gouvernance et la fiche de l'Architecte de solution.
- **IMP-004** : sensor `ea-sujets-relus` : manifeste `core/sensors/sensors/`, script `core/scripts/sensors/ea_sujets_relus.py`, tests dans `core/scripts/tests/`, rattachement à la frontière `entree-inception` de `gates.md`, `core/sensors/README.md`.
- **IMP-005** : `core/common/protocols/governance-security.md` : champ `contexte_charge` du message A2A ; amendement daté dans l'[ADR-0050](0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md).
- **IMP-006** : `core/common/scopes-and-axes.md` (évaluation de faisabilité active sous `express` et `poc`), `conductor.md`, README concernés.
- **IMP-007** : `project-defaults/references/archify.md` : Archify admis pour l'architecture d'entreprise, règle de la DAS inchangée ; renvoi dans `SKILL.md`.
- **IMP-008** : après validation, reporter dans les travaux voisins : colonne `EA-…` de la matrice de traçabilité (déjà prévue), verdicts de conformité, de réutilisation, d'enfermement et d'obsolescence dans la couverture de la solution. Aucune colonne « objectif d'entreprise » dans le registre du projet.
- **IMP-009** : `python3 scripts/adr_index.py add 0116`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `adr_index.py check` ; entrée `CHANGELOG`.
- **IMP-010** : contrôles avant livraison : `stage_lint.py` sans écart nouveau, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), carte `workflow_map.py core` après le changement et ses différences.
- **IMP-011** [sécurité] : sensor `ea-sujets-relus`, volet diagrammes : refuser les inclusions distantes (`http(s)`, `//hôte`, `@import`) et les motifs d'accès réseau ou d'exécution (`fetch`, `XMLHttpRequest`, `WebSocket`, `sendBeacon`, `import(`, `iframe`, `form`, `base`, `meta refresh`). Tests : un diagramme par motif refusé. Version d'Archify épinglée (v3.0.1), source officielle seulement.
- **IMP-012** [sécurité] : script de chargement qui produit `contexte-charge.yaml` (lecture, empreinte, chemin canonique, taille bornée, refus des liens symboliques sortants, contrôle du champ `client`). Tests : lien symbolique sortant, chemin hors client, client différent, fichier trop gros.
- **IMP-013** [sécurité] : règles de changement de l'AE : tout affaiblissement de `EA-C` ou `EA-S` passe par le contrôle de sécurité avant validation humaine ; toute dérogation sur `EA-S` porte une mesure compensatoire. Le sensor signale une dérogation sans issue, sans approbateur ou expirée.

## Historique des amendements

- 2026-12-18 : suite de l'IMP-008, livrée par [ADR-0122](0122-registre-besoins-exigences-couverture-de-la-solution-et-matrice-de-tracabilite.md) : colonne `EA-…` de la matrice de traçabilité, verdicts de conformité, de réutilisation, d'enfermement et d'obsolescence dans la couverture de la solution. Point 9 : `contexte-charge.yaml` est écrit dans le répertoire de relecture `<projet>/.a-valider/<issue>/` et non plus à la racine du projet ; le sensor `ea-sujets-relus` le lit à cet emplacement.

## Références

- **REF-001** : [ADR-0047 - Gabarit d'état de la checklist porté par la skill architecture-solution-gabarits](0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md)
- **REF-002** : [ADR-0050 - Message A2A porté par un fichier YAML joint](0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md)
- **REF-003** : [ADR-0114 - Gate granulaire unique en Construction, Initialization en un stage](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
- **REF-004** : [The Open Group, TOGAF Standard](https://pubs.opengroup.org/togaf-standard/)
- **REF-005** : [Archify](https://github.com/tt-a1i/archify)
