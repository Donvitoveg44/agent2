import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from mistralai.client import models as api_models

from image_generation import ImageGenerationError, generate_illustration_image


def tool_execution(url: str) -> api_models.ToolExecutionEntry:
    return api_models.ToolExecutionEntry(
        name="image_generation",
        arguments="{}",
        info={"result": json.dumps({"url": url})},
    )


def message_with_file() -> api_models.MessageOutputEntry:
    return api_models.MessageOutputEntry(
        content=[
            api_models.ToolFileChunk(
                tool="image_generation",
                file_id="file-123",
                file_name="image_generated_0",
                file_type="png",
            )
        ]
    )


class FakeConversations:
    def __init__(self, outputs: list[object]) -> None:
        self.response = SimpleNamespace(outputs=outputs)
        self.calls: list[dict[str, object]] = []

    async def start_async(self, **kwargs: object) -> SimpleNamespace:
        self.calls.append(kwargs)
        return self.response


class FakeClient:
    def __init__(self, outputs: list[object]) -> None:
        self.conversations = FakeConversations(outputs)
        self.beta = SimpleNamespace(conversations=self.conversations)


class GenerateIllustrationImageTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_url_from_tool_execution(self) -> None:
        url = "https://images.example/illustration.png"
        client = FakeClient([tool_execution(url)])

        result = await generate_illustration_image("un chat", client=client)

        self.assertEqual(result["url"], url)
        self.assertEqual(result["prompt"], "un chat")
        call = client.conversations.calls[0]
        self.assertEqual(call["model"], "mistral-large-4")
        self.assertEqual(call["inputs"], "un chat")
        self.assertEqual(call["tools"], [{"type": "image_generation"}])
        self.assertFalse(call["store"])

    async def test_returns_file_metadata_from_message(self) -> None:
        client = FakeClient([message_with_file()])

        result = await generate_illustration_image("une forêt", client=client)

        self.assertEqual(result["file_id"], "file-123")
        self.assertEqual(result["file_name"], "image_generated_0")
        self.assertEqual(result["file_type"], "png")

    async def test_ignores_other_tool_results(self) -> None:
        other = api_models.ToolExecutionEntry(
            name="web_search", arguments="{}", info={"result": "{}"}
        )
        client = FakeClient([other, message_with_file()])

        result = await generate_illustration_image("un dragon", client=client)

        self.assertEqual(result["file_id"], "file-123")

    async def test_raises_when_no_image_is_returned(self) -> None:
        client = FakeClient([])

        with self.assertRaises(ImageGenerationError):
            await generate_illustration_image("un chat", client=client)

    async def test_rejects_empty_prompt_without_calling_api(self) -> None:
        client = FakeClient([])

        with self.assertRaises(ValueError):
            await generate_illustration_image("  ", client=client)

        self.assertEqual(client.conversations.calls, [])

    async def test_requires_api_key_when_client_is_missing(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ImageGenerationError):
                await generate_illustration_image("un chat")


if __name__ == "__main__":
    unittest.main()
