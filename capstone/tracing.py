"""
tracing.py - LangSmith tracing when it is configured, a no-op when it is not (Session 17).

Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in .env and every @traceable function shows
up as a step in a LangSmith trace. Without them the decorator does nothing, so the project
still runs offline.
"""
import os

ENABLED = bool(os.getenv("LANGSMITH_API_KEY")) and os.getenv("LANGSMITH_TRACING", "").lower() == "true"

try:
    if not ENABLED:
        raise ImportError
    from langsmith import traceable                    # noqa: F401
except ImportError:
    def traceable(*dargs, **dkwargs):
        if dargs and callable(dargs[0]) and not dkwargs:
            return dargs[0]
        return lambda fn: fn
