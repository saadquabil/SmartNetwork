# SmartNetwork

Projet du Master IASC, FST Mohammedia. **Phase 1 — initialisation et architecture.**

Ce premier écran vérifie la communication entre React et FastAPI avec les données fictives
du projet. Il permet de sélectionner une liaison, d’afficher les prix, latences ou capacités,
de trier les liaisons et d’importer ou exporter un fichier JSON.

## Premier lancement sous Windows

1. Installer au besoin [Python](https://www.python.org/downloads/windows/) à partir de la version 3.10. La version testée est Python 3.12.
2. Dans l’Explorateur de fichiers, faire **Extraire tout** sur le ZIP. Ouvrir le dossier extrait, puis **SmartNetwork**.
3. Double-cliquer sur **Installer_sur_le_Bureau.cmd**. Le programme demande à Windows où se trouve le Bureau, copie le projet dans **SmartNetwork**, crée un environnement Python privé `.venv`, installe les dépendances du serveur puis ouvre le navigateur. La première installation nécessite Internet. Si un dossier du même nom existe déjà ailleurs sur le Bureau, il reste intact.
4. Garder la fenêtre de commande ouverte. Si le navigateur ne s’ouvre pas, utiliser l’adresse affichée, habituellement [http://127.0.0.1:8000](http://127.0.0.1:8000). Pour arrêter le serveur, appuyer sur **Ctrl+C**.

Pour les prochains lancements, ouvrir **Demarrer.cmd** dans **Bureau → SmartNetwork**.
Ce fichier peut aussi servir à tester directement l’application à l’endroit où elle a été extraite.
Si le dossier est déjà au bon endroit, aucune recopie n’est nécessaire.
Pour ouvrir le projet dans VS Code, sélectionner **Fichier → Ouvrir le dossier → Bureau → SmartNetwork**.

Le ZIP contient l’interface compilée. Node.js et PostgreSQL ne sont pas nécessaires pour tester cette version.
Sur Linux ou macOS, depuis la racine du dossier décompressé, utiliser `python3 scripts/start.py`.

## Essai rapide

- Vérifier l’état **API connectée** et la présence de 5 sites et 8 liaisons.
- Choisir **Rabat – Mohammedia**. Les trois mesures doivent être 9 000 DH, 2 ms et 10 Mbit/s.
- Choisir **Latence** puis cliquer sur la liaison Tanger – Casablanca. Elle doit afficher 11 ms.
- Cliquer sur **Importer JSON**, choisir `data/marrakech.json` et vérifier les 6 sites et 9 liaisons.
- Utiliser **Exporter JSON** pour conserver une copie et **Démo** pour retrouver le réseau initial.

Les données restent en mémoire. Recharger l’onglet rétablit le jeu initial. Le schéma représente les
liaisons candidates. Il ne présente pas encore un tracé géographique ou le résultat d’une optimisation.

## Développement avec deux terminaux PowerShell

Les commandes suivantes se lancent depuis le dossier SmartNetwork. Si le lanceur a déjà créé
`.venv`, passer directement à la commande d’installation des dépendances de développement.
Le mode de développement utilise le port 8000 pour l’API. Fermer au préalable le lanceur de démonstration.

**Terminal 1 — serveur Python**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — interface React** (Node.js 22.12 ou ultérieur, testé avec Node.js 24)

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Ouvrir [http://127.0.0.1:5173](http://127.0.0.1:5173). Vite relaie les appels HTTP vers l’API locale.
Pour voir les modifications du frontend avec **Demarrer.cmd**, exécuter `npm.cmd run build` depuis
`frontend`, puis relancer **Demarrer.cmd**. Si le projet vient d’un dépôt Git sans `frontend/dist`,
effectuer d’abord `npm.cmd ci` puis `npm.cmd run build` dans `frontend`.

## Tests et mises à jour du contrat

Depuis la racine, une fois les dépendances de développement installées, exécuter les vérifications.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
.\.venv\Scripts\python.exe reference\SmartNetwork_verification.py
npm.cmd --prefix frontend run build
```

Après une modification des modèles Python ou de l’API, régénérer les descriptions et les types,
puis relancer les tests.

```powershell
.\.venv\Scripts\python.exe scripts\export_schema.py
npm.cmd --prefix frontend run types
```

## Où continuer

Lire [l’architecture](docs/Architecture.md) pour la répartition des trois modules et les prochaines phases.
Le répertoire `reference` conserve le script expérimental des rapports sans modification.
Son exemple utilise les kDH et contient des assertions propres à ses budgets d’origine. L’application
utilise les DH. Les tests vérifient la conversion. Aucune optimisation du script n’est exécutée dans l’interface.

Pour commencer le suivi Git sur un dossier extrait, lancer `git init -b main` depuis sa racine si Git
est installé. Le projet inclut un fichier `.gitignore`. Les dépendances locales et les fichiers générés
ne doivent pas être ajoutés au dépôt.
