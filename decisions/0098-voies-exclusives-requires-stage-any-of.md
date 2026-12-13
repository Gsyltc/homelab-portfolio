---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Déploiement Kestra
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Voies exclusives : `requires_stage_any_of`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `requires_stage` exprime une conjonction. Or certains stages suivent des voies déclarées exclusives selon le scope. Lister toutes les voies dans `requires_stage` rend la dépendance fausse sur chaque scope.
- **Technique** : `closure` liste en conjonction `file-deposit`, `vault-keys-write`, `kestra-deployment`, `n8n-branch` et `home-assistant-branch`. `kestra-deployment` liste `file-deposit`, `vault-keys-write`, `version-update-approval` et `version-update-application`. Les voies sont standard, version, `n8n` et `home-assistant`.
- **Technique** : l'exclusivité n'est portée que par le texte (Step 0 bis de `kestra-deployment`). `stage_lint.py` ne la voit pas. Le graphe reste faux sur quatre scopes.
- **Technique** : `consumes-requires` et `consumes-incomplet` supposent que tout stage de `requires_stage` s'exécute. Retirer un stage de la liste pour rendre le graphe exact casse ces contrôles.
- **Métier** : `stage_lint.py --strict` doit rester bloquant, sans dérogation par stage.
- **Tension** : graphe exact par voie ⇄ contrat de front-matter simple, lisible par le parseur.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | La dépendance est exacte sur chaque voie | must (3) |
| CRI-002 | `stage_lint.py --strict` contrôle les voies | must (3) |
| CRI-003 | Un stage par rôle, sans duplication de fiche | should (2) |
| CRI-004 | Coût de migration faible | nice-to-have (1) |

## Décision

Ajouter au front-matter le champ optionnel `requires_stage_any_of`, lu par `stage_lint.py --strict`, et la clé optionnelle `required_on` des entrées de `consumes`. Ils expriment l'alternative entre voies exclusives et l'obligation par voie, sans dupliquer de stage.

1. **Forme** : mapping de voies nommées. Une voie est une liste de slugs, tous requis si elle est suivie. Au moins une voie est suivie.

   ```yaml
   requires_stage: [human-granular-validation]
   requires_stage_any_of:
     standard: [file-deposit, vault-keys-write, kestra-deployment]
     version: [version-update-application, kestra-deployment]
     n8n: [n8n-branch]
     home-assistant: [home-assistant-branch]
   ```

2. **Rôle de `requires_stage`** : il ne porte que les prérequis communs à toutes les voies. Il reste valide seul quand le stage n'a pas de voie.
3. **Obligation par voie** : une entrée de `consumes` peut porter `required_on: [<voie>, ...]`. L'artefact est alors obligatoire sur ces voies seulement, facultatif ailleurs. Un artefact sans `required_on` garde `required` tel quel.

   ```yaml
   consumes: [{artifact: depot_fichiers_confirme, required: false, required_on: [standard]}]
   ```

4. **Stage conditionnel dans une voie** : l'obligation est lue dans `required_on`, pas dans la condition du stage. Un stage de voie dont l'artefact n'est dans aucun `required_on` est facultatif : son absence est tolérée. Un stage dont l'artefact est dans `required_on` est obligatoire sur la voie : son absence arrête le consommateur.
5. **Contrôles** (`stage_lint.py`) :
   - `renvoi-invalide` : tout slug d'une voie existe.
   - `consumes-requires` : un artefact obligatoire a son producteur dans `requires_stage` ou dans chaque voie. Un artefact facultatif l'a dans `requires_stage` ou dans au moins une voie. Un artefact avec `required_on` a son producteur dans chacune des voies listées.
   - `consumes-incomplet` : chaque stage d'une voie fournit au moins un artefact au `consumes`, comme pour `requires_stage`.
   - `voie-invalide` (nouveau) : moins de deux voies, voie vide, voies identiques, slug présent à la fois dans `requires_stage` et dans une voie, `required_on` nommant une voie inconnue ou combiné à `required: true`.
   - Inversion d'ordre (`_is_before`) : les ancêtres incluent les stages de toutes les voies.
6. **Application** : `closure` et `kestra-deployment` expriment leurs voies. `closure` suit `standard`, `version`, `n8n` et `home-assistant`. `kestra-deployment` suit `standard` et `version`, avec `depot_fichiers_confirme` en `required_on: [standard]`. Le Step 0 bis de `kestra-deployment` renvoie au front-matter pour l'exclusivité.

Justification : le champ rend le graphe exact par scope et garde le contrôle en lint strict. Il n'ajoute qu'un champ optionnel, sans impact sur les stages sans voie.

## Conséquences

### Positives

- **POS-001** : le graphe de `closure` et de `kestra-deployment` suit la voie réellement exécutée.
- **POS-002** : le lint strict contrôle les références, les artefacts obligatoires et la cohérence des voies.
- **POS-003** : aucun stage dupliqué ; les fiches existantes gardent un seul rôle.
- **POS-004** : les stages sans voie et les autres workflows ne changent pas.

### Négatives

- **NEG-001** : le contrat de front-matter et `stage_lint.py` gagnent un champ et une règle à maintenir.
- **NEG-002** : l'obligation par voie ne s'exprime que sur les artefacts consommés. Une obligation qui ne passe pas par un artefact (une action) reste portée par le texte de la fiche. *Mitigation* : `required_on` rétablit l'obligation de `depot_fichiers_confirme` sur la voie `standard`, contrôlée au lint (producteur dans la voie, voie connue).
- **NEG-003** : le lint n'évalue pas la condition d'un stage conditionnel de voie. *Mitigation* : le caractère obligatoire ou facultatif vient de `required_on`, pas de la condition. `vault-keys-write` n'a pas de `required_on` : son absence est tolérée. `file-deposit` en a un : son absence sur `standard` arrête `kestra-deployment`. Seule la véracité de la condition reste hors lint.
- **NEG-004** : un workflow qui adopte le champ doit documenter la règle dans son propre `stage-definition`.

## Alternatives étudiées

### ALT-001 - Documenter l'exception

`requires_stage` garde la conjonction. Une note de `stage-definition` précise que les stages de voies exclusives y sont tous listés.

**Raison du rejet** : le graphe reste faux sur quatre scopes et le lint ne peut pas contrôler les voies.

### ALT-002 - Dupliquer un stage de convergence

Une fiche `closure` par voie (standard, version, `n8n`, `home-assistant`), chacune avec un `requires_stage` exact.

**Raison du rejet** : quatre fiches quasi identiques à maintenir, plus une duplication dans `kestra-deployment`.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | 0 | −2 |
| CRI-004 | 1 | 0 | +1 | −1 |
| **Total** | | **0** | **−5** | **−3** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `homelab/common/protocols/stage-definition.md` : ajouter `requires_stage_any_of` et `required_on` au gabarit de front-matter, au tableau des champs et aux règles de cohérence.
- **IMP-002** : `scripts/stage_lint.py` : lecture du champ (`Stage.any_of()`), contrôles de la décision, règle `voie-invalide` dans `RULES` et dans l'en-tête du module. Champ optionnel : `REQUIRED_KEYS` inchangé.
- **IMP-003** : `scripts/tests/test_stage_lint.py` : cas de voie valide, slug inconnu, artefact obligatoire absent d'une voie, voie unique, voies identiques, doublon avec `requires_stage`, `required_on` valide, voie inconnue, producteur hors voie, combiné à `required: true`.
- **IMP-004** : `closure` et `kestra-deployment` : front-matter par voie ; Step 0 bis de `kestra-deployment` renvoyant au front-matter pour l'exclusivité. La liste actuelle de `requires_stage` est remplacée seulement après la livraison du lint.
- **IMP-005** : consigner la livraison au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests (`core/scripts/tests`, `scripts/tests`) sans écart.

## Historique des amendements

- `2026-12-13` : le lecteur de front-matter de `stage_lint.py` ne lit qu'un champ par ligne, en notation `{...}` et `[...]`. `requires_stage_any_of` s'écrit donc sur une ligne : `requires_stage_any_of: {standard: [file-deposit, ...], version: [...]}`. L'exemple multiligne de la Décision (point 1) en est la forme développée ; le sens est inchangé.

## Références

- **REF-001** : [ADR-0096 - Clôture sans gate, dépendance par voie exclusive](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md)
- **REF-002** : [ADR-0093 - Parcours version : approbation et application scindées](0093-parcours-version-approbation-et-application-scindees.md)
- **REF-003** : [ADR-0092 - Écriture des clés Vault dans un stage distinct](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md)
