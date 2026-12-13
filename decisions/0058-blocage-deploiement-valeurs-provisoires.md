---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-06"
supersedes: ""
superseded_by: "0095-blocage-deploiement-valeurs-provisoires-accord-unique.md"
---

# Blocage du déploiement tant que des valeurs provisoires subsistent

## Status

Superseded par [ADR-0095](0095-blocage-deploiement-valeurs-provisoires-accord-unique.md)

## Date de création

2026-12-06

## Contexte

- **Problème** : un déploiement lancé avec une valeur provisoire démarre puis échoue à l'exécution, ou expose un service dégradé.
- **Technique** : le déploiement est déclenché par un flux depuis une étape de validation ; le contrôle de fin de parcours existant s'exécute après le déploiement, donc trop tard.
- **Métier** : la confirmation que les valeurs sont ajustées et l'autorisation de lancer sont deux décisions humaines distinctes.
- **Tension** : « avancer vite » ⇄ « ne jamais déployer une valeur non réelle ».
- **Organisation / humain** : deux actes humains en fin de parcours, à ne pas confondre.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Échec sûr : aucun lancement si une valeur non réelle subsiste | must |
| CRI-002 | Aucune valeur de clé émise dans le message de blocage | must |
| CRI-003 | Un consentement antérieur ne peut pas déclencher un lancement | must |
| CRI-004 | Visibilité immédiate des clés en cause, par leur nom | should |

## Décision

Le déploiement d'une stack est refusé tant qu'une de ses clés Vault n'a pas une valeur réelle : le contrôle s'exécute **avant l'appel au flux**, est **rejoué juste avant le lancement**, et le lancement exige une approbation humaine **postérieure** à un contrôle conforme.

- **Contrôle bloquant** : pour chaque clé attendue — valeur présente, non vide, différente de `-`, sans `to_change` (casse ignorée). Échec → aucun lancement, déploiement bloqué, seuls les **noms** des clés en cause sont affichés.
- **Rejeu** : jamais de réutilisation d'un contrôle antérieur. La `metadata.version` KV v2 des deux chemins est relevée au contrôle conforme ; une version différente au lancement annule l'accord.
- **Autorisation distincte du lancement** : le « oui » de confirmation des valeurs ne vaut pas lancement. L'approbation est un message humain postérieur à un contrôle conforme, jamais une parole d'agent. Après correction : relancer le contrôle, puis redemander l'accord.
- **Clôture** : le même contrôle s'applique à la fermeture ; un écart est signalé par le nom de la clé.

## Conséquences

### Positives

- **POS-001** : aucun déploiement avec une valeur provisoire.
- **POS-002** : le blocage apparaît avant l'appel au flux, pas après.
- **POS-003** : les valeurs ne sortent jamais du message de blocage.
- **POS-004** : le lancement exige un acte humain explicite, jamais une inertie de consentement.

### Négatives

- **NEG-001** : deux actes humains en fin de parcours.
- **NEG-002** : une lecture Vault supplémentaire avant chaque lancement.
- **NEG-003** : une valeur modifiée entre contrôle et lancement oblige à redemander l'accord.

## Alternatives étudiées

### ALT-001 - Contrôle au seul gate de clôture

Le contrôle resterait dans l'étape de fermeture, après le déploiement.

**Raison du rejet** : trop tardif ; le déploiement a déjà eu lieu quand l'écart est détecté.

### ALT-002 - Contrôle d'existence des clés et confirmation humaine, sans lecture de valeur

Le déploiement serait autorisé dès que toutes les clés existent.

**Raison du rejet** : un placeholder est une valeur existante ; le flux démarre puis échoue à l'exécution.

## Notes d'implémentation

- **IMP-001** : le contrôle bloquant vit dans l'étape de déploiement Kestra (Step 2), avant l'appel ; le contrôle de clôture ne sert que de trace.
- **IMP-002** : format de sortie `⛔ nom de clé` avec un motif énuméré, sans valeur.
- **IMP-003** : contrat de validation humaine — état des clés par nom, jamais la valeur ; autorisation puis lancement.
- **IMP-004** : contrat de clôture — même règle de valeur, mêmes motifs.

## Références

- **REF-001** : [ADR-0057](0057-ecriture-cles-vault-nouvelle-stack.md) — écriture des clés d'une nouvelle stack.
- **REF-002** : [ADR-0059](0059-controle-valeurs-vault-sans-emission.md) — contrôle des valeurs sans émission.
