from __future__ import annotations

try:
    import pygame
except ImportError:  # pragma: no cover - exercised only when pygame is absent
    pygame = None


def require_pygame():
    if pygame is None:
        raise RuntimeError(
            "pygame is required for rendering and interactive examples. "
            "Install project dependencies first."
        )
    return pygame
