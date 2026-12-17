---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-11"
supersedes: ""
superseded_by: ""
---

# Moteur de mesure Laya générique dans la skill, règles paramétrées par contrat

## Status

Accepted

## Date de création

2026-12-11

## Contexte

- **Problème** : les trois scripts de pré-sélection D6, D7 et D8 sont quasi identiques (appel HTTP, garde de preuve, échec fermé, artefact, ligne de commande). Seule la fonction de décision diffère. Chaque changement se reporte trois fois et aucun autre workflow ne peut les réutiliser. Le journal des passages, le rapport de scoring et l'emplacement des données privées sont aussi du code commun, rangé dans le workflow.
- **Technique** : la skill `laya` porte déjà le démarrage, l'appel générique et l'arrêt du service. L'extrait ciblé vit à part, dans le workflow. D5 (authentification, invariant de sélection) a une règle plus riche (information minimale, exclusion d'édition payante, renvoi à l'humain de SAML et LDAP, valeur par défaut) qui exige un troisième type de règle.
- **Organisation / humain** : le responsable de la plateforme veut réutiliser le mécanisme dans d'autres workflows et garder les règles propres à chaque workflow dans ce workflow.
- **Tension** : réutilisation sans duplication ⇄ aucune exécution de code ni règle implicite venant d'ailleurs que du contrat.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Réutilisable par d'autres workflows, sans dépendance au workflow | must |
| CRI-002 | Décisions D6, D7 et D8 identiques avant et après | must |
| CRI-003 | Aucun code exécuté depuis le contrat de l'appelant | must |
| CRI-004 | Aucune duplication entre décisions | should |
| CRI-005 | Règle lisible et modifiable sans écrire de code | should |

## Décision

Le moteur de mesure passe dans la skill `laya` (plugin `general-purpose-assistant`). Les règles restent dans le contrat de chaque workflow.

- **Moteur** : `laya_measure.py` enchaîne extrait ciblé (`laya_extract.py`, déplacé), appel (`laya_call.py`), garde de preuve, règle, échec fermé et artefact.
- **Journal et scoring** : `laya_journal.py` (passages, verdicts, rapport de seuils et de gardes à revoir) et `laya_private.py` (données privées hors git) sont déplacés dans la skill. Le journal ne connaît aucune décision : le nom de la décision est libre, et la clé, l'artefact et les valeurs viennent du contrat.
- **Évaluateurs** (`laya_rules.py`) : `premier_oui` (chaîne ordonnée, le doute bloque seulement avant le premier « oui »), `plus_fort_score` (marge de moindre privilège, valeurs secondaires) et `etapes` (étapes ordonnées avec renvoi à l'humain, exclusion d'édition payante par signal lexical, affinage par une question de plus, valeur par défaut).
- **Paramètres** : bloc `regle` du contrat de l'appelant (type, artefact, clé, valeurs par question ou étapes, motif sans « oui » ou défaut, marge, secondaires, valeur sans information), champs `model`, `information_minimale` et `exclusion_payante`. Le bloc est validé contre les questions : toute dérive échoue fermé.
- **La skill porte des évaluateurs, jamais leurs paramètres ni leurs valeurs.** Elle ne référence aucun workflow ; le workflow ne la cite que par son nom.
- **D5, D6, D7, D8** : scripts et tests par décision supprimés. Règles, seuils, questions et preuves inchangés (D5 : contrat v6 conservé) ; tests de contrat sur réponses simulées.
- **Artefact et empreinte de contrat inchangés** : l'empreinte exclut `regle` et `model`, le journal reste continu. Contrat illisible : artefact `laya_mesure`, clé `valeur`, décision `humain` / `review`.

## Conséquences

### Positives

- **POS-001** : une seule implémentation testée de l'appel, de la garde et de l'échec fermé, au lieu de trois.
- **POS-002** : une nouvelle décision se réduit à un contrat et à ses tests de contrat.
- **POS-003** : décisions identiques mesurées : 240 000 réponses simulées (D5 à D8) comparées entre anciens scripts et nouveau moteur, et rejeu sur le corpus des 49 stacks pour D5, D6, D7 et D8 (mêmes résultats par stack, mêmes rapports).

### Négatives

- **NEG-001** : une erreur dans le bloc `regle` change une décision sans changer de code. Atténuation : validation stricte du bloc et tests de contrat.
- **NEG-002** : trois types de règle seulement. Un nouveau type, ou une nouvelle option de `etapes`, change la skill et passe par une revue.
- **NEG-003** : les expressions régulières `preuve` du contrat s'exécutent dans la skill. Contrat versionné et extrait borné à 10 000 caractères ; le coût d'une expression pathologique n'est pas mesuré.
- **NEG-004** : un contrat illisible n'est plus consigné au journal (nom d'artefact inconnu) ; l'échec reste tracé dans l'artefact.
- **NEG-007** : `record` exige le contrat et `verdict` un passage déjà consigné : une commande de plus à fournir pour le workflow, plus aucun nom de décision imposé.
- **NEG-005** : le workflow dépend de la skill pour D5 à D8. `etapes` porte l'invariant de sélection d'authentification : une erreur du moteur touche aussi D5. Atténuation : test différentiel contre l'ancien script et tests de contrat.
- **NEG-006** : la revue de l'Architecte de sécurité Homelab n'est pas faite à l'acceptation ; D5 porte l'invariant de sélection d'authentification.

## Alternatives étudiées

### ALT-001 - Conserver trois scripts

Un script par décision, comme aujourd'hui.

**Raison du rejet** : duplication, aucune réutilisation possible hors du workflow.

### ALT-002 - Module partagé dans le workflow

Le moteur reste dans `homelab/scripts/decisions/`, partagé par D5 à D8.

**Raison du rejet** : un autre workflow ne peut pas l'utiliser sans dépendre du workflow Homelab.

### ALT-003 - Fonction de décision fournie par le workflow

La skill charge et exécute la fonction `decide()` de l'appelant.

**Raison du rejet** : exécute du code venu de l'appelant ; la règle n'est plus lisible comme donnée.

Notes pondérées (référence : trois scripts = 0 sur chaque critère ; CRI-002 vaut 0 pour toutes les options, il est vérifié par test).

| Critère | Poids | Décision | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | +3 | 0 | +3 |
| CRI-003 | 3 | 0 | 0 | -3 |
| CRI-004 | 2 | +2 | +2 | +2 |
| CRI-005 | 1 | +1 | 0 | 0 |
| **Total** | | **+6** | **+2** | **+2** |

## Notes d'implémentation

- **IMP-001** : skill `laya` : `laya_measure.py`, `laya_rules.py`, `laya_extract.py` ; `laya_call.py` n'envoie plus le champ `preuve`. Tests sans réseau.
- **IMP-002** : contrats `auth-preselection`, `database-preselection`, `kuma-level-preselection` et `main-group-preselection` : champs `model` et `regle` ajoutés. Les tests de contrat rejouent les cas des anciens scripts.
- **IMP-003** : journal : `record` reçoit le contrat et consigne les valeurs par question avec le passage ; `verdict` valide la valeur sur ce passage ; `report` n'a plus besoin du workflow. Les entrées déjà consignées sans `valeurs` restent lisibles (aucune garde à revoir pour elles). Le journal et le corpus restent dans `$LAYA_DATA_DIR`, hors dépôt. Outil d'évaluation : contrat chargé par un adaptateur, moteur de la skill.
- **IMP-004** : suivi : toute modification de règle, de marge, de seuil ou de terme de preuve reste soumise à l'[ADR-0063](0063-garde-de-preuve-et-boucle-de-scoring-laya.md).

## Références

- **REF-001** : [ADR-0061 - Pré-sélection Laya de la base de données](0061-preselection-laya-base-de-donnees-obligatoire.md)
- **REF-002** : [ADR-0063 - Garde de preuve et boucle d'amélioration du scoring](0063-garde-de-preuve-et-boucle-de-scoring-laya.md)
- **REF-003** : [ADR-0069 - Pré-sélection de la criticité Uptime Kuma](0069-preselection-laya-criticite-uptime-kuma.md)
- **REF-004** : [ADR-0070 - Pré-sélection du groupe Authentik](0070-preselection-laya-groupe-authentik-et-groupe-secondaire.md)
- **REF-005** : [ADR-0065 - Règle d'authentification v6](0065-regle-authentification-laya-v6.md)
- **REF-006** : [Skill laya](../plugins/general-purpose-assistant/skills/laya/SKILL.md)

## Historique des amendements

- 2026-12-16 : quatrième évaluateur `tous_les_oui` (usage multi-étiquettes) ajouté à la liste des évaluateurs de `laya_rules.py` : liste de tous les « oui » confiants, liste des questions en doute, route `review` s'il y en a. Additif : les trois évaluateurs, la garde de preuve, l'échec fermé, l'artefact et l'empreinte de contrat ne changent pas ; le moteur reste sans connaissance du workflow.
- 2026-12-11 : décision acceptée sans la revue de l'Architecte de sécurité Homelab mentionnée en NEG-006, à la demande du responsable de la plateforme. La revue reste à planifier ; la décision ne relâche aucune règle de sélection (décisions identiques mesurées avant et après).
