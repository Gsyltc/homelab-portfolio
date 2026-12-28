---
name: create-architecture-decision-record
description: "Créer un document ADR (Architectural Decision Record) pour une documentation de décision optimisée pour l'IA."
---

# Créer un Architectural Decision Record

Créer un document ADR pour `${input:DecisionTitle}` en utilisant un format structuré optimisé pour la consommation par l'IA et la lisibilité humaine.

## Workflow

- Step 1: Entrées complètes
- Step 2: Auteurs déterminés
- Step 3: Décision confirmée significative et unique
- Step 4: Front matter, Status et Date de création rédigés
- Step 5: Sections de fond de l'ADR rédigées
- Step 6: ADR enregistré dans decisions/ (NNNN-titre.md)
- Step 7: Contrôle de forme obligatoire et bloquant : `python3 <dossier de la skill>/scripts/validate_adr.py --root <projet> --path decisions/NNNN-titre.md` ; tant que le code retour n'est pas 0, corriger l'ADR et relancer, sans la livrer ni passer à la suite

## Critères de complétion

- [ ] `scripts/validate_adr.py` a été lancé sur l'ADR et renvoie le code retour 0 (un écart ou un contrôle indisponible bloque).
- [ ] Le fichier est enregistré sous `decisions/NNNN-titre.md` avec un numéro NNNN unique (aucun autre fichier du même numéro).
- [ ] Le front matter et les sections `Status`, `Date de création`, `Contexte`, `Décision`, `Conséquences`, `Alternatives étudiées`, `Notes d'implémentation`, `Références` sont présents et non vides.
- [ ] Le champ `Status` contient exactement une valeur parmi `Proposed`, `Accepted`, `Rejected`, `Superseded`, `Deprecated` (ou `Superseded par [ADR](lien)`).
- [ ] Une recherche `grep` de termes de pilotage (agent, stage, sensor, gate, scope) dans l'ADR ne renvoie aucune occurrence.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Entrées

- **Contexte** : `${input:Context}`
- **Décision** : `${input:Decision}`
- **Alternatives** : `${input:Alternatives}`
- **Parties prenantes** : `${input:Stakeholders}`
- **Auteurs** : `${input:Authors}`

## Validation des entrées
Si l'une des entrées requises n'est pas fournie ou ne peut pas être déterminée à partir de l'historique de la conversation, demandez à l'utilisateur de fournir les informations manquantes avant de procéder à la génération de l'ADR.

## Exigences

- **Critères de décision toujours obligatoires**, quelle que soit la date de l'ADR.
- **`POS-`, `NEG-` et `ALT-` présents** : chaque partie (Positives, Négatives, Alternatives étudiées) porte au moins une puce codée ou, à défaut, une ligne `Sans Object`. Les trois sont indépendantes.
- **Section `Status`** : une seule ligne, `Proposed`, `Accepted`, `Rejected`, `Superseded`, `Deprecated` ou `Superseded par [ADR](lien)`. La date va dans `Date de création`, seule.
- **Aucun secret** dans le texte : mot de passe, jeton, clé, URL avec identifiants. Reformuler toute phrase du type « secret : … ».
- **Nom** `NNNN-slug.md` (minuscules, chiffres, tirets), numéro unique dans son dossier. Sous `architecture/decisions/`, le fichier est dans `<domaine>/<service>/`.
- **Remplacement** : `supersedes` et `superseded_by` désignent des ADR existantes (numéro ou chemin relatif au dossier). Une ADR `Superseded` cite sa remplaçante, et réciproquement.
- Utiliser un langage précis et sans ambiguïté
- **Une décision = un ADR.** Un ADR porte une seule décision d'architecture ; plusieurs décisions donnent plusieurs ADR liés par des références
- **Décision architecturalement significative uniquement.** Documenter un ADR seulement si la décision touche la structure, les caractéristiques de qualité, les dépendances ou interfaces (surtout externes) ou les techniques de construction. Sinon, la consigner localement (section du livrable concerné) plutôt que dans `decisions/`
- **Immutabilité.** Ne jamais modifier le contenu d'un ADR `Accepted`. Pour faire évoluer l'information, l'amender par ajout dans `## Historique des amendements` (date + changement) ; pour changer la décision, créer un nouvel ADR qui remplace l'ancien (`supersedes` / `superseded_by`, statut `Superseded`)
- Respecter le format ADR standardisé avec front matter
- Inclure à la fois les conséquences positives et négatives
- **Mitigations des impacts négatifs.** Pour chaque conséquence négative, ajouter si possible une ou plusieurs mitigations, en sous-puces `Mitigation :` sous la puce `NEG-NNN` concernée. Une mitigation est une action concrète qui réduit la probabilité ou l'effet de l'impact. Sans mitigation réaliste, ne rien ajouter (pas de mitigation fictive)
- Documenter les critères de décision (ID, critère, importance) avant la décision, puis les alternatives avec la justification de leur rejet
- À partir de trois options, présenter la comparaison sous forme de tableau critères × options (matrice de Pugh : note −1 / 0 / +1 par rapport à une option de référence, multipliée par le poids du critère). Dater toute donnée chiffrée volatile (coût, échéance, volumétrie)
- Structurer pour l'analyse automatique (machine) et la consultation humaine
- Utiliser des puces codées (codes de 3-4 lettres + numéros à 3 chiffres) pour les sections à éléments multiples
- **Jamais de référence au workflow.** L'ADR documente une décision d'architecture **produit**, pas le processus qui l'a produite. Ne jamais mentionner, dans aucune section ni le front matter, un élément du workflow qui a généré l'ADR : noms ou rôles d'agents (Architecte de solution, Reviewer de sécurité, OpenSpec Expert, coordinateur…), stages ou phases (ideation, inception, construction, cadrage, découpage…), sensors, gates, scopes, protocoles, statuts d'issue Multica (`in_progress`, `ADR Proposée`, `cancelled`…), branches git du workflow, ou tout autre artefact de pilotage. L'ADR se lit seule, par un lecteur qui ignore tout du workflow. Seul le champ `## Status` de l'ADR (valeur en anglais) décrit l'état de la décision — il ne fait pas référence au workflow.
- **Concision stricte — prose au minimum.** Les sections **Décision**, **Conséquences** et **Alternatives étudiées** doivent être **claires et immédiatement compréhensibles**, avec la prose réduite au strict minimum nécessaire à la compréhension. Préférer les puces courtes aux paragraphes ; une idée par puce ; pas de redite, pas de remplissage, pas de contexte déjà couvert ailleurs. Chaque conséquence et chaque alternative tient en une à deux phrases factuelles ; la Décision énonce le choix et sa justification sans développement superflu.
- **Langue par défaut : le français.** La documentation ADR doit être rédigée en français par défaut, sauf demande explicite contraire de l'utilisateur
- **Statuts en anglais.** Les valeurs de statut (front matter et section Status) restent en anglais (`Proposed`, `Accepted`, `Rejected`, `Superseded`, `Deprecated`) pour rester compatibles avec des outils d'architecture tels que Structurizr
- **Titre de section Status en anglais.** Le titre de la section statut doit être `Status` (en anglais) et non `Statut`, pour la compatibilité avec des outils tels que Structurizr
- **Statut unique.** La section Status ne doit pas lister toutes les valeurs possibles : ne conserver que le statut retenu
- **Date de création obligatoire.** Immédiatement **sous la section `## Status`**, l'ADR porte une section `## Date de création` renseignée avec la date de création de l'ADR au format **`YYYY-MM-DD`** (ex. `2026-10-06`). Cette date est fixée à la création du document et n'est pas modifiée ensuite (distincte de « accepté le » du front matter, qui est la date d'acceptation par le client).
- **Auteurs : toujours déduits de l'architecte de solution (humain) du projet.** L'auteur par défaut d'une ADR est le **nom réel de l'humain tenant le rôle « Architecte de solution » du projet**. Le déterminer **systématiquement dans cet ordre**, sans solliciter l'humain tant qu'une source répond :
  1. **README du projet** — section `## Équipe`, ligne « Architecte de solution : <nom> » (voir [Métadonnées du projet](../project-defaults/SKILL.md) de la skill `project-defaults`, source unique de vérité) ;
  2. **sinon** l'arrimage du document `001-document-architecture-solution.md` — matrice RACI, rôle « Architecte de solution », colonne « Nom » (voir aussi la règle « Noms de responsables » dans [`core/rules/workspace.md`](../../../../core/rules/workspace.md)).

  **Ne demander le ou les noms des auteurs à l'humain que si l'information est absente des deux sources** (README sans l'entrée « Architecte de solution » *et* arrimage `001` vide ou DAS absente). **Ne jamais mettre le nom d'un agent dans les auteurs.** Un auteur supplémentaire explicitement fourni par l'humain complète ou remplace ce défaut.
- **Pas d'issues en référence.** Ne jamais ajouter d'issues (tickets) dans la section Références
- **Liens markdown.** Toute référence à d'autres ADR ou à la documentation du projet doit utiliser le format de lien markdown `[texte](chemin)`
- **URL pour les liens externes.** Toute référence à un lien externe (internet) doit inclure l'URL complète, au format `[texte](https://...)`
- **Parties prenantes.** Renseigner `parties_prenantes` dans le front matter avec les rôles ou noms de l'entrée `Stakeholders` (vide si non fournie)
- **Clés de front matter normalisées.** Le front matter est en **tout début de fichier**, avant le titre H1, avec des clés sans accent ni espace : `auteurs`, `parties_prenantes`, `accepte_par`, `accepte_le`, `supersedes`, `superseded_by`
- Par défaut, le nom du client et la date d'acceptation doivent restée vide. Si une instruction indique que le client a accepté l'ADR, renseigne le nom du client et la date de l'acceptation.
- **ADR refusée.** `Status` vaut `Rejected` ; `rejete_par` (personne qui a refusé) et `rejete_le` (`YYYY-MM-DD`) remplacent `accepte_par` et `accepte_le`.

L'ADR doit être enregistré dans le répertoire des adrs du projet `decisions/` en respectant la convention de nommage : `NNNN-titre.md`, où NNNN est le numéro séquentiel à 4 chiffres (en partant de 0001) suivi du slug du titre (par ex. `0001-database-selection.md`).

## Structure de documentation requise

Le fichier de documentation doit suivre le modèle ci-dessous, en veillant à ce que toutes les sections soient correctement renseignées. Le front matter du markdown doit être structuré correctement comme dans l'exemple suivant :

```md
---
auteurs: [Par défaut l'architecte de solution (humain) du projet — déduit du README `## Équipe` puis, à défaut, de l'arrimage RACI « Nom » du `001` ; sinon noms fournis par l'humain]
parties_prenantes: [Rôles ou noms des parties prenantes concernées par la décision]
accepte_par: [Nom du client ayant accepté l'ADR]
accepte_le: [Date de l'acceptation par le client]
supersedes: ""
superseded_by: ""
---

# [Titre de la décision]

## Status

Proposed

## Date de création

YYYY-MM-DD

## Contexte

<!-- Une force par puce, une phrase. Nommer la tension quand deux forces s'opposent. -->

- **Problème** : [situation à résoudre, en une phrase]
- **Technique** : [contraintes, dépendances, état existant]
- **Métier** : [exigences, échéances, budget]
- **Organisation / humain** : [compétences, politique interne, gouvernance]
- **Tension** : [ex. « délai court » ⇄ « robustesse attendue »]

## Critères de décision

<!-- Critères ayant servi à choisir, avec leur importance (must / should / nice-to-have ou poids numérique). -->

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | [Critère] | [must / should / nice-to-have] |
| CRI-002 | [Critère] | [must / should / nice-to-have] |

## Décision

[Solution retenue + justification du choix, en une à trois phrases. Prose au strict minimum : énoncer le choix et pourquoi, sans développement superflu. Structuré le texte avec des éléments de styles si cela aide à la clarté du texte (exemple: Puces et numéros, paragraphe, et autre éléments de style)]

## Conséquences

<!-- Une conséquence par puce, une à deux phrases factuelles. Pas de prose de liaison. Mitigations : sous-puces courtes sous chaque NEG. -->

### Positives

- **POS-001** : [Résultat bénéfique ou avantage]
- **POS-002** : [Gain de performance, maintenabilité ou scalabilité]
- **POS-003** : [Alignement avec les principes d'architecture]

### Négatives

- **NEG-001** : [Compromis, limitation ou inconvénient]
  - Mitigation : [action qui réduit l'impact]
  - Mitigation : [autre action, si pertinent]
- **NEG-002** : [Dette technique ou complexité introduite]
  - Mitigation : [action qui réduit l'impact]
- **NEG-003** : [Risque ou défi futur, sans mitigation réaliste : aucune sous-puce]

## Alternatives étudiées

<!-- Chaque alternative : description et raison du rejet en une à deux phrases chacune. -->

### ALT-001 - [Nom de l'alternative 1]

[Brève description technique]

**Raison du rejet** : [Pourquoi cette option n'a pas été retenue]

### ALT-002 - [Nom de l'alternative 2]

[Brève description technique]

**Raison du rejet** : [Pourquoi cette option n'a pas été retenue]

<!-- Dès trois options : matrice de Pugh (note −1/0/+1 vs option de référence × poids). Supprimer ce bloc sinon. -->

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | [poids] | 0 | [note × poids] | [note × poids] |
| **Total** | | **0** | **[somme]** | **[somme]** |

## Notes d'implémentation

- **IMP-001** : [Considérations clés d'implémentation]
- **IMP-002** : [Stratégie de migration ou de déploiement, le cas échéant]
- **IMP-003** : [Critères de suivi et de réussite]

## Historique des amendements

<!-- Optionnel. Ajouter, sans jamais réécrire l'existant : `YYYY-MM-DD` — [information ajoutée]. -->

## Références

- **REF-001** : [ADR associé] au format lien markdown, par ex. `[ADR-0001 - Sélection de la base de données](0001-database-selection.md)`
- **REF-002** : [Documentation externe] au format lien markdown avec l'URL complète, par ex. `[Documentation PostgreSQL](https://www.postgresql.org/docs/)`
- **REF-003** : [Norme ou cadre de référence] au format lien markdown avec l'URL complète, par ex. `[ADR Template de Michael Nygard](https://github.com/joelparkerhenderson/architecture-decision-record)`
```

## Scripts

Tous les scripts d'ADR sont dans `scripts/`, à lancer depuis la racine du projet (ou avec `--root`).

| Script | Rôle |
| --- | --- |
| `validate_adr.py` | forme d'une ADR, bloquant |
| `adr_index.py` | index local : présélection, extraits, ajout, contrôle de cohérence des remplacements et relations |
| `adr_links.py` | liens relatifs de `decisions/*.md` ; exemptions dans `decisions/liens-exemptes.tsv` |

## Validation

[`scripts/validate_adr.py`](scripts/validate_adr.py) contrôle la forme de toute ADR, avec les mêmes règles partout : front matter et clés, `Status`, date, sections obligatoires non vides et sans gabarit non rempli, puces codées ou `Sans Object`, commentaires HTML refermés, absence de secret, nom, numéro, emplacement et remplacements. Ce contrôle est obligatoire à chaque ADR rédigée et **bloquant** : une ADR non conforme n'est ni présentée, ni livrée, et le travail qui la demande n'avance pas avant correction. Joindre la sortie du script au compte rendu.
