"""
Small compatibility layer so agent modules can import without DSPy installed.
"""

from types import SimpleNamespace
from typing import Any

try:
    import dspy as _dspy  # type: ignore

    dspy = _dspy
    DSPY_AVAILABLE = True
except ImportError:
    DSPY_AVAILABLE = False

    class _Field:
        def __init__(self, desc: str = ""):
            self.desc = desc

    class _Signature:
        pass

    class _Module:
        pass

    class _ChainOfThought:
        def __init__(self, _signature: Any):
            self._signature = _signature

        def __call__(self, **kwargs: Any) -> Any:
            # Return a namespace so call sites can access attributes safely.
            return SimpleNamespace(**kwargs)

    class _DSPYStub:
        Module = _Module
        Signature = _Signature
        ChainOfThought = _ChainOfThought

        @staticmethod
        def InputField(desc: str = "", **_kwargs: Any) -> _Field:
            return _Field(desc=desc)

        @staticmethod
        def OutputField(desc: str = "", **_kwargs: Any) -> _Field:
            return _Field(desc=desc)

    dspy = _DSPYStub()
