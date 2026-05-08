import logging
import os
from typing import Any
import httpx
from openai import AsyncOpenAI, OpenAIError

logger = logging.getLogger(__name__)

_client = None

def _get_client():
    global _client
    if _client is None:
        base_url = os.getenv("LLM_BASE_URL", "http://localhost:8000/v1")
        _client = AsyncOpenAI(
            base_url=base_url,
            api_key=os.getenv("LLM_API_KEY", "local"),
            timeout=httpx.Timeout(120.0),
        )
    return _client

DEFAULT_MODEL = os.getenv("LLM_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")

async def generate(messages, temperature=0.3, max_tokens=2048, model=None, **kwargs):
    chosen_model = model or DEFAULT_MODEL
    client = _get_client()
    try:
        response = await client.chat.completions.create(
            model=chosen_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        return response.choices[0].message.content.strip()
    except OpenAIError as e:
        logger.error(f"LLM error: {e}")
        raise RuntimeError(f"Backend error: {e}")

async def health_check():
    client = _get_client()
    try:
        models = await client.models.list()
        return len(models.data) > 0
    except Exception:
        return False
