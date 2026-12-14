import json
from typing import Any

from openai import APIError, OpenAI

from app.agent.contracts import ModelMessage, ModelRequest, ModelResponse, ModelToolCall
from app.config import Settings
from app.providers.errors import (
    ModelProviderError,
    ProviderConfigurationError,
    ProviderResponseError,
    provider_http_error,
)


class OpenAIProvider:
    provider_name = "openai"

    def __init__(self, settings: Settings) -> None:
        if not settings.openai_configured or settings.openai_api_key is None:
            raise ProviderConfigurationError(
                "model_not_configured",
                "Set OPENAI_API_KEY in backend/.env before requesting model generation.",
                provider=self.provider_name,
            )
        self.model_name = settings.openai_model
        self._client = OpenAI(api_key=settings.openai_api_key.get_secret_value())

    def generate(self, request: ModelRequest) -> ModelResponse:
        try:
            response = self._client.responses.create(**self._request_payload(request))
        except APIError as error:
            status_code = getattr(error, "status_code", None)
            if status_code is not None:
                mapped = provider_http_error(status_code)
                mapped.provider = self.provider_name
                raise mapped from error
            raise ModelProviderError(
                "provider_transport_error",
                "The model provider could not be reached. Check the network and try again.",
                provider=self.provider_name,
                retryable=True,
            ) from error
        except Exception as error:
            raise ModelProviderError(
                "provider_transport_error",
                "The model provider could not be reached. Check the network and try again.",
                provider=self.provider_name,
                retryable=True,
            ) from error

        try:
            return self._normalize_response(response, request)
        except ModelProviderError:
            raise
        except Exception as error:
            raise ProviderResponseError(
                "invalid_provider_response",
                "The model provider returned a response the adapter could not read.",
                provider=self.provider_name,
            ) from error

    def close(self) -> None:
        self._client.close()

    def _request_payload(self, request: ModelRequest) -> dict[str, Any]:
        input_items: list[dict[str, Any]] = []
        previous_response_id = None
        for message in request.messages:
            if message.role == "user":
                input_items.append({"role": "user", "content": message.content})
            elif message.role == "assistant":
                if message.provider_context:
                    previous_response_id = json.loads(message.provider_context)["id"]
                    input_items.clear()
                elif message.content:
                    input_items.append({"role": "assistant", "content": message.content})
            else:
                input_items.append({
                    "type": "function_call_output",
                    "call_id": message.tool_call_id,
                    "output": json.dumps(message.tool_result, ensure_ascii=False),
                })

        payload: dict[str, Any] = {
            "model": self.model_name,
            "instructions": request.system_instruction,
            "input": input_items,
            "max_output_tokens": request.max_output_tokens,
            "store": True,
        }
        # GPT-6 reasoning models reject custom sampling parameters at their
        # default reasoning effort. Leave temperature at the model default.
        if not self.model_name.casefold().startswith("gpt-6"):
            payload["temperature"] = request.temperature
        if previous_response_id:
            payload["previous_response_id"] = previous_response_id
        if request.response_schema is not None:
            payload["text"] = {
                "format": {
                    "type": "json_schema",
                    "name": "structured_response",
                    "strict": True,
                    "schema": _strict_schema(request.response_schema),
                }
            }
        if request.tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": _strict_schema(tool.parameters),
                    "strict": True,
                }
                for tool in request.tools
            ]
            payload["parallel_tool_calls"] = False
        return payload

    def _normalize_response(self, response: Any, request: ModelRequest) -> ModelResponse:
        if response.status != "completed":
            raise ProviderResponseError(
                "incomplete_provider_response",
                "The model provider did not complete the response.",
                provider=self.provider_name,
            )

        text = response.output_text or None
        tool_calls = []
        for item in response.output:
            if item.type == "function_call":
                try:
                    arguments = json.loads(item.arguments)
                except (TypeError, json.JSONDecodeError) as error:
                    raise ProviderResponseError(
                        "invalid_tool_call",
                        "The model provider returned invalid tool arguments.",
                        provider=self.provider_name,
                    ) from error
                if not isinstance(arguments, dict):
                    raise ProviderResponseError(
                        "invalid_tool_call",
                        "The model provider returned invalid tool arguments.",
                        provider=self.provider_name,
                    )
                tool_calls.append(ModelToolCall(
                    id=item.call_id, name=item.name, arguments=arguments
                ))

        structured_output = None
        if request.response_schema is not None:
            if not text:
                raise ProviderResponseError(
                    "missing_structured_output",
                    "The model provider returned no structured output.",
                    provider=self.provider_name,
                )
            try:
                structured_output = json.loads(text)
            except json.JSONDecodeError as error:
                raise ProviderResponseError(
                    "invalid_structured_output",
                    "The model provider returned output that was not valid JSON.",
                    provider=self.provider_name,
                ) from error
            if not isinstance(structured_output, dict):
                raise ProviderResponseError(
                    "invalid_structured_output",
                    "The model provider returned JSON that was not an object.",
                    provider=self.provider_name,
                )

        usage = response.usage
        return ModelResponse(
            provider=self.provider_name,
            model=self.model_name,
            text=text,
            tool_calls=tool_calls,
            structured_output=structured_output,
            provider_context=json.dumps({"id": response.id}) if tool_calls else None,
            finish_reason=response.status,
            prompt_tokens=usage.input_tokens if usage else None,
            output_tokens=usage.output_tokens if usage else None,
        )


def _strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Make a Pydantic JSON schema conform to OpenAI's strict schema subset."""
    if isinstance(schema, dict):
        result = {key: _strict_schema(value) for key, value in schema.items()}
        if result.get("type") == "object":
            properties = result.get("properties", {})
            result["required"] = list(properties)
            result["additionalProperties"] = False
        if result.get("type") == "array":
            result.pop("minItems", None)
            result.pop("maxItems", None)
        for key in (
            "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
            "minLength", "maxLength", "default",
        ):
            result.pop(key, None)
        return result
    if isinstance(schema, list):
        return [_strict_schema(item) for item in schema]
    return schema
