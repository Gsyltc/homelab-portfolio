# Protocole — revue (reviewer)

Deux natures de revue coexistent dans le workflow, distinctes et non substituables. Elles s'exercent à **trois moments** : la **proposition** (revue de sécurité ciblée, conditionnelle), l'**ADR** (revues successives, sans gate) et le **contrôle final** du lot de Construction (une seule fois, avant le gate unique). Aucune revue par livrable, ni sur les maquettes ni sur les besoins. Ces revues d'agents n'alimentent pas la part « revue pair » de la checklist d'architecture, réservée à un pair humain ([`architecture-checklist.md`](architecture-checklist.md), section 3).

> **Où se tient la revue : dans l'issue qui porte l'artefact revu — l'issue ADR quand il s'agit d'une ADR.** Une revue se tient **toujours sur l'issue qui porte l'artefact revu**, jamais sur une autre issue du flux. Sur impact structurant, l'artefact revu est l'**ADR** : les deux revues (cohérence puis sécurité) se tiennent donc **dans l'issue ADR dédiée** (l'issue parente de la décision créée au découpage — [`../stages/inception/deliverables-breakdown.md`](../stages/inception/deliverables-breakdown.md), Step 3.1), **et jamais dans l'issue d'origine** qui a déclenché le flux. **Seule exception** : la revue de sécurité ciblée de la proposition (§ 2) se tient sur l'issue d'origine, car l'artefact revu est la proposition, portée par cette issue (il n'y a pas encore d'ADR). La sollicitation se fait par mention A2A **sur l'issue ADR**, et les reviewers y postent leurs conclusions. Poster une revue d'ADR ailleurs que sur l'issue ADR est une **faute de flux** : la piste d'audit de la décision doit rester entière sur l'issue qui la porte. Hors impact structurant, il n'y a pas d'ADR et donc pas de revue d'ADR : le lot est contrôlé au contrôle final.

> **Qui peut solliciter une revue (source unique).** **Tout spécialiste ou architecte** peut solliciter une revue par mention A2A, pas uniquement le coordinateur — qui en reste le demandeur usuel au fil du stage. Les mentions « le coordinateur sollicite » des stages désignent le cas courant, elles ne restreignent pas ce droit. Reste au seul **coordinateur** ce qui relève de la coordination : passages de statut d'issue et fermeture de la boucle A2A. L'invariant de rôle est posé ci-dessous.

> **Séparation des rôles (non contournable).** L'**auteur d'un artefact n'en est jamais le relecteur**, ni un participant à sa production : un reviewer déclaré en appui d'un stage en ronde (`mob`) n'entre pas dans la ronde ; le message `delegation` liste les participants et le reviewer atteste dans son rapport n'avoir produit aucune partie de l'artefact revu (`revue.verifications`, contrôle « independance »). Une revue (cohérence, sécurité ou autre) signée de l'auteur de l'artefact revu — pour une ADR, y compris via sa section `## Review` — est **nulle** : l'indépendance est perdue. Si une revue requise manque, elle est sollicitée auprès du reviewer dédié ; l'auteur ne la supplée jamais.

> **Le reviewer d'ADR retourne toujours à l'auteur (pivot unique, non contournable).** Exception unique : au **contrôle final**, le reviewer ne mentionne personne et passe sa tâche en revue (§ « Contrôle final »). Pour une revue d'ADR, quel que soit son verdict, un reviewer **mentionne toujours le spécialiste** (auteur du livrable revu) par lien de mention actif, et **jamais** un autre reviewer ni le coordinateur en remontée de verdict. Le spécialiste est le pivot : lui seul fait avancer l'artefact d'une revue à la suivante Les revues d'ADR n'ont pas de RENVOI (elles n'ouvrent aucune boucle). Enchaînement complet des stages : [`stage-protocol.md`](stage-protocol.md), « Cycle de livrable d'un spécialiste ».

## 1. Revue de cohérence (Reviewer de cohérence, rôle QA)

Portée : cohérence **documentation ↔ décisions structurantes**, absence de conflits entre décisions, complétude / structure / format.

- **Portée par une fonction « review-only » distincte** : le **Reviewer de cohérence** (persona `consistency-reviewer-agent`). Il tient le rôle **QA** du workflow : il n'existe pas d'autre agent QA.
- **Revue d'ADR** : correspondance avec les ADR existantes, conflits, complétude, conventions. Notes d'implémentation de nature `coherence`.
- **Contrôle final** : correspondance documentation ↔ ADR, absence de décision structurante non tracée, absence d'artefact orphelin, conventions (langue, diagrammes en code, aucun secret), suivi des notes d'implémentation de cohérence. Sur une DAS, vérifie aussi les conventions de la skill `architecture-solution-gabarits` : renvois vers l'architecture détaillée au **format d'ancre Structurizr** (`documentation/<Software System>#<ancre>`, **jamais** par chemin de fichier ; libellé = nom de section, pas de colonne « Fichier »), **pas de suffixe de nom de système** ni de préfixe dans les titres du détail, page `00` présente par dossier détaillé, et historique du `001` consolidé (une ligne = un livrable). Le sensor `detailed-arch-refs` (advisory) factualise les deux premiers points sans s'y substituer.
- **Longueur de prose du livrable revu** : le reviewer l'évalue et, si elle peut être réduite sans nuire au contenu (verbosité, redites, remplissage), consigne les éléments exacts à réduire dans `revue.reductions_prose` de son YAML. Ce point porte sur le **livrable** ; la **forme du retour** est toujours YAML sans prose.
- Retour : à l'auteur de l'ADR par lien de mention actif (revue d'ADR) ; par tâche passée en revue au contrôle final.
- **Classe** `review_class: advisory` pour la revue de cohérence ; elle **ne remplace jamais** le contrôle sécurité ni la validation humaine.

## 2. Revue de sécurité (Reviewer de sécurité) — obligatoire, non substituable

Portée : analyse des risques (OWASP / STRIDE toujours actifs ; NIST / COBIT si documentation des risques ; PCI DSS / GDPR / Loi 25 / LPRPDE **sur demande explicite uniquement**).

- **Portée par une fonction « review-only » distincte** : le **Reviewer de sécurité** (persona `security-reviewer-agent`).
- **Classe** `review_class: adversarial` pour la revue de sécurité.
- **Trois moments** :
  - **Revue ciblée de la proposition** (avant son gate, sans gate propre, **conditionnelle**). Requise selon le champ `ciblee_requise` du bloc `revue` de `impacts_securite.json`, calculé par `security_impact.py`, seule source de ses conditions. **Requise par défaut** : fichier absent, code retour non nul ou bloc incohérent valent doute, donc revue requise ; une revue requise n'est jamais allégée. Portée : la proposition et ses impacts de sécurité ; chaque impact a une réponse dans la spécification. Parcours du contrôle final ci-dessous : tâche ouverte par le coordinateur d'après le fichier (jamais par l'agent qui a lancé le script), rapport joint, tâche passée en revue **sans mention**, un seul réveil du coordinateur, qui la clôt après lecture, aucun renvoi. Le rapport est affiché tel quel au gate de la proposition (sous `express` et `poc`, au gate de l'ADR s'il y en a une, sinon au gate unique de Construction) ; un rapport non rendu est affiché comme écart « revue non rendue ». [`openspec-proposal`](../stages/inception/openspec-proposal.md), Step 5.
  - **Revue d'ADR** (avant le gate d'Inception). **Adaptée** par défaut : l'ADR (décision, alternatives, conséquences) et les impacts de sécurité identifiés (`impacts_securite.json` du Step 1b de `design-and-decisions`, complétés par le lead sur l'issue ADR) ; chaque impact doit avoir une réponse dans la décision ; pas d'exploration hors de cette portée. **Complète** sous `security-patch` et `enterprise`, et dès que `adr_complete` est vrai dans le bloc `revue` (conditions : `security_impact.py`) : analyse adversariale libre, même profondeur que le contrôle final, sur l'ADR et ce qu'elle engage.
  - **Contrôle final** (avant le gate unique de Construction) : analyse adversariale du lot, couverture de chaque impact de sécurité, suivi des notes d'implémentation de sécurité, recherche active de ce qui n'a pas été vu en amont.
- **Déclenchée systématiquement** : toute ADR (la revue ciblée de la proposition, elle, est conditionnelle et s'ajoute), et tout lot qui produit ou modifie une architecture ou une **surface de sécurité** (instructions exécutables, frontières de délégation, contrôle de sécurité).
- **Notes d'implémentation de sécurité** : la revue d'ADR les porte dans `revue.notes_implementation` (nature `securite`). Le reviewer ne modifie aucun fichier ; l'auteur de l'ADR les reporte.
- **Plancher SG-3** : aucune revue de cohérence, aucun gate / sensor advisory, aucun script ne peut porter, remplacer, conditionner ni court-circuiter une revue de sécurité existante ; un script peut seulement **ajouter** une revue ou **augmenter la profondeur** d'une revue. La revue de l'ADR et le contrôle final restent inconditionnels (leur condition de scope est inchangée). Un « vert » de gate ne dispense jamais de la revue de sécurité.

## Revues d'ADR : successives, sans gate

**Recevabilité** : le compte rendu de l'auteur joint la sortie du contrôle de forme (code 0) de la version revue. Sortie absente, en écart, indisponible ou antérieure à la dernière modification : le reviewer refuse l'ADR avec ce motif, sans la revoir sur le fond ; l'auteur corrige et la remet. Le même contrôle conditionne le passage au gate humain. Ce refus ne remplace aucune revue et n'en allège aucune.

Dans la même tâche (l'issue ADR) : revue de cohérence, puis revue de sécurité. Chaque reviewer retourne son rapport à l'auteur de l'ADR, qui lance la suivante.

- **Sans gate** : aucun renvoi, aucune boucle de correction, aucune nouvelle revue.
- **Notes d'implémentation** : l'auteur les reporte telles quelles dans `## Notes d'implémentation` de l'ADR (`IMP-nnn` marquées `[sécurité]` ou `[cohérence]`) avant `ADR Proposée`. Elles sont reprises dans la mission de chaque producteur ; le contrôle final vérifie leur suivi.
- **Écart grave de sécurité** que l'auteur ne lève pas : présenté à l'humain au gate d'Inception avec le rapport.
- **Faille de conception trouvée au contrôle final sur une ADR acceptée** : ADR amendée ou remplacée, arrêt, mention de l'humain.

## Contrôle final : parcours de revue unique (source unique)

Une seule passe cohérence + sécurité, sur le lot complet, avant le gate unique de Construction ([`security-consistency-check`](../stages/construction/security-consistency-check.md)). Les autres textes renvoient ici.

1. **Production** : aucun reviewer. Les producteurs lancent leurs sensors, joignent leur retour et rendent la main.
2. **Ouverture** : toutes les productions closes (celles remises en revue : clôturées par le coordinateur) et le réglage de réveil à la livraison vérifié ([`plateforme.md`](plateforme.md)), le coordinateur ouvre **dans le même tour** deux tâches de revue d'une même étape, une par reviewer, sur le même lot, avec un message `delegation` chacune ([`plateforme.md`](plateforme.md)).
3. **Revue** : chaque reviewer analyse le lot **une seule fois**, rédige tous ses points d'un coup, joint son rapport `rapport-verification` et passe sa tâche en revue.
   - **Aucune mention ni aucun commentaire de retour**, quel que soit le verdict.
   - Un retour partiel (une seule tâche livrée) ne déclenche rien.
4. **Jointure** : le coordinateur est réveillé **une seule fois**, quand les deux tâches sont livrées ou arrêtées (sans rapport joint : [`plateforme.md`](plateforme.md)). Il lit les deux rapports, rend **une synthèse unique** (écarts dédoublonnés, classés, points à décision humaine isolés), puis clôt les deux tâches.
5. **Suite** :
   - Aucun écart : `controle_securite_coherence` est produit.
   - Écarts : **un seul lot de correctifs** par spécialiste (délégation A2A listant les points).
   - Après correctifs : **une seule** nouvelle revue (mêmes deux tâches, rouvertes), limitée aux éléments listés et à leurs effets directs. Tout effet de bord nouveau est un nouveau point ; toute modification hors liste est signalée.
6. **Interventions humaines** : un écart de sécurité non levé est présenté au gate unique ; aucun reviewer ne s'adresse à l'humain.

```mermaid
flowchart LR
    P[Production - sensors seuls] --> O[Ouverture - deux taches]
    O --> QA[Revue coherence - QA]
    O --> DS[Revue securite - adversariale]
    QA --> J[Jointure - un seul reveil]
    DS --> J
    J --> SY[Synthese unique du coordinateur]
    SY --> VH[Gate unique de Construction]
    SY -.->|lot de correctifs| P
```

- Les deux revues sont **indépendantes** : aucune ne conditionne l'autre.
- La revue de sécurité **précède toujours** la validation humaine sur toute modification d'architecture.
- La **validation humaine granulaire** reste l'unique gate décisionnel contraignant (invariant).

## Forme de la revue — retour YAML sans prose (obligatoire)

> **Règle.** Tout retour de revue (cohérence, sécurité, ou tout autre reviewer du `core`) adressé à un agent est un **message A2A YAML joint** (`type: rapport-verification`, schéma : « Schéma du message A2A » de [`governance-security.md`](governance-security.md)). **Le verdict, les écarts et les vérifications sont portés par le YAML, jamais par de la prose dans le fil.** Le commentaire se limite à la **mention active de l'auteur + le nom du fichier YAML joint** (au contrôle final : aucun commentaire, le rapport est joint à la tâche). Une revue en prose Markdown (« Verdict : RENVOI », « Vérifié, sans écart »…) vers un agent est un **écart de flux A2A**.
>
> **Exception unique.** Une présentation destinée à l'**humain** (gate humaine) reste en Markdown détaillé — [`output-format.md`](output-format.md) et [`governance-security.md`](governance-security.md), « Deux formes de commentaire ».

Le message de revue suit le schéma A2A (`de`, `vers` = auteur de l'ADR ou coordinateur, `stage`, `objet`, `sensors_resultats`, `artefacts` consultés, `resultat`, `gate_humaine`, `reference_audit`) et porte en plus le bloc `revue` ci-dessous, propre au retour de reviewer :

```yaml
type: rapport-verification
de: <Reviewer de cohérence | Reviewer de sécurité | ...>
vers: <auteur de l'ADR ; au contrôle final : coordinateur, sans mention>
stage: <slug>
objet: "revue <cohérence|sécurité> de <artefact>"
revue:
  nature: coherence | securite
  verdict: ok | renvoi                     # revue d'ADR : renvoi = écart grave présenté à l'humain, sans boucle
  ecarts:                                  # vide si verdict ok
    - {id: E1, localisation: "<fichier § section / paragraphe>", motif: "<écart, norme OWASP/STRIDE le cas échéant>", correction: "<action attendue / condition de levée>", gravite: bloquant | mineur}
  reductions_prose:                        # éléments exacts à réduire, vide si aucun
    - {localisation: "<section / paragraphe / tableau>", motif: redite | remplissage | verbosite}
  notes_implementation:                    # revue d'ADR : notes à suivre par les producteurs, vide si aucune
    - {nature: securite | coherence, note: "<note actionnable>", cible: "<producteur ou livrable concerné>"}
  verifications:                           # ce qui a été contrôlé
    - {controle: "<point vérifié>", resultat: conforme | ecart | non_verifie, detail: "<ligne factuelle>"}
  fichiers_modifies: []                    # toujours vide : un reviewer ne modifie rien
sensors_resultats: []                      # verdicts de sensor.py, jamais réinterprétés
resultat: {statut: ok | ecart}             # ok <=> verdict ok
gate_humaine: aucune
reference_audit: <id de commentaire ou d'artefact>
```

- Cohérence : `verdict: ok` ⇔ `ecarts` vide ⇔ `resultat.statut: ok`. Un écart bloquant impose `renvoi` / `ecart`.
- `localisation` et `motif` sont **obligatoires** pour chaque écart ; chaque écart reste compréhensible seul (aucun implicite). Les valeurs libres sont courtes, sans prose de remplissage, et **entre guillemets** si elles contiennent `:`, une virgule, `{` ou `}`.
- Le lien de mention reste **actif** et l'UUID résolu à chaque fois ; la réduction de prose ne touche jamais au lien.
- Si le téléversement de l'attachement échoue, appliquer le mode dégradé de la « Règle A2A » de [`governance-security.md`](governance-security.md) (YAML intégral dans un unique bloc ```` ```yaml ````) ; jamais de prose de verdict hors du YAML.

### Réduction du contenu

> La réduction ci-dessous s'applique aux **valeurs** du YAML ; elle décline, pour la revue, l'exigence commune de [`output-format.md`](output-format.md). La revue n'a pas les sections fixes de ce format (`## Résumé` / `## Sensors` / …) : son verdict YAML prime.

S'applique à **toute revue** (cohérence comme sécurité), sur n'importe quel verdict (OK comme RENVOI) :

- Le reviewer **doit réduire la prose** des valeurs de son YAML : formulations courtes, une idée par entrée, aucun remplissage, aucune reformulation de ce qui est déjà tracé. La réduction se fait **sans perte de contexte** — chaque écart, risque ou recommandation reste **intégralement compréhensible** et actionnable de façon autonome par le spécialiste, sans que celui-ci ait à reconstituer l'implicite.
- **Structure plutôt que tableaux** : les listes d'écarts et de vérifications sont des listes YAML à champs fixes ; aucun tableau Markdown dans un retour de revue à un agent.
- Objectif : un retour **dense et sans ambiguïté**. La concision ne justifie jamais d'omettre un écart, une référence de norme (OWASP / STRIDE…) ou une condition de levée d'un RENVOI.
- **Qui applique la réduction.** Le reviewer ne réécrit **jamais** la prose du livrable (séparation des rôles) : il la **signale** dans `revue.reductions_prose` (verdict `renvoi` si bloquant) et le **spécialiste auteur** corrige. Séparément, le reviewer rédige son propre YAML en valeurs courtes (règle ci-dessus).
- **Analyse de la prose du livrable (obligatoire).** Le reviewer évalue la longueur de la prose du livrable revu. Chaque entrée de `revue.reductions_prose` est **précise et localisée** (section / paragraphe / puce / tableau visés + motif : redite, remplissage, verbosité) — jamais une injonction vague « réduire la prose ». Si la longueur est justifiée par le contenu, `reductions_prose` reste vide et aucune réduction n'est demandée.

## Fin de revue

Une **revue d'ADR** n'est jamais close sans un **retour A2A par lien de mention actif vers l'auteur de l'ADR** — jamais directement vers un autre reviewer, le coordinateur ou l'humain (encadré « Le reviewer d'ADR retourne toujours à l'auteur »). Les conclusions (verdict OK / RENVOI, écarts, éléments à réduire, vérifications, condition de levée) voyagent **exclusivement** dans le YAML `rapport-verification` joint à l'issue ; le commentaire est réduit à la mention active + le nom du fichier joint. Les mécanismes de ce retour (passage de statut, lien actif posé par l'agent lui-même, vérification de l'accusé de déclenchement, anti-wake parasite) sont définis **une seule fois** dans la « Checklist de sortie de stage » de [`stage-protocol.md`](stage-protocol.md) et la « Règle A2A » / « Schéma du message A2A » de [`governance-security.md`](governance-security.md) — non redéfinis ici.

**Contrôle final** : le reviewer joint son rapport à sa tâche et la passe en revue, sans mention ni commentaire de retour ; la livraison des deux tâches déclenche la jointure ([`plateforme.md`](plateforme.md)).

