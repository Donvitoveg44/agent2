from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from api.routers.api.images import require_caller
from db.models.generated_image import GeneratedImage

from conftest import build_app


@pytest.fixture
def client() -> TestClient:
    app = build_app()
    app.dependency_overrides[require_caller] = lambda: None
    return TestClient(app)


def _image() -> GeneratedImage:
    return GeneratedImage(
        id=uuid4(),
        prompt="Un chat orange dans un bureau",
        media_type="image/png",
        data=b"\x89PNG\r\n\x1a\nimage",
        created_at=datetime.now(timezone.utc),
    )


def test_list_images(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    image = _image()

    async def fake_list_images() -> list[GeneratedImage]:
        return [image]

    monkeypatch.setattr("api.routers.api.images.route.list_images", fake_list_images)
    response = client.get("/api/images")
    assert response.status_code == 200
    assert response.json()[0]["id"] == str(image.id)
    assert response.json()[0]["prompt"] == image.prompt


def test_generate_returns_text_without_image(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_generate_and_store(prompt: str) -> tuple[str, list[GeneratedImage]]:
        return "Précisez le style souhaité.", []

    monkeypatch.setattr("api.routers.api.images.route.generate_and_store", fake_generate_and_store)
    response = client.post("/api/images/generate", json={"prompt": "Un chat"})
    assert response.status_code == 200
    assert response.json() == {"text": "Précisez le style souhaité.", "images": []}


def test_generate_returns_stored_image(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    image = _image()

    async def fake_generate_and_store(prompt: str) -> tuple[str, list[GeneratedImage]]:
        return "C’est prêt.", [image]

    monkeypatch.setattr("api.routers.api.images.route.generate_and_store", fake_generate_and_store)
    response = client.post("/api/images/generate", json={"prompt": image.prompt})
    assert response.status_code == 200
    assert response.json()["images"][0]["id"] == str(image.id)


def test_image_content(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    image = _image()

    async def fake_get_image(image_id) -> GeneratedImage | None:
        return image

    monkeypatch.setattr("api.routers.api.images.route.get_image", fake_get_image)
    response = client.get(f"/api/images/{image.id}/content")
    assert response.status_code == 200
    assert response.content == image.data
    assert response.headers["content-type"] == "image/png"


def test_image_content_not_found(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_get_image(image_id) -> GeneratedImage | None:
        return None

    monkeypatch.setattr("api.routers.api.images.route.get_image", fake_get_image)
    response = client.get(f"/api/images/{uuid4()}/content")
    assert response.status_code == 404


def test_generate_validates_prompt(client: TestClient) -> None:
    response = client.post("/api/images/generate", json={"prompt": ""})
    assert response.status_code == 422
