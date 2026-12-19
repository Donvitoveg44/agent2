import httpx
import pytest
import mistralai.agents as agents

from api import image_generation
from db.models.generated_image import GeneratedImage

PNG = b"\x89PNG\r\n\x1a\nimage"


@pytest.mark.asyncio
async def test_run_agent_collects_generated_image(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeAgent:
        async def run(self, prompt: str, on_event):
            block = agents.ImageContentBlock(uri="https://images.test/image.png", media_type="image/png")
            entry = agents.ToolResultEntry(
                id="entry-1",
                turn_id="turn-1",
                tool_call_id="call-1",
                name="client.generate_image",
                content=(block,),
                structured_content=None,
                is_error=False,
                meta={},
            )
            await on_event(
                agents.EntryCompleted(
                    id="event-1",
                    session_id="session-1",
                    turn_id="turn-1",
                    entry=entry,
                )
            )
            return agents.Completed(
                session_id="session-1",
                turn_id="turn-1",
                cursor="event-1",
                text="C’est prêt.",
                output="C’est prêt.",
            )

    monkeypatch.setattr(image_generation, "load_agent", lambda: FakeAgent())
    text, images = await image_generation.run_agent("Un chat")
    assert text == "C’est prêt."
    assert len(images) == 1
    assert images[0].uri == "https://images.test/image.png"


@pytest.mark.asyncio
async def test_download_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "image/png"}, content=PNG)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(image_generation.httpx, "AsyncClient", lambda **kwargs: client)
    data, media_type = await image_generation.download_image("https://images.test/image.png")
    assert data == PNG
    assert media_type == "image/png"


@pytest.mark.asyncio
async def test_download_image_rejects_invalid_url() -> None:
    with pytest.raises(image_generation.ImageDownloadError):
        await image_generation.download_image("http://images.test/image.png")


@pytest.mark.asyncio
async def test_download_image_rejects_non_image(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "text/plain"}, content=b"not an image")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(image_generation.httpx, "AsyncClient", lambda **kwargs: client)
    with pytest.raises(image_generation.ImageDownloadError):
        await image_generation.download_image("https://images.test/image.png")


@pytest.mark.asyncio
async def test_generate_and_store(monkeypatch: pytest.MonkeyPatch) -> None:
    block = agents.ImageContentBlock(uri="https://images.test/image.png", media_type="image/png")
    image = GeneratedImage(prompt="Un chat", data=PNG, media_type="image/png")
    captured = []

    async def fake_run_agent(prompt: str):
        return "C’est prêt.", [block]

    async def fake_download_image(url: str):
        return PNG, "image/png"

    async def fake_create_images(items):
        captured.extend(items)
        return [image]

    monkeypatch.setattr(image_generation, "run_agent", fake_run_agent)
    monkeypatch.setattr(image_generation, "download_image", fake_download_image)
    monkeypatch.setattr(image_generation, "create_images", fake_create_images)
    text, images = await image_generation.generate_and_store("Un chat")
    assert text == "C’est prêt."
    assert images == [image]
    assert captured == [("Un chat", PNG, "image/png")]
