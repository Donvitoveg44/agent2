from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select

from db import get_session_maker
from db.models.generated_image import GeneratedImage


async def create_images(items: Sequence[tuple[str, bytes, str]]) -> list[GeneratedImage]:
    images = [GeneratedImage(prompt=prompt, data=data, media_type=media_type) for prompt, data, media_type in items]
    if not images:
        return []
    async with get_session_maker()() as session:
        session.add_all(images)
        await session.commit()
    return images


async def get_image(image_id: UUID) -> GeneratedImage | None:
    async with get_session_maker()() as session:
        return await session.get(GeneratedImage, image_id)


async def list_images(limit: int = 24) -> list[GeneratedImage]:
    async with get_session_maker()() as session:
        result = await session.execute(
            select(GeneratedImage).order_by(GeneratedImage.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())
