---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0005, 0135"
superseded_by: ""
---

# Une seule règle de forme des ADR, contrôlée à la rédaction de façon bloquante

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : deux contrôles de forme différents s'appliquaient aux ADR, celui de la skill de rédaction et un sensor de `homelab` ; une ADR conforme à l'un pouvait être refusée par l'autre.
- **Métier** : les ADR des trois workflows suivent les mêmes règles, et une ADR non conforme ne fait pas avancer le travail.
- **Technique** : un workflow ne dépend pas d'une skill, et `core` ne lit aucun chemin de plugin.
- **Organisation** : un agent qui porte une skill peut en utiliser les instructions et les scripts.
- **Tension** : une seule source de règles ⇄ un contrôle lancé automatiquement par le workflow.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune dépendance d'un workflow envers une skill | must |
| CRI-002 | Une seule source des règles de forme | must |
| CRI-003 | Même contrôle quel que soit le workflow | must |

## Décision

Toute ADR est contrôlée avec les mêmes règles, portées par la skill `create-architecture-decision-record`. Tout agent qui rédige une ADR lance ce contrôle, **obligatoire et bloquant**.

- **Scripts** : tous les scripts d'ADR (forme, index, liens) appartiennent à la skill. Le contrôle de workflow du dépôt les appelle.
- **Recevabilité** : la sortie du contrôle (code 0) est jointe ; sans elle, les reviewers refusent l'ADR et elle n'atteint pas le gate humain.
- **Sans dépendance** : les trois workflows exigent le contrôle sans lire la skill ni son script.
- **Sensors retirés** : `required-sections-adr` (`core`) et `adr-service-sections` (`homelab`).
- **Amendement** : l'ajout daté à une ADR acceptée n'est pas une rédaction et n'est pas bloqué.
- **Mise en conformité** : les ADR acceptées non conformes peuvent être corrigées dans leur forme seule, décision inchangée. Cette dérogation à l'immutabilité est tracée dans leur historique.

| Point | Règle |
| --- | --- |
| Critères de décision | toujours obligatoires |
| Contenu | un gabarit non rempli est refusé |
| Positives, Négatives, Alternatives | puces `POS-`, `NEG-`, `ALT-`, ou `Sans Object` pour chacune |
| Status | une ligne : l'une des cinq valeurs, ou `Superseded par [ADR](lien)` |
| Secrets | refusés |
| Nom et numéro | `NNNN-slug.md`, numéro unique par dossier ; `<domaine>/<service>/` sous `architecture/decisions/` |
| Remplacement | l'ADR citée existe ; réciprocité exigée dès que l'ancienne est `Superseded` |
| Commentaire HTML non refermé | refusé |

Ceci remplace, dans l'ADR-0005, le caractère advisory du contrôle de forme des ADR, et dans l'ADR-0135, le contrôle des ADR de service par un sensor de `homelab`.

## Conséquences

### Positives

- **POS-001** : une ADR conforme dans un workflow l'est dans les trois.
- **POS-002** : `core` et `homelab` restent sans dépendance envers un plugin.

### Négatives

- **NEG-001** : aucun hook ni gate ne lance le contrôle ; son exécution repose sur l'agent.
  - Mitigation : étape et critère de la skill, sortie jointe exigée par les reviewers.
- **NEG-002** : un agent qui ne porte pas la skill ne peut pas rédiger d'ADR conforme à cette règle.
  - Mitigation : déclarer la skill sur tout agent qui rédige des ADR.
- **NEG-003** : les motifs de secret existent dans la skill et dans les sensors de `homelab`.
  - Mitigation : modifier les deux ensemble.
- **NEG-004** : des ADR anciennes ne sont pas conformes.
  - Mitigation : mise en conformité de forme dans une demande séparée.

## Alternatives étudiées

### ALT-001 - Garder un sensor de workflow avec les mêmes règles

**Raison du rejet** : deux copies des règles finissent par diverger.

### ALT-002 - Sensor de `core` appelant le script de la skill

**Raison du rejet** : `core` lirait un chemin de plugin.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | −3 |
| CRI-002 | 3 | 0 | −3 | 0 |
| CRI-003 | 3 | 0 | 0 | 0 |
| **Total** | | **0** | **−3** | **−3** |

## Notes d'implémentation

- **IMP-001** : porter toutes les règles et leurs tests dans la skill, script bloquant par défaut.
- **IMP-002** : retirer les deux sensors et leurs références.
- **IMP-003** : inscrire la règle et la recevabilité dans la skill, les protocoles des trois workflows et les consignes de revue.
- **IMP-004** : critère de réussite : aucun chemin de plugin lu par le code d'un workflow, tests verts.
- **IMP-005** : déplacer l'index et le contrôle des liens dans la skill, avec leurs tests ; adapter le contrôle de workflow, le hook et la CI.

## Références

- **REF-001** : [ADR-0047 - Gabarit porté par la skill, sans couplage de core vers un plugin](0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md) — dépend de
- **REF-002** : [ADR-0005 - Verification gates et sensors advisory](0005-verification-gates-et-sensors.md) — remplace
- **REF-003** : [ADR-0135 - ADR de suivi des services et stacks](0135-adr-de-suivi-des-services-et-stacks-homelab.md) — remplace
