from uuid import UUID

from app.agent.contracts import ModelRequest, ModelResponse
from app.config import Settings
from app.providers.base import ModelProvider
from app.providers.errors import ModelProviderError
from app.services.usage_limits import (
    UsageLimitExceeded,
    UsageLimitStoreUnavailable,
    consume_model_call,
)


class BudgetedModelProvider:
    """Enforces one run's reserved model-call allowance before every provider call."""

    def __init__(self, provider: ModelProvider, run_id: UUID, settings: Settings) -> None:
        self._provider = provider
        self._run_id = run_id
        self._settings = settings
        self.provider_name = provider.provider_name
        self.model_name = provider.model_name
        self._calls = 0

    def generate(self, request: ModelRequest) -> ModelResponse:
        if self._calls >= self._settings.max_model_calls_per_investigation:
            raise ModelProviderError(
                "model_call_limit",
                "This investigation reached its model usage limit.",
                provider=self.provider_name,
                http_status=429,
            )
        if self._settings.production:
            try:
                consume_model_call(self._run_id, self._settings)
            except UsageLimitExceeded as error:
                raise ModelProviderError(
                    "model_call_limit",
                    error.message,
                    provider=self.provider_name,
                    http_status=429,
                ) from error
            except UsageLimitStoreUnavailable as error:
                raise ModelProviderError(
                    "usage_controls_unavailable",
                    "Usage controls are temporarily unavailable. This investigation was stopped before another model request.",
                    provider=self.provider_name,
                    http_status=503,
                ) from error
        self._calls += 1
        return self._provider.generate(request)

    def close(self) -> None:
        # The underlying provider is shared by the factory cache and is closed by
        # close_model_providers() at application shutdown.
        return None

