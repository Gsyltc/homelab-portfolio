# Groupes Authentik

Fichier de référence de la skill `configuration-applications`. Il liste les groupes de sécurité Authentik utilisables pour `main_group` et pour le groupe additionnel d'une application OAuth.

## Utilisation

- `main_group` est un scalaire `string` : le groupe de sécurité principal de la stack, choisi **strictement** dans ce tableau.
- Une application OAuth peut recevoir un groupe additionnel (`oauth_additionnal_mapping`), toujours **différent** de `main_group`. Il est facultatif.
- Un groupe plus large que nécessaire élargit l'accès à l'application : en cas de doute, demander à l'humain.

## Groupes disponibles

| Groupe | Usage |
|---|---|
| `Canada` | Applications pour les utilisateurs standard. |
| `Développeurs` | Applications de développement. |
| `Gestion Gaston` | Applications administratives ou techniques. |
