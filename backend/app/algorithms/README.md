# Méthodes et limites expérimentales

Les trois méthodes sont implémentées dans engine.py. Les contributions du projet sont des adaptations et comparaisons expérimentales. Aucune priorité scientifique n’est revendiquée.

## Construction

Kruskal trie par coût, puis par paire d’identifiants. Une structure d’ensembles disjoints écarte les cycles. Pour un arbre fixé, la perte d’une arête crée deux composantes. Un câble de secours les reconnecte exactement quand son chemin dans l’arbre contient cette arête. Les chemins sont codés en masques binaires, obtenus par XOR des chemins depuis la racine. On maximise le nombre de bits de leur union sous budget. Chaque panne simple de l’arbre a le même poids. Le résultat ne mesure ni la disponibilité réelle ni les pannes multiples.

À chaque achat, recalculer le nombre de nouvelles arêtes protégées. Comparer prix croissant, gain marginal maximal et gain par DH. Jusqu’à 15 secours abordables, conserver pour chaque masque le plan le moins cher après chaque offre. Deux plans ayant le même masque ont les mêmes gains futurs, ce qui justifie cette élimination. Le coût peut être exponentiel. L’optimum est conditionnel à l’arbre retenu. Aucun arbitrage entre arbres ex æquo.

## Routage

Un premier Dijkstra fournit distances et parents. Après panne ou hausse sur une arête de l’arbre des chemins, invalider le sous-arbre du fils. Les chemins des autres sites restent valides. Tout chemin de remplacement entre dans cette zone par une arête frontière. Initialiser la file avec les meilleurs accès extérieurs et relâcher les arcs. Une baisse amorce les relâchements depuis l’extrémité améliorée. Une hausse hors arbre conserve les distances. Si la fraction détectée dépasse le seuil, repartir de la source. Le seuil de 40 % est réglable et non calibré. Le traitement inclut la copie des distances et le repérage de la zone. Le compteur d’arcs exclut la construction de la liste des enfants. La comparaison vérifie chaque distance à une tolérance relative et absolue de 10^-12. Une déconnexion est représentée par une distance infinie.

## Capacité

Ford-Fulkerson utilise une recherche en largeur dans le résiduel. Les deux sens d’un câble ont initialement la même capacité. Un envoi diminue le résiduel aller et accroît le retour. Les sommets atteignables à saturation déterminent une coupe minimale. Tout plan améliorant strictement le flux doit augmenter au moins une liaison de cette coupe, sinon sa capacité reste une borne supérieure. Explorer ces achats puis recalculer la coupe, même si le premier achat ne suffit pas. Dédupliquer les ensembles achetés. Une hausse préserve la faisabilité du flot antérieur, ce qui permet de reprendre les augmentations dans une copie du résiduel. Comparer au redémarrage à zéro, à débit maximal puis prix minimal. Au-delà de 512 plans par recherche, le résultat est une borne réalisable. Les recherches tronquées peuvent explorer des plans différents.

## Campagne livrée

Python 3.12.10, Windows AMD64, perf_counter_ns, un échauffement puis 31 essais en inversant l’ordre à chaque tour. Valeurs en microsecondes, médiane et quartiles. Hors chargement de fichiers, API et affichage. Les temps de routage excluent l’initialisation commune avant modification. Pour les secours, la dernière colonne CSV indique les DH supplémentaires. Pour le flux, elle indique les augmentations cumulées sur les plans testés. Pour le routage, elle indique les arcs examinés. Dans l’interface, seules 3 ou 5 répétitions sont effectuées pour une réponse rapide.

Les réseaux de routage sont des chaînes de 10, 40 et 100 sites enrichies de raccourcis volontairement lents, graine 125 + taille. Ils isolent trois types d’événements et ne représentent pas une distribution réelle de pannes. À 100 sites, la panne 98–99 prend 11,3 µs en dynamique et 68,5 µs en complet. Pour 0–1, les durées sont 91,8 et 70,4 µs. Le repli peut donc coûter davantage. Sur les cinq villes, le flux avec réutilisation prend 20,6 µs contre 26,0 µs à zéro. Ces mesures ne prouvent pas une accélération générale.

Les tests à graine 125 utilisent 60 petits réseaux connexes et des énumérations indépendantes des arbres, pannes, achats et coupes. Les 3 033 mises à jour sont confrontées au Dijkstra complet. Le contrôle NetworkX séparé est facultatif et limité aux tests. Les jeux de données et mesures sont locaux. Aucun résultat de la littérature n’est utilisé.
