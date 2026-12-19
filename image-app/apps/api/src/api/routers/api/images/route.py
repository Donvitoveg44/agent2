from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from utils.mistral import CallerNotAuthenticatedError, MistralNotConfiguredError

from api.image_generation import ImageDownloadError, ImageGenerationError, generate_and_store
from db.accessors.generated_images import get_image, list_images
from db.models.generated_image import GeneratedImage

router = APIRouter()


class GenerateImageRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)


class ImageMetadata(BaseModel):
    id: UUID
    prompt: str
    media_type: str
    created_at: datetime


class GenerateImageResponse(BaseModel):
    text: str
    images: list[ImageMetadata]


def _metadata(image: GeneratedImage) -> ImageMetadata:
    return ImageMetadata(
        id=image.id,
        prompt=image.prompt,
        media_type=image.media_type,
        created_at=image.created_at,
    )


@router.post("/generate", operation_id="generate_image", response_model=GenerateImageResponse)
async def generate_image(request: GenerateImageRequest) -> GenerateImageResponse:
    try:
        text, images = await generate_and_store(request.prompt)
    except CallerNotAuthenticatedError as error:
        raise HTTPException(status_code=401, detail="Connexion Mistral requise.") from error
    except MistralNotConfiguredError as error:
        raise HTTPException(status_code=503, detail="Le service Mistral n’est pas configuré.") from error
    except (ImageGenerationError, ImageDownloadError) as error:
        raise HTTPException(status_code=502, detail="La génération d’image a échoué.") from error
    return GenerateImageResponse(text=text, images=[_metadata(image) for image in images])


@router.get("", operation_id="list_images", response_model=list[ImageMetadata])
async def list_generated_images() -> list[ImageMetadata]:
    return [_metadata(image) for image in await list_images()]


@router.get("/{image_id}/content", operation_id="image_content")
async def image_content(image_id: UUID) -> Response:
    image = await get_image(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Image introuvable.")
    return Response(
        content=image.data,
        media_type=image.media_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )
