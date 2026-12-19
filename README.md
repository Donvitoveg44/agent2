# agent2

Application Mistral Studio de génération d’images.

- `image-app/` contient l’agent, l’API FastAPI, la galerie Postgres et l’interface web.
- Les vérifications se lancent avec `bun run check` depuis `image-app/`.
- Le déploiement se fait avec `mistral deploy` depuis `image-app/`.
- Pour le développement local, configurez `MISTRAL_API_KEY` dans `image-app/.env`.
