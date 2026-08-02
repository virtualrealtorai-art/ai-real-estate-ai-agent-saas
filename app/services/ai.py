import asyncio
from collections.abc import AsyncIterator

from huggingface_hub import AsyncInferenceClient

from app.core.config import settings
from app.models import Property
from app.services.mock_agent import build_demo_response
from app.services.prompts import SYSTEM_PROMPT, build_user_prompt


class RealEstateAI:
    def __init__(self) -> None:
        self.client = AsyncInferenceClient(token=settings.hf_api_token or None)

    async def stream(
        self,
        message: str,
        context: str,
        properties: list[Property],
        conversation_history: str = "",
    ) -> AsyncIterator[str]:
        if not settings.model_enabled:
            response = build_demo_response(message, properties)
            for token in response.split(" "):
                yield token + " "
                await asyncio.sleep(0.018)
            return

        try:
            stream = await self.client.chat_completion(
                model=settings.hf_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_prompt(message, context, conversation_history)},
                ],
                max_tokens=420,
                temperature=0.2,
                top_p=0.9,
                stream=True,
            )
            async for chunk in stream:
                token = chunk.choices[0].delta.content or ""
                if token:
                    yield token
        except Exception:
            response = build_demo_response(message, properties)
            for token in response.split(" "):
                yield token + " "
                await asyncio.sleep(0.012)


real_estate_ai = RealEstateAI()
