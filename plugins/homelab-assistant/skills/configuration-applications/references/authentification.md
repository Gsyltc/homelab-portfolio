# Authentification d'une stack

Fichier de référence de la skill `configuration-applications`. Il regroupe tous les aspects liés à l'authentification d'une stack : déduction du type d'authentification depuis le docker compose (middlewares Traefik et variables d'environnement), indices concrets, exemples, cas limites, et correspondance avec les sections du template ([references/template-stack.md](references/template-stack.md)).

**Règle transversale** : en cas de doute ou d'ambiguïté, poser la question à l'humain — ne jamais inventer une valeur ni choisir arbitrairement.

## Type d'authentification : règle de décision

Règle de décision : examiner, pour chaque service exposé, ses labels Traefik et ses variables d'environnement / fichiers de configuration dans le docker compose, puis trancher entre les cas du tableau.

Indices concrets permettant de trancher :

| Cas | Middleware(s) du Homelab | Indices dans le docker compose |
|---|---|---|
| **Pas d'authentification** | `securedNoAuth`, `securedNoSSO` | Aucun middleware d'authentification sur le routeur Traefik du service, et aucune trace OAuth / ForwardAuth dans les variables d'environnement ou fichiers de config montés. Seuls des labels Traefik « standards » sont présents (`rule`, `entrypoints`, `tls.certresolver`, `service.port`). |
| **Authentification locale** | `securedLocalAuth` | L'application s'authentifie elle-même, sans Authentik. Route en place lue en lecture seule, ou label du compose. Aucune section Authentik ; écrire `authentik_mandatory = false`. |
| **ForwardAuth** | `securedWithForwardAuth` | Un middleware `forwardAuth` est appliqué au routeur du service. Deux formes possibles : référence à un middleware Authentik existant (`traefik.http.routers.<r>.middlewares=<app>-outpost@authentik` ou `authentik@file`), ou définition locale (`traefik.http.middlewares.<m>.forwardauth.address=http://…/outpost.goauthentik.io/…`). Souvent accompagné d'un routeur dédié à l'outpost : `traefik.http.routers.<r>-outpost.rule=Path(`/outpost.goauthentik.io/`)`. → renseigner `forwardauth[]` (et `skip_path_regex[]` si nécessaire). |
| **SAML** | *(retiré — non supporté, voir ADR-0020)* | SAML et LDAP ne sont plus pris en charge par le workflow ni ce template ; une stack requérant SAML est remontée à l'humain (réintégration tracée dans l'ADR-0020). |
| **OAuth** | `securedWithOIDC` | Pas de middleware `forwardAuth` ; l'application est cliente OAuth2/OIDC : variables contenant `OAUTH` ou `OIDC` (`OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OIDC_ISSUER`…), URI de callback de type `/oauth2/callback` ou `/authorization-code/callback`, URLs Authentik de la forme `/application/o/<slug>/authorize` ou `/token`. → renseigner `oauth[]`, `allowed_redirect_uris[][]`. |

La colonne « Middleware(s) du Homelab » donne la correspondance officielle entre les middlewares nommés du provider fichier (`<nom>@file`) et le type d'authentification : c'est l'indice prioritaire dès qu'un middleware de cette liste est référencé sur le routeur du service.

**Exposition sans Authentik** : un service exposé (`cloudflare_dns_nb` > 0) exige une authentification locale et `authentik_mandatory = false`, validés par l'humain. Avec `securedNoAuth` ou `securedNoSSO` et sans authentification propre : `cloudflare_dns_nb = 0`.

Exemple ForwardAuth :

```yaml
labels:
  - "traefik.http.routers.portainer.rule=Host(`portainer.mondomaine.tld`)"
  - "traefik.http.routers.portainer.middlewares=portainer-outpost@authentik"
```

Exemple OAuth :

```yaml
environment:
  - OAUTH_CLIENT_ID=xxxxxxxx
  - OAUTH_REDIRECT_URI=https://grafana.mondomaine.tld/oauth2/callback
```

Cas limites :

- Service non exposé par Traefik (aucun label Traefik) : il n'a pas d'intégration Authentik → aucune intégration Authentik ; « Authentification locale » si l'application possède son propre login, sinon « Pas d'authentification ». Un login interne (un login applicatif natif n'est pas une intégration Authentik et ne remplit aucune section OAuth/ForwardAuth).
- Middleware référencé mais défini hors du compose (provider fichier ou dynamique) : se baser sur la colonne « Middleware(s) du Homelab » de la table ci-dessus ; si le nom n'y figure pas et que sa nature reste incertaine → demander à l'humain.
- Un même service présentant à la fois un middleware `forwardAuth` ET des variables OAuth : ambiguïté → demander à l'humain.
- Stack multi-services avec des modes différents : classer chaque service indépendamment ; un service n'apparaît que dans la section du template correspondant à son propre mode.

## Correspondance avec le template

Un service n'apparaît que dans la section du template correspondant à son propre mode. Une section dont le tableau est vide n'est jamais écrite dans le fichier de sortie (blocs non vides uniquement — voir [references/template-stack.md](references/template-stack.md)) :

| Cas | Section / variables du template à remplir |
|---|---|
| **Pas d'authentification** | Aucune section Authentik pour ce service. Si aucun service de la stack n'utilise Authentik : aucune section Authentik du tout (ni commune, ni OAuth/ForwardAuth). |
| **Authentification locale** | Aucune section Authentik ; `authentik_mandatory = false`. |
| **ForwardAuth** | « Authentik - ForwardAuth » : `forwardauth[]` (+ `skip_path_regex[]` si nécessaire). |
| **OAuth** | « Authentik - OAuth » : `oauth[]`, `allowed_redirect_uris[][]`, plus les scalaires `oauth_email_verified` et `oauth_additionnal_mapping`. |

La section « Authentik - configuration commune » (`main_group`, `publisher[]`) accompagne toute utilisation de l'un des deux modes Authentik.

> **SAML / LDAP non supportés.** Ces types d'authentification ont été retirés du workflow et de ce template (voir ADR-0020). Un service requérant SAML ou LDAP est remonté à l'humain ; leur réintégration (bloc `saml[]`/`saml_description[]`/`acs_url[]`, middleware `@file` dédié, playbook Authentik) fera l'objet des actions tracées dans l'ADR-0020.
