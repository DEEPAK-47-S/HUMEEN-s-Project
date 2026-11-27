from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Protocol
import openai
from openai import OpenAI, APITimeoutError, RateLimitError, APIError, AuthenticationError

from app.ai.config import ai_config
from app.ai.exceptions import (
    AINotConfiguredException,
    AIRateLimitException,
    AITimeoutException,
    AIProviderException,
)


@dataclass
class ProviderToolCall:
    id: str
    call_id: str
    name: str
    arguments: str  # JSON string from OpenAI response


@dataclass
class ProviderUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


@dataclass
class ProviderResponse:
    id: str
    model: str
    output_text: str
    tool_calls: List[ProviderToolCall] = field(default_factory=list)
    usage: ProviderUsage = field(default_factory=ProviderUsage)


class OpenAIProviderProtocol(Protocol):
    """Protocol allowing clean dependency injection of live or deterministic mock OpenAI providers."""

    def create_response(
        self,
        model: str,
        instructions: str,
        input_items: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        previous_response_id: Optional[str] = None,
    ) -> ProviderResponse:
        ...


class LiveOpenAIResponsesProvider:
    """
    Official OpenAI Python SDK Responses API provider (`client.responses.create`).
    Strictly server-side; fails closed on missing key and maps SDK exceptions safely.
    """

    def __init__(self, api_key: Optional[str] = None, timeout: Optional[float] = None, max_retries: Optional[int] = None):
        key = api_key if api_key is not None else ai_config.OPENAI_API_KEY
        if not key or not key.strip():
            raise AINotConfiguredException()
        self._client = OpenAI(
            api_key=key,
            timeout=timeout or float(ai_config.OPENAI_TIMEOUT_SECONDS),
            max_retries=max_retries if max_retries is not None else ai_config.OPENAI_MAX_RETRIES,
        )

    def create_response(
        self,
        model: str,
        instructions: str,
        input_items: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        previous_response_id: Optional[str] = None,
    ) -> ProviderResponse:
        try:
            kwargs: Dict[str, Any] = {
                "model": model,
                "instructions": instructions,
                "input": input_items,
            }
            if tools:
                kwargs["tools"] = tools
            if previous_response_id:
                kwargs["previous_response_id"] = previous_response_id

            resp = self._client.responses.create(**kwargs)

            tool_calls: List[ProviderToolCall] = []
            for item in getattr(resp, "output", []) or []:
                if getattr(item, "type", None) == "function_call":
                    tool_calls.append(
                        ProviderToolCall(
                            id=getattr(item, "id", getattr(item, "call_id", "")),
                            call_id=item.call_id,
                            name=item.name,
                            arguments=item.arguments or "{}",
                        )
                    )

            raw_usage = getattr(resp, "usage", None)
            usage = ProviderUsage(
                input_tokens=int(getattr(raw_usage, "input_tokens", 0) or 0),
                output_tokens=int(getattr(raw_usage, "output_tokens", 0) or 0),
                total_tokens=int(getattr(raw_usage, "total_tokens", 0) or 0),
            )

            return ProviderResponse(
                id=resp.id,
                model=getattr(resp, "model", model) or model,
                output_text=getattr(resp, "output_text", "") or "",
                tool_calls=tool_calls,
                usage=usage,
            )

        except RateLimitError as ex:
            raise AIRateLimitException(f"OpenAI rate limit exceeded: {ex}") from ex
        except APITimeoutError as ex:
            raise AITimeoutException(f"OpenAI request timed out: {ex}") from ex
        except AuthenticationError as ex:
            raise AINotConfiguredException(f"OpenAI authentication failed: {ex}") from ex
        except APIError as ex:
            raise AIProviderException(f"OpenAI API error: {ex}") from ex
        except Exception as ex:
            raise AIProviderException(f"Unexpected OpenAI client error: {ex}") from ex
