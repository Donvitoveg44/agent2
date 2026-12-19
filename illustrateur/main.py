from mistralai import agents

from image_generation import generate_illustration_image


@agents.tool
async def generate_illustration(prompt: str) -> dict[str, str]:
    """Generate an illustration from a detailed prompt and return its image URL or file ID."""
    return await generate_illustration_image(prompt)


agent = agents.Agent(
    model="mistral-large-4",
    name="illustrateur",
    instructions=(
        "Tu es un générateur d’illustrations. "
        "Clarifie le sujet, le style et le format si nécessaire. "
        "Appelle generate_illustration avec un prompt détaillé. "
        "Réponds en français avec l’URL ou l’identifiant du fichier renvoyé. "
        "Ne dis jamais qu’une image a été générée si l’outil a échoué."
    ),
    tools=[generate_illustration],
)
