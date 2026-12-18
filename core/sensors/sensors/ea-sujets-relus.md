---
id: ea-sujets-relus
kind: deterministic
command: "python3 core/scripts/sensors/ea_sujets_relus.py"
default_severity: advisory
description: "Vérifie que l'architecture d'entreprise du client a été relue (empreintes de contexte-charge.yaml égales au contenu actuel), que sa structure est cohérente (objectifs, enfermement et sortie, écarts, obsolescence, dérogations, revue périodique) et que ses diagrammes HTML sont autoportants."
category: provenance
fire_on: gate
matches: ".a-valider/*/contexte-charge.yaml"
origine: HOM-499
---

# Sensor `ea-sujets-relus` : architecture d'entreprise relue et cohérente

Check déterministe au gate de phase. Il lit `.a-valider/<issue>/contexte-charge.yaml` du projet (produit par `core/scripts/ea_charger.py`) et l'AE du client à **`<projet>/../architecture-entreprise.md`**, jamais à un chemin fourni par les données. Protocole des règles : [`architecture-entreprise.md`](../../common/protocols/architecture-entreprise.md). **Advisory.**

## Contrat de vérification (`checks`)

```yaml
checks:
  lecture:
    requis: [EA-V, EA-P, EA-C, EA-S, EA-G]            # relues pour tout projet
    par_couche: entrées EA-T et EA-K des couches déclarées dans la preuve
    rubriques_demandees: rubriques EA-H / EA-K / EA-T / EA-R listées dans la preuve
    verdict: empreinte de la preuve égale à celle du contenu actuel ; sinon sujet non relu ou relu avant modification
    couches: au moins une couche déclarée, valeurs business | data | application | technology
  structure:
    identifiants: format valide, uniques
    rubriques: les neuf présentes et renseignées (entrée ou « Sans objet »)
    objectif: EA-P, EA-T, EA-R, EA-G citent un EA-V ou un EA-C existant
    ouverture: EA-C ouvert | propriétaire
    enfermement: EA-K faible | moyen | élevé ; moyen ou élevé exige une stratégie de sortie
    ecart: EA-T renseigné ; autre que conservé renvoie à une transition EA-R existante ; accepté exige un motif
    obsolescence: EA-K à migrer, retiré ou en fin de support sous 12 mois cité par une transition EA-R
    derogations: entrée, projet, approbateur, issue, échéance renseignés ; expirée signalée ; EA-S exige une mesure compensatoire
    revue: version, revue, sensibilite présents ; revue plus ancienne que revue_max_mois signalée ; section Historique
  diagrammes:
    chemin: sous architecture-entreprise/diagrammes/*.html, confiné au client, sans lien symbolique
    autoportant: aucune URL distante, requête réseau, inclusion externe ni exécution (voir le script pour la liste)
    empreinte: déclarée dans l'AE = empreinte du fichier = empreinte de la preuve de chargement
```

## Sortie (piste d'audit)

Verdicts : `✅` conforme · `⚠️` écart · `⛔` indisponible (preuve absente, AE absente, lien symbolique, hors du client, trop grosse, client différent : jamais lu comme conforme, SG-2). Source tracée (SG-5).

```
Sensor ea-sujets-relus — contexte-charge.yaml   (source : core/sensors/sensors/ea-sujets-relus.md @ <commit>)
- verdict : ✅ conforme | ⚠️ <écarts « lecture : », « structure : », « diagrammes : »> | ⛔ indisponible : <motif>
```

## Garde-fou

Advisory : ne remplace ni la validation humaine ni le contrôle de sécurité (SG-3). Parsing statique, sans réseau ni exécution (SG-4). Prouve le chargement du contenu courant, pas sa compréhension, et ne juge pas la justesse d'un diagramme.
