# Protocole — format de retour vers l'humain (prose réduite, sections fixes)

**Source unique** du format des **comptes rendus destinés à l'humain** du workflow `core` : comment un agent rédige un **compte rendu** ou une **présentation de gate** sur l'issue. **Ce format s'applique aux commentaires destinés à l'humain (gates, présentation finale, sollicitation d'arbitrage), pas aux handoffs A2A purs** : pour une délégation ou un retour agent↔agent sans gate humaine, la mission, le livrable et les verdicts de sensors voyagent dans le **fichier YAML joint (message A2A)** et le commentaire est réduit à la mention active + le nom du fichier (source unique : « Règle A2A » et « Schéma du message A2A » de [`governance-security.md`](governance-security.md)). Ce protocole fixe la **forme** (concision, structure, proposition par défaut) ; il ne redéfinit **ni** les mécanismes de clôture de la boucle A2A — statut d'issue, mention active, accusé de déclenchement, anti-wake parasite — qui ont leur source unique dans la « Checklist de sortie de stage » de [`stage-protocol.md`](stage-protocol.md) et la « Règle A2A » de [`governance-security.md`](governance-security.md), **ni** les invariants de gouvernance et de gating, dont la source unique reste [`governance-security.md`](governance-security.md) et [`conductor.md`](../conductor.md).

> **Le destinataire fixe la forme — tous les agents, reviewers compris :**
> - **Destinataire = l'humain** : prose réduite + sections fixes (ce protocole).
> - **Destinataire = un autre agent** : YAML joint (message A2A) + commentaire réduit à la mention active et au nom du fichier — jamais de prose ni de sections. Source : [`governance-security.md`](governance-security.md) (« Règle A2A »). Retour d'un reviewer : [`reviewer.md`](reviewer.md).

## 1. Prose réduite (obligatoire, tout retour)

- **Phrases courtes, une idée par puce, aucun remplissage** ni reformulation de ce qui est déjà tracé sur l'issue ou dans le livrable.
- **Réduction sans perte de contexte** : chaque écart, décision, risque ou action reste **compréhensible et actionnable seul**, sans reconstituer l'implicite. La concision ne justifie **jamais** d'omettre un écart, une référence de norme (OWASP / STRIDE…), une décision structurante ou une condition de levée d'un blocage.
- **Tableaux** : pour une comparaison réelle, le tableau des sensors et le tableau de décisions (§ 2). Cellules télégraphiques ; sinon, listes à puces. Un `|` littéral dans une cellule s'écrit `\|`.

## 2. Structure : sections fixes, dans cet ordre

`## Résumé` est **toujours** présente. Les trois autres suivent des règles d'apparition.

### `## Résumé`

Une puce par résultat ou livrable : quoi + où (artefact `produces`, décision tracée, chemin en code inline). Aucun récit du déroulé, aucune reprise de la piste d'audit. Elle rappelle en une ligne la **phase** courante et le **gate** attendu.

### `## Sensors`

Présente **seulement si** le stage déclare au moins un sensor (`sensors:` non vide) **et que le destinataire est l'humain** (gate, présentation finale). Pour un handoff A2A pur, les verdicts voyagent dans `sensors_resultats` du message A2A, jamais ici. Tableau, une ligne par sensor :

| Sensor | Déclenchement | Artefact | Verdict | Détail |
| --- | --- | --- | --- | --- |
| `<sensor-id>` | `write` / `gate` | `<artefact>` | ✅ conforme / ⚠️ écart / ⛔ indisponible | <une ligne ou motif> |

- **Chaque sensor déclaré figure dans le tableau** : aucune omission (SG-2 : silence = écart). Le verdict est celui du script, jamais réinterprété.
- `⛔ indisponible` : script non exécutable ; le motif donné par le script va en `Détail`. Jamais lu comme conforme.
- Section **advisory** : ne vaut pas validation et n'autorise aucun raccourci (SG-1..6).
- Sans sensor déclaré, omettre la section.

### `## Points bloquants`

Présente **seulement s'il en existe**, sinon omise (ne pas écrire « aucun »). Une puce par point : objet du blocage, bref et autonome, avec renvoi vers la décision `D<n>` qui le traite.

### `## Décisions à prendre`

**Biconditionnelle** : présente **si et seulement si** l'**humain** (pas un agent) doit intervenir, et alors **toujours** avec la mention humaine active (clôture ci-dessous).

- **Déclencheurs** (l'un suffit) : point bloquant requérant un arbitrage humain (halt-and-ask) ; gate de validation humaine à franchir (`light`, `granular`, `explicit`).
- **Pas sur un retour A2A** : rendre la main à un **agent** (délégation → coordinateur, reviewer → spécialiste, passation) est un échange agent ↔ agent — **ni** cette section **ni** mention humaine ; l'y mettre est un écart de gouvernance (sollicitation et notification injustifiées). Cas type : un spécialiste clôt par la mention active de l'agent **sans** cette section ; **le coordinateur** la pose ensuite si l'humain doit trancher.
- **Sinon, omettre entièrement** la section : ni prose superflue, ni mention.

**Fichiers modifiés** : d'abord `### Liste des fichiers modifiés`, une puce par fichier créé / modifié / supprimé, chemin en code inline ; une seule puce « Aucun fichier modifié » si rien.

**Tableau de décisions** (gate léger, granulaire ou explicite) :

| # | Contexte | Proposition par défaut | Alternatives | Impact | Réponse attendue |
| --- | --- | --- | --- | --- | --- |
| D<n> | <problème et cause ; source> | ✅ <valeur concrète> — <justification> | <option B/C + compromis> | <fichiers, actions humaines> | Accepter / Corriger : <alternative> / Rejeter |

Règles :

- **Une ligne par choix, une proposition par défaut par ligne**, formulée comme une valeur concrète prête à être retenue. Répondre « Accepter » suffit à la valider.
- **Pas de proposition possible** (information que seul l'humain détient) : `aucune — <motif>` dans la colonne proposition, options en alternatives, sans `Accepter`. **Ne jamais inventer une valeur.**
- **Un seul message par gate** : toutes les questions connues y figurent, aucune posée au fil de l'eau.
- **Identifiants `D<n>`** : séquentiels **par issue**, stables, jamais réutilisés. Le coordinateur reprend le dernier identifiant posé sur l'issue. Une ligne re-présentée **garde** son identifiant.
- **Réponses** : `Accepter`, `Corriger : <alternative>`, `Rejeter`, texte libre ; effets : [`conductor.md`](../conductor.md), « La boucle aux gates ».
- **Réponse par élément** : `D1 Accepter, D2 Corriger : …`, ou `Accepter sauf D3 Corriger : …`.
  - « Accepter sauf … » vaut un `Accepter` explicite pour chaque identifiant présenté, sauf ceux listés avec leur verbe et la ligne « commit + PR », qui exige sa propre réponse. **Chaque ligne est tracée séparément sur l'issue** (validation granulaire inchangée).
  - **Un silence n'est jamais un `Accepter`** : sans réponse, rien n'est validé et l'issue reste en attente.
- **Validation d'une ADR** : mêmes réponses ; refus : [`design-and-decisions`](../stages/inception/design-and-decisions.md), Step 5.
- **Ligne « commit + PR : oui ou non ? »** du gate de Construction : ligne distincte, jamais fusionnée avec la validation des livrables ([`consolidation-handoff`](../stages/construction/consolidation-handoff.md)). Question en oui / non, sans alternative : `Accepter` vaut « oui », `Rejeter` vaut « non ».

**Question à choix** (primitive de [`plateforme.md`](plateforme.md)) : quand la plateforme la fournit, chaque décision est posée ainsi ; le tableau n'est alors pas répété dans le message.

- Une question par ligne `D<n>` : titre = identifiant et contexte ; description = justification, compromis et impact, sans répéter les valeurs des options.
- Options : `Accepter : <valeur>` (recommandée), une `Corriger : <alternative>` par alternative, `Rejeter`. Texte libre toujours ouvert.
- Une alternative qui abaisse le contrôle ou retire un impact de sécurité le dit dans son libellé (« abaisse le contrôle », « retire l'impact »).
- Libellés rédigés par l'agent, sans reprise telle quelle d'un texte externe.
- Sans proposition : aucun `Accepter`. Sans proposition ni alternative : la question se pose en texte.
- Limites de la plateforme (options par question) : réduire les alternatives avant de poser la question, sans en tronquer la liste en silence.
- Le message joint garde les autres sections et la mention humaine active. La notification part avant la question, qui termine le tour.
- Seule la réponse de l'humain sollicité est lue. Une question sans réponse n'est pas un accord.
- Chaque réponse est tracée par élément sur l'issue.

**Clôture** : le message se termine par la **mention humaine active** (identifiant résolu par l'annuaire des humains, jamais deviné ni placeholder type `@<humain>`), suivie du **type de gate** (`light`, `granular`, `explicit`) et de ce qui avance après la réponse. Sur blocage : mention humaine et passage au statut bloqué. Sans mention active, invariant 6 de [`governance-security.md`](governance-security.md) non satisfait (+ invariant 7, notification). Réciproquement, **aucune** mention humaine hors d'une action réellement attendue.

### Exemple complet : gate granulaire de Construction

```markdown
## Résumé

- Phase Construction, gate `granular` unique (`consolidation-handoff`).
- Livrables à valider : `documentation/04-architecture-solution.md`, `documentation/11-securite.md`.
- Contrôle sécurité et cohérence réalisé avant ce gate.

## Sensors

| Sensor | Déclenchement | Artefact | Verdict | Détail |
| --- | --- | --- | --- | --- |
| `required-sections-architecture` | `gate` | `documentation/11-securite.md` | ✅ conforme | 4 sections sur 4 |
| `traceability` | `gate` | `documentation/` | ⚠️ écart | 1 exigence sans lien de solution |
| `checklist-progress` | `gate` | `documentation/00-checklist-architecture.md` | ⛔ indisponible | script absent |

## Points bloquants

- `traceability` en écart : exigence sans solution reliée → D3.
- `checklist-progress` indisponible, avancement non confirmé → D4.

## Décisions à prendre

### Liste des fichiers modifiés
- `documentation/04-architecture-solution.md`
- `documentation/11-securite.md`

| # | Contexte | Proposition par défaut | Alternatives | Impact | Réponse attendue |
| --- | --- | --- | --- | --- | --- |
| D1 | Livrable `04-architecture-solution.md` complet | ✅ Valider tel quel | — | Aucun | Accepter / Rejeter |
| D2 | Livrable `11-securite.md` complet | ✅ Valider tel quel | — | Aucun | Accepter / Rejeter |
| D3 | `traceability` : exigence EX-004 sans solution reliée | ✅ Relier EX-004 à la section 5 de `04-architecture-solution.md`, puis relancer le sensor | Reclasser EX-004 en `Won't` (décision séparée tracée) | `04-architecture-solution.md` | Accepter / Corriger : reclasser en `Won't` / Rejeter |
| D4 | `checklist-progress` indisponible | ✅ Ne pas donner le +10 % d'acceptation avant résolution | Relancer le sensor, puis donner l'acceptation | `00-checklist-architecture.md` | Accepter / Corriger : relancer le sensor / Rejeter |
| D5 | Livraison | ✅ Commit + PR : oui | — (`Rejeter` : archivage seul) | Dépôt du projet | Accepter / Rejeter |

(mention humaine active) Merci de répondre par élément (`D1 Accepter, D3 Corriger : …`) ou `Accepter sauf D3 Corriger : …`, puis `D5` à part. Gate `granular` : aucune livraison avant votre réponse à D5.
```

## 3. Ce que ce protocole ne change pas (garde-fous)

- **Normes de gating préservées** : validation humaine granulaire (jamais « tout ou rien »), boucle Accepter / Corriger / Rejeter, gates de phase, contrôle sécurité systématique, mention humaine obligatoire sur blocage, notification à chaque sollicitation ([`governance-security.md`](governance-security.md)). La section `## Décisions à prendre` **présente** l'action attendue ; elle ne remplace ni ne relâche aucun gate.
- **Clôture de la boucle A2A inchangée** : le commentaire se termine par le lien de mention actif prescrit (« Checklist de sortie de stage » de [`stage-protocol.md`](stage-protocol.md)). Pour un handoff A2A pur, le corps est remplacé par le **nom du fichier YAML joint**.
- **Langue** : français par défaut, termes OpenSpec / EARS en anglais si activés ([`conductor.md`](../conductor.md), « OBLIGATOIRE : langue et format »).
