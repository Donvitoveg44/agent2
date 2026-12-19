# illustrateur

Agent d’illustration construit avec le [Mistral Agents SDK](https://docs.mistral.ai/studio/agents/overview).
L’agent et l’outil `generate_illustration` sont dans `main.py` ; l’adaptateur vers le service
`image_generation` est dans `image_generation.py`.

Set `MISTRAL_API_KEY` in `.env`, with a key from Studio's [API keys](https://console.mistral.ai/api-keys)
page, unless `agents init` already did. `.env` is git-ignored: never commit it. If you export
`MISTRAL_API_KEY` in your shell instead, it takes precedence over `.env`. Then:

```bash
uv run --env-file .env agents info
uv run --env-file .env agents chat
uv run --env-file .env agents serve
uv run --env-file .env agents deploy
```

## Tests

```bash
uv run python -m unittest discover -s tests -t . -v
```

Les tests simulent l’API Mistral et n’effectuent aucune génération d’image réelle.

`agents deploy` builds the commit you pushed: the project must be in a GitHub repository, and the
GitHub Connector must be enabled on your Mistral account in Studio.
