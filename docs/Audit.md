# Audit SmartNetwork et trame de soutenance

## Décision client

Sur les cinq villes, la pose minimale coûte 42 000 DH. Pour 24 000 DH supplémentaires, A–E protège les quatre liaisons de cet arbre contre une coupure simple. Le premier secours par prix, B–D, coûte 14 000 DH et en protège deux. Le choix de A–E porte le total à 66 000 DH. Le taux de couverture ne représente pas une probabilité de disponibilité.

Valider les cinq liaisons, puis couper C–D entre A et E. Les deux calculs trouvent 11 ms. La mise à jour examine 6 arcs contre 8, soit 25 % de moins. Le coût de détection et de copie peut rendre cette méthode plus lente. Montrer les temps médians séparément. Sur le réseau complet, la panne A–B provoque un recalcul complet.

Après rétablissement, investir 12 000 DH sur A–B et B–C porte le débit de 8 à 12 Mbit/s sur le plan, soit +50 %. Sur les huit liaisons candidates, le résultat diffère, de 14 à 18. Importer ensuite data/serie.json pour montrer pourquoi une décision investissement par investissement échoue. Chaque achat seul laisse 5 Mbit/s, les deux ensemble donnent 9.

## Contributions et domaine de validité

- Kruskal fixe l’arbre. Le programme compare les gains marginaux et le gain par DH à une recherche exacte par masques jusqu’à 15 secours abordables. Il ne recherche pas le meilleur arbre parmi les ex æquo.
- Dijkstra répare une zone et vérifie chaque distance contre le calcul complet. Le seuil de 40 % est expérimental. Le temps mesuré exclut le calcul initial commun.
- Ford-Fulkerson utilise un parcours en largeur. Les coupes successives guident les achats et le résiduel permet de reprendre un flot réalisable. Si la recherche est tronquée à 512 plans, présenter le meilleur gain observé sans certifier l’optimum.
- Ces contributions portent sur la formulation et l’évaluation de la décision. Aucune nouveauté scientifique générale n’est revendiquée. Les campagnes historiques de mesures.csv restent distinctes des essais interactifs.

## Reproduire les contrôles depuis la racine

Avec Docker Compose démarré, Edge installé et Python 3.12 dans .venv, utiliser PowerShell.

    .venv/Scripts/python -m pip install -r backend/requirements-dev.txt playwright pypdf
    .venv/Scripts/python -m unittest discover -s backend/tests
    docker compose exec -T frontend npm run build
    .venv/Scripts/python scripts/audit_ui.py

Les 23 tests Python passent, dont 3 033 comparaisons de distances. TypeScript et Vite compilent. Le script Edge vérifie notamment le zoom après renommage, la grille, le tri, les métriques, la création de sites et la modification d’une liaison, les trois jeux de données, les incidents, les graphiques, la largeur à 390 et 1 366 px, les réimports JSON et CSV et le texte du rapport PDF. Il crée un projet Audit et un scénario, contrôle les lignes par psql, recharge la page, rejoue et supprime ses propres lignes. Une interruption peut laisser les données de test.

## Limites avant commercialisation

Le déploiement est local. Prévoir des comptes, des droits par projet, des sauvegardes avec restauration testée et des essais de charge avant un service partagé. Le PDF reprend les résultats transmis par le client et sa police WinAnsi limite les alphabets. Pour un rapport certifié, recalculer les résultats côté serveur et embarquer une police Unicode. Les marqueurs Leaflet et la grille ont été testés. Les tuiles distantes restent tributaires du réseau. Le redémarrage du volume, l’impression physique et toutes les interactions tactiles ne font pas partie du test.

## Vérification de la refonte

Edge a affiché les cinq espaces et le sous-onglet Inspection aux largeurs 390, 980, 1 180 et 1 440 px. Les essais ont vérifié la largeur de la page et les parcours sur ordinateur. Ils ne couvrent pas tous les gestes tactiles.

Sur Tanger – Casablanca, les quatre câbles de l’arbre relient toujours cinq sites avant panne. Le dénominateur du taux de protection est le nombre de câbles de cet arbre. La vérification visuelle recalcule un chemin de remplacement après retrait de chaque câble, indépendamment des masques du serveur.

| Budget supplémentaire | Secours | Coupures simples tolérées | Coût total |
| ---: | --- | ---: | ---: |
| 0 ou 13 999 DH | Aucun | 0/4 | 42 000 DH |
| 14 000 ou 23 999 DH | B–D | 2/4 | 56 000 DH |
| 24 000 DH | A–E | 4/4 | 66 000 DH |

Le bouton de validation applique la sélection visible. Pour reproduire la rupture, valider l’arbre seul et choisir la panne B–C dans Dijkstra de A vers E. Pour rétablir un chemin, revenir à Kruskal et valider le plan à 66 000 DH. Le PDF de Kruskal compare toutes les stratégies. La validation concerne le routage et le débit.

## Laboratoire des contributions

Le moteur ajoute aux résultats les étapes du calcul, les mesures par méthode et les recommandations. La collecte des étapes a lieu hors chronométrage. Les courbes de budget conservent les meilleurs résultats réalisables observés. La validation complémentaire porte le total à 27 tests Python. Le script scripts/audit_lab.py complète les parcours Edge par des contrôles sur chacun des trois corridors et sur le cas à 96 000 DH. Voir [le protocole de soutenance](Soutenance.md).
