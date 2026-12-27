"""Image generation for outfit try-on.

Talks to Google's own Gemini API (`generateContent`) when the base URL is Google's, because its
OpenAI-compatible endpoint cannot edit from reference images. Any other base URL gets the
OpenRouter image-generation request shape (`modalities` plus an `images` array on the returned
message). Every call costs money, so nothing here retries. Provider response bodies
and any text they carry are never logged: they can echo the prompt or the user's photo.
"""

import asyncio
import base64
import binascii
import json
import logging
from dataclasses import dataclass
from urllib.parse import quote, urlsplit

import httpx

from app.config import get_settings
from app.utils.prompts import load_prompt

logger = logging.getLogger(__name__)

# Bump when the prompt or the garment data sent with it changes, so cached try-ons turn stale.
PROMPT_VERSION = "2"

ERROR_NO_IMAGE = "TRY_ON_NO_IMAGE"
ERROR_FAILED = "TRY_ON_FAILED"

# Limits on what a provider may send back, so a broken or hostile one cannot exhaust memory:
# the response body is cut off while streaming, and the decoded image has its own cap.
MAX_RESPONSE_BYTES = 40 * 1024 * 1024
MAX_IMAGE_BYTES = 30 * 1024 * 1024

GEMINI_HOST = "generativelanguage.googleapis.com"
IMAGE_EXTENSIONS = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}

DATA_URL_PREFIXES = {
    "data:image/png;base64,": ".png",
    "data:image/jpeg;base64,": ".jpg",
    "data:image/webp;base64,": ".webp",
}


class TryOnGenerationError(Exception):
    def __init__(self, error_code: str):
        self.error_code = error_code
        super().__init__(error_code)


@dataclass(frozen=True)
class GeneratedImage:
    data: bytes
    extension: str


@dataclass(frozen=True)
class Garment:
    """One outfit item as sent to the model."""

    type: str
    subtype: str | None
    colors: list[str]
    primary_color: str | None
    layer: str | None


def garment_record(garment: Garment) -> dict:
    record: dict = {
        "type": garment.type,
        "subtype": garment.subtype,
        "colors": list(garment.colors),
        "primary_color": garment.primary_color,
    }
    if garment.layer:
        record["layer"] = garment.layer
    return record


def _escaped_json(value: object) -> str:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def build_prompt(garments: list[Garment]) -> str:
    present_slots = sorted({g.type for g in garments})
    return (
        f"{load_prompt('outfit_try_on')}\n\n"
        f"<present_slots>\n{_escaped_json(present_slots)}\n</present_slots>\n\n"
        f"<garment_data>\n{_escaped_json([garment_record(g) for g in garments])}\n</garment_data>"
    )


def _data_url(jpeg: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii")


def parse_generated_image(payload: object) -> GeneratedImage:
    """Pick the first usable image out of a chat completion response."""
    try:
        images = payload["choices"][0]["message"]["images"]  # type: ignore[index]
        urls = [image["image_url"]["url"] for image in images]
    except (KeyError, IndexError, TypeError):
        raise TryOnGenerationError(ERROR_NO_IMAGE) from None

    for url in urls:
        if not isinstance(url, str):
            continue
        for prefix, extension in DATA_URL_PREFIXES.items():
            if url.startswith(prefix):
                encoded = url[len(prefix) :]
                if len(encoded) > MAX_IMAGE_BYTES * 4 // 3 + 4:
                    raise TryOnGenerationError(ERROR_FAILED)
                try:
                    data = base64.b64decode(encoded, validate=True)
                except (binascii.Error, ValueError):
                    break
                if data:
                    return GeneratedImage(data=data, extension=extension)
                break
    raise TryOnGenerationError(ERROR_NO_IMAGE)


def is_gemini(base_url: str) -> bool:
    parts = urlsplit(base_url.strip())
    return parts.scheme == "https" and parts.hostname == GEMINI_HOST


def parse_gemini_image(payload: object) -> GeneratedImage:
    """Pick the final image out of a Gemini `generateContent` response."""
    try:
        parts = payload["candidates"][0]["content"]["parts"]  # type: ignore[index]
    except (KeyError, IndexError, TypeError):
        # A safety refusal comes back without candidates or without content.
        raise TryOnGenerationError(ERROR_NO_IMAGE) from None
    if not isinstance(parts, list):
        raise TryOnGenerationError(ERROR_NO_IMAGE)

    # Drafts made while thinking are flagged `thought` and come before the final image.
    for part in reversed(parts):
        if not isinstance(part, dict) or part.get("thought"):
            continue
        inline = part.get("inlineData")
        if not isinstance(inline, dict):
            continue
        extension = IMAGE_EXTENSIONS.get(str(inline.get("mimeType")))
        encoded = inline.get("data")
        if extension is None or not isinstance(encoded, str):
            continue
        if len(encoded) > MAX_IMAGE_BYTES * 4 // 3 + 4:
            raise TryOnGenerationError(ERROR_FAILED)
        try:
            data = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            continue
        if data:
            return GeneratedImage(data=data, extension=extension)
    raise TryOnGenerationError(ERROR_NO_IMAGE)


def _gemini_request(prompt: str, jpegs: list[bytes]) -> tuple[str, dict, dict]:
    settings = get_settings()
    parts: list[dict] = [{"text": prompt}]
    for jpeg in jpegs:
        encoded = base64.b64encode(jpeg).decode("ascii")
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": encoded}})
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {"aspectRatio": "3:4", "imageSize": "1K"},
        },
    }
    # Fixed root: the tagging settings point at .../v1beta/openai, and either form works here.
    model = quote(settings.ai_image_model.strip().removeprefix("models/"), safe="")
    url = f"https://{GEMINI_HOST}/v1beta/models/{model}:generateContent"
    # In a header, never the query string, so the key cannot end up in logged URLs.
    headers = {
        "x-goog-api-key": (settings.ai_image_api_key or "").strip(),
        "Content-Type": "application/json",
    }
    return url, headers, body


def _openai_request(prompt: str, jpegs: list[bytes]) -> tuple[str, dict, dict]:
    settings = get_settings()
    content: list[dict] = [{"type": "text", "text": prompt}]
    for jpeg in jpegs:
        content.append({"type": "image_url", "image_url": {"url": _data_url(jpeg)}})
    body = {
        "model": settings.ai_image_model,
        "modalities": ["image", "text"],
        "messages": [{"role": "user", "content": content}],
    }
    headers = {
        "Authorization": f"Bearer {settings.ai_image_api_key}",
        "Content-Type": "application/json",
    }
    return f"{settings.ai_image_base_url.rstrip('/')}/chat/completions", headers, body


async def generate_try_on_image(
    person_jpeg: bytes, garment_jpegs: list[bytes], garments: list[Garment]
) -> GeneratedImage:
    settings = get_settings()
    gemini = is_gemini(settings.ai_image_base_url)
    build_request = _gemini_request if gemini else _openai_request
    url, headers, body = build_request(build_prompt(garments), [person_jpeg, *garment_jpegs])

    try:
        # httpx timeouts apply to each phase, so a total deadline bounds the whole exchange.
        async with asyncio.timeout(settings.ai_image_timeout):
            payload = await _post_json(url, headers, body, settings.ai_image_timeout)
    except httpx.HTTPStatusError as e:
        logger.warning("Try-on generation failed: HTTP %s", e.response.status_code)
        raise TryOnGenerationError(ERROR_FAILED) from None
    except _ResponseTooLargeError:
        logger.warning("Try-on generation failed: response too large")
        raise TryOnGenerationError(ERROR_FAILED) from None
    except (httpx.HTTPError, ValueError, TimeoutError) as e:
        logger.warning("Try-on generation failed: %s", type(e).__name__)
        raise TryOnGenerationError(ERROR_FAILED) from None

    return parse_gemini_image(payload) if gemini else parse_generated_image(payload)


class _ResponseTooLargeError(Exception):
    pass


async def _post_json(url: str, headers: dict, body: dict, timeout: int) -> object:
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        async with client.stream("POST", url, headers=headers, json=body) as response:
            response.raise_for_status()
            declared = response.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > MAX_RESPONSE_BYTES:
                raise _ResponseTooLargeError
            chunks: list[bytes] = []
            size = 0
            async for chunk in response.aiter_bytes():
                size += len(chunk)
                if size > MAX_RESPONSE_BYTES:
                    raise _ResponseTooLargeError
                chunks.append(chunk)
    return json.loads(b"".join(chunks))
