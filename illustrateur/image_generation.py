from __future__ import annotations

import json
import os
from collections.abc import Sequence
from typing import Any

from mistralai.client import Mistral
from mistralai.client import models as api_models

IMAGE_MODEL = "mistral-large-4"


class ImageGenerationError(RuntimeError):
    pass


def _url_from_tool_execution(entry: api_models.ToolExecutionEntry) -> str | None:
    if entry.name != "image_generation":
        return None
    info = entry.info or {}
    raw_result = info.get("result")
    if isinstance(raw_result, str):
        try:
            result = json.loads(raw_result)
        except json.JSONDecodeError:
            return None
    elif isinstance(raw_result, dict):
        result = raw_result
    else:
        return None
    if not isinstance(result, dict):
        return None
    url = result.get("url")
    return url if isinstance(url, str) and url else None


def _file_from_message(entry: api_models.MessageOutputEntry) -> dict[str, str] | None:
    for chunk in entry.content:
        if not isinstance(chunk, api_models.ToolFileChunk) or chunk.tool != "image_generation":
            continue
        image = {"file_id": chunk.file_id}
        if chunk.file_name:
            image["file_name"] = chunk.file_name
        if chunk.file_type:
            image["file_type"] = chunk.file_type
        return image
    return None


def _extract_image(outputs: Sequence[Any]) -> dict[str, str] | None:
    for entry in outputs:
        if isinstance(entry, api_models.ToolExecutionEntry):
            url = _url_from_tool_execution(entry)
            if url:
                return {"url": url}
    for entry in outputs:
        if isinstance(entry, api_models.MessageOutputEntry):
            image = _file_from_message(entry)
            if image:
                return image
    return None


async def generate_illustration_image(
    prompt: str, *, client: Mistral | None = None
) -> dict[str, str]:
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if client is None:
        api_key = os.environ.get("MISTRAL_API_KEY")
        if not api_key:
            raise ImageGenerationError("MISTRAL_API_KEY is not set")
        client = Mistral(api_key=api_key)
    response = await client.beta.conversations.start_async(
        model=IMAGE_MODEL,
        inputs=prompt,
        tools=[{"type": "image_generation"}],
        store=False,
    )
    image = _extract_image(response.outputs)
    if image is None:
        raise ImageGenerationError("image_generation returned no image")
    return {"prompt": prompt, **image}
