# Charte graphique du diagramme

**Source unique** du rendu du diagramme joint à la proposition d'un flux ou d'une automatisation (stages de Production qui la citent). Outil : skill `archify`, type `workflow` ([`archify.md`](../../../plugins/architecture-assistant/skills/project-defaults/references/archify.md)).

## Charte de l'éditeur de flux (thème sombre)

- Fond anthracite à points.
- Nœud : carré arrondi à icône colorée, libellé dessous, sous-libellé `opération: ressource` grisé.
- Déclencheur : bord gauche très arrondi, éclair orange.
- Entrée à encoche, sortie en pastille grise.
- Liaisons courbes grises, sorties nommées (`true` / `false`, `loop` / `done`).
- Sous-nœuds d'un agent IA, le cas échéant : ronds, reliés en pointillés, étiquetés (modèle, mémoire, outil).

## Verdict Archify (v3.0.1, vérifié)

Le schéma `workflow` est fermé : ni thème, ni forme de nœud, ni couleur personnalisés. Aucun thème dédié n'est défini : modifier le moteur reviendrait à forker la source officielle. La charte est rendue par correspondance.

| Élément de la charte | Rendu Archify |
| --- | --- |
| Thème sombre, fond à points | Rendu. `data-theme="dark"` par défaut, bascule dans le visualiseur. |
| Sous-libellé `opération: ressource` | Rendu : champ `sublabel`. |
| Nœud arrondi à icône colorée | Approché : rectangle arrondi, couleur selon `type`, icône de coin. |
| Sorties nommées | Rendu : `label` d'arête (`true`, `false`, `loop`, `done`). |
| Sous-nœuds IA en pointillés, étiquetés | Rendu : arêtes `dashed`, `role: branch`, `label` modèle / mémoire / outil. |
| Libellé sous le nœud, nœuds ronds, déclencheur arrondi à éclair, encoche et pastille, liaisons courbes | **Non rendu** : écart accepté. |

## Règles de production

1. `diagram_type: workflow`, `visual_preset: classic`, `animation: none`, `quality_profile: showcase`.
2. Une voie `flux` pour la chaîne principale. Au-delà de 6 colonnes, continuer sur une voie suivante. Une voie `ia` pour les sous-nœuds d'un agent.
3. `label` = nom du nœud dans le flux (déclencheur, condition ou action). `sublabel` = `opération: ressource`.
   - Largeur par défaut 92 px : libellé court (environ 14 caractères). Deux nœuds liés sur des colonnes adjacentes exigent 28 px de dégagement : sauter une colonne, sinon réduire la largeur (`width` ≤ 52) et raccourcir les textes. Un diagramme tient sur 6 colonnes au plus.
4. Correspondance de `type` :

   | Nœud du flux | `type` | `icon` |
   | --- | --- | --- |
   | Déclencheur | `external` | `start` |
   | Action, appel de service, application, HTTP | `backend` | défaut |
   | Logique de flux (condition, choix, boucle, fusion, attente) | `messagebus` | défaut |
   | Données (table, entité, état, mémoire) | `database` | défaut |
   | Agent IA, modèle, outil IA | `cloud` | défaut |
   | Réponse, sortie | `frontend` | défaut |

5. Chaque sortie nommée d'un nœud logique : une arête portant son nom en `label`. Chaque sous-nœud : une arête `variant: dashed`, `role: branch`, vers l'agent.
6. Nœud nouveau ou modifié : arête entrante `variant: emphasis`. Nœud supprimé : absent du diagramme, cité dans les modifications.
7. Aucun secret : un identifiant n'est cité que par son nom.
8. Livraison : `node bin/archify.mjs finalize workflow <candidat.json> <sortie.html> --quality showcase --json`, reçu `pass` sur les quatre portes. Un navigateur est requis pour `browser-check` (`ARCHIFY_CHROME`). Sans navigateur, la porte est `skipped` : le déclarer, jamais annoncer un succès.
9. Installation : source officielle `github.com/tt-a1i/archify` seulement ([`archify.md`](../../../plugins/architecture-assistant/skills/project-defaults/references/archify.md) § Garde d'authenticité).
