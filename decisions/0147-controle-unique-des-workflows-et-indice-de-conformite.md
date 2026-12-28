---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0133"
superseded_by: ""
---

# Contrôle unique d'un workflow et indice de conformité indicatif

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : les contrôles existent mais aucune commande ne couvre en une passe les ADR, les agents et le graphe d'un workflow.
- **Technique** : `workflow_check.py` ne lit pas les liens de `decisions/`.
- **Technique** : 3 liens relatifs de `decisions/*.md` sont cassés sur 1 161 (2026-12-27).
- **Organisation** : les skills et les plugins sont agnostiques des workflows ; ils ne relèvent pas du contrôle d'un workflow.
- **Métier** : un contrôle de workflow lance les seuls scripts de contrôle ; il ne teste pas les tests.
- **Métier** : l'humain veut suivre la qualité dans le temps par une mesure chiffrée.
- **Tension** : une note unique est lisible ⇄ elle peut masquer un défaut bloquant.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun défaut bloquant masqué | must |
| CRI-002 | Résultat reproductible, sans modèle de langage | must |
| CRI-003 | Une seule commande à lancer | should |
| CRI-004 | Évolution visible d'un contrôle à l'autre | should |

## Décision

`workflow_check.py <workflow>` devient le point d'entrée unique et affiche, à côté du verdict, un indice de conformité indicatif.

- **ADR contrôlées** : celles du workflow (portée de l'index) et les ADR communes (`hors-workflow`), pour l'index, les remplacements, les relations et les liens. Une ADR sans portée connue reste contrôlée.
- **Contrôle ajouté** : liens relatifs de ces ADR. Le hook et la CI vérifient ceux de toutes les ADR.
- **Clone neuf** : l'index local absent est reconstitué sans saisie avant les contrôles. C'est la seule écriture du script, ce qui remplace, dans l'ADR-0133, la lecture seule stricte.
- **Règles de graphe** : `agent-inconnu` et `conducteur-stages` sont actives sur les trois workflows.
- **Hors périmètre** : skills et plugins. Leurs validations propres restent inchangées.
- **Tests** : ceux d'un script modifié sont mis à jour et exécutés pendant la modification. Le contrôle, script et revues, n'en exécute aucun. Cette règle remplace, dans l'ADR-0133, l'exécution des tests du workflow.
- **Verdict** : inchangé. Un ⛔ ou un `indisponible` bloque, quel que soit l'indice.
- **Indice** (0 à 100) : moyenne pondérée de cinq domaines ; chaque contrôle vaut 1 (✅), 0,5 (⚠️) ou 0 (⛔, `indisponible`).

| Domaine | Poids | Contrôles |
| --- | --- | --- |
| Graphe et front-matter | 35 % | `stage-lint`, `liens`, `fichiers-non-references`, `cloisonnement` |
| ADR | 25 % | `adr-index`, `adr-liens` |
| Agents | 20 % | `agents` |
| Rédaction | 10 % | `redaction` |
| Sécurité heuristique | 10 % | `securite` |

- `adr-actives-concernees` est une information et n'entre pas dans l'indice.
- **Évolution** : `--reference <rapport.json>` compare l'indice à celui d'un rapport précédent.
- **Seuil** : aucun. Un seuil bloquant demande une nouvelle décision, après mesure des faux positifs.

## Conséquences

### Positives

- **POS-001** : une commande couvre les ADR, les agents et le graphe.
- **POS-002** : l'indice est reproductible et comparable d'un rapport à l'autre.

### Négatives

- **NEG-001** : un défaut d'un skill utilisé par un workflow n'apparaît pas dans son contrôle.
  - Mitigation : le hook et la CI continuent de valider les skills modifiés.
- **NEG-002** : les poids sont un choix, non une mesure.
  - Mitigation : les garder dans une constante unique et les réviser après calibration.
- **NEG-003** : une régression d'un script de workflow n'est plus détectée par le contrôle.
  - Mitigation : mettre à jour et exécuter les tests de tout script modifié avant le contrôle.

## Alternatives étudiées

### ALT-001 - Note par domaine, sans total

**Raison du rejet** : le suivi global demandé disparaît.

### ALT-002 - Score bloquant avec seuil

**Raison du rejet** : aucun seuil ne peut être justifié avant d'avoir mesuré les faux positifs.

### ALT-003 - Notation par un modèle de langage

**Raison du rejet** : résultat non reproductible.

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 | −3 |
| CRI-002 | 3 | 0 | 0 | 0 | −3 |
| CRI-003 | 2 | 0 | 0 | 0 | 0 |
| CRI-004 | 2 | 0 | −2 | 0 | −2 |
| **Total** | | **0** | **−2** | **0** | **−8** |

ALT-002 est à égalité avec la référence sur ces critères ; elle est écartée faute de mesure pour fixer le seuil.

## Notes d'implémentation

- **IMP-001** : créer le contrôle des liens de `decisions/*.md`, avec une liste d'exemptions motivées.
- **IMP-002** : ajouter le contrôle `adr-liens` à `workflow_check.py`, puis l'indice, le verdict et `--reference` en texte et en JSON.
- **IMP-003** : borner la taille des fichiers lus par le nouveau contrôle et tester des entrées piégées.
- **IMP-004** : ajouter le contrôle des liens d'ADR au hook `pre-commit` et à la CI.
- **IMP-005** : corriger les liens de 0137 et 0144 ; exempter celui de 0027, dont la cible a disparu.
- **IMP-006** : critère de réussite : tests verts, un cas dégradé détecté, aucun nouveau ⛔ sur `core` et `homelab`.
- **IMP-007** : activer `agent-inconnu` et `conducteur-stages` sur les trois workflows.
- **IMP-008** : reconstituer l'index absent sans saisie (`adr_index.py reconstituer`).
- **IMP-009** : limiter les contrôles d'ADR au workflow et aux ADR communes.

## Références

- **REF-001** : [ADR-0133 - Contrôle final de workflow](0133-controle-final-de-workflow-script-et-revues-independantes.md) — remplace
