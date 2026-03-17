from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Hashable, Iterable

from .cards import Card, Deck
from .colors import BLACK, CREAM, NAVY, RED, WHITE, Color
from .compat import require_pygame

LocationLabeler = Callable[[Hashable], str]
LocationShortLabeler = Callable[[Hashable], str]
LocationMetadataFactory = Callable[[Hashable], dict[str, object]]


@dataclass
class BoardLocation:
    coordinate: Hashable
    label: str
    surface_name: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)

    @property
    def key(self) -> tuple[str | None, Hashable]:
        return (self.surface_name, self.coordinate)

    def matches(self, coordinate: Hashable, *, surface_name: str | None = None) -> bool:
        if coordinate != self.coordinate:
            return False
        if surface_name is None or self.surface_name is None:
            return True
        return surface_name == self.surface_name


@dataclass
class LocationCard(Card):
    location: BoardLocation | None = None
    short_label: str = ""
    category: str = "Location"

    @classmethod
    def from_location(
        cls,
        location: BoardLocation,
        *,
        face_up: bool = False,
        short_label: str = "",
        color: Color = CREAM,
        back_color: Color = NAVY,
    ) -> "LocationCard":
        return cls(
            name=location.label,
            face_up=face_up,
            color=color,
            back_color=back_color,
            location=location,
            short_label=short_label or location.label,
        )

    def matches_location(self, coordinate: Hashable, *, surface_name: str | None = None) -> bool:
        return self.location is not None and self.location.matches(
            coordinate,
            surface_name=surface_name,
        )

    def render(self, surface) -> None:
        pygame = require_pygame()
        x, y = self.position
        width, height = self.size
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (round(x), round(y))

        fill = self.color if self.face_up else self.back_color
        pygame.draw.rect(surface, fill.rgb(), rect, border_radius=10)
        pygame.draw.rect(surface, BLACK.rgb(), rect, width=2, border_radius=10)

        if not self.face_up:
            font = pygame.font.SysFont("arial", 18, bold=True)
            label = font.render("BGS", True, WHITE.rgb())
            label_rect = label.get_rect(center=rect.center)
            surface.blit(label, label_rect)
            return

        header_font = pygame.font.SysFont("arial", 12, bold=True)
        label_font = pygame.font.SysFont("arial", 16, bold=True)
        sub_font = pygame.font.SysFont("arial", 12)

        header = header_font.render(self.category, True, BLACK.rgb())
        header_rect = header.get_rect(midtop=(rect.centerx, rect.top + 8))
        surface.blit(header, header_rect)

        label_text = self.short_label or self.name
        for index, line in enumerate(_wrap_card_text(label_text, max_chars=12, max_lines=3)):
            text = label_font.render(line, True, BLACK.rgb())
            text_rect = text.get_rect(center=(rect.centerx, rect.centery - 10 + index * 18))
            surface.blit(text, text_rect)

        if self.location is not None and self.location.surface_name:
            footer = sub_font.render(self.location.surface_name, True, RED.rgb())
            footer_rect = footer.get_rect(midbottom=(rect.centerx, rect.bottom - 8))
            surface.blit(footer, footer_rect)


@dataclass
class LocationDeckIndex:
    cards: list[LocationCard]

    def card_for_location(
        self,
        coordinate: Hashable,
        *,
        surface_name: str | None = None,
    ) -> LocationCard | None:
        matches = [
            card
            for card in self.cards
            if card.matches_location(coordinate, surface_name=surface_name)
        ]
        if surface_name is None and len(matches) > 1:
            raise ValueError(
                f"Multiple location cards match coordinate {coordinate}; "
                "provide a surface_name to disambiguate."
            )
        return matches[0] if matches else None

    def location_for_card(self, card: LocationCard) -> BoardLocation | None:
        return card.location

    def matches(
        self,
        card: LocationCard,
        coordinate: Hashable,
        *,
        surface_name: str | None = None,
    ) -> bool:
        return card.matches_location(coordinate, surface_name=surface_name)

    @classmethod
    def from_deck(cls, deck: Deck) -> "LocationDeckIndex":
        cards = [card for card in deck.cards + deck.discard_pile if isinstance(card, LocationCard)]
        return cls(cards=cards)

    @classmethod
    def from_cards(cls, cards: Iterable[LocationCard]) -> "LocationDeckIndex":
        return cls(cards=list(cards))


def create_location_deck(
    locations: Iterable[BoardLocation],
    *,
    face_up: bool = False,
    label: str = "Location Deck",
    short_labeler: Callable[[BoardLocation], str] | None = None,
    color: Color = CREAM,
    back_color: Color = NAVY,
) -> Deck:
    cards = [
        LocationCard.from_location(
            location,
            face_up=face_up,
            short_label=short_labeler(location) if short_labeler is not None else "",
            color=color,
            back_color=back_color,
        )
        for location in locations
    ]
    return Deck(cards=cards, label=label)


def create_surface_location_deck(
    surface,
    *,
    surface_name: str | None = None,
    face_up: bool = False,
    label: str = "Location Deck",
    labeler: LocationLabeler | None = None,
    short_labeler: LocationShortLabeler | None = None,
    metadata_factory: LocationMetadataFactory | None = None,
    color: Color = CREAM,
    back_color: Color = NAVY,
) -> Deck:
    locations = locations_from_surface(
        surface,
        surface_name=surface_name,
        labeler=labeler,
        metadata_factory=metadata_factory,
    )
    return create_location_deck(
        locations,
        face_up=face_up,
        label=label,
        short_labeler=(
            None
            if short_labeler is None
            else lambda location: short_labeler(location.coordinate)
        ),
        color=color,
        back_color=back_color,
    )


def locations_from_surface(
    surface,
    *,
    surface_name: str | None = None,
    labeler: LocationLabeler | None = None,
    metadata_factory: LocationMetadataFactory | None = None,
) -> list[BoardLocation]:
    resolved_surface_name = surface_name or getattr(surface, "name", None)
    locations: list[BoardLocation] = []
    for coordinate in surface.iter_coordinates():
        locations.append(
            BoardLocation(
                coordinate=coordinate,
                label=_location_label(surface, coordinate, labeler),
                surface_name=resolved_surface_name,
                metadata=metadata_factory(coordinate) if metadata_factory is not None else {},
            )
        )
    return locations


def _location_label(surface, coordinate: Hashable, labeler: LocationLabeler | None) -> str:
    if labeler is not None:
        return labeler(coordinate)
    if hasattr(surface, "region") and isinstance(coordinate, str):
        return surface.region(coordinate).name
    return str(coordinate)


def _wrap_card_text(text: str, *, max_chars: int, max_lines: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if len(candidate) <= max_chars:
            current = candidate
            continue
        lines.append(current)
        current = word
        if len(lines) == max_lines - 1:
            break
    lines.append(current)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
    if len(words) > 1 and len(lines) == max_lines:
        remaining_words = words[len(" ".join(lines).split()):]
        if remaining_words:
            lines[-1] = f"{lines[-1][: max(0, max_chars - 1)]}…"
    return lines
