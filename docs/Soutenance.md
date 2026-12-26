# SmartNetwork · Démonstration des trois contributions

## En cinq minutes

Ouvrir http://localhost:5173 puis descendre jusqu’à **Réseaux de démonstration** dans le tableau de bord. **Comparer les tailles** effectue les calculs sur trois réseaux complets sans modifier le projet ouvert. Les boutons de taille chargent une topologie synthétique dans l’éditeur. Enregistrer les modifications en cours avant de changer de projet.

### 1. Combien économise-t-on pour la même protection ?

Choisir **Démonstration** dans le menu des projets, puis **Simulations**. Dans Kruskal, entrer **96 000 DH** de budget supplémentaire, comparer et ouvrir **Analyse comparative → Investissement**.

| Plan | Secours | Coût de pose avec secours | Coupures de l’arbre tolérées |
| --- | --- | ---: | ---: |
| Kruskal classique | Aucun | 42 000 DH | 0/4 |
| Prix croissant | B–D, A–C, C–E | 86 000 DH | 4/4 |
| Recommandation | A–E | 66 000 DH | 4/4 |

Le réseau relie les cinq villes dans les trois cas. La liaison A–E économise 20 000 DH sur les secours face au tri par prix, soit 45,45 %. Les deux heuristiques par gain trouvent aussi cette solution. La courbe montre que 24 000 DH supplémentaires suffisent pour atteindre la couverture maximale. Ce résultat porte sur une seule panne à la fois, sans estimation de disponibilité annuelle.

Pour départager les heuristiques de la recherche exacte, choisir **Corridor · 10 sites** puis **Comparer les méthodes**. Les cinq secours facultatifs se chevauchent. À 24 000 DH, le gain marginal protège 7 liaisons sur 9, le tri par prix 4 et la recherche exacte 9. Montrer **Arbre obtenu** puis **Avec secours** dans le lecteur. L’optimum est conditionné à l’arbre de départ et limité à 15 secours abordables.

### 2. Que faut-il recalculer après une coupure ?

Dans **Tableau de bord → Comparer les tailles**, basculer entre les trois incidents. Le dernier câble affecte uniquement la destination. Le premier invalide une grande partie de l’arbre des chemins. Le câble hors trajet choisi dans ces exemples ne fait pas partie de cet arbre.

| Sites | Dernier câble, examens complets → dynamiques | Premier câble | Hors arbre |
| ---: | ---: | ---: | ---: |
| 10 | 26 → 2 | 26 → 26 | 26 → 0 |
| 50 | 106 → 2 | 106 → 106 | 106 → 0 |
| 100 | 206 → 2 | 206 → 206 | 206 → 0 |

Charger le corridor à 100 sites, choisir **Dijkstra**, conserver la panne 98–99 et le seuil de 40 %, puis comparer. Utiliser **Avant**, **Zone détectée** et **Après**. La latence passe de 99 à 102 ms. Les deux méthodes donnent la même distance après modification.

Les examens comptent les voisins consultés lors de la mise à jour. Ils ne mesurent pas la copie des distances et la construction de la zone. Le temps médian inclut ces opérations, hors calcul initial commun. Le repli peut être plus lent que le calcul complet. Le seuil est réglable et expérimental. Les contrôles comparent toutes les distances, y compris les sites devenus inaccessibles.

### 3. Pourquoi acheter deux renforcements ensemble ?

Sur un corridor complet, choisir **Ford-Fulkerson** du premier au dernier site avec **12 000 DH**. Ouvrir **Coupe initiale**, avancer dans le lecteur, puis afficher **Coupe finale**. Deux liaisons d’extrémité limitent le débit. Chaque achat coûte 6 000 DH. La première augmentation seule laisse le débit à 7 Mbit/s, alors que les deux portent le débit à 11 Mbit/s. La courbe de budget montre ce palier.

Comparer les deux recherches combinées. Elles trouvent le même débit pour le même prix. Le cumul sur les plans étudiés passe de 12 augmentations en repartant de zéro à 5 avec reprise du résiduel. Le lecteur rejoue le chemin d’investissement retenu, et le tableau agrège toute la recherche. Une coupe est une limite collective. Renforcer une de ses liaisons peut être nécessaire sans être suffisant. Au-delà de 512 plans par recherche, le résultat peut être incomplet.

## Interpréter et reproduire

Ces corridors sont des chaînes avec cinq raccourcis plus lents, des coordonnées fictives et deux goulots intentionnels. Ils permettent d’isoler le rôle de la taille et la complémentarité des offres. Ils ne représentent pas un échantillon de réseaux d’opérateurs. Ne pas généraliser les gains à toute topologie. Les médianes de trois ou cinq essais interactifs sont indicatives. Les courbes utilisent le meilleur résultat des plans étudiés sous chaque plafond. Pour les grands problèmes, l’application indique quand la recherche est limitée.

Les exemples sont livrés dans data/corridor-10.json, data/corridor-50.json et data/corridor-100.json. Le service /api/v1/examples/{size} les génère selon la même règle. Les tests vérifient leur identité et comparent les courbes à une énumération des sous-ensembles avec NetworkX.

Depuis la racine du projet, avec Edge et Docker Compose démarré, utiliser PowerShell.

    .venv/Scripts/python -m unittest discover -s backend/tests
    .venv/Scripts/python scripts/audit_ui.py
    .venv/Scripts/python scripts/audit_lab.py
    .venv/Scripts/python scripts/audit_layout.py
    docker compose exec -T frontend npm run build

Le test du laboratoire utilise Playwright et pypdf. Il ne modifie pas la base. Le test du parcours général crée un projet et un scénario de test, vérifie les lignes en SQL puis les supprime. Le test de mise en page actualise les captures dans docs.
