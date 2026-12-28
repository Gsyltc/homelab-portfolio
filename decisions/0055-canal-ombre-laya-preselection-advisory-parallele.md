---
auteurs: Mika (agent), sur demande de Sylvain Goubaud
parties_prenantes: Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-11-21"
supersedes: ""
superseded_by: "0060-preselection-laya-authentification-obligatoire.md"
---

# Canal ombre Laya — pré-sélection advisory parallèle de l'authentification

## Status

Superseded

## Date de création

2026-11-21

## Contexte

La règle active de sélection d'authentification est RULE-GL-011 (`oidc → forwardauth → local`, doute → humain), résultat de l'ADR-0024 qui a retiré `saml` et `ldap` tant que les briques aval (middleware Traefik `@file`, template Terraform, playbook Authentik) ne sont pas ré-implémentées. L'expérience HOM-325 propose une règle différente, dite v5 : `oidc → saml → ldap → local`, `forwardauth` si l'auth locale est désactivable, `forwardauth` par défaut. Un test réel sur la documentation Actual Budget (HOM-324) donne `oidc` sur trois variantes, en accord avec la proposition D5 du Tech Lead, mais cette vérité terrain n'est pas encore validée par le gate.

Il s'agit de mesurer cette règle dans le workflow réel sans toucher au chemin actif : la règle v5 sélectionne des types (`saml`, `ldap`) que l'ADR-0024 interdit encore en production.

## Critères de décision

Non consigné à la rédaction.

## Décision

1. **Nouveau stage de Phase 0** `auth-preselection-shadow`, enregistré dans `homelab/common/conductor.md`. Il s'exécute **en parallèle** de `auth-preselection`, avec les mêmes entrées (`detection_stack_existante_vs_nouvelle`, `lien_documentation_officielle`) et la même dépendance `deployment-target-preselection` — donc sans créer de chaîne sérielle.
2. **Canal advisory** : il produit `auth_type_preselectionne_shadow` avec `livrable: false`, consigné dans un commentaire d'issue séparé préfixé `[CANAL OMBRE — ADVISORY]`, avec le verdict de comparaison Keep / Modify / Redo. Aucune écriture dans `auth_type_preselectionne`, `preselection.json` ou `.a-valider/`.
3. **Aucun effet de bord** : `sensors: []`, `human_gate: none`, aucun message A2A, aucun sensor, aucun gate, aucune modification des fiches actives à l'exécution. Le défaut est `humain` / `review` si Laya est indisponible ou s'abstient sur la question décisive.
4. **Implémentation additive** : contrats, schémas et documentation sous `homelab/` ; scripts sous `homelab/scripts/decisions/` ; aucun fichier existant du workflow n'est réécrit, seules des mentions d'enregistrement sont ajoutées au conducteur.
5. **Promotion exclue** : la règle v5 n'est pas adoptée. La réintroduire exigerait un nouvel ADR, les actions de l'ADR-0024 pour SAML/LDAP, un contrôle sécurité et un gate humain dédié.

## Conséquences

### Positives

- **POS-001** : la règle expérimentale est mesurée dans les conditions réelles du workflow (même documentation, même phase), avec une piste d'audit séparée et aucune ambiguïté sur la décision active.
- **POS-002** : **Invariant préservé** : RULE-GL-011, les garde-fous SEC-1 et l'ADR-0024 restent la source de vérité ; aucun choix d'auth implicite n'est introduit dans le chemin actif.

### Négatives

- **NEG-001** : deux pré-sélections d'authentification coexistent sur l'issue pendant la phase de test ; le Tech Lead doit les présenter comme telles et ne jamais proposer la valeur ombre au gate humain.

## Alternatives étudiées

Sans Object

Non consigné à la rédaction.

## Notes d'implémentation

Non consigné à la rédaction.

## Historique des amendements

- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `Status` réduit à sa valeur, note d'origine déplacée ci-dessous ; conséquences réparties en `Positives` et `Négatives` avec des puces codées, texte inchangé ; rubriques « Critères de décision », « Alternatives étudiées », « Notes d'implémentation », « Références » ajoutées avec la mention « Non consigné à la rédaction ».

  > Statut **Accepted** : demande explicite sur HOM-325 (commentaire du 2026-11-21, « Intègre ce mécanisme dans le workflow (stage, etc. en parallèle de l'existant) »). Cette décision **n'approuve ni la promotion de la règle v5, ni la modification de la règle active** de sélection d'authentification. Aucun secret, aucun sensor bloquant, aucune surface de déploiement.

## Références

Non consigné à la rédaction.
