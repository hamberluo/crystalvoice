"""From switching on to beating Whitney, with a restart after every part."""
import scan_latin
from conftest import DATA, continue_game, to_bedroom
from gbrun import Runner
from tour import EMBER, Tour

CUT = 0x0F


def first_errand(t):
    """From the bedroom to Mr. Pokémon and back to the lab."""
    t.go((7, 0), to="PLAYERS_HOUSE_1F")
    t.go((8, 7), (9, 7), to="NEW_BARK_TOWN")
    t.go((6, 3), to="ELMS_LAB")
    t.go((6, 4))
    t.talk("up")
    assert t.r.read("wPartyCount")[0] == 1
    t.go((4, 11), (5, 11), to="NEW_BARK_TOWN")
    t.edge("left", "ROUTE_29")
    t.edge("left", "CHERRYGROVE_CITY")
    t.edge("up", "ROUTE_30")
    t.go((19, 5), to="MR_POKEMONS_HOUSE")
    t.talk("up")


def back_to_the_lab(t):
    t.go((2, 7), (3, 7), to="ROUTE_30")
    t.edge("down", "CHERRYGROVE_CITY")
    t.edge("right", "ROUTE_29")
    t.edge("right", "NEW_BARK_TOWN")
    t.go((6, 3), to="ELMS_LAB")
    t.go((5, 3))
    t.talk("up")
    t.go((4, 11), (5, 11), to="NEW_BARK_TOWN")


def to_falkner(t):
    t.edge("left", "ROUTE_29")
    t.edge("left", "CHERRYGROVE_CITY")
    t.edge("up", "ROUTE_30")
    t.edge("up", "ROUTE_31")
    t.go((4, 6), (4, 7), to="ROUTE_31_VIOLET_GATE")
    t.go((0, 4), (0, 5), to="VIOLET_CITY")
    t.go((23, 1), to="SPROUT_TOWER_1F")
    t.go((4, 4), to="SPROUT_TOWER_2F")


def flash(t):
    """Up the tower and down again."""
    t.go((15, 3), to="SPROUT_TOWER_1F")
    t.go((0, 6), to="SPROUT_TOWER_2F")
    t.go((8, 14), to="SPROUT_TOWER_3F")
    t.go((8, 3))
    t.talk("up")
    t.go((8, 14), to="SPROUT_TOWER_2F")
    t.go((0, 6), to="SPROUT_TOWER_1F")
    t.go((15, 3), to="SPROUT_TOWER_2F")
    t.go((4, 4), to="SPROUT_TOWER_1F")
    t.go((7, 15), (8, 15), to="VIOLET_CITY")


def gym(t):
    """Falkner is in the cave first."""
    t.go((39, 24), (39, 25), to="ROUTE_31_VIOLET_GATE")
    t.go((9, 4), (9, 5), to="ROUTE_31")
    t.go((34, 5), to="DARK_CAVE_VIOLET_ENTRANCE")
    t.go((6, 2))
    t.settle()
    t.go((3, 15), to="ROUTE_31")
    t.go((4, 6), (4, 7), to="ROUTE_31_VIOLET_GATE")
    t.go((0, 4), (0, 5), to="VIOLET_CITY")
    t.go((18, 17), to="VIOLET_GYM")
    t.go((5, 3))
    t.talk("up")
    assert t.r.read("wJohtoBadges")[0] == 1


def egg(t):
    t.go((4, 17), (5, 17), to="VIOLET_CITY")  # Elm calls
    t.go((31, 25), to="VIOLET_POKECENTER_1F")
    t.visit(10, 2)
    assert t.r.read("wPartyCount")[0] == 2
    t.go((5, 7), (6, 7), to="VIOLET_CITY")


def to_azalea(t):
    t.edge("down", "ROUTE_32")
    t.go((6, 79), to="UNION_CAVE_1F")
    t.go((17, 43), to="ROUTE_33")
    t.edge("left", "AZALEA_TOWN")


def well(t):
    t.go((9, 5), to="KURTS_HOUSE")
    t.visit(3, 2)
    t.go((3, 7), (4, 7), to="AZALEA_TOWN")
    t.go((31, 7), to="SLOWPOKE_WELL_ENTRANCE")
    t.go((7, 5), to="SLOWPOKE_WELL_B1F")
    t.visit(5, 2)


def cart(t, number):
    """The gym's spiders carry the player."""
    t.visit(*t.at(number))


def bugsy(t):
    t.visit(3, 2)
    t.go((3, 7), (4, 7), to="AZALEA_TOWN")
    t.go((10, 15), to="AZALEA_GYM")
    cart(t, 1)
    cart(t, 4)
    t.visit(3, 4)  # the switches
    cart(t, 4)
    t.visit(1, 10)
    cart(t, 4)
    t.visit(7, 3)
    assert t.r.read("wJohtoBadges")[0] == 3


def rival(t):
    cart(t, 4)
    t.visit(1, 10)
    cart(t, 4)
    t.visit(3, 4)
    cart(t, 4)
    cart(t, 1)
    t.go((6, 23), (7, 23), to="AZALEA_TOWN")
    t.go((5, 10), (5, 11))
    t.settle()
    t.go((2, 10), (2, 11), to="ILEX_FOREST_AZALEA_GATE")
    t.go((0, 4), (0, 5), to="ILEX_FOREST")


def forest(t):
    """Farfetch'd runs from the side it is spoken to from."""
    t.visit(*t.at(1))
    t.visit(*t.at(1), [(0, -1)])
    t.visit(*t.at(1), [(0, -1)])
    t.visit(*t.at(1), [(0, 1), (1, 0)])
    t.visit(7, 30)
    t.r.write("wPartyMon1Moves", [EMBER, CUT])
    t.visit(10, 27)
    t.go((3, 7), to="ROUTE_34_ILEX_FOREST_GATE")
    t.go((4, 0), (5, 0), to="ROUTE_34")


def radio_quiz(t):
    t.edge("up", "DAYCARE")  # Lyra shows the way in
    t.go((0, 4), (0, 5), to="ROUTE_34")
    t.edge("up", "GOLDENROD_CITY")
    t.go((9, 15), to="RADIO_TOWER_1F")
    t.go((12, 4))
    t.no, t.asked = {3, 4, 5}, 0
    t.talk("down")
    assert t.asked == 6
    t.go((2, 7), (3, 7), to="GOLDENROD_CITY")


def whitney(t):
    t.go((28, 7), to="GOLDENROD_GYM")
    t.visit(8, 3)
    t.go((8, 5))  # she cries until the player leaves
    t.settle()
    t.visit(8, 3)
    assert t.r.read("wJohtoBadges")[0] == 7


ROUTE = [first_errand, back_to_the_lab, to_falkner, flash, gym, egg, to_azalea, well, bugsy, rival, forest, radio_quiz, whitney]


def test_tour(rom_zh, tmp_path):
    """The cartridge is taken out after every part; no English comes up on the way."""
    sav = None
    for part in ROUTE:
        with Runner(rom_zh, sav) as r:
            tour = Tour(r)
            if sav:
                continue_game(r)
            else:
                to_bedroom(r)
            part(tour)
            tour.settle()
            sav = tmp_path / f"{part.__name__}.sav"
            sav.write_bytes(tour.save())
            assert not tour.english.keys() - {"Milky"}  # nicknames keep their letters


def test_the_scanner_sees_english(rom_en):
    with Runner(rom_en, DATA / "en-3.3.0.sav") as r:
        continue_game(r)
        r.press("start")
        r.wait(60)
        assert [w for w, _, _ in scan_latin.words(r.image())] == ["Bag", "Save", "Options", "Exit"]
