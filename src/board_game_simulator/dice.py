from __future__ import annotations

import random
from dataclasses import dataclass, field

from .colors import BLACK, Color, WHITE
from .compat import require_pygame


@dataclass
class Die:
    sides: int = 6
    value: int | None = None
    position: tuple[float, float] = (0.0, 0.0)
    size: int = 48
    color: Color = WHITE
    pip_color: Color = BLACK

    def roll(self, rng: random.Random | None = None) -> int:
        generator = rng or random.Random()
        self.value = generator.randint(1, self.sides)
        return self.value

    def render(self, surface) -> None:
        pygame = require_pygame()
        rect = pygame.Rect(0, 0, self.size, self.size)
        rect.center = (round(self.position[0]), round(self.position[1]))
        pygame.draw.rect(surface, self.color.rgb(), rect, border_radius=8)
        pygame.draw.rect(surface, self.pip_color.rgb(), rect, width=2, border_radius=8)

        if self.value is None:
            return

        font = pygame.font.SysFont("arial", max(18, self.size // 2), bold=True)
        label = font.render(str(self.value), True, self.pip_color.rgb())
        label_rect = label.get_rect(center=rect.center)
        surface.blit(label, label_rect)


@dataclass
class DicePool:
    dice: list[Die] = field(default_factory=list)

    def roll_all(self, rng: random.Random | None = None) -> list[int]:
        generator = rng or random.Random()
        return [die.roll(generator) for die in self.dice]

    @property
    def total(self) -> int:
        return sum(die.value or 0 for die in self.dice)
