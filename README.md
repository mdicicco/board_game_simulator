# Board Game Simulator

Reusable Python primitives for building 2D board and card games with `pygame`.

This repository is structured as a small game-simulation toolkit first and a set of example games second. The engine layer provides boards, grids, pieces, cards, decks, dice, players, and a lightweight pygame loop. The example games show how to compose those primitives into complete playable rulesets without introducing separate one-off systems for each game.

## What This Project Includes

- A `Board` abstraction with a central play surface and named buffer zones around it
- Grid primitives for square, triangle, and hex layouts
- A `MapSurface` primitive for irregular polygon-based strategy maps with named regions and an optional PNG overlay
- Reusable `GamePiece` objects with coordinates, colors, overlays, snapping, selection state, and drag support
- Card and deck abstractions for simple card games
- Location-card abstractions for associating cards with board squares, hexes, or named map regions
- Dice and dice-pool primitives
- Player objects with hand, graveyard, score, and metadata storage
- A `BaseGame` loop for pygame event handling, updates, and rendering
- Six complete example games built on those primitives:
  `Checkers`, `War`, `Othello`, `Hex`, `Pig`, and `World Conquest`
- Test coverage for the core rule and state logic

## Example Games

### Checkers

<img src="assets/screenshots/checkers.png" alt="Screenshot of the checkers example" width="720" />

- Uses draggable board pieces on a square grid
- Demonstrates snapping, occupancy queries, captures, promotion, and off-board graveyard zones
- Run with `python3 examples/checkers.py` or `pixi run checkers`

### War

<img src="assets/screenshots/war.png" alt="Screenshot of the war card game example" width="720" />

- Uses cards, decks, players, battle piles, and buffer-zone UI
- Demonstrates draw piles, won piles, face-up and face-down cards, and simple round resolution
- Run with `python3 examples/war.py` or `pixi run war`

### Othello

<img src="assets/screenshots/othello.png" alt="Screenshot of the othello example" width="720" />

- Uses a square grid with click-to-place pieces
- Demonstrates legal move generation, occupancy checks, piece flipping, turn passing, and scoring
- Run with `python3 examples/othello.py` or `pixi run othello`

### Hex

<img src="assets/screenshots/hex.png" alt="Screenshot of the hex example" width="720" />

- Uses the hex grid directly
- Demonstrates hex-cell placement, neighbor traversal, and connected-path win detection
- Run with `python3 examples/hex.py` or `pixi run hex`

### Pig

<img src="assets/screenshots/pig.png" alt="Screenshot of the pig dice game example" width="720" />

- Uses players, score tracking, a die, and board-position tokens
- Demonstrates dice rolling, score banking, turn transitions, and non-grid UI controls
- Run with `python3 examples/pig.py` or `pixi run pig`

### World Conquest

<img src="assets/screenshots/world_conquest.png" alt="Screenshot of the world conquest map example" width="720" />

- Uses the new polygon-based `MapSurface` with a downloaded world-map PNG overlay
- Demonstrates named regions, region centers, adjacency, region ownership, and simple Risk-style reinforce-or-attack turns
- Run with `python3 examples/world_conquest.py` or `pixi run world`

## Engine Features

### Board And Zones

The `Board` primitive provides:

- A rectangular play surface used for active game state
- Four buffer zones around the play surface: top, bottom, left, and right
- Helpers to place pieces into zones for hands, graveyards, status areas, or controls
- Layered rendering for zones, grids, and pieces

This is the foundation for both board-centric examples like `Checkers` and `Othello` and card-centric examples like `War`.

### Grids

The `Grid` primitive supports:

- `square` cells
- `triangle` cells
- `hex` cells
- Configurable rows, columns, cell size, origin, colors, and line width
- Cell-center lookup and point-to-cell detection
- Optional snapping of pieces to cell centers
- Occupancy queries against a set of pieces

Current example usage:

- `Checkers` and `Othello` use the square grid
- `Hex` uses the hex grid
- The triangle grid is implemented in the simulator and ready for additional games

### Map Surfaces

`MapSurface` is the irregular-region counterpart to `Grid`. It supports:

- Arbitrary polygon regions instead of repeated cells
- Named region keys instead of numeric coordinates
- Explicit per-region centers for piece placement and snapping
- Point-to-region hit testing
- Occupancy queries against placed pieces
- Optional adjacency metadata for map-based strategy games
- An optional PNG overlay rendered beneath the region boundaries

Current example usage:

- `World Conquest` uses a downloaded world map overlay and ten named strategic regions

### Pieces And Visual Composition

`GamePiece` is the basic movable object in the system. A piece has:

- Pixel position
- Optional grid coordinate
- Size and shape
- Fill color
- Draggable or fixed behavior
- Selection state
- Arbitrary metadata for game-specific state
- Visual overlays such as labels and outlines

This allows the same piece type to represent:

- Checkers men and kings
- Othello disks
- Hex stones
- Pig score tokens
- World-map army tokens
- Cards, via the `Card` subclass

### Cards And Decks

The card system includes:

- A `Card` class with suit, rank, value, face-up/face-down rendering, and a rectangular card visual
- A `Deck` class with draw, discard, recycle, shuffle, and render helpers
- A helper for creating a standard 52-card deck

This is exercised heavily in `War` and is intended to be reused for additional card games.

### Location Cards

The location-card layer supports Pandemic-style mechanics where cards correspond to board locations:

- `BoardLocation` stores a generic board coordinate plus a human-readable label
- `LocationCard` is a card that carries a `BoardLocation`
- `create_surface_location_deck(...)` builds a location deck directly from a `Grid` or `MapSurface`
- `LocationDeckIndex` lets a game match a drawn card back to a board coordinate or region quickly

This allows multiple decks to refer to the same underlying board spaces without hard-coding separate lookup tables.

### Dice

The dice layer includes:

- A `Die` class with configurable sides, stored current value, and rendering
- A `DicePool` for grouped dice rolling and totals

The `Pig` example uses a single die, but the primitive is generic enough for other dice-driven games.

### Players

The `Player` abstraction keeps per-player state in a reusable shape:

- `hand`
- `graveyard`
- `score`
- free-form `metadata`

This makes it usable for:

- board pieces in hand or captured zones
- card hands and won piles
- numeric score-based games

### Base Pygame Loop

`BaseGame` provides:

- pygame initialization and the main loop
- event handling hooks
- drag lifecycle management for pieces
- update and render hooks

Examples can override only the interaction and rule logic they need while still using a common board and rendering model.

## Feature Coverage By Example

| Example | Square Grid | Hex Grid | Map Surface | Dragging | Click Placement | Cards/Decks | Dice | Players | Buffer Zones | Occupancy Queries | Path / Capture Logic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Checkers | Yes | No | No | Yes | No | No | No | Yes | Yes | Yes | Captures and promotion |
| War | No | No | No | No | Yes | Yes | No | Yes | Yes | No | Battle resolution |
| Othello | Yes | No | No | No | Yes | No | No | Yes | Yes | Yes | Flips and pass logic |
| Hex | No | Yes | No | No | Yes | No | No | Yes | Yes | Yes | Connected-path win check |
| Pig | Yes | No | No | No | Yes | No | Yes | Yes | Yes | No | Score banking and turn busts |
| World Conquest | No | No | Yes | No | Yes | No | Yes | Yes | Yes | Yes | Adjacency and attack resolution |

## Repository Layout

```text
.
├── assets/screenshots/        # README screenshots
├── examples/                  # Complete example games
├── src/board_game_simulator/  # Reusable simulator package
├── tests/                     # Core logic tests
├── scripts/                   # Utility scripts such as screenshot capture
├── pyproject.toml             # Packaging, pytest, and pixi config
└── README.md
```

## Installation

### Option 1: Pixi

Pixi is the cleanest way to run the project in this repository because the `pyproject.toml` already includes Pixi dependencies and tasks.

```bash
pixi install
```

Available tasks:

```bash
pixi run checkers
pixi run war
pixi run othello
pixi run hex
pixi run pig
pixi run world
pixi run test
```

### Option 2: pip

If you prefer a standard Python environment:

```bash
python3 -m pip install -e .[dev]
```

## Running The Examples

You can run any example directly with Python:

```bash
python3 examples/checkers.py
python3 examples/war.py
python3 examples/othello.py
python3 examples/hex.py
python3 examples/pig.py
python3 examples/world_conquest.py
```

## Running Tests

```bash
python3 -m pytest
```

Or with Pixi:

```bash
pixi run test
```

## Using The Simulator In Your Own Games

The reusable package lives under `src/board_game_simulator`. Import the primitives you need and build your own rules on top of them:

```python
from board_game_simulator import Board, Grid, MapSurface, GamePiece, Player, Die, Card, Deck, BaseGame
```

Typical composition looks like:

1. Create a `Board`
2. Add one or more `Grid` instances
3. Create `Player` objects
4. Create pieces, cards, or dice as needed
5. Implement your game rules in a subclass of `BaseGame`
6. Render through the board and override input handling where needed

The examples in `examples/` are intended to be copied from and modified.

## Notes

- The screenshots in this README were generated from the actual example games in this repository using `scripts/capture_screenshots.py`
- The project currently targets Python `>=3.9`
- The triangle grid exists in the engine but does not yet have a dedicated example game
- The world map overlay used by `World Conquest` lives in `assets/maps/` with source attribution beside it
