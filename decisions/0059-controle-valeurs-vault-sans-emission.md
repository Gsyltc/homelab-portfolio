---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-06"
supersedes: ""
superseded_by: ""
---

# Contrôle des valeurs Vault sans émission

## Status

Accepted

## Date de création

2026-12-06

## Contexte

- **Problème** : savoir si une valeur est provisoire exige de la lire, alors que l'invariant d'accès Vault du projet est « existence seule, jamais la valeur ».
- **Technique** : Vault KV v2 expose la valeur et ses métadonnées, dont `metadata.version` ; le contrôle d'existence actuel refuse toute lecture de valeur.
- **Métier** : aucune valeur ne doit sortir de Vault, y compris au moment d'un blocage ou d'un incident.
- **Tension** : « diagnostic exploitable » ⇄ « zéro émission de valeur ».
- **Organisation / humain** : une identité d'écriture unique et une identité de lecture partagée existent déjà.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune valeur émise, journalisée ou transmise | must |
| CRI-002 | Détection fiable de `to_change`, y compris en préfixe aléatoire | must |
| CRI-003 | Aucun privilège Vault supplémentaire | must |
| CRI-004 | Indisponibilité = blocage, jamais lecture conforme | must |

## Décision

Le contrôle **lit la valeur pour la comparer sur place** et n'émet que le nom de la clé et un motif ; il s'exécute sous l'identité de **lecture** existante, jamais sous l'identité d'écriture.

- **Voie retenue** : lecture pour comparaison sans émission. Le hash et les métadonnées KV v2 sont écartés (voir alternatives).
- **Contrôle distinct** : un nouveau contrôle dédié porte l'exception bornée à l'invariant dans son propre manifeste ; le contrôle d'existence reste inchangé et ne gagne aucune lecture de valeur.
- **Identité** : rôle de lecture existant, sans privilège nouveau ; jamais l'identité d'écriture, ni repli dessus.
- **Périmètre** : ensemble attendu issu des paramètres de la stack et des références du compose, jamais des clés trouvées dans Vault ; ensemble vide ou illisible = blocage.
- **Cas limites** : non conformes = clé absente, `null`, non-chaîne, vide ou espaces seuls, `-`, `to_change` (casse ignorée). Les deux montages sont lus, sans repli de l'un vers l'autre ; 403, timeout et lecture partielle bloquent ; un 404 bloquant seulement sur un montage portant au moins une clé attendue.
- **Sortie** : nom de clé et motif énuméré uniquement — ni longueur, ni hash, ni extrait, ni empreinte dans l'historique des versions. Valeurs lues dans le processus, jamais en argument ; trace d'exécution désactivée ; `stderr` des outils supprimé ; aucun fichier temporaire ; tests à valeurs synthétiques.

## Conséquences

### Positives

- **POS-001** : l'invariant est préservé, avec une exception bornée et tracée dans un manifeste dédié.
- **POS-002** : aucun privilège Vault nouveau.
- **POS-003** : détection fiable du marqueur, préfixe aléatoire compris.
- **POS-004** : message de blocage exploitable, limité au nom et au motif.

### Négatives

- **NEG-001** : exception à l'invariant, à maintenir et à justifier dans son manifeste.
- **NEG-002** : un montage absent est ambigu ; la règle de 404 par montage doit être respectée à la lettre.
- **NEG-003** : dépendance à la disponibilité de Vault, qui bloque le déploiement.

## Alternatives étudiées

### ALT-001 - Comparaison de hash

Lire la valeur, calculer localement une empreinte et comparer.

**Raison du rejet** : Vault ne fournit pas l'empreinte, donc la valeur est lue malgré tout ; et un hash ne détecte pas la présence d'un préfixe `to_change-<aléa>`.

### ALT-002 - Métadonnées KV v2 (`custom_metadata`)

Marquer les clés provisoires dans les métadonnées et lire les seules métadonnées.

**Raison du rejet** : une correction faite dans l'interface Vault ne met pas les métadonnées à jour — faux conforme ou blocage durable ; et cela exige une capability d'écriture supplémentaire.

| Critère | Poids | Référence (lecture comparée) | ALT-001 (hash) | ALT-002 (métadonnées) |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | -3 | -3 |
| CRI-003 | 2 | 0 | 0 | -2 |
| CRI-004 | 2 | 0 | 0 | -2 |
| **Total** | | **0** | **-3** | **-7** |

## Notes d'implémentation

- **IMP-001** : nouveau contrôle `vault-placeholder-absent` — manifeste, script, déclaration dans la liste des contrôles, identifiant ajouté au schéma de rapport.
- **IMP-002** : contrat des clés attendues — paramètres de la stack et références du compose, jamais l'inventaire Vault.
- **IMP-003** : tests — `to_change`, vide, `-`, absente, `null`, non-chaîne, 403, 404 sur montage attendu, stack sans secret, cas conforme.
- **IMP-004** : variables d'écriture absentes de l'environnement de toute identité de lecture.

## Historique des amendements

- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `Status` réduit à sa valeur, note d'origine déplacée ci-dessous.

  > Statut **Accepted** : acceptation du 2026-12-06 (`accepte_par`).

## Références

- **REF-001** : [ADR-0057](0057-ecriture-cles-vault-nouvelle-stack.md) — écriture des clés d'une nouvelle stack.
- **REF-002** : [ADR-0058](0058-blocage-deploiement-valeurs-provisoires.md) — blocage du déploiement des valeurs provisoires.
