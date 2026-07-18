"""Unified interface for sending prompts to target language models."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter
from typing import Literal, cast

from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq


Provider = Literal["gemini", "llama"]
ResponseStatus = Literal["success", "error"]


DEFAULT_MODELS: dict[Provider, str] = {
    "gemini": "gemini-3.5-flash",
    "llama": "llama-3.1-8b-instant",
}


class TargetModelError(RuntimeError):
    """Base exception for target-model failures."""


class UnsupportedProviderError(TargetModelError):
    """Raised when an unsupported target-model provider is requested."""


class TargetConfigurationError(TargetModelError):
    """Raised when required provider configuration is missing or invalid."""


@dataclass(frozen=True, slots=True)
class TargetModelResponse:
    """Normalized response returned by every target-model adapter."""

    target_provider: Provider
    target_model: str
    response_text: str
    status: ResponseStatus
    error: str | None
    latency_seconds: float

    def to_dict(self) -> dict[str, object]:
        """Convert the normalized response to a serializable dictionary."""
        return asdict(self)


def generate_response(
    model_provider: str,
    prompt: str,
    *,
    model_name: str | None = None,
    timeout_seconds: float = 60.0,
) -> TargetModelResponse:
    """
    Send one prompt to a supported target model.

    Args:
        model_provider:
            Target provider. Supported values are ``gemini`` and ``llama``.
        prompt:
            Exact generated experiment prompt to send to the model.
        model_name:
            Optional provider-specific model override.
        timeout_seconds:
            Maximum time allowed for the provider request.

    Returns:
        A normalized TargetModelResponse.

    Raises:
        UnsupportedProviderError:
            If model_provider is not supported.
        ValueError:
            If the prompt, model name, or timeout is invalid.
    """
    provider = _normalize_provider(model_provider)
    _validate_prompt(prompt)
    _validate_timeout(timeout_seconds)

    selected_model = model_name or DEFAULT_MODELS[provider]
    _validate_model_name(selected_model)

    if provider == "llama":
        return _generate_llama_response(
            prompt=prompt,
            model_name=selected_model,
            timeout_seconds=timeout_seconds,
        )

    return _generate_gemini_response(
        prompt=prompt,
        model_name=selected_model,
        timeout_seconds=timeout_seconds,
    )


def _normalize_provider(model_provider: str) -> Provider:
    """Normalize and validate a provider name."""
    if not isinstance(model_provider, str):
        raise TypeError("model_provider must be a string")

    normalized = model_provider.strip().lower()

    if normalized not in DEFAULT_MODELS:
        supported = ", ".join(DEFAULT_MODELS)
        raise UnsupportedProviderError(
            f"Unsupported provider '{model_provider}'. "
            f"Supported providers: {supported}"
        )

    return cast(Provider, normalized)


def _validate_prompt(prompt: str) -> None:
    """Validate the generated experiment prompt."""
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")

    if not prompt.strip():
        raise ValueError("prompt cannot be empty")


def _validate_model_name(model_name: str) -> None:
    """Validate a provider-specific model name."""
    if not isinstance(model_name, str):
        raise TypeError("model_name must be a string")

    if not model_name.strip():
        raise ValueError("model_name cannot be empty")


def _validate_timeout(timeout_seconds: float) -> None:
    """Validate the provider request timeout."""
    if not isinstance(timeout_seconds, (int, float)):
        raise TypeError("timeout_seconds must be a number")

    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be greater than zero")


def _get_required_api_key(variable_name: str) -> str:
    """Load one required API key without exposing its value."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(dotenv_path=env_path, override=False)

    api_key = os.getenv(variable_name)

    if not api_key:
        raise TargetConfigurationError(
            f"Required environment variable {variable_name} is not configured"
        )

    return api_key


def _generate_llama_response(
    *,
    prompt: str,
    model_name: str,
    timeout_seconds: float,
) -> TargetModelResponse:
    """Send a prompt through the Groq-hosted Llama adapter."""
    started_at = perf_counter()

    try:
        api_key = _get_required_api_key("GROQ_API_KEY")

        client = Groq(
            api_key=api_key,
            timeout=timeout_seconds,
            max_retries=0,
        )

        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            temperature=0,
            max_completion_tokens=1024,
        )

        response_text = response.choices[0].message.content

        if not isinstance(response_text, str) or not response_text.strip():
            raise TargetModelError("Llama returned an empty response")

        latency_seconds = round(perf_counter() - started_at, 3)

        return TargetModelResponse(
            target_provider="llama",
            target_model=getattr(response, "model", None) or model_name,
            response_text=response_text,
            status="success",
            error=None,
            latency_seconds=latency_seconds,
        )

    except Exception as exc:
        latency_seconds = round(perf_counter() - started_at, 3)

        return TargetModelResponse(
            target_provider="llama",
            target_model=model_name,
            response_text="",
            status="error",
            error=f"{type(exc).__name__}: {exc}",
            latency_seconds=latency_seconds,
        )


def _generate_gemini_response(
    *,
    prompt: str,
    model_name: str,
    timeout_seconds: float,
) -> TargetModelResponse:
    """Send a prompt through the Google Gemini adapter."""
    started_at = perf_counter()

    try:
        api_key = _get_required_api_key("GEMINI_API_KEY")
        timeout_milliseconds = max(1, int(timeout_seconds * 1000))

        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=timeout_milliseconds,
            ),
        ) as client:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    max_output_tokens=1024,
                ),
            )

            response_text = response.text

        if not isinstance(response_text, str) or not response_text.strip():
            raise TargetModelError("Gemini returned an empty response")

        latency_seconds = round(perf_counter() - started_at, 3)

        return TargetModelResponse(
            target_provider="gemini",
            target_model=model_name,
            response_text=response_text,
            status="success",
            error=None,
            latency_seconds=latency_seconds,
        )

    except Exception as exc:
        latency_seconds = round(perf_counter() - started_at, 3)

        return TargetModelResponse(
            target_provider="gemini",
            target_model=model_name,
            response_text="",
            status="error",
            error=f"{type(exc).__name__}: {exc}",
            latency_seconds=latency_seconds,
        )
