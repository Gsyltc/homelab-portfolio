---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Déploiement Kestra
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: "0058-blocage-deploiement-valeurs-provisoires.md"
superseded_by: ""
---

# Blocage du déploiement sur valeurs provisoires, accord unique de lancement

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `kestra-deployment` recueille deux accords successifs après le même contrôle des valeurs : confirmation que les valeurs sont ajustées, puis approbation du lancement. L'accès au flux Kestra n'est vérifié qu'après ces accords.
- **Technique** : l'humain est sollicité deux fois sur le même état, puis apprend que Kestra est injoignable.
- **Technique** : l'[ADR-0058](0058-blocage-deploiement-valeurs-provisoires.md) porte le blocage sur valeurs provisoires et impose ces deux actes distincts. L'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) et l'[ADR-0094](0094-gate-leger-version-et-accord-de-lancement-distinct.md) renvoient la forme de l'accord à une décision distincte.
- **Technique** : le contrôle sans émission de valeur relève de l'[ADR-0059](0059-controle-valeurs-vault-sans-emission.md), inchangée.
- **Métier** : aucun lancement sans approbation humaine postérieure à un contrôle conforme (RULE-PH-003). Une valeur provisoire démarre puis échoue, ou expose un service dégradé.
- **Tension** : une seule sollicitation humaine ⇄ « ne jamais déployer une valeur non réelle ».

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun lancement sans approbation postérieure à un contrôle conforme, rejoué avant l'appel | must (3) |
| CRI-002 | Aucune valeur de clé émise dans un message de blocage | must (3) |
| CRI-003 | L'humain n'est sollicité que si le lancement est techniquement possible | should (2) |
| CRI-004 | Peu de sollicitations humaines sur le même état | should (2) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

Le déploiement d'une stack est refusé tant qu'une clé Vault n'a pas de valeur réelle. `kestra-deployment` recueille un seul accord humain, après le contrôle et la vérification de l'accès Kestra. Cette décision remplace l'ADR-0058.

1. **Ordre** : contrôle des valeurs, vérification de l'accès Kestra, accord unique, rejeu du contrôle, lancement.
2. **Contrôle bloquant** : avant l'appel au flux, pour chaque clé attendue : valeur présente, non vide, différente de `-`, sans `to_change` (casse ignorée). Échec : aucun lancement, seuls les **noms** des clés en cause sont affichés.
3. **Accès Kestra** : vérifié par le Spécialiste Déploiement Kestra avant toute sollicitation. Injoignable : aucun accord demandé, aucun lancement, signalement à l'humain.
4. **Accord unique** : message humain postérieur au contrôle conforme, qui couvre la confirmation des valeurs et l'approbation du lancement. Il montre les clés par nom, catégorie et état, jamais une valeur, et l'environnement visé. « Non » ou absence de réponse : aucun lancement.
5. **Rejeu** : jamais de réutilisation d'un contrôle antérieur. La `metadata.version` KV v2 des deux chemins est relevée au contrôle conforme. Après l'accord, le contrôle est rejoué et les versions relues. Tout écart annule l'accord ; retour au contrôle, puis nouvel accord. Les versions sont relues une dernière fois juste avant l'appel.
6. **Garde-fous** : l'intention de déployer (gate final ou gate léger) ne vaut jamais accord. La parole d'un agent n'autorise jamais.
7. **Clôture** : le même contrôle s'applique à la fermeture, en trace ; un écart est signalé par le nom de la clé.

Justification : le contrôle, la version Vault relue et le rejeu portent la garantie. Le second accord ne protège rien de plus et sollicite l'humain deux fois sur le même état.

## Conséquences

### Positives

- **POS-001** : aucun déploiement avec une valeur provisoire ; le blocage apparaît avant l'appel au flux.
- **POS-002** : les valeurs ne sortent jamais du message de blocage.
- **POS-003** : une seule sollicitation humaine avant le lancement, au lieu de deux.
- **POS-004** : l'humain n'est jamais sollicité quand Kestra est injoignable.

### Négatives

- **NEG-001** : un seul « oui » couvre valeurs et lancement ; la distinction disparaît du dialogue. *Mitigation* : le message nomme les deux engagements et liste clés et environnement.
- **NEG-002** : une lecture Vault supplémentaire avant chaque lancement, et un nouvel accord si une valeur change entre contrôle et lancement.
- **NEG-003** : l'accès Kestra est vérifié même si l'humain refuse ensuite. *Mitigation* : vérification en lecture seule, sans effet sur Kestra.

## Alternatives étudiées

### ALT-001 - Conserver deux accords successifs

Confirmation des valeurs, puis approbation du lancement, accès Kestra vérifié après.

**Raison du rejet** : deux sollicitations sur le même état, et l'humain apprend l'indisponibilité de Kestra après avoir approuvé.

### ALT-002 - Accord unique sans rejeu du contrôle

L'accord unique déclenche le lancement directement après le contrôle initial.

**Raison du rejet** : une valeur ou une version Vault modifiée entre l'accord et l'appel passerait inaperçue.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | −3 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 2 | 0 | −2 | 0 |
| CRI-005 | 1 | 0 | +1 | +1 |
| **Total** | | **0** | **−3** | **−2** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : `kestra-deployment` : `outputs`, Objectif, Steps. Nouvel ordre : contrôle (Step 2), accès Kestra (Step 3), accord unique (Step 4), rejeu et relecture des versions (Step 5), lancement (Step 6). Renvois des fiches `human-granular-validation`, `version-update-application`, `closure`, `vault-keys-write` alignés.
- **IMP-002** : `rules/phases/deploiement.md` (RULE-PH-003) : approbation humaine unique, postérieure au contrôle, distincte de l'intention de déployer. Scope `service-version-update` aligné.
- **IMP-003** : l'ADR-0058 passe en `Superseded`. Les renvois du sensor `vault-placeholder-absent`, de `required-parameters` et de RULE-PH-003 pointent vers cette ADR. Consigner la livraison au `CHANGELOG.md`.
- **IMP-004** : `stage_lint.py --workflow homelab --strict` et tests sans écart ; rechercher « deux actes humains distincts » et « faire autoriser le déploiement ».

## Historique des amendements

- 2026-12-13 : le contrôle des valeurs lit `parametres.json`, conservé jusqu'à `closure`, et les références Vault du compose déposé (`docker/stacks/<domaine>/<stack>.yml`), le répertoire de relecture ne contenant plus le compose ([ADR-0100](0100-cycle-de-vie-repertoire-de-relecture-parametres-conserve.md)).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `Status` réduit à sa valeur, note d'origine déplacée ci-dessous.

  > Statut **Accepted** : acceptation du 2026-12-13 (`accepte_par`). Remplace l'[ADR-0058](0058-blocage-deploiement-valeurs-provisoires.md) : le blocage sur valeurs provisoires est repris, les deux accords successifs sont remplacés par un accord unique.

## Références

- **REF-001** : [ADR-0058 - Blocage du déploiement tant que des valeurs provisoires subsistent](0058-blocage-deploiement-valeurs-provisoires.md)
- **REF-002** : [ADR-0059 - Contrôle des valeurs Vault sans émission](0059-controle-valeurs-vault-sans-emission.md)
- **REF-003** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-004** : [ADR-0094 - Gate léger du parcours version et accord de lancement distinct](0094-gate-leger-version-et-accord-de-lancement-distinct.md)
