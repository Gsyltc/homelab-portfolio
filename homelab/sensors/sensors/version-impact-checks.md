---
id: version-impact-checks
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire version-impact-checks"
default_severity: advisory
description: "Constate les contrôles déterministes de l'analyse d'impact de version (rupture annoncée, avis de sécurité, variables modifiées, pré-version, source introuvable, vide ou tronquée) ; le fait est émis, jamais une acceptation."
category: governance
fire_on: gate
input: environment
origine: HOM-394
---

# Sensor `version-impact-checks` : contrôles déterministes de l'impact de version

Constat exécuté par [`version-impact-analysis`](../../common/stages/ideation/version-impact-analysis.md), avant et indépendamment de Laya. Il émet le fait et ses motifs. Il ne lève aucun halt : seul l'humain débloque, et [`version-impact-acceptance`](version-impact-acceptance.md) contrôle l'acceptation.

## Entrées

`VERSION_SOURCES_FILE` (environnement) : chemin d'un fichier JSON ; les chemins sont relatifs à son répertoire et n'en sortent pas (absolu ou `..` : source introuvable).

```json
{
  "actuelle": "1.2.0",
  "visee": "1.4.0",
  "versions": [
    {"version": "1.3.0", "release": "1.3.0-release.md", "changelog": "1.3.0-changelog.md"},
    {"version": "1.4.0", "release": "1.4.0-release.md", "changelog": null}
  ],
  "declaratif": {"actuelle": "env-1.2.0", "visee": "env-1.4.0"}
}
```

- `versions` : chaque version stable après `actuelle` jusqu'à `visee` incluse, sans doublon. Le sensor ne vérifie pas que la liste est complète.
- `changelog: null` : le dépôt n'a aucune section pour cette version.
- `declaratif` : fichier déclaratif amont aux deux versions, ou `null`. Comparé par [`env_diff.py`](../../scripts/env_diff.py) ; `env_file`, `extends`, `include`, clé complexe, à échappement, étiquetée, ancrée ou donnée par alias, ligne ou nom trop long : diff indisponible. 200 noms au plus sont émis.

Chaque source est un fichier ordinaire (lien symbolique refusé), jamais exécuté ni recopié.

## Contrat

Motifs relevés (le contenu des sources n'est jamais émis ; pour les variables, les noms seuls) :

| Motif | Condition |
| --- | --- |
| `rupture_declaree` | La regex `preuve` de la question `rupture_declaree` ([contrat `version-impact`](../../scripts/decisions/version-impact/version-impact.questions.json), source unique) figure dans une source |
| `impact_securite` | Un identifiant `CVE-…` ou `GHSA-…` figure dans une source |
| `variable_env` | Un nom est ajouté ou supprimé, ou une valeur par défaut modifiée, dans le fichier déclaratif |
| `pre_version` | `visee` porte un suffixe `alpha`, `beta`, `rc`, `pre`, `preview`, `dev`, `nightly`, `snapshot` ou `canary` |
| `source_introuvable` | Version déclarée dont la source est absente, inexistante, lien symbolique ou illisible |
| `source_vide` | Fichier sans contenu |
| `source_tronquee` | Plus de 50 000 caractères : au-delà de ce que lit la skill `laya` |

| Cas | Verdict |
| --- | --- |
| Aucun motif | ✅ constat : `halt = non` |
| Au moins un motif | ✅ constat : `halt = oui`, motifs listés |
| Fichier des sources absent, illisible ou invalide ; contrat illisible | ⛔ indisponible |

Un ⛔ est un halt : jamais lu comme « aucun motif ». Fichier déclaratif absent ou illisible : « diff indisponible », sans motif, jamais « aucun changement ». Un `halt = non` ne dit pas « aucun impact » : le Tech Lead lit toujours toutes les sources déclarées.

## Sortie (piste d'audit)

```
Sensor version-impact-checks — <version>   (source : homelab/sensors/sensors/version-impact-checks.md @ <commit>)
- verdict : ✅ constat : halt = non | ✅ constat : halt = oui (motifs : <liste>) | ⛔ indisponible : <motif>
  - motif : <motif> (<release | changelog> <version>)
  - variable <ajoutee | modifiee | supprimee> : <NOM>
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Lecture seule du système de fichiers, aucune écriture, aucun réseau (SG-4). Le halt d'impact de version reste un invariant non abaissable ([`governance-security.md`](../../common/protocols/governance-security.md), SEC-1).
