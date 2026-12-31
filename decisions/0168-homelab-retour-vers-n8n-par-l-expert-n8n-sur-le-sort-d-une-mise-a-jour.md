---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Expert n8n, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-30"
supersedes: ""
superseded_by: ""
---

# homelab : retour vers n8n par l'Expert n8n sur le sort d'une mise à jour de version

## Status

Accepted

## Date de création

2026-12-30

## Contexte

- **Problème** : n8n détecte une nouvelle version et crée la demande, mais n'apprend jamais si elle a été refusée, appliquée ou a échoué.
- **Technique** : le flux « FLOW - Confirmation de mise à jour de Service » a un déclencheur webhook qui reçoit `service` et `version`.
- **Technique** : sa version publiée traite tout appel comme une mise à jour terminée.
- **Technique** : son brouillon prend en compte `statut`, mais il n'est pas publié ; un `statut` inconnu s'y arrête sans alerte et l'exécution ne rend aucun résultat à l'appelant.
- **Technique** : le serveur MCP de n8n exécute la version publiée d'un flux à webhook, avec un corps de requête.
- **Organisation / humain** : seul l'Expert n8n accède à n8n ; le coordinateur n'y agit pas.
- **Organisation / humain** : les appels MCP en écriture ou en exécution sont réservés à l'application d'une demande n8n autorisée.
- **Métier** : le message de mise à jour doit refléter le sort réel de la demande.
- **Tension** : ouvrir une exécution n8n hors d'une demande n8n ⇄ garder cet accès strictement borné.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | L'information envoyée correspond au sort réel | 3 |
| CRI-002 | L'accès à n8n reste chez l'Expert n8n | 3 |
| CRI-003 | Aucun nouveau secret à distribuer | 2 |

## Décision

Au moment où le sort est connu, le Tech Lead demande à l'Expert n8n d'exécuter le flux par MCP, sur sa version publiée, avec `service`, la `version` visée et `statut`.

| Situation | `statut` | Moment |
| --- | --- | --- |
| Refus de la mise à jour par l'humain | `refusée` | `version-update-approval` |
| Contrôle post-déploiement conforme | `terminée` | `post-deployment-check` |
| Exécution Kestra en échec ou interrompue, ou contrôle en écart ou indisponible | `échec` | `post-deployment-check` |
| Abandon écrit du déploiement | `refusée` | `post-deployment-check` |

- **Aucune exécution** : absence de réponse, analyse bloquée, reroutage vers `security-patch`, refus du seul lancement Kestra.
- **Exception bornée** : ce flux seul, ces trois champs seuls ; aucune lecture de contenu au-delà du résultat de l'exécution, aucune modification ni publication.
- **Autorisation** : le message qui demande la validation annonce ces exécutions et l'effet d'un refus côté n8n ; la réponse de l'humain vaut autorisation.
- **Échec** : une exécution impossible ou en erreur est signalée sur l'issue et ne change pas le résultat de la mise à jour.
- **Flux adapté** avant la mise en service :
  - publication de la prise en compte de `statut` ;
  - `statut` inconnu : alerte, sans écriture ;
  - résultat de sortie indiquant le traitement fait : terminée, refusée, échec, ligne introuvable ou statut inconnu ;
  - déclencheur webhook conservé, avec son authentification : l'exécution par MCP l'utilise.

## Conséquences

### Positives

- **POS-001** : n8n classe le message selon le sort réel de la mise à jour.
- **POS-002** : L'accès existant de l'Expert n8n suffit, sans adresse ni secret de webhook à configurer.
- **POS-003** : Le résultat de l'exécution est vérifiable par MCP.

### Négatives

- **NEG-001** : Avec le flux publié à ce jour, un `refusée` classerait le message « Mise à jour terminée ».
  - Mitigation : Mettre en service après l'adaptation et la publication du flux.
- **NEG-002** : Une exécution MCP devient possible hors d'une demande n8n.
  - Mitigation : Limiter l'exception à un flux, trois champs et les situations listées.
- **NEG-003** : Chaque retour demande une délégation de plus.
- **NEG-004** : Une demande qui n'est pas issue de n8n produit une exécution sans ligne correspondante.
- **NEG-005** : `terminée` ne prouve pas la version installée, que le contrôle post-déploiement ne lit pas.

## Alternatives étudiées

### ALT-001 - Requête au webhook par le coordinateur

Le coordinateur envoie une requête HTTP au webhook.

**Raison du rejet** : L'humain a remplacé ce choix par l'exécution MCP, qui évite de distribuer l'adresse et l'authentification du webhook.

### ALT-002 - Exécution unique à la validation

Une seule exécution suit la réponse de l'humain.

**Raison du rejet** : Le flux annoncerait une mise à jour avant son déploiement et n'apprendrait jamais un échec.

| Critère | Poids | Référence (ALT-001) | ALT-002 | Décision |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | -3 | 0 |
| CRI-002 | 3 | 0 | +3 | +3 |
| CRI-003 | 2 | 0 | +2 | +2 |
| **Total** | | **0** | **+2** | **+5** |

## Notes d'implémentation

- **IMP-001** : appels de la mission ajoutés à `version-update-approval` et `post-deployment-check`, avec l'agent d'appui Expert n8n.
- **IMP-002** : exception écrite dans le conducteur, la fiche de l'Expert n8n et la fiche du Tech Lead.
- **IMP-003** : exécution en mode `production` sur le déclencheur webhook, puis lecture de son état.
- **IMP-004** : fiche du scope et entrée CHANGELOG.
- **IMP-005** : adaptation du flux dans n8n, sur autorisation humaine : brouillon existant, sortie « statut inconnu », résultat de sortie, puis publication.
- **IMP-006** : avant la mise en service, vérifier qu'une exécution par MCP passe avec l'authentification du webhook, et qu'un résultat de sortie est lisible.

## Références

- **REF-001** : [ADR-0164 - Contrôle après déploiement](0164-homelab-controle-en-lecture-seule-apres-le-deploiement-d-un-service.md) — complète
- **REF-002** : [ADR-0094 - Accord de lancement distinct](0094-gate-leger-version-et-accord-de-lancement-distinct.md) — complète
- **REF-003** : [ADR-0101 - Voies de la clôture et du déploiement](0101-voies-completes-closure-et-kestra-deployment.md) — dépend de
- **REF-004** : [Outils du serveur MCP n8n](https://docs.n8n.io/connect/connect-to-n8n-mcp-server/mcp-server-tools-reference)

## Historique des amendements

- **2026-12-31** : précision sur l'exception bornée. Avant d'exécuter le flux, l'Expert n8n lit son identifiant et le nom de son déclencheur webhook. Cette identification s'ajoute à la lecture du résultat de l'exécution.
- **2026-12-31** : remplacement partiel par [ADR-0170](0170-homelab-retour-vers-n8n-sur-refus-pendant-le-blocage-de-l-analyse-d-impact.md). Deux parties changent : « analyse bloquée » ne figure plus parmi les cas sans exécution pour un refus écrit pendant un blocage sur enjeu, et l'autorisation peut venir de la réponse à l'annonce du blocage.
