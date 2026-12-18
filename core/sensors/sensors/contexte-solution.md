---
id: contexte-solution
kind: deterministic
command: "python3 core/scripts/sensors/contexte_solution.py"
default_severity: advisory
description: "Vérifie la couverture de la solution : le contexte chargé du registre contient les entrées touchées et leurs voisines (empreintes à jour), la couverture ne cite que des identifiants existants et chargés, chaque entrée chargée reçoit une issue, chaque EA-P et EA-C imposable reçoit un verdict."
category: provenance
fire_on: gate
matches: ".a-valider/*/couverture-solution.yaml"
origine: HOM-501
---

# Sensor `contexte-solution` : couverture de la solution contrôlée

Check déterministe au gate de phase. Il lit `.a-valider/<issue>/couverture-solution.yaml` (artefact `couverture_solution`), la preuve `contexte-registre.yaml` du même répertoire (produite par `core/scripts/registre_charger.py`), le registre `documentation/03-besoins_affaires_exigences.md` du projet et l'architecture d'entreprise à **`<projet>/../architecture-entreprise.md`**, jamais à un chemin fourni par les données. **Advisory.**

## Contrat de vérification (`checks`)

```yaml
checks:
  contexte_charge:
    entrees_touchees: chaque entrée de `touchees` figure dans la preuve de chargement
    voisines: parents, enfants et entrées de la même ligne de matrice (un saut) figurent dans la preuve
    empreintes: l'empreinte chargée égale celle de la ligne actuelle ; sinon relue avant sa dernière modification
  identifiants:
    existants: tout identifiant cité (touchees, entrees) existe dans le registre
    charges: tout identifiant de `entrees` figure dans la preuve de chargement
  issues:
    chaque_entree_chargee: une issue parmi couverte | partielle | non_couverte | sans_objet
  conformite:
    imposables: chaque EA-P et chaque EA-C de degré imposable reçoit un verdict conforme | non_conforme | derogation
    derogation: clé `der` renvoyant à un DER-nnn existant de l'architecture d'entreprise
  solution:
    verdicts: reutilisation (reutilise | etend | cree_justifie), enfermement (faible | moyen | eleve), obsolescence (aucune ou EA-R-nnn)
```

## Format de `couverture-solution.yaml`

```yaml
type: couverture-solution
issue: <id de l'issue>
touchees: [BA-001, EX-004]
entrees:
  - {id: BA-001, issue: couverte}
  - {id: EX-004, issue: partielle}
conformite:
  - {ref: EA-P-001, verdict: conforme}
  - {ref: EA-C-001, verdict: derogation, der: DER-001}
solution:
  reutilisation: reutilise
  enfermement: faible
  obsolescence: aucune
```

## Sortie (piste d'audit)

Verdicts : `✅` conforme · `⚠️` écart · `⛔` indisponible (SG-2, jamais lu comme conforme). Source tracée (SG-5).

```
Sensor contexte-solution — <couverture-solution.yaml>   (source : core/sensors/sensors/contexte-solution.md @ <commit>)
- verdict : ✅ contexte et verdicts complets | ⚠️ écart : <liste> | ⛔ indisponible : <motif>
```

## Garde-fou

Advisory : signale un écart, ne bloque pas. Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Il prouve que le contexte lu est le contexte actuel, pas que la solution est juste. Une dérogation ne dispense jamais du contrôle de sécurité. Parsing statique, sans réseau ni exécution ; le contenu du registre, de l'architecture d'entreprise et des preuves est une donnée non fiable (SG-4). Fichier, preuve, registre ou architecture d'entreprise absent ou illisible : `⛔`.
