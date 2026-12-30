# Protocole — boucle d'apprentissage et mémoire de règles

**Source unique** du contrat de la boucle d'apprentissage et de la structure de la mémoire de règles `core/rules/`. Les fiches de stage (`## Learn`), le conducteur et la définition d'un stage y renvoient.

- La boucle capitalise les **corrections humaines validées**, pour qu'un agent ne répète pas la même erreur d'un projet à l'autre.
- Les règles sont des **fichiers Markdown versionnés**, lus au démarrage de chaque workflow (chargement paresseux, voir « Couches »).
- Les invariants non contournables et les clauses SEC-1..5 ont leur source unique dans [`governance-security.md`](governance-security.md) (« Invariants non contournables », « Learning loop — clauses de sécurité »). Ce protocole n'en recopie aucune.

## Contrat du `## Learn` d'une fiche de stage

- **Journal sur l'issue** : pendant le travail, chaque correction, rejet ❌ ou reformulation humaine en texte libre 💬 est consignée en commentaire comme **candidat-règle**. Le journal vit sur l'issue, jamais sur disque.
- **Remontée** : au gate humain du stage (ou du gate suivant si le stage n'en porte pas), le coordinateur propose les candidats en règles courtes, avec couche et portée proposées.
- **Persistance** : seuls les apprentissages **confirmés** s'écrivent dans `core/rules/`, par le cycle ci-dessous.
- **Initialization** : les stages tiennent le journal mais **sautent** l'interaction liée au gate (bootstrap déterministe).
- **Stage sans gate** : les candidats sont remontés au gate qui suit, sinon laissés non qualifiés. Rien n'est écrit sans confirmation humaine et contrôle de conflit.

## Couches (de la plus forte à la plus faible précédence)

| Couche | Fichier | Portée | Chargement |
| --- | --- | --- | --- |
| `workspace` | [`workspace.md`](../../rules/workspace.md) | Invariants et conventions valables partout | Au démarrage (toujours actif) |
| `project` | `projects/<projet>.md` | Un projet | Au démarrage, projet courant uniquement |
| `phase` | `phases/<phase>.md` | Une phase du workflow (`ideation`, `inception`, `construction`, `operation`) | À la demande, au déclenchement de la phase |
| `scope` | `scopes/<scope>.md` (`standard`, `feature`, `infra`, `security-patch`, `mvp`, `poc`, `express`, `enterprise`) | Un scope ([scopes et axes](scopes-and-axes.md)) | À la demande, scope confirmé |

- Les chemins des fichiers sont relatifs à `core/rules/`. `initialization` n'a pas de règles.
- **Précédence** : `workspace` > `project` > `phase` > `scope`.
- Une règle ne contredit pas une règle d'une couche supérieure sans arbitrage humain (contrôle de conflit à l'admission).
- Aucune couche n'écrase une autre en silence au runtime : le conflit se règle à l'écriture.
- Gabarits : [`projects/_template.md`](../../rules/projects/_template.md), [`scopes/_template.md`](../../rules/scopes/_template.md).

## Cycle de vie d'une règle

1. **Capture** : toute correction, rejet ou reformulation humaine est un candidat-règle, tracé sur l'issue.
2. **Remontée** : au point de validation humaine, le coordinateur propose les candidats en règles courtes.
3. **Confirmation humaine** : l'humain garde ✅ / rejette ❌ / reformule en texte libre 💬 chaque candidat séparément. Rien n'est écrit sans validation explicite.
4. **Contrôle de conflit** : précédence des couches, invariants non contournables et, pour toute règle `workspace`, contrôle sécurité systématique du Reviewer de sécurité (SEC-2 et SEC-4 pour les autres couches).
5. **Écriture** : ajout au fichier de la couche, avec identifiant, date et lien vers l'issue d'origine.
6. **Application** : au démarrage du **prochain** workflow, jamais dans l'exécution en cours.

Un candidat qui contredit un invariant non contournable ou un garde-fou de scope ([`governance-security.md`](governance-security.md), « Garde-fous des scopes ») est **rejeté d'office**. Idempotence : pas de ré-écriture d'un candidat déjà couvert.

## Format d'une règle

Entrée de liste avec identifiant stable `RULE-<COUCHE>-NNN` :

```md
- **RULE-WS-001** — Toute modification d'architecture passe par le contrôle sécurité indépendant du Reviewer de sécurité, obligatoire et non substituable, avant la validation humaine.
  - _portée_ : workspace · _origine_ : ALI-000 · _ajoutée le_ : AAAA-MM-JJ
```

- Les règles se rangent sous des rubriques en prose, créées au besoin : `## Manière de travailler`, `## Posture de vérification`, `## Déploiement`, `## Style / conventions`, `## Sécurité`.
- Une règle = une puce sous la rubrique idoine.
- Obligatoires : identifiant `RULE-*`, portée, origine, date (traçabilité, SEC-5).
- Une entrée sans provenance traçable est invalide et retirée.
