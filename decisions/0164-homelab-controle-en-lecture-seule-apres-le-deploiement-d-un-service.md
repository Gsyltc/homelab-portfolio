---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Spécialiste Déploiement Kestra, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-29"
supersedes: ""
superseded_by: ""
---

# homelab : contrôle en lecture seule après le déploiement d'un service

## Status

Accepted

## Date de création

2026-12-29

## Contexte

- **Problème** : après un déploiement, rien ne vérifie que l'authentification, le routage et la supervision du service correspondent à la configuration attendue.
- **Technique** : `config.tfvars` et le compose déposé décrivent l'attendu ; Authentik et les moniteurs Uptime Kuma ne sont créés qu'en production.
- **Technique** : Uptime Kuma n'a pas de rôle en lecture seule, et sa clé API ne donne accès qu'aux métriques.
- **Technique** : un fournisseur OAuth lu par l'API Authentik contient son secret client.
- **Technique** : seul le Spécialiste Déploiement Kestra accède à Kestra.
- **Technique** : une skill de lecture seule de Traefik Manager existe ; aucune n'existe pour Authentik ni pour Uptime Kuma.
- **Organisation / humain** : les accès à Authentik, Traefik Manager et Uptime Kuma passent par des skills.
- **Métier** : un écart doit être vu et traité avant de considérer le service livré.
- **Tension** : comparer toutes les valeurs ⇄ limiter les droits des identifiants utilisés.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Toutes les valeurs attendues sont comparées | 3 |
| CRI-002 | Aucune écriture et aucun secret exposé | 3 |
| CRI-003 | Résultat reproductible | 2 |

## Décision

Un stage `post-deployment-check` est ajouté entre `kestra-deployment` et `closure`. Le Tech Lead y lance un script en lecture seule qui compare l'état réel à l'attendu.

- **Déclenchement** : exécution Kestra terminée avec succès, ou déploiement manuel confirmé par l'humain.
- **Accès** : les trois services sont lus uniquement par des skills en lecture seule : `traefik-manager-read`, existante, `authentik-read` et `uptime-kuma-read`, à créer. Le script compare leurs sorties et n'appelle aucun service lui-même.
- **Protocoles** : API REST en `GET` pour Authentik et Traefik Manager ; Socket.IO pour Uptime Kuma, faute d'API REST de lecture des moniteurs.
- **Authentik** : fournisseurs, applications, liaisons de groupe et rattachement à l'outpost, comparés à `config.tfvars`.
- **Traefik Manager** : route présente, règle d'hôte, point d'entrée, middlewares, service joignable et absence d'erreur de configuration.
- **Uptime Kuma** : moniteur présent, cible, intervalle, délai, tentatives, renvoi, activation, criticité, groupe et notification.
- **Sans objet** : Authentik et Uptime Kuma hors production ; Authentik pour un service sans authentification.
- **Résultat** : conforme, écart ou indisponible, pour chaque point. Un contrôle indisponible ne vaut jamais conforme.
- **Écart ou indisponibilité** : signalement sur l'issue, notification ntfy, issue bloquée. Le Tech Lead ne corrige rien ; le contrôle est rejoué après correction.
- **Déploiement manuel** : le Tech Lead demande à l'humain de confirmer le déploiement et attend. Une renonciation explicite au déploiement est tracée, et la clôture indique que le contrôle n'a pas été fait.

La clôture exige le rapport de ce contrôle et le reprend dans son récapitulatif.

## Conséquences

### Positives

- **POS-001** : Un écart entre la configuration et le service réel est vu avant la clôture.
- **POS-002** : La comparaison faite par script est reproductible.
- **POS-003** : La clôture reste sans question à l'humain.

### Négatives

- **NEG-001** : Les identifiants Uptime Kuma permettent aussi d'écrire.
  - Mitigation : La skill `uptime-kuma-read` n'expose aucune commande d'écriture et n'émet que des événements d'une liste fermée, vérifiée par ses tests.
  - Mitigation : Le verrou est dans le code de la skill, pas dans les droits du compte.
  - Mitigation : Identifiants en variables d'environnement, jamais affichés.
- **NEG-002** : La réponse d'Authentik contient des secrets clients.
  - Mitigation : La skill `authentik-read` ne restitue que les champs comparés ; la réponse brute n'est ni affichée ni écrite.
  - Mitigation : Compte de service Authentik en lecture seule.
- **NEG-003** : L'interface Socket.IO d'Uptime Kuma peut changer à une montée de version.
  - Mitigation : L'échec de lecture rend le contrôle indisponible et bloque l'issue.
- **NEG-004** : Un déploiement manuel non confirmé laisse l'issue ouverte.
- **NEG-005** : Une panne d'un des trois services bloque la clôture d'un déploiement correct.
  - Mitigation : Rejouer le contrôle une fois le service rétabli.

## Alternatives étudiées

### ALT-001 - Lecture d'Uptime Kuma par les métriques et la clé API

La clé API ne permet aucune écriture.

**Raison du rejet** : Les intervalles, les délais et les tentatives ne sont pas lisibles.

### ALT-002 - Comparaison faite par le modèle depuis les réponses brutes

Le coordinateur interroge les trois API et compare lui-même.

**Raison du rejet** : Les secrets clients entreraient dans son contexte et le résultat varierait d'un passage à l'autre.

### ALT-003 - Contrôle ajouté dans la clôture

La clôture porte les trois vérifications et la demande de confirmation.

**Raison du rejet** : La clôture n'émet aucune sollicitation.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | Décision |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | -3 | -3 | -3 |
| CRI-003 | 2 | 0 | -2 | 0 | 0 |
| **Total** | | **0** | **-2** | **0** | **0** |

Le total égal à la référence est accepté : la comparaison de toutes les valeurs est demandée, et la perte de moindre privilège est limitée par les mitigations de NEG-001.

## Notes d'implémentation

- **IMP-001** : nouvelle fiche `post-deployment-check` : Tech Lead, exécution conditionnelle en ligne, sollicitation `explicit` réservée à la confirmation d'un déploiement manuel, produit `controle_post_deploiement`.
- **IMP-002** : script de comparaison et ses tests : entrées issues des trois skills, sortie limitée aux champs comparés.
- **IMP-003** : `kestra-deployment` rend l'état final de l'exécution, obtenu par le Spécialiste Déploiement Kestra.
- **IMP-004** : `closure` consomme le rapport ; frontière `phase5-cloture`, conducteur, scopes et README raccordés.
- **IMP-005** : skills `authentik-read` (script en `GET` seuls) et `uptime-kuma-read` (liste fermée d'événements de lecture) dans le plugin Homelab, avec liste des champs restitués et tests ; fiche du Tech Lead : skills `traefik-manager-read`, `authentik-read` et `uptime-kuma-read`, variables d'environnement d'accès, puis resynchronisation.
- **IMP-006** : entrée CHANGELOG.

## Historique des amendements

- `2026-12-29` — Preuve du contrôle : le script écrit un rapport avec l'empreinte de chaque entrée, refuse une lecture antérieure au déploiement ou vieille de plus de 15 minutes, et la clôture vérifie ce rapport.
- `2026-12-29` — Risque accepté : un rapport écrit à la main passe cette vérification.
- `2026-12-29` — NEG-002 : le jeton Authentik utilisé est en lecture seule.
- `2026-12-29` — Comparaison : le tableau ne départage pas la décision d'ALT-001 ni d'ALT-003. ALT-001 est écartée parce que toutes les valeurs doivent être comparées, ALT-003 parce que la clôture ne pose aucune question.
- `2026-12-30` — Uptime Kuma : sans identifiants, la lecture se fait sans authentification et n'émet aucun événement ; avec identifiants, la connexion est inchangée.

## Références

- **REF-001** : [ADR-0101 - Voies de la clôture et du déploiement](0101-voies-completes-closure-et-kestra-deployment.md) — complète
- **REF-002** : [ADR-0096 - Clôture sans gate](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) — complète
- **REF-003** : [ADR-0087 - Sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md) — dépend de
- **REF-004** : [ADR-0098 - Voies exclusives](0098-voies-exclusives-requires-stage-any-of.md) — dépend de
- **REF-005** : [ADR-0095 - Accord unique de lancement](0095-blocage-deploiement-valeurs-provisoires-accord-unique.md) — dépend de
- **REF-006** : [Documentation de l'API Uptime Kuma](https://github.com/louislam/uptime-kuma/wiki/API-Documentation)
