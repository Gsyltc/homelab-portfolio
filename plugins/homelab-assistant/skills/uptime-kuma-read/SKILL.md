---
name: uptime-kuma-read
description: "Lire en lecture seule les moniteurs Uptime Kuma (cible, intervalles, tentatives, tags, groupe, notifications) par Socket.IO, verrouillée sur le seul événement de connexion. Utiliser pour vérifier ou comparer la supervision d'un service après un déploiement ; déclencheurs : Uptime Kuma, healthcheck, moniteur, supervision, contrôle post-déploiement."
metadata:
  user-invocable: "false"
  author: Gsyltc
---

# Uptime Kuma — lecture seule

## Workflow

- Step 1: Vérifier que UPTIME_KUMA_URL est définie ; identifiants seulement si Kuma exige une authentification
- Step 2: Lister les noms des moniteurs à lire
- Step 3: Lancer `python3 scripts/uptime_kuma_read.py <nom> [<nom> ...]`
- Step 4: Contrôler le code retour (2 : lecture impossible, rapportée telle quelle)
- Step 5: Rendre compte sans exécuter aucune écriture

## Critères de complétion

- [ ] Le script se termine avec le code 0, ou le motif du code 2 est rapporté.
- [ ] Aucune autre connexion à Uptime Kuma que celle du script n'a été ouverte.
- [ ] Ni le mot de passe ni un jeton n'apparaît dans le compte rendu.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Authentification

| `UPTIME_KUMA_USERNAME` et `UPTIME_KUMA_PASSWORD` | Comportement |
|---|---|
| tous deux définis | connexion par l'événement `login` |
| tous deux absents ou vides | authentification désactivée dans Kuma : aucun événement émis |
| un seul défini | refus (code 2), la variable manquante est nommée |

## Verrou de lecture seule

- Uptime Kuma n'a pas de compte en lecture seule : le verrou est dans le script.
- Seul l'événement `login` peut être émis (`READ_EVENTS`), et aucun sans authentification ; les moniteurs arrivent d'eux-mêmes.
- Ne jamais élargir la liste, ni utiliser ces identifiants avec un autre client.
- Le compte ne doit pas exiger de double authentification.

## Sortie

`{"monitors": [...]}` : `name`, `type`, `url`, `hostname`, `port`, `interval`, `retryInterval`,
`resendInterval`, `maxretries`, `timeout`, `active`, `group`, `tags[]`, noms des `notifications`.
Un moniteur absent ne figure pas dans la liste.
