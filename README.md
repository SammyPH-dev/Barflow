# Barflow-test
Bienvenu a BARFLOW
Pour utiliser React, il faut faire le suivant sur un terminal:
1- npm install (Sur le ficher Barflow dans le folder Front-end)
2- nom run dev (Run le serveur)

## Prérequis
- Docker Desktop avec Docker Compose
- Node.js et npm (pour développer le frontend sans docker)
- Un accès à une base de données

## Configuration
Créez un fichier `.env` à la racine du projet contenant `DATABASE_URL` et `JWT_SECRET_KEY`. Ne versionnez pas ce fichuer. La base de données doit être accessible depuis les conteneurs: `localhost` dans un conteneur désigne ce conteneur, pas votre ordinateur.

## Lancer l'application
Depuis la racine du projet:

    docker compose up --build

Ouvrez le frontend à http://localhost:3000.
La passerelle API est accessible à http://localhost:8000.

pour arrêter les services:

    Docker compose down

## Facultatif: Développer le frontend sans Docker

    npm ci
    npm run dev

## Exécuter les tests
Depuis la racine du projet:

    python -m pip intall -r requirements-dev.txt
    pytest
