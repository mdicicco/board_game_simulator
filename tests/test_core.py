from __future__ import annotations

from board_game_simulator import (
    BoardLocation,
    Deck,
    Die,
    GamePiece,
    Grid,
    LocationCard,
    LocationDeckIndex,
    MapRegion,
    MapSurface,
    Player,
    create_location_deck,
    create_surface_location_deck,
)
from board_game_simulator.cards import Card
from examples.checkers import CheckersGame
from examples.hex import HexGame
from examples.othello import OthelloGame
from examples.pig import PigGame
from examples.war import WarGame
from examples.world_conquest import WorldConquestGame


def test_square_grid_lookup_and_snap() -> None:
    grid = Grid("square", rows=8, cols=8, cell_size=40, origin=(20, 30))
    assert grid.cell_center((2, 3)) == (160.0, 130.0)
    assert grid.cell_at_point((161, 131)) == (2, 3)


def test_hex_grid_center_lookup() -> None:
    grid = Grid("hex", rows=4, cols=4, cell_size=20, origin=(10, 15))
    center = grid.cell_center((1, 2))
    assert grid.cell_at_point(center) == (1, 2)


def test_map_surface_lookup_and_snap() -> None:
    surface = MapSurface(
        regions=[
            MapRegion(
                key="west",
                name="West",
                polygon=((0, 0), (50, 0), (50, 40), (0, 40)),
                center=(25, 20),
            ),
            MapRegion(
                key="east",
                name="East",
                polygon=((50, 0), (100, 0), (100, 40), (50, 40)),
                center=(75, 20),
            ),
        ],
        origin=(10, 20),
        size=(100, 40),
        source_size=(100, 40),
    )
    assert surface.cell_at_point((30, 35)) == "west"
    assert surface.snap_point((80, 30)) == (85.0, 40.0)


def test_piece_placement_and_occupancy() -> None:
    grid = Grid("square", rows=4, cols=4, cell_size=50)
    piece = GamePiece(name="pawn")
    piece.place_on_grid(grid, (1, 2))
    assert piece.grid_position == (1, 2)
    assert grid.is_occupied((1, 2), [piece])


def test_die_roll_stays_in_range() -> None:
    die = Die(sides=12)
    value = die.roll()
    assert 1 <= value <= 12


def test_deck_draw_and_player_recycle() -> None:
    cards = [Card(name=f"Card {index}", rank="2", suit="Clubs") for index in range(4)]
    deck = Deck(cards=cards.copy())
    drawn = deck.draw(2)
    player = Player("Tester", hand=drawn, graveyard=deck.cards.copy())
    player.recycle_graveyard_to_hand()
    assert len(player.hand) == 4
    assert len(player.graveyard) == 0


def test_location_card_matches_square_grid_coordinate() -> None:
    location = BoardLocation(coordinate=(2, 3), label="Delta Hub", surface_name="board")
    card = LocationCard.from_location(location, face_up=True)
    assert card.matches_location((2, 3), surface_name="board")
    assert not card.matches_location((2, 2), surface_name="board")


def test_surface_location_deck_supports_map_regions() -> None:
    surface = MapSurface(
        regions=[
            MapRegion(
                key="alpha",
                name="Alpha",
                polygon=((0, 0), (60, 0), (60, 50), (0, 50)),
                center=(30, 25),
            ),
            MapRegion(
                key="beta",
                name="Beta",
                polygon=((60, 0), (120, 0), (120, 50), (60, 50)),
                center=(90, 25),
            ),
        ],
        origin=(0, 0),
        size=(120, 50),
        source_size=(120, 50),
    )
    deck = create_surface_location_deck(surface, surface_name="world", label="Infection")
    index = LocationDeckIndex.from_deck(deck)
    card = index.card_for_location("beta", surface_name="world")
    assert card is not None
    assert card.location is not None
    assert card.location.label == "Beta"


def test_create_location_deck_preserves_drawn_card_location() -> None:
    deck = create_location_deck(
        [
            BoardLocation(coordinate="atlanta", label="Atlanta", surface_name="cities"),
            BoardLocation(coordinate="chicago", label="Chicago", surface_name="cities"),
        ],
        label="Player Cities",
    )
    drawn = deck.draw(1)[0]
    assert isinstance(drawn, LocationCard)
    assert drawn.location is not None
    assert drawn.location.coordinate in {"atlanta", "chicago"}
    assert drawn.matches_location(drawn.location.coordinate, surface_name="cities")


def test_checkers_initial_setup_and_legal_move_generation() -> None:
    game = CheckersGame()
    assert len(game.players["Red"].hand) == 12
    assert len(game.players["Black"].hand) == 12
    piece = next(
        active_piece
        for active_piece in game.players["Red"].hand
        if active_piece.grid_position == (2, 1)
    )
    destinations = {move.destination for move in game.legal_moves_for_piece(piece)}
    assert destinations == {(3, 0), (3, 2)}


def test_war_round_preserves_total_card_count() -> None:
    game = WarGame(seed=7)
    before = game.total_cards("North") + game.total_cards("South")
    game.play_round()
    after = game.total_cards("North") + game.total_cards("South")
    assert before == 52
    assert after == 52


def test_othello_opening_move_flips_a_disk() -> None:
    game = OthelloGame()
    legal_moves = set(game.legal_moves("Black"))
    assert legal_moves == {(2, 3), (3, 2), (4, 5), (5, 4)}
    assert game.play_move((2, 3))
    flipped = game.occupied_piece((3, 3))
    assert flipped is not None
    assert game.piece_owner(flipped) == "Black"


def test_hex_blue_path_detection() -> None:
    game = HexGame(size=5)
    for coordinate in [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)]:
        game.create_piece("Blue", coordinate)
    assert game.check_winner("Blue")
    assert not game.check_winner("Red")


def test_pig_roll_and_hold_updates_scores() -> None:
    game = PigGame(seed=3)
    assert game.roll_turn(forced_value=5) == 5
    assert game.turn_total == 5
    assert game.hold_turn()
    assert game.players["Blue"].score == 5
    assert game.current_player == "Red"
    assert game.roll_turn(forced_value=1) == 1
    assert game.turn_total == 0
    assert game.current_player == "Blue"


def test_world_conquest_attack_captures_adjacent_region() -> None:
    game = WorldConquestGame(seed=5)
    assert game.perform_attack(
        "north_america",
        "central_america",
        attack_roll=6,
        defense_roll=1,
    )
    captured = game.region_token("central_america")
    assert game.token_owner(captured) == "Blue"
    assert captured.metadata["armies"] == 1
