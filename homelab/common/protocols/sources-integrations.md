# Sources et intégrations : champs requis et risques connus

**Source unique** de la règle appliquée au Cadrage quand la stack lit ou appelle une source externe (supervision, onduleur, médiathèque, orchestrateur, domotique, fournisseur d'identité…). Objectif : une seule question par source, le risque connu signalé dès le choix.

## Déclencheur

- Source ou intégration retenue : citée dans la demande, dans `scope_confirme`, ou ajoutée par l'humain à une réponse du Cadrage.
- Aucune source retenue : règle sans objet.

## Règle

1. **Lister tous les champs requis, une seule fois.**
   - Lire la documentation officielle de chaque source (jamais de mémoire).
   - Champs usuels : hôte ou URL, port, identifiant de la ressource ciblée (nom, instance, compte), mode d'authentification, jeton ou clé et sa portée.
   - Un champ que la documentation ne permet pas de déterminer : `À fournir : <nom exact du champ>`, jamais une valeur devinée ([`conductor.md`](../conductor.md), « Élément dépendant d'une valeur manquante »).
2. **Poser toutes les questions en un seul message.**
   - Bloc « Sources et intégrations » du message de Cadrage ([`required-parameters-collection`](../stages/cadrage/required-parameters-collection.md)), après les lignes de [`preselection`](../stages/cadrage/preselection.md).
   - Une ligne par source : champs requis, valeur proposée et sa source (ou `À fournir`), risque connu.
   - Source ajoutée par un `Corriger` : même règle, dans la réponse à ce `Corriger`.
3. **Signaler le risque connu au choix de la source.**
   - Portée du jeton : proposer la portée minimale (lecture seule quand la source l'offre) ; si elle ne la limite pas, le dire.
   - Accès réseau : réseaux à joindre, intermédiaire d'accès (socket proxy : n'ouvrir que les points d'accès requis).
   - Format : `Risque : <fait>. Mesure proposée : <mesure>.` Aucun risque documenté : `Aucun risque connu dans la documentation`, jamais un risque inventé.
4. **Consigner sans valeur.**
   - Chaque champ non public devient une entrée de la liste Vault ([`preselection`](../stages/cadrage/preselection.md) Step 6) : jeton ou clé dans `secrets`, hôte ou URL dans `variables`.
   - La portée ou la mesure retenue va dans `besoin`.
   - Aucune valeur dans `preselection.json`, `parametres.json` ni le message.
