from urllib.parse import urlparse

import httpx
import mistralai.agents as agents
from db.accessors.generated_images import create_images
from db.models.generated_image import GeneratedImage
from env.agents import env as agent_env
from utils.mistral import caller_credentials, mistral_app_token, mistral_api_url

ALLOWED_MEDIA_TYPES = frozenset({"image/png", "image/jpeg", "image/gif", "image/webp"})
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class ImageGenerationError(RuntimeError):
    pass


class ImageDownloadError(RuntimeError):
    pass


def _agents_client() -> agents.Client:
    credentials = caller_credentials()
    if credentials is not None:
        return agents.Client(api_key=credentials.token, server_url=credentials.server_url)
    return agents.Client(api_key=mistral_app_token(), server_url=mistral_api_url())


def load_agent() -> agents.Agent:
    return agents.Agent.load_from(agent_name=agent_env.agent_name, client=_agents_client())


async def run_agent(prompt: str) -> tuple[str, list[agents.ImageContentBlock]]:
    images: list[agents.ImageContentBlock] = []

    async def collect(event: agents.Event) -> None:
        if not isinstance(event, agents.EntryCompleted):
            return
        entry = event.entry
        if not isinstance(entry, agents.ToolResultEntry) or entry.is_error:
            return
        images.extend(block for block in entry.content if isinstance(block, agents.ImageContentBlock))

    result = await load_agent().run(prompt, on_event=collect)
    if isinstance(result, agents.Completed):
        text = result.output if isinstance(result.output, str) else result.text or ""
        return text, images
    if isinstance(result, agents.Blocked):
        return result.text or "L’agent attend une confirmation.", images
    raise ImageGenerationError("L’agent n’a pas pu terminer la génération.")


def _sniff_media_type(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def download_image(url: str) -> tuple[bytes, str]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ImageDownloadError("URL d’image invalide.")
    try:
        async with httpx.AsyncClient(follow_redirects=False, timeout=30) as client:
            async with client.stream("GET", url) as response:
                response.raise_for_status()
                if response.is_redirect:
                    raise ImageDownloadError("Redirection d’image refusée.")
                data = bytearray()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > MAX_IMAGE_BYTES:
                        raise ImageDownloadError("L’image est trop volumineuse.")
                if not data:
                    raise ImageDownloadError("L’image est vide.")
                media_type = _sniff_media_type(bytes(data))
                if media_type is None or media_type not in ALLOWED_MEDIA_TYPES:
                    raise ImageDownloadError("Le fichier reçu n’est pas une image supportée.")
                header_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                if header_type and header_type != media_type:
                    raise ImageDownloadError("Le type de l’image est incohérent.")
                return bytes(data), media_type
    except ImageDownloadError:
        raise
    except httpx.HTTPError as error:
        raise ImageDownloadError("Le téléchargement de l’image a échoué.") from error


async def generate_and_store(prompt: str) -> tuple[str, list[GeneratedImage]]:
    text, blocks = await run_agent(prompt)
    downloads = [await download_image(str(block.uri)) for block in blocks]
    images = await create_images([(prompt, data, media_type) for data, media_type in downloads])
    return text, images
