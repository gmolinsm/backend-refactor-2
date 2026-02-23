"""Request-scoped context variables.

Holds per-request state (e.g. correlation ID) that middleware sets at the
start of each request and log filters read from any logger in the call stack.
"""

from contextvars import ContextVar

# Set by the HTTP logging middleware at the start of every request.
# Default "-" means "no active request" (startup logs, background tasks, etc.)
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")
