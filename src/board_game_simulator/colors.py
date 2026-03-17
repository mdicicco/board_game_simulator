from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Color:
    r: int
    g: int
    b: int
    a: int = 255

    def to_tuple(self) -> tuple[int, int, int, int]:
        return (self.r, self.g, self.b, self.a)

    def rgb(self) -> tuple[int, int, int]:
        return (self.r, self.g, self.b)

    def with_alpha(self, alpha: int) -> "Color":
        return Color(self.r, self.g, self.b, alpha)

    @classmethod
    def from_hex(cls, value: str, alpha: int = 255) -> "Color":
        stripped = value.removeprefix("#")
        if len(stripped) != 6:
            raise ValueError("Expected a 6-digit hex color.")
        return cls(
            int(stripped[0:2], 16),
            int(stripped[2:4], 16),
            int(stripped[4:6], 16),
            alpha,
        )


WHITE = Color(245, 245, 245)
BLACK = Color(25, 25, 25)
GRAY = Color(120, 120, 120)
LIGHT_GRAY = Color(210, 210, 210)
RED = Color(191, 62, 62)
BLUE = Color(67, 92, 168)
GREEN = Color(52, 135, 89)
GOLD = Color(209, 170, 63)
CREAM = Color(240, 225, 200)
NAVY = Color(33, 42, 73)
FOREST = Color(45, 87, 66)
SAND = Color(214, 202, 169)
