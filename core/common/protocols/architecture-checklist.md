# Protocole — checklist d'architecture (cycle lecture / écriture)

**Source unique** du **processus de checklist d'architecture** du workflow `core` : comment l'**état d'avancement de l'architecture** est tenu, lu et mis à jour tout au long des **5 phases** (`Initialization → Ideation → Inception → Construction → Operation`). La checklist est un **processus à part** — ni un stage, ni un livrable d'architecture : elle **suit** l'avancement des livrables sans les produire. Ce protocole fixe la **mécanique** (structure, calcul du %, règles d'écriture, vérification de conformité) ; il ne redéfinit **ni** les gates de phase et la validation humaine granulaire — source unique [`../conductor.md`](../conductor.md) et [`governance-security.md`](governance-security.md) — **ni** les sections mandatory des livrables — source unique [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md) et, pour les livrables détaillés qu'il ne couvre pas, leurs gabarits de sections.

> **Qui est concerné.** Le **coordinateur** (Architecture Solution & Intégration) tient la checklist : il la lit sur demande humaine et ne fait **progresser le % d'un élément** que sur des faits **vérifiés** — conformité des sections, revue par un **pair humain**, et **acceptation humaine explicite** pour la part finale. Les agents spécialisés produisent les livrables ; ils ne s'**auto-acceptent jamais** un élément de la checklist.

## 1. État de la checklist (où il vit)

- L'**état** est un **livrable versionné** du projet : `documentation/00-checklist-architecture.md`, initialisé (copie idempotente du **gabarit d'état**, tous éléments à `0 %`). Ce protocole **reste la source unique du processus** (logique, barème 80/10/10).
- Chaque **changement de %** (et la composante qui l'a produit : sections conformes, revue pair, acceptation humaine) est **aussi tracé sur l'issue** (piste d'audit — source unique [`conductor.md`](../conductor.md), « OBLIGATOIRE : piste d'audit sur l'issue ») : objet, ancien % → nouveau %, composante modifiée, référence du ou des documents, verdict de conformité.
- Une **copie** du fichier d'état est publiée dans l'espace documentaire (titre « Checklist d'architecture : <projet> »), créée à l'initialisation et mise à jour après chaque changement de %, dans la même étape que le fichier. Le fichier du projet reste la source ; la copie n'est jamais éditée ([`plateforme.md`](plateforme.md), « Espace documentaire »).
- Le fichier d'état est un **livrable** : il est soumis à l'invariant **« aucune note de génération / méta-production »**. La traçabilité (qui a accepté, quand, via quelle issue) vit **sur l'issue**, pas dans le fichier.

## 2. Structure imposée (sections et éléments)

Quatre sections, éléments **fixes** ; aucun ajout / retrait sans décision tracée (ADR). Chaque élément porte un **pourcentage d'avancement** (0–100, défaut `0 %`).

- **Cadrage**
- **Besoins (MoSCoW)** — Entreprises et affaires · Solutions · Technologique · Sécurité
- **Livrables** — Architecture de solution (DAS) · Architecture Logicielle détaillée · Architecture de données détaillée · Architecture de sécurité détaillée · Architecture infrastructure détaillée
- **Projets** — Planification · Coûts · Risques · Exploitation · **Arrimages** (élément décomposé par **rôles mandatory**, section 2.1)

> **Registre et matrice : source des éléments Besoins (MoSCoW).**
> - Les quatre éléments de la section sont les quatre **domaines** du registre `documentation/03-besoins_affaires_exigences.md` : `affaires`, `solution`, `technologique`, `securite`.
> - Chaque besoin `BA-nnn` et chaque exigence `EX-nnn` y porte son domaine, sa priorité MoSCoW et son statut (stage [`../stages/inception/requirements-analysis.md`](../stages/inception/requirements-analysis.md), Steps 1b et 1c).
> - La **matrice de traçabilité** du même fichier (une ligne par exigence, tenue par [`../stages/construction/detailed-deliverables.md`](../stages/construction/detailed-deliverables.md), Step 4) établit la couverture.
> - Le sensor [`traceability`](../../sensors/sensors/traceability.md) recoupe le décompte `couverts / total` de chaque domaine ; le coordinateur le lit pour tenir la checklist.

Chaque élément est suivi **en pourcentage** selon le **barème 80/10/10** de la section 3. Un élément n'atteint **100 %** que lorsque sa part « sections conformes » est complète **et** que sa **revue par un pair humain** et son **acceptation humaine** sont réalisées (section 3).

Les **sections requises** d'un livrable — celles qui composent sa part de conformité — ont leur **source unique** dans les contrats de sections : [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md) (et, pour les données, [`data-lifecycle`](../../sensors/sensors/data-lifecycle.md)), ou les gabarits du livrable qu'il ne couvre pas. Ce protocole ne les **liste pas** : le **gabarit d'état** en déploie seulement les **tables de suivi**, livrable par livrable, sans redéfinir le contrat.

### 2.1 Arrimages — rôles mandatory

L'élément **Arrimages** (section Projets) n'est **pas** une simple unité binaire : sa part 80 % se **décompte par rôle mandatory** (comme un livrable se décompte par section), à partir de la **matrice d'arrimage des rôles (RACI)** du fichier DAS `documentation/001-document-architecture-solution.md` (section « Arrimages » — « Arrimage des rôles », source de la liste des rôles ; ce fichier est l'un des 7 mandatory du volet `das:` du sensor [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md)). Un rôle est **conforme** lorsqu'il est **présent et nommé** (colonne « Nom » renseignée) dans cette matrice.

**Rôles mandatory :**

| Rôle mandatory | Règle de décompte |
| --- | --- |
| Architecte de solution **ou** Architecte de solution intégrateur | **l'un ou l'autre** suffit — compte pour **un seul** rôle |
| Chef de projet | présent et nommé |
| Responsable produit | présent et nommé |
| Responsable Affaires | présent et nommé |
| Lead Assurance Qualité | présent et nommé |
| Responsable Légal | **conditionnel** : mandatory **uniquement si la Loi 25 est activée** sur le projet — sinon **hors dénominateur** |

- **Dénominateur** = nombre de rôles mandatory **applicables** : **5** par défaut, **6** lorsque la Loi 25 est activée (le Responsable Légal entre alors au dénominateur — application du **dénominateur dynamique**, section 3).
- Le couple « Architecte de solution / intégrateur » compte pour **une** unité : nommer l'un **ou** l'autre le rend conforme.
- La liste et la matrice RACI ont leur **source** dans le DAS `001` ; la checklist **ne redéfinit pas** la matrice, elle **décompte** les rôles mandatory présents et nommés.

## 3. Calcul du pourcentage (barème 80/10/10)

Chaque élément est noté **en pourcentage** selon un barème **homogène** à toutes les sections :

```
% élément = 80 × (sections conformes / total sections mandatory)
          + 10 × (revue pair réalisée)
          + 10 × (acceptation humaine)
```

où `revue pair réalisée` et `acceptation humaine` valent `0` ou `1`. Résultat calculé sur la fraction exacte, puis arrondi à l'entier **au demi supérieur** (`82,5 → 83`).

**Calcul** : `python3 core/scripts/checklist_score.py calculer --projet <projet> --issue <issue>`, en lecture seule. Le script applique cette section sans la redéfinir : il lit les faits constatés du fichier d'état (conformité, `couverts / total`, sections conformes, rôles, acceptation), la part revue pair rendue par `peer_review.py lire` et l'activation de la Loi 25, puis rend le % de chaque élément, de chaque section, le % global, le verdict du gate et chaque écart avec les % portés. Il ne juge aucune conformité (section 6). Le coordinateur ne calcule aucun % : il reporte ceux que rend le script.

- **Part 80 % — conformité des sections.** `sections conformes / total sections mandatory` est la proportion des **sous-éléments mandatory** présents et conformes (section 6) :
  - pour un **livrable** (section Livrables) : ses **sections mandatory** d'après le contrat **source unique** [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md) ;
  - pour **Arrimages** (section Projets) : ses **rôles mandatory** d'après la matrice RACI du DAS `001` (section 2.1), avec dénominateur **5** (ou **6** si Loi 25 activée) ;
  - pour les quatre éléments **Besoins (MoSCoW)** (un par domaine du registre), la part 80 % est `80 × (entrées couvertes / entrées actives du domaine)` : voir « Décompte des Besoins » ci-dessous ;
  - pour les éléments **sans sous-éléments mandatory décomptés** (Cadrage, et Projets **sauf Arrimages**), la part 80 % est **binaire** : `0` tant que l'élément n'est pas présent et conforme, `80` dès qu'il l'est — l'élément est traité comme une **unité suivie**.
- **Part +10 % — revue par un pair humain.** Ajoutée **une fois** qu'une revue de l'élément par un **pair humain** est annoncée sur l'issue (source unique du prédicat) :
  - **Pair** : un humain, **distinct de l'humain qui accepte l'élément**. Aucun agent ne vaut pair : ni spécialiste, ni coordinateur, ni Reviewer de cohérence, ni Reviewer de sécurité. Les revues d'agents ([`reviewer.md`](reviewer.md)) et leurs rapports `rapport-verification` n'alimentent jamais cette part.
  - **Moment** : à tout moment, indépendamment des deux autres parts.
  - **Trace** : un commentaire d'un humain sur l'issue annonce que l'élément nommé a été relu et nomme le pair. L'annonce peut être rapportée par un autre humain que le pair. Une annonce rédigée par un agent ne compte pas.
  - **Constat** : calculé par `python3 core/scripts/peer_review.py constater`, sur l'enregistrement du commentaire exporté tel quel (export : [`plateforme.md`](plateforme.md), « Enregistrement d'un commentaire »). Le pair y est désigné par sa mention, sinon il est l'auteur. Le coordinateur ne recopie ni l'auteur ni le pair ; il reporte dans le fichier d'état la part rendue par `peer_review.py lire` et cite le commentaire dans la piste d'audit (section 4). Il ne présume jamais la revue. Annonce refusée par le script, élément non nommé, pair ambigu, ou pair identique à l'humain qui accepte : la part reste à `0` ; en cas de doute, il informe l'humain.
  - **Contrôle à l'acceptation** : chaque acceptation d'un élément est enregistrée par `peer_review.py accepter`. Si l'humain qui accepte est le pair, le script repasse la part revue pair à `0` et le trace. Un retrait annoncé par un humain passe par `peer_review.py retirer`.
  - Sans second humain sur le projet, un élément plafonne à 90 % ; le gate de la section 3 reste atteignable.
- **Part +10 % — acceptation humaine.** Ajoutée **une fois** que l'humain a **explicitement accepté** l'élément (gate de validation humaine granulaire — source unique [`../conductor.md`](../conductor.md), « La boucle aux gates : Accepter / Corriger / Rejeter » ; en Construction, ce gate est le gate unique de [`consolidation-handoff`](../stages/construction/consolidation-handoff.md)). Aucun agent ne s'auto-accepte.

Les trois parts sont **indépendantes** : la revue pair et l'acceptation peuvent se faire **en parallèle** du travail sur les sections. Un élément à **100 %** a toutes ses sections conformes **et** sa revue par un pair humain **et** son acceptation humaine.

### Dénominateur dynamique

Le `total sections mandatory` d'un livrable est celui du contrat `required-sections-architecture` **au moment du calcul**. Toute **section ou fichier mandatory ajouté au fil de l'eau** s'ajoute au **dénominateur total** ; la part 80 % se **recalcule** sur le nouveau total (une section nouvellement requise non encore produite **abaisse** mécaniquement le %). La checklist ne redéfinit **aucun** contrat de sections : `required-sections-architecture` fait foi. Le même principe vaut pour **Arrimages** : l'**activation de la Loi 25** fait entrer le **Responsable Légal** au dénominateur (5 → 6 rôles mandatory), recalculant d'autant la part 80 %.

### Décompte des Besoins (couverts / total)

- **Dénominateur** : entrées du domaine au statut `actif` ou `modifié`, `BA-nnn` et `EX-nnn` comptés chacun. `Won't` et `retiré` sortent du dénominateur, qui se recalcule à chaque ajout (dénominateur dynamique).
- **Entrée couverte** :
  - une exigence est couverte quand sa ligne de matrice est complète : besoin ↔ exigence, solution reliée à un ADR `Accepted` ou à une section validée de la documentation, spécification liée (`Sans objet` si OpenSpec est désactivé), `EA-…` si applicable ;
  - un besoin est couvert quand il a au moins une exigence active et que toutes le sont.
- **Statut déduit du décompte** : l'élément est affiché `couverts / total` (ex. `3 / 5`). Une entrée non couverte n'est pas terminée ; aucun statut « reporté ».
- **Domaine sans entrée active** : part 80 % à 0 tant que l'humain n'a pas validé « Sans objet » pour ce domaine (jamais présumé conforme).
- **Seule sortie** pour une entrée non couverte : reclassement `Won't`, par une décision séparée, validée et tracée (ligne distincte du gate unique de [`consolidation-handoff`](../stages/construction/consolidation-handoff.md)). Une entrée non couverte bloque la clôture de l'issue d'origine, jamais la livraison.
- Les parts +10 % (revue pair, acceptation humaine) restent indépendantes du décompte.

### Agrégation (section et global)

- **% section** = **moyenne** des % entiers de ses éléments, arrondie à l'entier au demi supérieur.
- **% global** = **moyenne** des % entiers de **tous** les éléments, toutes sections confondues, arrondie de même.

### Gate de planification / réalisation

Le **% global** calculé (arrondi) sert de **gate** au lancement de la planification / réalisation :

- **`< 80 %` ⇒ bloqué** : le lancement n'est pas autorisé. Un élément dont un fait est illisible (`non_evalue` : ligne ou colonne absente, `0 / n`, total nul, valeur inconnue) bloque aussi : sa part est à `0` et rien n'est présumé.
- **`≥ 80 %` ⇒ déblocage possible** : le lancement devient autorisable, **soumis à décision humaine**. Le seuil est une condition **nécessaire, non suffisante** — il ne remplace **ni** la validation humaine **ni** le contrôle sécurité. La revue pair (+10 %) et l'acceptation (+10 %) peuvent se poursuivre **en parallèle** après déblocage.

## 4. Mise à jour (écriture) — composantes du %

Le % d'un élément n'évolue que par la mise à jour de ses **trois composantes**, chacune sur un fait **vérifié** :

1. **Part 80 % (sections conformes)** — le fait constaté (`n / total`, `conforme`, rôles) est reporté après **vérification de conformité** (section 6) du ou des documents attendus ; la part est rendue par `checklist_score.py`. Une section ne compte comme conforme que si elle est **présente et non vide** ; en cas de doute, elle **ne compte pas** (« ne jamais deviner »).
2. **Part +10 % (revue pair)** — ajoutée sur l'**annonce humaine**, sur l'issue, de la revue par un **pair humain** (prédicat : section 3), telle que la rend `peer_review.py lire`.
3. **Part +10 % (acceptation humaine)** — ajoutée **uniquement** sur **annonce explicite de l'humain** que l'élément est accepté (gate de validation humaine granulaire — source unique [`../conductor.md`](../conductor.md), « La boucle aux gates : Accepter / Corriger / Rejeter »). Une validation d'agent ne suffit **jamais**.

L'acceptation humaine (+10 %) est le **seul** chemin vers **100 %** : aucun scope, aucune règle apprise, aucun sensor advisory ne s'y substitue. Si l'humain **rejette** (❌ Rejeter) un élément ou son livrable, le motif est tracé sur l'issue et la part acceptation **reste à 0** jusqu'à reprise.

En **cas de doute** sur la conformité d'une section ou sur l'intention humaine : **ne pas compter la part concernée**, informer l'humain et attendre. Chaque changement de % (et sa composante) est tracé sur l'issue **avant** report dans le fichier d'état : objet, ancien % → nouveau %, composante modifiée, verdict de conformité, référence du ou des documents. Les % reportés (élément, section, global) sont ceux que rend `checklist_score.py calculer` ; un écart qu'il signale est corrigé avant le gate.

## 5. Lecture — sur demande humaine

Sur demande, le coordinateur affiche, en **prose réduite** (source unique [`output-format.md`](output-format.md)) :

- **chaque section** avec son **% d'avancement** ;
- pour **chaque élément**, son **% d'avancement** et, pour les Livrables, le **détail des trois composantes** (sections conformes / total, revue pair, acceptation) le cas échéant ;
- le **% global** ;
- l'indication du **gate** planification / réalisation, **bloqué** ou **déblocable**, telle que la rend `checklist_score.py` (avec ses motifs).

Le fichier d'état comme la lecture présentent l'**état**, jamais le **calcul** : conformité constatée (`n / total` sections), revue pair, acceptation humaine et % de l'élément — **aucun rappel de formule ni d'opération** (par exemple `Part 80 % = 80 × …` est proscrit dans la checklist). La mécanique du barème reste dans ce protocole.

La lecture est une **restitution d'état** : elle ne modifie aucun % et ne vaut ni revue pair ni acceptation.

## 6. Vérification de conformité (décompte de la part 80 %)

Pour établir la **part 80 %** d'un élément (proportion `sections conformes / total sections mandatory`), le coordinateur vérifie que :

- le ou les **documents attendus existent** et sont **au bon format** ;
- ils sont **clairs**, **sans note de génération d'agent**, **sans doublon**, **sans incohérence** ;
- pour la section **Livrables**, **chaque section requise** est comptée **conforme** uniquement si elle est **présente et non vide**, selon le sensor [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md) (**source unique** du contrat et du **total** servant de dénominateur — ne pas le redupliquer ici ; le sensor reste **advisory** et **n'autorise jamais** à se passer de la validation humaine). Pour l'**architecture de sécurité détaillée**, le décompte porte sur les sections des volets `das:` (fichier `11`) et `securite:` ; la section « Frontières de confiance » n'est conforme que si son **diagramme** est présent et valide ;
- pour l'élément **Arrimages** (section Projets), **chaque rôle mandatory** (section 2.1) est compté **conforme** uniquement s'il est **présent et nommé** (colonne « Nom » renseignée) dans la matrice RACI du DAS `001` ; le couple « Architecte de solution / intégrateur » est conforme dès que **l'un** des deux est nommé ; le **Responsable Légal** n'entre au dénominateur **que si la Loi 25 est activée**.
- pour les éléments de la section **Besoins (MoSCoW)**, la part 80 % est le décompte `couverts / total` du domaine (section 3, « Décompte des Besoins »), lu dans le registre et sa matrice ; une chaîne **incomplète** (exigence sans besoin, ligne de matrice incomplète, ADR non `Accepted`, renvoi qui ne se résout pas) **ne compte pas** (recoupe le sensor [`traceability`](../../sensors/sensors/traceability.md)).

Le **total** de sections mandatory (dénominateur) suit le **dénominateur dynamique** (section 3). Toute section en échec de vérification ou ambiguë **ne compte pas** ⇒ elle **abaisse** la part 80 % ; en cas de doute, **ne pas compter** et informer l'humain (section 4).

Les parts **+10 % (revue pair)** et **+10 % (acceptation humaine)** sont **indépendantes** de ce décompte : elles s'ajoutent sur annonce humaine de la revue par un pair humain (section 3) et sur annonce humaine explicite d'acceptation, sans attendre que les sections soient toutes conformes.

### Mapping élément Livrables → document(s) attendu(s)

Le mapping **livrable → document(s) attendu(s)** et la **source du contrat de sections** :

| Élément de la section **Livrables** | Document(s) attendu(s) dans `documentation/` | Contrat de sections |
| --- | --- | --- |
| Architecture de solution (DAS) | fichiers mandatory du DAS (`001`, `01`, `02`, `06`, `08`, `10`, `11`) | sensor [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md) |
| Architecture Logicielle détaillée | `documentation/00-architecture-detaillee.md` (volet logiciel) | gabarit DAS `00-architecture-detaillee` |
| Architecture de données détaillée | `documentation/10-cycle_vie_donnees.md` + modèles de données | sensor [`data-lifecycle`](../../sensors/sensors/data-lifecycle.md) |
| Architecture de sécurité détaillée | `documentation/11-securite.md` + chapitre `architecture-securite/` | sensor [`required-sections-architecture`](../../sensors/sensors/required-sections-architecture.md) (fichier `11` et chapitre `architecture-securite/`) |
| Architecture infrastructure détaillée | `documentation/09-deploiement.md` + diagrammes d'infrastructure | gabarit DAS `09-deploiement` |

Le **détail des sections requises** (et le **total** servant de dénominateur) n'est pas tenu ici : sa **source unique** est ces contrats (et, pour les données, `data-lifecycle`). En cas d'écart de nommage ou de découpage, **ces sources font foi**. Le **gabarit d'état** en déploie seulement les **tables de suivi**, sans redéfinir le contrat.

## 7. Ce que ce protocole ne change pas (garde-fous)

- **Validation humaine granulaire** — la part **+10 % acceptation** d'un élément n'est ajoutée que sur annonce humaine explicite, et reste le **seul** chemin vers **100 %** ; aucun scope, aucune règle apprise, aucun sensor advisory ne peut l'y substituer (invariants [`../conductor.md`](../conductor.md), [`governance-security.md`](governance-security.md)).
- **Piste d'audit sur l'issue** — chaque changement de % (et la composante qui l'a produit) y est tracé ; le fichier d'état ne porte aucune méta-production.
- **Sensors advisory** — `required-sections-architecture` et `data-lifecycle` **assistent** le décompte de la part 80 % sans jamais bloquer ni remplacer la validation humaine (SG-1..6).
- **Gate ≥ 80 % non suffisant** — le seuil de déblocage planification / réalisation est une condition nécessaire, jamais une validation automatique : le lancement reste une décision humaine.
- **Ne jamais deviner** — doute sur la conformité d'une section ou l'intention humaine ⇒ informer l'humain, ne pas compter la part concernée.
- **Langue** — français par défaut (humain) ; voir [`../conductor.md`](../conductor.md), « OBLIGATOIRE : langue et format ».
