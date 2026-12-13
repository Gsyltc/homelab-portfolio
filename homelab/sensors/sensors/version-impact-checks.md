---
id: version-impact-checks
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire version-impact-checks"
default_severity: advisory
description: "Constate les contrôles déterministes de l'analyse d'impact de version (rupture annoncée, pré-version, source introuvable, vide ou tronquée) ; le fait est émis, jamais une acceptation."
category: governance
fire_on: gate
input: environment
origine: HOM-394
---

# Sensor `version-impact-checks` : contrôles déterministes de l'impact de version

Constat exécuté par [`version-impact-analysis`](../../common/stages/ideation/version-impact-analysis.md), avant et indépendamment de Laya ([ADR-0076](../../../decisions/0076-laya-impact-de-version.md), [ADR-0085](../../../decisions/0085-analyse-d-impact-de-version-en-ideation.md)). Il émet le fait et ses motifs. Il ne lève aucun halt : seul l'humain débloque, et [`version-impact-acceptance`](version-impact-acceptance.md) contrôle l'acceptation.

## Entrées (environnement)

| Variable | Valeur | Sens |
| --- | --- | --- |
| `VERSION_TARGET` | Version visée (lettres, chiffres, `.` `_` `+` `-`, 64 caractères au plus) | Contrôle du suffixe de pré-version |
| `RELEASE_NOTES_FILE` | Chemin du fichier des notes de la `Release` de la version visée | Source obligatoire |
| `CHANGELOG_FILE` | Chemin du fichier de la section du `CHANGELOG` de la version visée | Source obligatoire, sauf `CHANGELOG_ABSENT=oui` |
| `CHANGELOG_ABSENT` | `oui` ou absente | Le dépôt n'a aucune section pour cette version : seule la `Release` est contrôlée |

Chaque source est un fichier ordinaire (lien symbolique refusé), lu en entier, jamais exécuté ni recopié.

## Contrat

Motifs relevés (le contenu des sources n'est jamais émis) :

| Motif | Condition |
| --- | --- |
| `rupture_declaree` | La regex `preuve` de la question `rupture_declaree` ([contrat `version-impact`](../../scripts/decisions/version-impact/version-impact.questions.json), source unique) figure dans une source |
| `pre_version` | `VERSION_TARGET` porte un suffixe `alpha`, `beta`, `rc`, `pre`, `preview`, `dev`, `nightly`, `snapshot` ou `canary` |
| `source_introuvable` | Variable absente ou vide, fichier inexistant, lien symbolique ou illisible |
| `source_vide` | Fichier sans contenu |
| `source_tronquee` | Plus de 50 000 caractères : au-delà de ce que lit la skill `laya` |

| Cas | Verdict |
| --- | --- |
| Aucun motif | ✅ constat : `halt = non` |
| Au moins un motif | ✅ constat : `halt = oui`, motifs listés |
| `VERSION_TARGET` absent ou invalide, `CHANGELOG_ABSENT` hors valeurs, contrat illisible | ⛔ indisponible |

Un ⛔ est un halt : jamais lu comme « aucun motif ». Un `halt = non` ne dit pas « aucun impact » : le Tech Lead lit toujours les deux sources.

## Sortie (piste d'audit)

```
Sensor version-impact-checks — <version>   (source : homelab/sensors/sensors/version-impact-checks.md @ <commit>)
- verdict : ✅ constat : halt = non | ✅ constat : halt = oui (motifs : <liste>) | ⛔ indisponible : <motif>
  - motif : <motif> (<release | changelog>)
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Lecture seule du système de fichiers, aucune écriture, aucun réseau (SG-4). Le halt d'impact de version reste un invariant non abaissable ([`rules/README.md`](../../rules/README.md), SEC-1).
