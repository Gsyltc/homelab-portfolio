---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Contrôles déterministes du Cadrage homelab : statut d'ADR, configuration existante, FQDN et paramètres

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : la précondition « ADR de service `Accepted` » est écrite deux fois en prose et aucun script ne la vérifie.
- **Problème** : les valeurs d'une stack existante et le FQDN d'une nouvelle stack sont lus ou calculés à la main, donc différemment d'une exécution à l'autre.
- **Problème** : la clé de version Swarm et le secret OIDC attendus ne sont pas exigés, et un identifiant écrit dans un champ texte des deux JSON du Cadrage n'est pas détecté.
- **Technique** : les noms des clés Vault viennent de la documentation de l'application et le réseau Traefik d'une nouvelle stack dépend de la nature du service. Aucune règle fixe ne les calcule.
- **Organisation / humain** : chaque valeur pré-sélectionnée reste validée ligne à ligne.
- **Tension** : retirer l'interprétation ⇄ ne pas recopier en code des règles tenues ailleurs.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Une règle fixe est exécutée et testée | must (3) |
| CRI-002 | Aucune valeur proposée en cas de doute | must (3) |
| CRI-003 | Aucune règle tenue à deux endroits | should (2) |
| CRI-004 | Peu de code à maintenir pour le gain obtenu | should (2) |

## Décision

Scripter les seules règles fixes, sans contrat Laya.

- **Statut d'ADR** : un script échoue si l'ADR de service désignée n'est pas `Accepted`, est illisible ou est hors de `architecture/decisions/`. Les deux fiches du Cadrage le lancent.
- **Stack existante** : un script lit la criticité Uptime Kuma, les groupes Authentik, le FQDN, le réseau Traefik et Valkey dans la configuration en place. Valeur absente ou multiple : aucune proposition. L'authentification et la base de données restent lues par l'agent.
- **FQDN** : un script compose `<stack_name>.<domaine du homelab>`, ou `<sous-domaine>.<domaine>` après correction. Domaine inconnu : échec.
- **Clé de version** : `required-parameters` exige une clé `VERSION` ou `VERSION_<SERVICE>` en cible Swarm, hors `infra-terraform`.
- **Secret OIDC** : `required-parameters` exige au moins un secret quand `auth_type` vaut `oidc`.
- **Identifiants en clair** : les deux sensors du Cadrage refusent les URL avec identifiants, les clés privées, les jetons reconnaissables et les affectations de mot de passe, sans afficher la valeur.

Restent hors script : le réseau Traefik d'une nouvelle stack, les noms des clés Vault, les valeurs OIDC fournies par l'humain et la rédaction des sources et intégrations.

## Conséquences

### Positives

- **POS-001** : un Cadrage sur une ADR refusée ou non validée s'arrête sur un code de sortie.
- **POS-002** : les valeurs simples d'une stack existante sont lues de la même façon à chaque fois.
- **POS-003** : une clé de version, un secret OIDC manquant ou un identifiant en clair est signalé avant le message à l'humain.

### Négatives

- **NEG-001** : le script de statut reçoit le chemin de l'ADR et ne détecte pas une ADR non désignée.
  - Mitigation : le gate de sortie d'Idéation exige déjà l'ADR sur un ajout ou un retrait.
- **NEG-002** : une configuration atypique n'est pas lue.
  - Mitigation : aucune proposition, l'humain tranche.
- **NEG-003** : les nouveaux contrôles restent consultatifs hors `new-stack` et `infra-terraform`.
- **NEG-004** : la détection par motifs ne reconnaît pas un secret sans forme connue.
  - Mitigation : les champs porteurs de valeur restent interdits.

## Alternatives étudiées

### ALT-001 - Garder la prose

Aucun script ajouté.

**Raison du rejet** : les préconditions et les lectures fixes restent interprétées (CRI-001).

### ALT-002 - Tout scripter

Ajouter le choix du réseau, un générateur de clés Vault, la déduction OIDC, le rendu des sources et la lecture de l'authentification et de la base de données.

**Raison du rejet** : ces entrées demandent un jugement ou recopient des règles existantes (CRI-003, CRI-004).

### ALT-003 - Contrat Laya pour le réseau Traefik

Classer la nature du service par le modèle.

**Raison du rejet** : il faut un corpus et une mesure pour une ligne que l'humain valide déjà (CRI-004).

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | 0 | −2 | 0 |
| CRI-004 | 2 | 0 | 0 | −2 | −2 |
| **Total** | | **0** | **−3** | **−7** | **−2** |

## Notes d'implémentation

- **IMP-001** : script de statut d'ADR et renvoi unique depuis `preselection` et `required-parameters-collection`.
- **IMP-002** : script de lecture de la configuration existante, `preselection` Steps 1 à 4.
- **IMP-003** : script de dérivation du FQDN, `preselection` Step 4.
- **IMP-004** : clé de version et secret OIDC dans `required_parameters.py` et son manifeste.
- **IMP-005** : motifs d'identifiants partagés dans `sensorlib`, appliqués par les deux sensors ; retrait de l'expression `CRED_IN_VALUE_RE`, jamais utilisée.
- **IMP-006** : tests, `scripts/decisions/README.md` (le script de réseau annoncé n'existe pas), `CHANGELOG.md` ; `workflow_check.py homelab` sans bloquant.

## Historique des amendements

- `2026-12-27` : précisions issues des revues, décision inchangée.
  - Les scripts de contrôle reçoivent le scope du parcours (`sensor.py`, `sensorlib/context.py`) pour la règle de la clé de version ([ADR-0103](0103-conditions-de-domaine-d-autorisation-et-de-cible-des-gates.md), [ADR-0099](0099-gates-noms-alignes-sur-produces-et-source-stage.md) : dépend de).
  - Les motifs partagés couvrent les deux sensors du Cadrage et le contrôle des ADR de service. La détection des livrables et celle des messages gardent leurs propres motifs.
  - Dans les JSON, une valeur hors guillemets faite de lettres seules n'est pas détectée ; la liste des jetons reconnus est finie.
- `2026-12-28` — Remplacée en partie par [ADR-0157](0157-adr-de-service-apres-les-decisions-de-cadrage.md) : le statut de l'ADR est contrôlé avant la production, plus pendant le cadrage.
- `2027-01-01` — Lecture d'une stack existante : l'exposition est lue aussi (variable absente = `0`, défaut du module), et `kuma_enabled = false` donne une supervision sans objet ([ADR-0173](0173-homelab-supervision-et-exposition-declarees-par-service.md)).

## Références

- **REF-001** : [ADR-0135 - ADR de suivi des services](0135-adr-de-suivi-des-services-et-stacks-homelab.md) — complète
- **REF-002** : [ADR-0072 - Stage unique de pré-sélection](0072-stage-unique-de-preselection-laya.md) — dépend de
- **REF-003** : [ADR-0111 - Version d'image et clé de version](0111-version-image-placeholder-et-ecriture-cle-version.md) — dépend de
- **REF-004** : [ADR-0065 - Règle d'authentification](0065-regle-authentification-laya-v6.md) — dépend de
