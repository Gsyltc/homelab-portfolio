---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Spécialiste Déploiement Kestra, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-30"
supersedes: "0044"
superseded_by: ""
---

# homelab : mise à jour de version manuelle sous Proxmox et clé de version écrite seulement si le déploiement est possible

## Status

Accepted

## Date de création

2026-12-30

## Contexte

- **Problème** : pour un service Proxmox, le flux Kestra applique un module qui ne met pas le service à jour ; un lancement peut réussir sans rien changer.
- **Problème** : la clé de version est écrite avant la vérification de l'accès Kestra et reste à la nouvelle valeur si le déploiement est abandonné.
- **Technique** : `terraform/services` gère Authentik, Uptime Kuma et Cloudflare, et n'installe aucune version.
- **Technique** : pour une stack Swarm, le déploiement lit la clé de version dans Vault.
- **Métier** : la clé de version doit indiquer la version réellement installée.
- **Tension** : écrire avant de déployer ⇄ ne pas annoncer une version absente.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | La clé de version reflète la version installée | 3 |
| CRI-002 | Aucun déploiement réussi sans effet | 3 |
| CRI-003 | Pas de nouveau mécanisme de déploiement à construire | 2 |

## Décision

**Proxmox** : la mise à jour est manuelle.

- Aucun flux Kestra n'est lancé.
- L'humain met le service à jour puis le confirme ; le contrôle post-déploiement suit.
- La clé de version est écrite après cette confirmation, avec l'autorisation donnée à la validation.

**Swarm** : la clé de version n'est écrite que si le déploiement est possible.

- L'accès Kestra est vérifié avant l'écriture.
- Accès indisponible : rien n'est écrit et l'issue est bloquée. L'humain rétablit l'accès, ou annonce un déploiement manuel, et la clé est alors écrite.
- Abandon écrit du déploiement : l'ancien numéro, relevé à l'analyse, est remis avant la clôture, sauf si la clé a changé depuis l'écriture.
- Échec d'exécution : la nouvelle valeur reste, pour relancer.

L'exception d'écriture Vault reste limitée aux clés de version. Elle remplace, dans ADR-0044, le déploiement Kestra des services Proxmox.

## Conséquences

### Positives

- **POS-001** : Aucun service Proxmox n'est annoncé mis à jour sans intervention réelle.
- **POS-002** : Un accès Kestra indisponible ne laisse plus Vault en avance sur le service.

### Négatives

- **NEG-001** : La mise à jour d'un service Proxmox demande une action humaine.
  - Mitigation : Concevoir un déploiement automatisé dans une décision ultérieure.
- **NEG-002** : La restauration ajoute une écriture Vault.
  - Mitigation : Mêmes garde-fous que l'écriture initiale : clés de version seules, relecture, aucune valeur dans les traces.
- **NEG-003** : La version d'un service Proxmox repose sur la parole de l'humain.

## Alternatives étudiées

### ALT-001 - Conserver le parcours actuel

Proxmox et Swarm suivent le flux Kestra.

**Raison du rejet** : Le flux ne met pas à jour les services Proxmox.

### ALT-002 - Automatiser Proxmox par Ansible

Un playbook met le service à jour.

**Raison du rejet** : Le rôle existant ne couvre que les conteneurs LXC et le mécanisme reste à concevoir.

### ALT-003 - Ne plus écrire la clé pour Proxmox

Le parcours Proxmox ne touche pas à Vault.

**Raison du rejet** : L'analyse suivante lirait une version actuelle périmée.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | Décision |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | -3 | +3 |
| CRI-002 | 3 | 0 | +3 | +3 | +3 |
| CRI-003 | 2 | 0 | -2 | 0 | 0 |
| **Total** | | **0** | **+4** | **0** | **+6** |

## Notes d'implémentation

- **IMP-001** : `version-update-approval` et `version-update-application` distinguent Proxmox et Swarm ; vérification d'accès Kestra avant écriture.
- **IMP-002** : `kestra-deployment` non exécuté pour Proxmox sur ce parcours ; `post-deployment-check` recueille la confirmation.
- **IMP-003** : écriture après confirmation pour Proxmox et restauration sur abandon pour Swarm, hors du contrôle en lecture seule.
- **IMP-004** : `closure`, frontière `phase5-cloture`, fiche du scope, tests et entrée CHANGELOG.
- **IMP-005** : entrée datée dans l'historique des amendements d'ADR-0044, qui nomme la partie remplacée.

## Références

- **REF-001** : [ADR-0044 - Parcours de mise à jour de version](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) — remplace
- **REF-002** : [ADR-0164 - Contrôle après déploiement](0164-homelab-controle-en-lecture-seule-apres-le-deploiement-d-un-service.md) — complète
- **REF-003** : [ADR-0093 - Approbation et application scindées](0093-parcours-version-approbation-et-application-scindees.md) — dépend de
- **REF-004** : [ADR-0101 - Voies de la clôture et du déploiement](0101-voies-completes-closure-et-kestra-deployment.md) — dépend de
- **REF-005** : [ADR-0111 - Clé de version](0111-version-image-placeholder-et-ecriture-cle-version.md) — dépend de
