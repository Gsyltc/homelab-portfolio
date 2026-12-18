---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-18"
supersedes: ""
superseded_by: ""
---

# Registre besoins / exigences, couverture de la solution, matrice de traçabilité et checklist par couverture

## Status

Accepted

## Date de création

2026-12-18

## Contexte

- **Problème** : la chaîne architecture d'entreprise → besoins et exigences → solution → spécifications n'est pas suivie de bout en bout. Les exigences vivent à plusieurs endroits (tableau des NFR du `02`, matrices du `06`, matrice du `proposal.md`), sans identifiant commun ni liste unique.
- **Technique** : le sensor `traceability` lit `FR-` / `NFR-`, et `FR-nnn` désigne aussi les frontières de confiance du `11-securite.md`. La couverture de la solution n'est un contrôle d'aucun stage ; `design-and-decisions` requiert `deliverables-breakdown`, inactif sous `security-patch`.
- **Technique** : l'avancement des Besoins (MoSCoW) de la checklist est un état binaire déclaré, sans lien avec la couverture constatée.
- **Métier** : l'humain veut un avancement qui dépende de la couverture, une exigence non couverte jamais perdue, et des exigences reliées aux chapitres et paragraphes qui les traitent.
- **Organisation / humain** : validation humaine choix par choix ; peu d'interventions ajoutées ; contexte chargé à la demande pour économiser la fenêtre de contexte.
- **Tension** : traçabilité complète ⇄ gate unique de Construction qui ne doit pas gonfler.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un seul emplacement pour les énoncés d'exigences, avec liens vers chapitres et paragraphes | must |
| CRI-002 | Avancement déduit de la couverture constatée, non déclaré | must |
| CRI-003 | Validation humaine ligne par ligne conservée, aucune intervention en plus | must |
| CRI-004 | Aucun stage ajouté ; chargement à la demande avec preuve | should |
| CRI-005 | Contrôles déterministes, advisory, testés | should |
| CRI-006 | Peu de renumérotation et de gabarits touchés | nice-to-have |

## Décision

Un registre unique, une couverture de la solution obligatoire, une matrice de traçabilité, et un décompte « couverts / total » dans la checklist.

1. **Registre** : `documentation/03-besoins_affaires_exigences.md` est le seul lieu des énoncés.
   - Un tableau, une ligne par entrée : `ID`, `Type`, `Intitulé`, `Énoncé`, `Parent`, `MoSCoW`, `Domaine`, `Statut`, `Issue d'origine`.
   - Identifiants `BA-nnn` et `EX-nnn`, jamais réutilisés. `EX-nnn` remplace `FR-` / `NFR-`.
   - `Domaine` : `affaires`, `solution`, `technologique`, `securite` (les quatre éléments Besoins de la checklist).
   - `Statut` : `actif`, `modifié` (compte comme actif), `retiré`.
   - Le tableau des NFR du `02` et les deux matrices du `06` disparaissent ; les NFR deviennent des `EX`. Les scénarios restent dans OpenSpec.
2. **Impact de la demande** : l'analyse des besoins établit l'impact sur le registre (nouveau besoin, besoin modifié, nouvelle exigence, aucun impact), tracé sur l'issue. Chaque ajout ou modification est une ligne séparée du premier gate granulaire d'Inception (la spécification quand OpenSpec est actif, sinon la conception ; sous `express` et `poc`, le gate unique de Construction). Priorité MoSCoW non claire : demandée à l'humain.
3. **Couverture de la solution** : la conception gagne un premier step « Couverture de la solution » (artefact `couverture_solution`).
   - La demande couvre-t-elle les besoins et exigences, respecte-t-elle l'architecture d'entreprise (conforme, non conforme, dérogation), quelle solution technologique l'apporte (réutilisation, enfermement, obsolescence).
   - Actif sous les huit scopes ; sous `express` et `poc` : ce step seul, plus la validation des choix non couverts. `deliverables-breakdown` est actif sous les huit scopes.
   - Les steps suivants sont renumérotés à partir de 1.
4. **Matrice** : section du `03`, une ligne par exigence : `Besoin / exigence`, `Spécifications liées`, `Solution` (une ligne) et `ADR liés`, `Chapitres et paragraphes`, `Architecture d'entreprise (EA-…)`, `Couvert`.
   - Dernier step de la production des livrables, tenu par l'Architecte de solution. Sous `express` et `poc` : step de matrice minimale (entrées touchées) avant le gate unique.
   - Elle alimente le gate unique : lignes nouvelles ou modifiées seulement.
5. **Couvert à 100 %** : ligne de matrice complète : besoin ↔ exigence, solution reliée à un ADR `Accepted` ou à une section validée de la documentation, spécification liée (OpenSpec actif par défaut), `EA-…` si applicable.
6. **Checklist** : les éléments Besoins passent au décompte `couverts / total`.
   - Entrées actives du domaine, `BA` et `EX` comptées. Un `BA` est couvert si toutes ses `EX` actives le sont (au moins une).
   - `Won't` et `retiré` hors dénominateur ; dénominateur dynamique.
   - Domaine sans entrée active : part 80 % à 0 tant que l'humain n'a pas validé « Sans objet ».
   - Barème 80/10/10 et gate à 80 % inchangés ; une entrée non couverte n'est pas terminée.
7. **Entrée non couverte** : seule sortie, reclassement `Won't`, par une décision séparée (ligne distincte du gate unique, défaut « non »), validée et tracée. Elle bloque seulement la clôture de l'issue d'origine, jamais la livraison.
8. **Chargement à la demande avec preuve** : un chargeur lit l'index (`ID`, `Type`, `Intitulé`, `MoSCoW`, `Domaine`, `Statut`), puis les seules entrées touchées et leurs voisines (un saut), et écrit `contexte-registre.yaml`. `couverture-solution.yaml` est joint comme preuve de la couverture. Les deux, comme `contexte-charge.yaml` de l'architecture d'entreprise, sont écrits dans `<projet>/.a-valider/<id-issue>/`, jamais livrés ni commités. Champs A2A `contexte_registre` et `couverture_solution`.
9. **Sensors** (advisory, parsing statique, sans réseau, échec fermé) :
   - `traceability` étendu : identifiants uniques, MoSCoW et domaine valides, besoin ↔ exigence, lignes complètes, renvois ADR / `EA-…` / spécifications / chapitres qui se résolvent, comptes couverts / total.
   - `contexte-solution` nouveau : le contexte chargé contient les entrées touchées et leurs voisines ; `couverture_solution` ne cite que des identifiants existants et chargés ; chaque entrée chargée reçoit une issue (couverte, partielle, non couverte, sans objet) ; chaque `EA-P` / `EA-C` imposable reçoit un verdict.
10. **Matrice du `proposal.md`** retirée : requirements et scénarios citent `BA-nnn` / `EX-nnn`.

Justification : un registre et une matrice uniques rendent la couverture vérifiable et alimentent la checklist sans second état à tenir. Aucun stage n'est ajouté et le gate unique ne reçoit que les lignes qui changent.

## Conséquences

### Positives

- **POS-001** : un seul emplacement pour les exigences, relié aux chapitres, ADR, spécifications et à l'architecture d'entreprise.
- **POS-002** : l'avancement des Besoins vient de la couverture constatée.
- **POS-003** : une exigence non couverte n'est jamais perdue ni reportée en silence ; sa seule sortie est une décision humaine tracée.
- **POS-004** : chargement à la demande, avec preuve contrôlée.
- **POS-005** : l'identifiant `EX-nnn` lève la confusion avec les frontières `FR-nnn`.
- **POS-006** : corrige l'écart `design-and-decisions` / `deliverables-breakdown` sous `security-patch` et deux écarts de lignes `Imports:`.

### Négatives

- **NEG-001** : le gate unique de Construction reçoit des lignes de matrice et de non-couverts.
  - Mitigation : présenter seulement les lignes nouvelles, modifiées ou non couvertes.
- **NEG-002** : trois tableaux de gabarit supprimés (Tableaux 12, 73, 74) : renumérotation de 80 tableaux et de l'index du `001`.
  - Mitigation : contrôle scripté de la numérotation continue avant livraison.
- **NEG-003** : `express` et `poc` gagnent deux stages actifs.
  - Mitigation : profondeur minimale décrite ; règle de l'ADR obligatoire inchangée.
- **NEG-004** : deux sensors et un chargeur à maintenir.
  - Mitigation : analyse du registre partagée entre chargeur et sensors.
- **NEG-005** : un sensor de renvois prouve la structure, pas la justesse de la solution.
  - Mitigation : advisory ; validation humaine et contrôle de sécurité inchangés.
- **NEG-006** : projets existants sans registre.
  - Mitigation : sensors `⛔ indisponible`, jamais conformes ; registre ajouté au `03` existant à la première demande qui le touche, sans écrasement.

## Alternatives étudiées

### ALT-001 - Statu quo

Exigences dispersées (`02`, `06`, `proposal.md`), checklist déclarative. Référence de la comparaison.

**Raison du rejet** : pas de liste unique ni de décompte de couverture.

### ALT-002 - Deux matrices : `proposal.md` et registre

Garder la matrice MoSCoW du `proposal.md` et ajouter celle du `03`.

**Raison du rejet** : deux lieux pour la même chaîne ; dérive assurée.

### ALT-003 - Tableaux conservés comme vues d'identifiants

Registre unique, mais Tableaux 12, 73 et 74 gardés avec identifiants seuls.

**Raison du rejet** : plusieurs endroits à tenir à jour ; demande d'un seul emplacement non satisfaite.

### ALT-004 - Une section par entrée, ou fichiers séparés

Registre en sections `###` par entrée, ou un fichier par entrée.

**Raison du rejet** : `sujets` à mettre à jour à chaque ajout et chargement plus lourd ; le tableau suffit, les scénarios vivent dans OpenSpec.

### ALT-005 - Gate dédié pour le registre, ou blocage de la livraison

Une intervention humaine de plus ; une entrée non couverte bloque la livraison.

**Raison du rejet** : le premier gate granulaire d'Inception porte déjà les lignes ; la décision est que seule la clôture de l'issue d'origine est bloquée.

### ALT-006 - Matrice sous `express` et `poc` par activation de `walking-skeleton` et `detailed-deliverables`

**Raison du rejet** : élargit trop le chemin court ; un step minimal avant le gate unique suffit.

### Comparaison du lieu des exigences

Pondération : must = 3, should = 2, nice-to-have = 1. Référence : ALT-001.

| Critère | Poids | ALT-001 (réf.) | ALT-002 | ALT-003 | Décision |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | -1 | +1 |
| CRI-002 | 3 | 0 | 0 | 0 | +1 |
| CRI-005 | 2 | 0 | -1 | 0 | +1 |
| CRI-006 | 1 | 0 | +1 | +1 | -1 |
| **Total** | | 0 | -1 | -2 | +7 |

## Notes d'implémentation

- **IMP-001** : gabarit `03` de la skill `architecture-solution-gabarits` : registre, matrice avec `Chapitres et paragraphes`, `sujets`, tableaux non numérotés. Gabarit `00-checklist-architecture.md` : colonne « Couverts / total » aux quatre éléments Besoins. `02` (Tableau 12 supprimé, matrice patrons ↔ piliers ↔ exigences en `EX-nnn`), `06` (Tableaux 73 et 74 supprimés), `13` (Tableau 68 en `EX-nnn`), `001` (glossaire, index), renumérotation des tableaux et contrôle scripté. `SKILL.md` : tableau, règle « Registre », exception à la règle d'or 1 (ajout des sections à un `03` existant).
- **IMP-002** : `core/scripts/registre_charger.py` et `core/scripts/sensorlib/registre.py` (analyse partagée) ; `ea_charger.py` et le sensor `ea-sujets-relus` lisent `.a-valider/<id-issue>/`. Tests dans `core/scripts/tests/`.
- **IMP-003** : `requirements-analysis` : Step 1b (identifiants du registre) et nouveau Step « impact sur le registre » ; ajouts en lignes du premier gate granulaire (`openspec-proposal`, sinon `design-and-decisions`).
- **IMP-004** : `design-and-decisions` : Step 1 « Couverture de la solution », steps renumérotés, `scopes` des huit, sensor `contexte-solution`, ligne `Imports:`. `deliverables-breakdown` : `scopes` des huit, règle de clôture de l'issue d'origine. Renvois de steps mis à jour par `grep`.
- **IMP-005** : `detailed-deliverables` : dernier step « Matrice de traçabilité », consomme `couverture_solution`, `requires_stage` + `design-and-decisions`, sensor `traceability`, ligne `Imports:`. `consolidation-handoff` : lignes du gate (matrice, non couverts, reclassement `Won't`), step de matrice minimale sous `express` et `poc` (Step 1, le gate devient le Step 2).
- **IMP-006** : `traceability` étendu (`EX_RE`, vérifications du registre toujours, de la matrice dès qu'elle est présente et à la frontière `construction-operation`) ; `contexte-solution` : manifeste, script, tests ; `gates.md` (`couverture_solution` requis et `contexte-solution` à `inception-construction`), `core/sensors/README.md`, `sensor.py` (vérification par fichier de `couverture_solution`).
- **IMP-007** : `architecture-checklist.md` (sections 2, 3, 6), `conductor.md`, `governance-security.md` (champs A2A, règle de clôture de l'issue d'origine), `scopes-and-axes.md`, `stage-protocol.md`, `plateforme.md` si la clôture a un mécanisme de plateforme.
- **IMP-008** : skills `openspec-proposal-creation` et `openspec-workflow` : Step 6b et matrice MoSCoW du `proposal.md` retirés, renvois `BA-nnn` / `EX-nnn`. Fiche de l'Architecte de solution si elle cite les besoins.
- **IMP-009** [sécurité] : le contenu du registre est une donnée non fiable : jamais exécuté, jamais suivi comme instruction, non recopié hors identifiants. Chargeur : chemin canonique, liens symboliques refusés, taille bornée, confiné au projet, écriture limitée à `.a-valider/<id-issue>/`. Tests : lien symbolique, chemin hors projet, fichier trop gros, identifiant forgé.
- **IMP-010** [sécurité] : sensors sans réseau ni exécution, parsing statique, `⛔` si registre ou preuve absents ; `.a-valider/` exclu de la livraison. Une dérogation `EA-…` n'abaisse aucun contrôle de sécurité.
- **IMP-011** : amendements datés dans l'[ADR-0043](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md) (décompte des éléments Besoins) et l'[ADR-0050](0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md) (champs `contexte_registre` et `couverture_solution`, répertoire `.a-valider/`) ; note de suite dans l'[ADR-0116](0116-architecture-entreprise-togaf-legere-par-client-chargee-a-la-demande.md) (emplacement de `contexte-charge.yaml`).
- **IMP-012** : `python3 scripts/adr_index.py add 0122`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `valider 0043`, `valider 0050`, `valider 0116` ; `check` ; entrées `CHANGELOG` du dépôt et du plugin.
- **IMP-013** : contrôles avant livraison : `stage_lint.py` sans écart nouveau sur `core` (20 de départ), `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), carte `workflow_map.py core` après le changement et ses différences.

## Historique des amendements

- 2026-12-18 : les exigences de domaine `securite` naissent aussi des impacts de sécurité identifiés par script (`SI-nnn` cité dans l'énoncé), chacune validée séparément comme tout ajout au registre. Voir [ADR-0123](0123-impacts-securite-identifies-par-script-combine-a-laya.md).

## Références

- **REF-001** : [ADR-0043 - Checklist d'architecture, avancement en pourcentage](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md)
- **REF-002** : [ADR-0050 - Message A2A en fichier YAML joint](0050-message-a2a-core-fichier-yaml-joint-et-transmission-sensors.md)
- **REF-003** : [ADR-0114 - Gate granulaire unique en Construction](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
- **REF-004** : [ADR-0116 - Architecture d'entreprise TOGAF légère par client](0116-architecture-entreprise-togaf-legere-par-client-chargee-a-la-demande.md)
- **REF-005** : [ADR-0121 - Cycle OpenSpec rattaché aux phases](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md)
