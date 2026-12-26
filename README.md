# SmartNetwork

Application de conception et de simulation de réseaux télécoms. React et Vite pour l’interface, FastAPI pour les calculs, PostgreSQL pour les projets et scénarios.

## Démarrer

Installer Docker Desktop avec Docker Compose v2 et démarrer le moteur en mode conteneurs Linux. Pour récupérer le projet avec Git, lancer

```powershell
git clone https://github.com/saadquabil/SmartNetwork.git
cd SmartNetwork
```

Sur GitHub, **Code → Download ZIP** permet aussi de récupérer le projet. Extraire l’archive avant de lancer l’application.

Sous Windows, double-cliquer sur **Lancer.cmd** ou **Demarrer.cmd**. Le lanceur démarre PostgreSQL, FastAPI et React, vérifie la base dans une transaction annulée, puis ouvre le navigateur. Pour lancer les mêmes services depuis un terminal, ouvrir le dossier contenant `compose.yaml` et exécuter

```powershell
docker compose up -d --build --wait
```

Ouvrir [SmartNetwork](http://127.0.0.1:5173) après le démarrage des trois services. La [documentation de l’API](http://127.0.0.1:5173/docs) est disponible sur le même port. Le premier démarrage nécessite Internet pour télécharger les images et les dépendances. Python et Node.js sont fournis par les conteneurs.

Chaque installation démarre avec sa propre base PostgreSQL. Pour transmettre un réseau enregistré à un collègue, l’exporter en JSON puis l’importer et l’enregistrer sur son poste. Les réseaux de démonstration sont inclus.

## Arrêter ou diagnostiquer

- Pour arrêter les services lancés dans le terminal, utiliser Ctrl+C.
- Pour arrêter les conteneurs lancés en arrière-plan, exécuter `docker compose down`. Le volume PostgreSQL est conservé.
- Pour voir leur état, utiliser `docker compose ps`.
- Pour lire les journaux, utiliser `docker compose logs -f backend frontend`.
- Pour consulter les tables, utiliser `docker compose exec postgres psql -U smartnetwork -d smartnetwork -c "\dt"`.

## Modifier le projet

| Emplacement | Contenu |
| --- | --- |
| frontend/src | Interface, éditeur, carte et graphiques |
| backend/app | API, persistance et rapports |
| backend/app/algorithms | Kruskal, Dijkstra, Ford-Fulkerson |
| backend/tests | Tests des calculs et du parcours de simulation |
| data | Réseaux de démonstration JSON |
| docs | Contrats API, protocole et mesures |
| scripts | Mesures et génération des contrats |
| compose.yaml | Services, ports, dépendances et volume PostgreSQL |

Les modifications dans frontend/src et backend/app sont prises en compte automatiquement. Relancer la commande avec --build après un changement de dépendances. Les fichiers du Bureau sont indépendants de la copie initiale. Ouvrir **SmartNetwork-Projet** comme dossier de travail pour toutes les modifications suivantes.

PostgreSQL est accessible uniquement depuis le réseau Docker du projet. L’installation Windows génère un mot de passe local dans .env. Conserver ce fichier avec le volume et ne pas le publier. Le démarrage direct sans .env utilise une valeur de développement. Le serveur est prévu pour un usage local.

La base PostgreSQL démarre vide. Les anciens projets SQLite restent dans leur dossier d’origine. Pour les transférer, les exporter en JSON depuis l’ancienne application, puis les importer et les enregistrer dans la nouvelle. La carte utilise des tuiles OpenStreetMap. La grille hors ligne reste disponible.

## Les cinq espaces

- **Tableau de bord** affiche les indicateurs du réseau candidat et les budgets supplémentaires. La somme des capacités ne représente pas le débit entre deux sites.
- **Conception** regroupe l’éditeur, la carte et le sous-onglet Inspection.
- **Simulations** permet de comparer les méthodes, vérifier les étapes de Kruskal et valider la topologie choisie.
- **Analyse comparative** détaille les résultats et les temps médians du dernier calcul.
- **Rapports** donne accès aux fichiers du réseau, au PDF et aux scénarios enregistrés. Rejouer un scénario recalcule les indicateurs.

## Démonstration intégrée

1. Ouvrir la démonstration Tanger – Casablanca, puis **Simulations**. Comparer les méthodes de Kruskal avec 24 000 DH de budget supplémentaire. Le secours A–E protège les quatre liaisons de l’arbre pour un coût total de 66 000 DH.
2. Sélectionner **Arbre de Kruskal**. Les cinq sites sont reliés, mais aucune des quatre coupures simples ne laisse le réseau connecté. Ouvrir **Voir les étapes** puis sélectionner **Plan sous budget**. Les quatre coupures sont maintenant tolérées. Cliquer sur **Valider le plan**. Les cinq liaisons retenues alimentent Dijkstra et Ford-Fulkerson. Les indicateurs en haut de page décrivent toujours le réseau candidat complet.
3. Dans Dijkstra, choisir A vers E et la panne C–D. Le trajet direct A–E prend 11 ms. Cliquer sur **Enregistrer le scénario** pour conserver le réseau, le plan et les paramètres. Le bouton **Rejouer** ouvre une copie indépendante et recalcule les mesures.
4. Choisir Ford-Fulkerson avec 12 000 DH. La panne était temporaire, C–D est rétablie. Le débit passe de 8 à 12 Mbit/s avec les deux offres A–B et B–C. Cliquer sur **Rapport PDF** pour exporter les résultats.
5. Cliquer sur **Toutes les liaisons** puis relancer la comparaison pour retrouver le réseau complet. Une modification des sites, câbles ou du budget de résilience annule également le plan. Enregistrer le projet conserve la topologie candidate. Pour conserver le plan actif, enregistrer un scénario de routage ou de débit.

## Autres essais sur le réseau complet

1. Dans Conception, choisir Nouveau, nommer le projet et ajouter des sites par coordonnées ou clic sur Carte. Saisir un code unique par site. Ajouter des liaisons, avec un prix et un débit additionnel pour chaque offre facultative. Valider chaque formulaire avant Enregistrer. Une topologie valide comporte 2 à 100 sites et 1 à 400 câbles distincts, non orientés, sans boucle. Coût en DH et capacité en Mbit/s entiers positifs, latence strictement positive. Les champs géographiques sont facultatifs par paire. Le schéma affiche aussi les sites non géolocalisés.
2. Exporter un CSV pour obtenir le modèle d’import UTF-8 à virgules, avec les types sites, links, offers, network. Traiter les textes comme données dans un tableur. JSON conserve le contrat de la phase 1. Importer data/marrakech.json pour afficher un autre réseau.
3. Revenir à Démonstration et lancer Kruskal avec 24 000 DH. Le coût de l’arbre vaut 42 000 DH. Le secours B–D couvre deux pannes sur quatre. A–E couvre les quatre. Le coût total avec A–E vaut 66 000 DH.
4. Dijkstra de A vers E, seuil 40 %. Tester successivement une panne de D–E, A–B et A–E. Ces cas illustrent la réparation locale, le recalcul et l’absence d’impact. Essayer ensuite A–E à 1 ms. Seul le scénario est modifié. Chaque comparaison repart de la topologie saisie.
5. Ford-Fulkerson de A vers E avec 12 000 DH. L’offre A–B porte le flux de 14 à 18 Mbit/s pour 6 000 DH. Importer data/serie.json puis utiliser A vers C. Chaque renforcement isolé laisse le flux à 5. Ensemble ils permettent 9 Mbit/s. Télécharger le rapport du scénario. Pour les noms hors alphabet occidental, préférer Imprimer puis Enregistrer au format PDF.
6. Sans plan validé, les calculs utilisent toutes les liaisons candidates.

## Vérification

Pour les tests locaux hors Docker, utiliser Python 3.12 et les commandes PowerShell suivantes.

    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
    .\.venv\Scripts\python -m unittest discover -s backend/tests -v
    .\.venv\Scripts\python scripts/benchmark.py
    .\.venv\Scripts\python scripts/export_schema.py

Le protocole est décrit dans backend/app/algorithms/README.md. Les mesures brutes sont dans docs/mesures.csv. La relance remplace ce CSV. docs/mesures.txt résume la campagne livrée. Les documents de phase 1 décrivent la version d’origine. frontend/src/Phase1.tsx conserve le visualiseur. L’API documentée se trouve sous /docs une fois le serveur lancé.

## État de validation

La compilation Vite et les tests Python passent, y compris les contrôles NetworkX et le parcours API avec SQLite temporaire. Les mesures sont spécifiques au poste. Les tests Edge et les contrôles SQL sont décrits dans [le rapport de vérification](docs/Audit.md). Les coordonnées d’exemple sont approximatives et n’interviennent pas dans les calculs.

## Laboratoire de soutenance

Voir [le parcours guidé](docs/Soutenance.md) pour comparer les trois contributions dans Edge. Dans le tableau de bord, descendre jusqu’à **Réseaux de démonstration** puis cliquer sur **Comparer les tailles**. Les réseaux synthétiques de 10, 50 et 100 sites sont également accessibles par le sélecteur de projets.

Le lecteur d’exécution montre le calcul sur le réseau actif. L’analyse comparative ajoute les temps, le travail effectué et les coûts. Les courbes de budget concernent la résilience et la capacité. Le routage compare plusieurs incidents et un seuil de recalcul.
