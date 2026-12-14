# Règles — couche `stack` : `overlook`

Règles rattachées à la stack `overlook`. Chargé au démarrage, uniquement pour la **stack courante**. Précédence : sous `global`, au-dessus de `phase` et `scope`.

## Sécurité / Hardening

- **RULE-ST-001** — Dans un compose Docker Swarm, ne pas déclarer `security_opt: no-new-privileges` : Swarm l'ignore dans `docker stack deploy`, la déclaration donne une fausse impression de durcissement.
  - _portée_ : stack `overlook` · _origine_ : HOM-478 · _ajoutée le_ : 2026-12-14
