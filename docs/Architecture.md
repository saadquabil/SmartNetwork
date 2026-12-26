# Architecture locale de SmartNetwork

Le frontend lit les données depuis FastAPI. Le serveur vérifie chaque fichier avec Pydantic.
Le modèle Python est la source de vérité. Les types TypeScript sont générés à partir du contrat OpenAPI.
Docker Compose publie Vite sur 127.0.0.1 au port 5173. Le proxy transmet /api, /docs et /openapi.json à FastAPI. Le fichier compose.override.yaml retire la publication directe du port 8000. PostgreSQL stocke les projets et scénarios sur le volume pgdata. Les tests locaux peuvent utiliser SQLite.

## Organisation

| Chemin | Rôle |
| --- | --- |
| `data/demo.json` | Réseau à cinq sites du rapport, budgets et offres compris. |
| `data/marrakech.json` | Deuxième cas à six sites du guide, sans offres. |
| `backend/app/main.py` | API et diffusion de l’interface compilée. |
| `backend/app/models.py` | Validation des sites, liaisons, offres et budgets. |
| `backend/app/algorithms/` | Moteur de calcul et protocole expérimental. |
| `backend/tests/` | Tests de l’API, des données et de la copie vers le Bureau. |
| `frontend/src/App.tsx` | État de l’écran, sélection, tri et import/export. |
| `frontend/src/components/Topology.tsx` | Schéma SVG interactif. La disposition est indépendante de la latence. |
| `frontend/src/lib/` | Client HTTP, formatage et types générés. |
| `docs/network.schema.json` et `docs/openapi.json` | Contrats générés et versionnés. |
| `scripts/start.py` | Copie facultative sur le Bureau, environnement Python et démarrage local. |
| `reference/SmartNetwork_verification.py` | Contrôle séparé des résultats pédagogiques. |

## Routes et données

| Méthode | Adresse locale | Réponse |
| --- | --- | --- |
| GET | `/api/v1/health` | Disponibilité et version. |
| GET | `/api/v1/demo` | Réseau initial avec ses 8 câbles possibles et ses 5 offres. |
| POST | `/api/v1/networks/validate` | Réseau validé en mémoire ou erreur 422. |
| GET, POST | `/api/v1/projects`, `/api/v1/scenarios` | Liste ou création. Lecture et suppression par identifiant, modification PUT pour un projet. |
| POST | `/api/v1/simulate` | Comparaison des méthodes et plan de construction. |
| POST | `/api/v1/report` | PDF généré à partir des résultats fournis par le navigateur. |
| POST | `/api/v1/import`, `/api/v1/export` | Conversion CSV. |
| GET | `/docs` | Documentation interactive FastAPI. Les ressources Swagger de cette page peuvent nécessiter Internet. |
| GET | `/openapi.json` | Description de l’API au format JSON. |

Un site porte un identifiant unique et un nom. Les coordonnées éventuelles vont par paires.
Une liaison représente un câble physique bidirectionnel dont le coût est compté une seule fois.
Le programme rejette les boucles, les doublons (y compris en sens inverse), les extrémités inconnues,
les coûts ou capacités non positifs et les offres sans câble. Les budgets peuvent être nuls.
Les trois mesures sont le prix de pose en **DH**, la latence en **ms** et la capacité par sens en **Mbit/s**.

Les limites actuelles de l’import sont 1 Mo dans le navigateur, 2 à 100 sites et 1 à 400 liaisons.
Au-delà de 10 sites, la vue Inspection isole la liaison sélectionnée et la liste reste complète.
La validation de la structure accepte un réseau déconnecté. Kruskal signale les composantes déconnectées.

## Plan des phases initial

| Phase | Travail et critère de fin |
| --- | --- |
| 1. Initialisation | Interface et API communiquent. Les deux jeux d’essai sont lisibles et la validation signale les erreurs. |
| 2. Tableau de bord | Gérer les écrans et l’ouverture d’un projet, sans afficher d’indicateurs inventés. |
| 3. Éditeur de réseau | Créer et déplacer des sites, éditer les câbles et saisir leurs propriétés sur une carte Leaflet. |
| 4. Persistance | Ajouter PostgreSQL, les migrations et la sauvegarde des scénarios. Vérifier le rechargement après arrêt du serveur. |
| 5. Kruskal | Membre 1. Calculer l’arbre puis comparer les plans de secours à budget égal. |
| 6. Dijkstra | Membre 2. Simuler des incidents et vérifier les distances après chaque changement. |
| 7. Flot maximal | Membre 3. Filtrer les offres et comparer le meilleur lot au calcul exhaustif sur petits réseaux. |
| 8. Expériences | Séparer les contrôles des chronométrages, enregistrer les mesures et comparer sur des données identiques. |
| 9. Livraison | Exporter le rapport et rejouer la démonstration de bout en bout. |

Pour les phases 5 à 7, distinguer câbles candidats, construits et actifs. Le résultat de Kruskal
validé par l’utilisateur alimente le routage et le débit. Une coupure désactive les deux sens.
Sur le cas initial, la protection AE doit précéder la simulation de coupure CD. Rétablir CD
avant de mesurer le gain de débit. Les limites connues du script de référence sur les budgets
faibles devront faire partie des tests du module d’investissement.

## Fonctionnement de la version intégrée

Les liaisons candidates restent dans le projet. Kruskal renvoie les clés des liaisons construites dans built. Le plan validé filtre les câbles et leurs offres avant les calculs de trajet et de débit. L’indice de l’incident est converti depuis le réseau candidat. Une panne ne concerne que le calcul en cours.

Les routes /api/v1/scenarios enregistrent et restituent une copie indépendante des entrées de simulation. La création idempotente de smartnetwork_scenarios complète la base de projets sans conversion de données. Les chronométrages sont recalculés à chaque lecture suivie d’une simulation.
