---
name: authentik-read
description: "Lire en lecture seule la configuration d'applications Authentik (application, provider proxy ou OAuth2, liaisons de groupe, outpost embarqué), de comptes et de groupes par l'API v3, sans jamais restituer de secret ni de valeur d'attribut. Utiliser pour vérifier ou comparer une configuration Authentik après un déploiement ; déclencheurs : Authentik, application, provider, ForwardAuth, OAuth, outpost, compte, groupe, App Password, HTTP-Basic, contrôle post-déploiement."
metadata:
  user-invocable: "false"
  author: Gsyltc
---

# Authentik — lecture seule

## Workflow

- Step 1: Vérifier que AUTHENTIK_URL et AUTHENTIK_API_TOKEN sont définies
- Step 2: Lister les slugs des applications à lire (nom en minuscules, espaces remplacés par `_`)
- Step 3: Lancer `python3 scripts/authentik_read.py <slug> [<slug> ...]`, avec `--user <nom>` et `--group <nom>` si un compte ou un groupe est à vérifier
- Step 4: Contrôler le code retour (2 : lecture impossible, rapportée telle quelle)
- Step 5: Rendre compte sans exécuter aucune écriture

## Critères de complétion

- [ ] Le script se termine avec le code 0, ou le motif du code 2 est rapporté.
- [ ] Aucun autre appel à l'API Authentik que celui du script n'a été émis.
- [ ] Ni le jeton, ni un secret, ni une valeur d'attribut n'apparaît dans le compte rendu.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Règles

- Lecture seule : le script n'émet que des `GET`. Aucun appel direct (`curl` ou autre) à l'API.
- Le jeton vient de l'environnement ; il n'est ni affiché ni passé en argument.
- Avant la mise en service, l'humain confirme que le jeton est celui d'un compte de service en lecture seule.

## Sortie

`{"apps": {"<slug>": {...}}}`, plus `users` et `groups` avec `--user` et `--group`. Objet absent : `{"found": false}`.

| Champ | Contenu |
|---|---|
| `name`, `slug`, `group`, `meta_launch_url`, `meta_publisher` | application |
| `bindings[]` | `group`, `enabled`, `negate` |
| `provider_type` | `proxy`, `oauth2` ou le modèle du provider |
| `provider` (proxy) | `external_host`, `mode`, `skip_path_regex`, `intercept_header_auth`, `basic_auth_enabled`, `basic_auth_user_attribute` et `basic_auth_password_attribute` (noms de clés) |
| `provider` (oauth2) | `redirect_uris[]`, noms des `property_mappings` |
| `in_embedded_outpost` | proxy seulement |
| `users.<nom>` | `type`, `is_active`, `groups` (directs), `attribute_names`, `app_passwords` (identifiants) |
| `groups.<nom>` | `attribute_names` |

Le jeton ne voit que ce que ses droits autorisent : `found: false` ou `app_passwords: []` peut venir d'un droit manquant. Ne pas conclure à l'absence sans avoir confirmé les droits.
