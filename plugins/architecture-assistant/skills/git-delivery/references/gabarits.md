# Gabarits : commit et PR/MR

## Message de commit

```
<type>(<portée>): <résumé à l'impératif, 72 caractères au plus> (<ID-issue>)
```

- `type` : `feat`, `fix`, `docs`, `chore`, `refactor`, `test`.
- `portée` : la stack, le composant ou le dossier concerné (ex. `overlook`).
- Un seul commit par livraison, sauf demande contraire.
- Corps facultatif : le pourquoi, jamais la liste des fichiers (`git show --stat` la donne).

## Titre de PR/MR

Le message de commit sans l'identifiant d'issue si le titre reste clair, sinon avec.

## Description de PR/MR

```md
## Objet
<une à trois phrases : ce qui est livré et pourquoi>

## Fichiers
- `<chemin>` : <nature>

## Vérification
- <contrôles faits : sensors, tests, `sha256` identiques à la version validée>

## Hors périmètre
- <ce qui n'est pas inclus, actions humaines restantes>
```

Aucun secret, aucune valeur sensible (domaine, jeton, mot de passe) dans le message ni la description.
