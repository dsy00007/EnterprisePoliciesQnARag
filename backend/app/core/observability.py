from __future__ import annotations

import os
from functools import wraps
from pathlib import Path
from typing import Any, Callable, TypeVar

from dotenv import load_dotenv


F = TypeVar("F", bound=Callable[..., Any])
DEFAULT_LANGFUSE_HOST = "http://localhost:3000"
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]

load_dotenv(REPOSITORY_ROOT / ".env", override=False)
os.environ.setdefault("OTEL_SERVICE_NAME", "enterprise-rag")


def _configure_langfuse_host() -> None:
    if not os.getenv("LANGFUSE_HOST"):
        os.environ["LANGFUSE_HOST"] = os.getenv("LANGFUSE_BASE_URL", DEFAULT_LANGFUSE_HOST)


def is_langfuse_enabled() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def observe_if_configured(*, name: str, as_type: str, capture_input: bool = False, capture_output: bool = False) -> Callable[[F], F]:
    """Apply Langfuse observe decorator only when credentials are configured.

    This prevents noisy auth warnings in local/offline runs while preserving
    the same call sites for production tracing.
    """

    def passthrough(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    if not is_langfuse_enabled():
        return passthrough

    _configure_langfuse_host()
    from langfuse import observe

    return observe(
        name=name,
        as_type=as_type,
        capture_input=capture_input,
        capture_output=capture_output,
    )


def get_langfuse_client() -> Any | None:
    if not is_langfuse_enabled():
        return None

    _configure_langfuse_host()
    from langfuse import get_client

    return get_client()


def flush_langfuse() -> None:
    client = get_langfuse_client()
    if client is None:
        return

    client.flush()


def update_current_span(
    *,
    input: Any | None = None,
    output: Any | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    client = get_langfuse_client()
    if client is None:
        return

    client.update_current_span(input=input, output=output, metadata=metadata)
