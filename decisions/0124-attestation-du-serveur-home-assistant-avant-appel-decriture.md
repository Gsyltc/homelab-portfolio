---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Expert Home Assistant
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-18"
supersedes: ""
superseded_by: ""
---

# Attestation du serveur Home Assistant relue avant chaque appel d'écriture

## Status

Accepted

## Date de création

2026-12-18

## Contexte

- **Problème** : le serveur d'outils Home Assistant refuse un appel d'écriture sans attestation de lecture de son guide de bonnes pratiques. Le refus survient avant toute écriture. Deux interruptions en ont résulté sur une même demande : un identifiant de sauvegarde invalide, puis le refus d'attestation manquante.
- **Technique** : l'attestation est une clé publiée en tête du guide. Elle change toutes les heures et n'est pas un secret. Une clé lue lors de la préparation de la proposition est périmée à l'exécution.
- **Technique** : l'outil de sauvegarde accepte l'identifiant de configuration ou l'entity_id complet, jamais le nom court.
- **Technique** : [ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) impose l'exécution exacte de la liste d'appels autorisée, sans rejeu automatique. [ADR-0107](0107-neutralite-de-plateforme-hors-plateforme-md.md) réserve les mécanismes concrets au document des mécanismes de plateforme.
- **Métier** : les écritures agissent sur une installation domotique. Un échec en cours d'exécution laisse la liste partiellement appliquée.
- **Organisation / humain** : le Responsable de la plateforme veut que cette exigence soit un élément obligatoire du flux, non une règle apprise.
- **Tension** : attestation fraîche au moment de l'appel ⇄ liste d'appels validée à l'avance, sans valeur de clé connue à ce moment.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun appel d'écriture refusé pour attestation absente | must (3) |
| CRI-002 | Attestation valide au moment exact de l'appel | must (3) |
| CRI-003 | Mécanisme concret limité au document des mécanismes de plateforme | must (3) |
| CRI-004 | Liste exécutée identique à la liste autorisée, sans rejeu automatique | must (3) |
| CRI-005 | Mode strict du serveur maintenu | must (3) |
| CRI-006 | Valeur de la clé absente des livrables | should (2) |
| CRI-007 | Coût de mise en œuvre faible | nice-to-have (1) |

## Décision

L'attestation du serveur est une exigence obligatoire du flux Home Assistant : elle est relue dans le guide du serveur juste avant chaque appel d'écriture qui l'exige. Cette relecture est la seule façon de garantir une clé valide, et la lecture est sans effet sur l'installation.

1. **Primitive neutre** : « Attestation du serveur d'outils » s'ajoute aux primitives de plateforme. Le paramètre, l'outil de lecture du guide et les identifiants de sauvegarde ne figurent que dans le document des mécanismes de plateforme.
2. **Préparation de la proposition**
   - Chaque appel d'écriture de la liste indique s'il exige l'attestation.
   - Le YAML proposé est contrôlé contre le guide avant présentation. Les écarts sont classés par gravité et présentés.
   - Le YAML validé n'est jamais modifié sans accord. La valeur de la clé n'est pas consignée.
3. **Exécution** : le guide est relu et l'attestation fournie juste avant chaque appel concerné. Un refus avant écriture est un échec : arrêt, sans rejeu automatique.
4. **Sauvegarde** : l'identifiant de configuration ou l'entity_id complet, jamais le nom court.
5. **Hors périmètre** : le serveur d'outils n8n. Aucune exigence analogue n'est établie ; une extension suivra une preuve.

## Conséquences

### Positives

- **POS-001** : supprime la cause des deux interruptions observées.
- **POS-002** : l'attestation est toujours fraîche, quel que soit le délai entre validation et exécution.
- **POS-003** : un seul document porte le mécanisme concret, conformément à [ADR-0107](0107-neutralite-de-plateforme-hors-plateforme-md.md).
- **POS-004** : aucun changement de graphe, de gate ni de sensor.

### Négatives

- **NEG-001** : un appel de lecture supplémentaire avant chaque écriture concernée.
- **NEG-002** : le flux dépend d'un comportement d'un serveur externe, qui peut évoluer. Une correction reste localisée au document des mécanismes de plateforme.
- **NEG-003** : le contrôle du YAML contre le guide reste un jugement. Les écarts sont soumis à l'humain, pas corrigés seuls.
- **NEG-004** : le serveur n8n n'est pas couvert tant qu'une preuve manque.

## Alternatives étudiées

### ALT-001 - Règle apprise

Consigner l'exigence comme règle candidate, sans modifier le contrat du flux.

**Raison du rejet** : une règle est facultative. L'exigence est imposée par le serveur et doit être obligatoire.

### ALT-002 - Clé lue à la préparation et consignée

Lire la clé en amont et la reporter dans la liste d'appels autorisée.

**Raison du rejet** : la clé change toutes les heures. Elle est périmée à l'exécution et figure dans un livrable.

### ALT-003 - Désactiver le mode strict du serveur

Retirer l'exigence d'attestation côté serveur.

**Raison du rejet** : supprime un contrôle du serveur et sort du périmètre du dépôt.

| Critère | Poids | Retenue (référence) | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | -3 | -3 | 0 |
| CRI-002 | 3 | 0 | 0 | -3 | 0 |
| CRI-003 | 3 | 0 | 0 | 0 | 0 |
| CRI-004 | 3 | 0 | 0 | 0 | 0 |
| CRI-005 | 3 | 0 | 0 | 0 | -3 |
| CRI-006 | 2 | 0 | 0 | -2 | 0 |
| CRI-007 | 1 | 0 | 1 | 1 | 1 |
| **Total** | | **0** | **-2** | **-7** | **-2** |

## Notes d'implémentation

- **IMP-001** : ajouter la primitive neutre et la section dédiée au serveur Home Assistant dans le document des mécanismes de plateforme.
- **IMP-002** : renseigner, à la préparation de la proposition, l'exigence d'attestation par appel et le contrôle du YAML contre le guide.
- **IMP-003** : à l'exécution, relire le guide avant chaque appel concerné et compter un refus avant écriture comme un échec.
- **IMP-004** : ajouter un renvoi vers le document des mécanismes de plateforme dans la méthode de l'agent chargé de Home Assistant.
- **IMP-005** : succès : aucune interruption pour attestation absente ou périmée sur les demandes suivantes. Les contrôles de forme des fiches et des agents passent.

## Historique des amendements

## Références

- **REF-001** : [ADR-0109 - Home Assistant : flux standard](0109-home-assistant-flux-standard-cadrage-production-validation-application.md)
- **REF-002** : [ADR-0107 - Neutralité de plateforme](0107-neutralite-de-plateforme-hors-plateforme-md.md)
