#!/usr/bin/env python3
"""Generate the Barnyard Baash pixel fonts (original designs, Phoenix Feather Studios).

    python tools/gen_fonts.py                   build both TTFs, then round-trip check them
    python tools/gen_fonts.py --specimens DIR   also write specimen PNGs and check that the
                                                TTF renders pixel-identical to the bitmaps

Outputs: assets/fonts/barnyard_small.ttf and assets/fonts/barnyard_big.ttf.
Output bytes are deterministic (fixed timestamps, sorted data).

How a glyph is drawn
--------------------
Each glyph is an ASCII-art string: '#' is a lit pixel, '.' is empty. Rows run from the
cap-height line downward; the last cap row sits ON the baseline. A glyph has either
`cap` rows (nothing below the baseline) or `cap + desc` rows (uses the descender).
The art width is the ink width; the advance is width + 1 (one pixel of letter spacing).

Metrics
-------
unitsPerEm 1000 and one font pixel = 125 units, so in Godot font_size 8 draws one font
pixel per screen pixel (16 = 2x, 24 = 3x). Every outline edge lands on a whole pixel.
Import settings in Godot: Antialiasing None, Hinting None, Subpixel Positioning Disabled.
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

UPM = 1000
PX = 125  # font units per font pixel
ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "assets" / "fonts"
# Fixed head.created / head.modified (seconds since 1904-01-01) so rebuilds are byte-identical.
# 2026-09-28 00:00:00 UTC = unix 1790553600; the Mac epoch offset is 2082844800.
FIXED_TIMESTAMP = 1790553600 + 2082844800
DESIGNER = "Phoenix Feather Studios"


# =====================================================================================
#  BARNYARD SMALL  -  cap 7, x-height 5, descender 2, ascent 8 / descent 2 (10 px line)
# =====================================================================================

SMALL_NOTDEF = """
#####
#...#
#...#
#...#
#...#
#...#
#####
"""

SMALL_ART = {
    " ": """
        ..
        ..
        ..
        ..
        ..
        ..
        ..
    """,
    "!": """
        #
        #
        #
        #
        #
        .
        #
    """,
    '"': """
        #.#
        #.#
        ...
        ...
        ...
        ...
        ...
    """,
    "#": """
        .#.#.
        .#.#.
        #####
        .#.#.
        #####
        .#.#.
        .#.#.
    """,
    "$": """
        ..#..
        .####
        #.#..
        .###.
        ..#.#
        ####.
        ..#..
    """,
    "%": """
        ##..#
        ##..#
        ...#.
        ..#..
        .#...
        #..##
        #..##
    """,
    "&": """
        .##..
        #..#.
        #.#..
        .#...
        #.#.#
        #..#.
        .##.#
    """,
    "'": """
        #
        #
        .
        .
        .
        .
        .
    """,
    "(": """
        ..#
        .#.
        #..
        #..
        #..
        .#.
        ..#
    """,
    ")": """
        #..
        .#.
        ..#
        ..#
        ..#
        .#.
        #..
    """,
    "*": """
        .....
        ..#..
        #.#.#
        .###.
        #.#.#
        ..#..
        .....
    """,
    "+": """
        .....
        ..#..
        ..#..
        #####
        ..#..
        ..#..
        .....
    """,
    ",": """
        ..
        ..
        ..
        ..
        ..
        ..
        .#
        #.
        ..
    """,
    "-": """
        ....
        ....
        ....
        ####
        ....
        ....
        ....
    """,
    ".": """
        .
        .
        .
        .
        .
        .
        #
    """,
    "/": """
        ..#
        ..#
        .#.
        .#.
        .#.
        #..
        #..
    """,
    "0": """
        .###.
        #...#
        #..##
        #.#.#
        ##..#
        #...#
        .###.
    """,
    "1": """
        .#.
        ##.
        .#.
        .#.
        .#.
        .#.
        ###
    """,
    "2": """
        .###.
        #...#
        ....#
        ...#.
        ..#..
        .#...
        #####
    """,
    "3": """
        .###.
        #...#
        ....#
        ..##.
        ....#
        #...#
        .###.
    """,
    "4": """
        ...#.
        ..##.
        .#.#.
        #..#.
        #####
        ...#.
        ...#.
    """,
    "5": """
        #####
        #....
        ####.
        ....#
        ....#
        #...#
        .###.
    """,
    "6": """
        ..##.
        .#...
        #....
        ####.
        #...#
        #...#
        .###.
    """,
    "7": """
        #####
        ....#
        ...#.
        ..#..
        ..#..
        ..#..
        ..#..
    """,
    "8": """
        .###.
        #...#
        #...#
        .###.
        #...#
        #...#
        .###.
    """,
    "9": """
        .###.
        #...#
        #...#
        .####
        ....#
        ...#.
        .##..
    """,
    ":": """
        .
        .
        #
        .
        .
        .
        #
    """,
    ";": """
        ..
        ..
        .#
        ..
        ..
        ..
        .#
        #.
        ..
    """,
    "<": """
        ...
        ..#
        .#.
        #..
        .#.
        ..#
        ...
    """,
    "=": """
        ....
        ....
        ####
        ....
        ####
        ....
        ....
    """,
    ">": """
        ...
        #..
        .#.
        ..#
        .#.
        #..
        ...
    """,
    "?": """
        .###.
        #...#
        ....#
        ...#.
        ..#..
        .....
        ..#..
    """,
    "@": """
        .###.
        #...#
        #.###
        #.#.#
        #.##.
        #....
        .###.
    """,
    "A": """
        .###.
        #...#
        #...#
        #####
        #...#
        #...#
        #...#
    """,
    "B": """
        ####.
        #...#
        #...#
        ####.
        #...#
        #...#
        ####.
    """,
    "C": """
        .###.
        #...#
        #....
        #....
        #....
        #...#
        .###.
    """,
    "D": """
        ####.
        #...#
        #...#
        #...#
        #...#
        #...#
        ####.
    """,
    "E": """
        #####
        #....
        #....
        ####.
        #....
        #....
        #####
    """,
    "F": """
        #####
        #....
        #....
        ####.
        #....
        #....
        #....
    """,
    "G": """
        .###.
        #...#
        #....
        #.###
        #...#
        #...#
        .###.
    """,
    "H": """
        #...#
        #...#
        #...#
        #####
        #...#
        #...#
        #...#
    """,
    "I": """
        ###
        .#.
        .#.
        .#.
        .#.
        .#.
        ###
    """,
    "J": """
        ...#
        ...#
        ...#
        ...#
        #..#
        #..#
        .##.
    """,
    "K": """
        #...#
        #..#.
        #.#..
        ##...
        #.#..
        #..#.
        #...#
    """,
    "L": """
        #...
        #...
        #...
        #...
        #...
        #...
        ####
    """,
    "M": """
        #...#
        ##.##
        #.#.#
        #.#.#
        #...#
        #...#
        #...#
    """,
    "N": """
        #...#
        #...#
        ##..#
        #.#.#
        #..##
        #...#
        #...#
    """,
    "O": """
        .###.
        #...#
        #...#
        #...#
        #...#
        #...#
        .###.
    """,
    "P": """
        ####.
        #...#
        #...#
        ####.
        #....
        #....
        #....
    """,
    "Q": """
        .###.
        #...#
        #...#
        #...#
        #.#.#
        #..#.
        .##.#
    """,
    "R": """
        ####.
        #...#
        #...#
        ####.
        #.#..
        #..#.
        #...#
    """,
    "S": """
        .###.
        #...#
        #....
        .###.
        ....#
        #...#
        .###.
    """,
    "T": """
        #####
        ..#..
        ..#..
        ..#..
        ..#..
        ..#..
        ..#..
    """,
    "U": """
        #...#
        #...#
        #...#
        #...#
        #...#
        #...#
        .###.
    """,
    "V": """
        #...#
        #...#
        #...#
        #...#
        .#.#.
        .#.#.
        ..#..
    """,
    "W": """
        #...#
        #...#
        #...#
        #.#.#
        #.#.#
        #.#.#
        .#.#.
    """,
    "X": """
        #...#
        #...#
        .#.#.
        ..#..
        .#.#.
        #...#
        #...#
    """,
    "Y": """
        #...#
        #...#
        .#.#.
        ..#..
        ..#..
        ..#..
        ..#..
    """,
    "Z": """
        #####
        ....#
        ...#.
        ..#..
        .#...
        #....
        #####
    """,
    "[": """
        ##
        #.
        #.
        #.
        #.
        #.
        ##
    """,
    "\\": """
        #..
        #..
        .#.
        .#.
        .#.
        ..#
        ..#
    """,
    "]": """
        ##
        .#
        .#
        .#
        .#
        .#
        ##
    """,
    "^": """
        ..#..
        .#.#.
        #...#
        .....
        .....
        .....
        .....
    """,
    "_": """
        .....
        .....
        .....
        .....
        .....
        .....
        .....
        #####
        .....
    """,
    "`": """
        #.
        .#
        ..
        ..
        ..
        ..
        ..
    """,
    "a": """
        .....
        .....
        .###.
        ....#
        .####
        #...#
        .####
    """,
    "b": """
        #....
        #....
        ####.
        #...#
        #...#
        #...#
        ####.
    """,
    "c": """
        ....
        ....
        .###
        #...
        #...
        #...
        .###
    """,
    "d": """
        ....#
        ....#
        .####
        #...#
        #...#
        #...#
        .####
    """,
    "e": """
        .....
        .....
        .###.
        #...#
        #####
        #....
        .###.
    """,
    "f": """
        ..##
        .#..
        ###.
        .#..
        .#..
        .#..
        .#..
    """,
    "g": """
        .....
        .....
        .####
        #...#
        #...#
        #...#
        .####
        ....#
        .###.
    """,
    "h": """
        #....
        #....
        ####.
        #...#
        #...#
        #...#
        #...#
    """,
    "i": """
        #
        .
        #
        #
        #
        #
        #
    """,
    "j": """
        ..#
        ...
        ..#
        ..#
        ..#
        ..#
        ..#
        ..#
        ##.
    """,
    "k": """
        #...
        #...
        #..#
        #.#.
        ##..
        #.#.
        #..#
    """,
    "l": """
        #.
        #.
        #.
        #.
        #.
        #.
        .#
    """,
    "m": """
        .....
        .....
        ##.#.
        #.#.#
        #.#.#
        #.#.#
        #.#.#
    """,
    "n": """
        .....
        .....
        ####.
        #...#
        #...#
        #...#
        #...#
    """,
    "o": """
        .....
        .....
        .###.
        #...#
        #...#
        #...#
        .###.
    """,
    "p": """
        .....
        .....
        ####.
        #...#
        #...#
        #...#
        ####.
        #....
        #....
    """,
    "q": """
        .....
        .....
        .####
        #...#
        #...#
        #...#
        .####
        ....#
        ....#
    """,
    "r": """
        ....
        ....
        #.##
        ##..
        #...
        #...
        #...
    """,
    "s": """
        .....
        .....
        .####
        #....
        .###.
        ....#
        ####.
    """,
    "t": """
        ....
        .#..
        ###.
        .#..
        .#..
        .#..
        ..##
    """,
    "u": """
        .....
        .....
        #...#
        #...#
        #...#
        #...#
        .####
    """,
    "v": """
        .....
        .....
        #...#
        #...#
        #...#
        .#.#.
        ..#..
    """,
    "w": """
        .....
        .....
        #...#
        #...#
        #.#.#
        #.#.#
        .#.#.
    """,
    "x": """
        .....
        .....
        #...#
        .#.#.
        ..#..
        .#.#.
        #...#
    """,
    "y": """
        .....
        .....
        #...#
        #...#
        #...#
        #...#
        .####
        ....#
        .###.
    """,
    "z": """
        .....
        .....
        #####
        ...#.
        ..#..
        .#...
        #####
    """,
    "{": """
        ..##
        .#..
        .#..
        #...
        .#..
        .#..
        ..##
    """,
    "|": """
        #
        #
        #
        #
        #
        #
        #
        #
        #
    """,
    "}": """
        ##..
        ..#.
        ..#.
        ...#
        ..#.
        ..#.
        ##..
    """,
    "~": """
        .....
        .....
        .#...
        #.#.#
        ...#.
        .....
        .....
    """,
    "°": """
        .#.
        #.#
        .#.
        ...
        ...
        ...
        ...
    """,  # degree
    "×": """
        ...
        ...
        #.#
        .#.
        #.#
        ...
        ...
    """,  # multiply
    "—": """
        .......
        .......
        .......
        #######
        .......
        .......
        .......
    """,  # em dash
    "‘": """
        .#
        #.
        #.
        ..
        ..
        ..
        ..
    """,  # left single quote
    "’": """
        .#
        .#
        #.
        ..
        ..
        ..
        ..
    """,  # right single quote
    "“": """
        .#..#
        #..#.
        #..#.
        .....
        .....
        .....
        .....
    """,  # left double quote
    "”": """
        .#..#
        .#..#
        #..#.
        .....
        .....
        .....
        .....
    """,  # right double quote
    "•": """
        ..
        ..
        ..
        ##
        ##
        ..
        ..
    """,  # bullet
    "…": """
        .....
        .....
        .....
        .....
        .....
        .....
        #.#.#
    """,  # ellipsis
    "←": """
        ......
        ..#...
        .##...
        ######
        .##...
        ..#...
        ......
    """,  # left arrow
    "↑": """
        ..#..
        .###.
        #####
        ..#..
        ..#..
        ..#..
        ..#..
    """,  # up arrow
    "→": """
        ......
        ...#..
        ...##.
        ######
        ...##.
        ...#..
        ......
    """,  # right arrow
    "↓": """
        ..#..
        ..#..
        ..#..
        ..#..
        #####
        .###.
        ..#..
    """,  # down arrow
    "★": """
        ...#...
        ..###..
        #######
        .#####.
        ..###..
        .##.##.
        .#...#.
    """,  # black star
    "♥": """
        .##.##.
        #######
        #######
        #######
        .#####.
        ..###..
        ...#...
    """,  # black heart suit
}

# =====================================================================================
#  BARNYARD BIG  -  caps 9, 2 px strokes, descender 2, ascent 10 / descent 2 (12 px line)
# =====================================================================================

BIG_NOTDEF = """
#######
#.....#
#.....#
#.....#
#.....#
#.....#
#.....#
#.....#
#######
"""

BIG_ART = {
    " ": """
        ...
        ...
        ...
        ...
        ...
        ...
        ...
        ...
        ...
    """,
    "!": """
        ###
        ###
        ###
        .##
        .##
        .#.
        ...
        .##
        .##
    """,
    '"': """
        ##.##
        ##.##
        ##.##
        .....
        .....
        .....
        .....
        .....
        .....
    """,
    "#": """
        .##..##.
        .##..##.
        ########
        ########
        .##..##.
        ########
        ########
        .##..##.
        .##..##.
    """,
    "%": """
        ##....##
        ##...##.
        ....##..
        ....##..
        ...##...
        ..##....
        ..##....
        .##...##
        ##....##
    """,
    "&": """
        .####...
        ##..##..
        ##..##..
        .####...
        ####..##
        ##.####.
        ##..##..
        #######.
        .###.###
    """,
    "'": """
        ##
        ##
        #.
        ..
        ..
        ..
        ..
        ..
        ..
    """,
    "(": """
        ..##
        .##.
        ##..
        ##..
        ##..
        ##..
        ##..
        .##.
        ..##
    """,
    ")": """
        ##..
        .##.
        ..##
        ..##
        ..##
        ..##
        ..##
        .##.
        ##..
    """,
    "*": """
        ......
        ..##..
        ######
        .####.
        .####.
        ##..##
        ......
        ......
        ......
    """,
    "+": """
        ......
        ......
        ..##..
        ..##..
        ######
        ######
        ..##..
        ..##..
        ......
    """,
    ",": """
        ..
        ..
        ..
        ..
        ..
        ..
        ..
        ##
        ##
        .#
        #.
    """,
    "-": """
        .....
        .....
        .....
        .....
        #####
        #####
        .....
        .....
        .....
    """,
    ".": """
        ..
        ..
        ..
        ..
        ..
        ..
        ..
        ##
        ##
    """,
    "/": """
        ....##
        ....##
        ...##.
        ...##.
        ..##..
        .##...
        .##...
        ##....
        ##....
    """,
    "0": """
        .#####.
        #######
        ##...##
        ##..###
        ##.#.##
        ###..##
        ##...##
        #######
        .#####.
    """,
    "1": """
        ..##..
        .###..
        ####..
        ..##..
        ..##..
        ..##..
        ..##..
        ######
        ######
    """,
    "2": """
        .#####.
        #######
        ##...##
        ....###
        ...###.
        ..###..
        .###...
        #######
        #######
    """,
    "3": """
        .#####.
        #######
        .....##
        ..####.
        ..#####
        .....##
        ##...##
        #######
        .#####.
    """,
    "4": """
        ##..##.
        ##..##.
        ##..##.
        ##..##.
        #######
        #######
        ....##.
        ....##.
        ....##.
    """,
    "5": """
        #######
        #######
        ##.....
        ######.
        #######
        .....##
        ##...##
        #######
        .#####.
    """,
    "6": """
        .#####.
        #######
        ##.....
        ######.
        #######
        ##...##
        ##...##
        #######
        .#####.
    """,
    "7": """
        #######
        #######
        .....##
        ....##.
        ...##..
        ..##...
        ..##...
        ..##...
        ..##...
    """,
    "8": """
        .#####.
        #######
        ##...##
        .#####.
        #######
        ##...##
        ##...##
        #######
        .#####.
    """,
    "9": """
        .#####.
        #######
        ##...##
        ##...##
        #######
        .######
        .....##
        #######
        .#####.
    """,
    ":": """
        ..
        ..
        ##
        ##
        ..
        ..
        ..
        ##
        ##
    """,
    ";": """
        ..
        ..
        ##
        ##
        ..
        ..
        ..
        ##
        ##
        .#
        #.
    """,
    "<": """
        .....
        ...##
        .###.
        ##...
        ##...
        .###.
        ...##
        .....
        .....
    """,
    "=": """
        ......
        ......
        ######
        ######
        ......
        ######
        ######
        ......
        ......
    """,
    ">": """
        .....
        ##...
        .###.
        ...##
        ...##
        .###.
        ##...
        .....
        .....
    """,
    "?": """
        .#####.
        #######
        ##...##
        ....###
        ...###.
        ...##..
        .......
        ...##..
        ...##..
    """,
    "A": """
        ..###..
        .#####.
        ##...##
        ##...##
        ##..###
        #######
        ###..##
        ##...##
        ##...##
    """,
    "B": """
        ######.
        #######
        ##...##
        ######.
        #######
        ##...##
        ##...##
        #######
        ######.
    """,
    "C": """
        .######
        #######
        ##....#
        ##.....
        ##.....
        ##.....
        ##....#
        #######
        .######
    """,
    "D": """
        ######.
        #######
        ##...##
        ##...##
        ##...##
        ##...##
        ##...##
        #######
        ######.
    """,
    "E": """
        ######.
        ######.
        ##...#.
        #####..
        #####..
        ##.....
        ##....#
        #######
        #######
    """,
    "F": """
        #######
        #######
        ##....#
        #####..
        #####..
        ##.....
        ##.....
        ##.....
        ##.....
    """,
    "G": """
        .######
        #######
        ##....#
        ##.....
        ##..###
        ##...##
        ##...##
        #######
        .#####.
    """,
    "H": """
        ##...##
        ##...##
        ##...##
        ##..###
        #######
        ###..##
        ##...##
        ##...##
        ##...##
    """,
    # Plain bar on purpose. Every serifed I tried rendered its top serif 1 px too high in
    # Godot 4.6.2 with the default "Light" hinting (FreeType autohinter); the bar is exact
    # under both Light and None.
    "I": """
        ##
        ##
        ##
        ##
        ##
        ##
        ##
        ##
        ##
    """,
    "J": """
        .....##
        .....##
        .....##
        .....##
        .....##
        ##...##
        ##...##
        #######
        .#####.
    """,
    "K": """
        ##...##.
        ##..##..
        ##.##...
        ####....
        ###.....
        ####....
        ##.##...
        ##..##..
        ##...###
    """,
    "L": """
        ##....
        ##....
        ##....
        ##....
        ##....
        ##....
        ##...#
        ######
        ######
    """,
    "M": """
        ##.....##
        ###...###
        ####.####
        ##.###.##
        ##..#..##
        ##.....##
        ##.....##
        ##.....##
        ##.....##
    """,
    "N": """
        ###...##
        ####..##
        ####..##
        ##.##.##
        ##.##.##
        ##..####
        ##..####
        ##...###
        ##...###
    """,
    "O": """
        .#####.
        #######
        ##...##
        ##...##
        ##...##
        ##...##
        ##...##
        #######
        .#####.
    """,
    "P": """
        ######.
        #######
        ##...##
        ##...##
        #######
        ######.
        ##.....
        ##.....
        ##.....
    """,
    "Q": """
        .#####.
        #######
        ##...##
        ##...##
        ##...##
        ##...##
        ##..###
        #######
        .######
        .....##
        .......
    """,
    "R": """
        ######..
        #######.
        ##...##.
        ##...##.
        ######..
        #####...
        ##.##...
        ##..##..
        ##...###
    """,
    "S": """
        .######
        #######
        ##....#
        ######.
        .######
        .....##
        #....##
        #######
        ######.
    """,
    "T": """
        ########
        ########
        #..##..#
        ...##...
        ...##...
        ...##...
        ...##...
        ...##...
        ...##...
    """,
    "U": """
        ##...##
        ##...##
        ##...##
        ##...##
        ##...##
        ##...##
        ##...##
        #######
        .#####.
    """,
    "V": """
        ##....##
        ##....##
        ##....##
        ##....##
        .##..##.
        .##..##.
        ..####..
        ..####..
        ...##...
    """,
    "W": """
        ##.....##
        ##.....##
        ##.....##
        ##.....##
        ##..#..##
        ##.###.##
        ####.####
        ###...###
        ##.....##
    """,
    "X": """
        ##....##
        ##....##
        .##..##.
        ..####..
        ...##...
        ..####..
        .##..##.
        ##....##
        ##....##
    """,
    "Y": """
        ##....##
        ##....##
        .##..##.
        ..####..
        ...##...
        ...##...
        ...##...
        ...##...
        ...##...
    """,
    "Z": """
        #######
        #######
        #...##.
        ...##..
        ..##...
        .##....
        ##....#
        #######
        #######
    """,
    "_": """
        .......
        .......
        .......
        .......
        .......
        .......
        .......
        .......
        .......
        #######
        #######
    """,
    "★": """
        ....#....
        ...###...
        ...###...
        #########
        .#######.
        ..#####..
        ..#####..
        .###.###.
        .##...##.
    """,  # black star
    "♥": """
        .........
        .##...##.
        ####.####
        #########
        #########
        .#######.
        ..#####..
        ...###...
        ....#....
    """,  # black heart suit
}

# Lowercase in the big font reuses the capitals so any string renders.
BIG_ALIASES = {chr(c): chr(c - 32) for c in range(ord("a"), ord("z") + 1)}
SMALL_ALIASES: dict[str, str] = {}
for _aliases in (BIG_ALIASES, SMALL_ALIASES):
    _aliases[" "] = " "  # no-break space

SMALL_REQUIRED = [chr(c) for c in range(32, 127)] + list(
    "←↑→↓★♥•×°…—“”’"
)
BIG_REQUIRED = (
    [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    + [chr(c) for c in range(ord("a"), ord("z") + 1)]
    + [chr(c) for c in range(ord("0"), ord("9") + 1)]
    + list("!?.,:;-+'\"/%&#()*=<>_ ★♥")
)


# =====================================================================================
#  Font specs
# =====================================================================================


@dataclass
class FontSpec:
    family: str
    filename: str
    cap: int  # px from baseline to cap height (rows above baseline in the art)
    desc: int  # descender rows in the art
    ascent: int  # px above baseline in the line box (hhea / OS2 / win)
    descent: int  # px below baseline in the line box
    x_height: int
    art: dict
    notdef: str
    aliases: dict
    required: list
    weight: int = 400
    bitmaps: dict = field(default_factory=dict)

    def __post_init__(self):
        self.bitmaps[".notdef"] = parse_art(self.notdef, ".notdef", self)
        for ch, art in self.art.items():
            self.bitmaps[ch] = parse_art(art, ch, self)

    @property
    def path(self) -> Path:
        return FONT_DIR / self.filename

    @property
    def rows(self) -> int:
        return self.cap + self.desc

    def lookup(self, ch: str) -> str:
        """Key of the bitmap that renders `ch` (alias-aware, .notdef if missing)."""
        if ch in self.bitmaps:
            return ch
        if ch in self.aliases:
            return self.aliases[ch]
        return ".notdef"


def parse_art(art: str, name: str, spec: FontSpec) -> np.ndarray:
    lines = [ln.strip() for ln in textwrap.dedent(art).strip("\n").splitlines()]
    lines = [ln for ln in lines if ln]
    if len(lines) not in (spec.cap, spec.cap + spec.desc):
        raise ValueError(f"{spec.family} {name!r}: {len(lines)} rows, expected {spec.cap} or {spec.rows}")
    width = len(lines[0])
    for ln in lines:
        if len(ln) != width or set(ln) - set("#."):
            raise ValueError(f"{spec.family} {name!r}: ragged or invalid row {ln!r}")
    bm = np.zeros((spec.rows, width), dtype=bool)
    for r, ln in enumerate(lines):
        bm[r] = [c == "#" for c in ln]
    return bm


SMALL = FontSpec(
    family="Barnyard Small",
    filename="barnyard_small.ttf",
    cap=7,
    desc=2,
    ascent=8,
    descent=2,
    x_height=5,
    art=SMALL_ART,
    notdef=SMALL_NOTDEF,
    aliases=SMALL_ALIASES,
    required=SMALL_REQUIRED,
)
BIG = FontSpec(
    family="Barnyard Big",
    filename="barnyard_big.ttf",
    cap=9,
    desc=2,
    ascent=10,
    descent=2,
    x_height=9,
    art=BIG_ART,
    notdef=BIG_NOTDEF,
    aliases=BIG_ALIASES,
    required=BIG_REQUIRED,
)
SPECS = [SMALL, BIG]


# =====================================================================================
#  Outline + TTF building
# =====================================================================================


def bitmap_rects(bm: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Cover the lit pixels with disjoint rectangles (x0, row0, x1, row1), half-open.

    Horizontal runs are found per row; a run that repeats with the same x-extent on the
    next row extends the rectangle downward instead of starting a new one.
    """
    rows, cols = bm.shape
    rects = []
    active: dict[tuple[int, int], int] = {}
    for r in range(rows + 1):
        runs = set()
        if r < rows:
            c = 0
            while c < cols:
                if bm[r, c]:
                    start = c
                    while c < cols and bm[r, c]:
                        c += 1
                    runs.add((start, c))
                else:
                    c += 1
        for key in sorted(active):
            if key not in runs:
                rects.append((key[0], active.pop(key), key[1], r))
        for key in sorted(runs):
            active.setdefault(key, r)
    return sorted(rects, key=lambda t: (t[1], t[0]))


def glyph_name(key: str) -> str:
    if key == ".notdef":
        return key
    from fontTools.agl import UV2AGL

    cp = ord(key)
    return UV2AGL.get(cp, f"uni{cp:04X}")


def build_font(spec: FontSpec) -> Path:
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables import ttProgram

    keys = [".notdef"] + sorted((k for k in spec.bitmaps if k != ".notdef"), key=ord)
    names = {k: glyph_name(k) for k in keys}
    assert len(set(names.values())) == len(names), "duplicate glyph names"

    glyphs, metrics = {}, {}
    for k in keys:
        bm = spec.bitmaps[k]
        pen = TTGlyphPen(None)
        rects = bitmap_rects(bm)
        for x0, r0, x1, r1 in rects:
            X0, X1 = x0 * PX, x1 * PX
            YT, YB = (spec.cap - r0) * PX, (spec.cap - r1) * PX
            # Clockwise (TrueType outer contour): up the left, across the top, down the right.
            pen.moveTo((X0, YB))
            pen.lineTo((X0, YT))
            pen.lineTo((X1, YT))
            pen.lineTo((X1, YB))
            pen.closePath()
        glyphs[names[k]] = pen.glyph()
        lsb = min((r[0] for r in rects), default=0) * PX
        metrics[names[k]] = ((bm.shape[1] + 1) * PX, lsb)

    cmap = {ord(k): names[k] for k in keys if k != ".notdef"}
    for src, dst in spec.aliases.items():
        cmap[ord(src)] = names[dst]

    asc, desc = spec.ascent * PX, spec.descent * PX
    ps_name = spec.family.replace(" ", "") + "-Regular"

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupHead(  # replaces the default head so the timestamps are fixed
        unitsPerEm=UPM,
        fontRevision=1.0,
        created=FIXED_TIMESTAMP,
        modified=FIXED_TIMESTAMP,
        flags=0x000B,  # baseline y=0, lsb x=0, integer ppem
        lowestRecPPEM=8,
    )
    fb.font.recalcTimestamp = False
    fb.setupGlyphOrder([names[k] for k in keys])
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=asc, descent=-desc, lineGap=0)
    fb.setupNameTable(
        {
            "copyright": f"Copyright 2026 {DESIGNER}",
            "familyName": spec.family,
            "styleName": "Regular",
            "uniqueFontIdentifier": f"{DESIGNER}: {spec.family}: 1.000",
            "fullName": spec.family,
            "version": "Version 1.000",
            "psName": ps_name,
            "manufacturer": DESIGNER,
            "designer": DESIGNER,
            "description": "Pixel font for Barnyard Baash. 1 font px = 125 units; use sizes 8, 16, 24.",
        }
    )
    fb.setupOS2(
        version=4,
        achVendID="PFS ",
        usWeightClass=spec.weight,
        fsType=0,
        fsSelection=0x00C0,  # REGULAR | USE_TYPO_METRICS
        sTypoAscender=asc,
        sTypoDescender=-desc,
        sTypoLineGap=0,
        usWinAscent=asc,
        usWinDescent=desc,
        sxHeight=spec.x_height * PX,
        sCapHeight=spec.cap * PX,
        ulCodePageRange1=1,  # Latin 1
    )
    fb.setupPost(underlinePosition=-PX, underlineThickness=PX)
    # A TrueType font without hinting programs is sent to FreeType's AUTOHINTER whenever a
    # renderer asks for hinting (Pillow always does; Godot's default is "Light"). The
    # autohinter snaps edges to zones it guesses and moved whole bars by one pixel (seen
    # on big "I" and the small arrows with FreeType 2.14.3). No-op fpgm + prep programs
    # (PUSHB_1 0, POP) route those renderers to the native TrueType hinter instead, which
    # leaves these already pixel-aligned outlines exactly where they are. Tested: prep
    # alone was not enough; fpgm is what flips FreeType's choice.
    for tag in ("fpgm", "prep"):
        table = newTable(tag)
        table.program = ttProgram.Program()
        table.program.fromBytecode(bytes([0xB0, 0x00, 0x21]))
        fb.font[tag] = table
    fb.font["maxp"].maxStackElements = 1
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    fb.save(str(spec.path))
    return spec.path


# =====================================================================================
#  Verification
# =====================================================================================


def verify_font(spec: FontSpec) -> list[str]:
    """Round-trip the TTF: coverage, no empty glyphs, metrics, and outline == bitmap."""
    from fontTools.ttLib import TTFont

    problems = []
    font = TTFont(str(spec.path))
    cmap = font.getBestCmap()
    glyf, hmtx = font["glyf"], font["hmtx"]
    missing = [f"U+{ord(c):04X}" for c in spec.required if ord(c) not in cmap]
    if missing:
        problems.append(f"missing codepoints: {missing}")
    for gn in font.getGlyphOrder():
        if gn != "space" and glyf[gn].numberOfContours == 0:
            problems.append(f"empty glyph {gn}")
    if font["head"].unitsPerEm != UPM:
        problems.append("unitsPerEm")
    hhea, os2 = font["hhea"], font["OS/2"]
    if (hhea.ascent, hhea.descent, hhea.lineGap) != (spec.ascent * PX, -spec.descent * PX, 0):
        problems.append("hhea metrics")
    if (os2.sTypoAscender, os2.sTypoDescender, os2.usWinAscent, os2.usWinDescent) != (
        spec.ascent * PX,
        -spec.descent * PX,
        spec.ascent * PX,
        spec.descent * PX,
    ):
        problems.append("OS/2 metrics")
    names = font["name"]
    if names.getDebugName(1) != spec.family or names.getDebugName(9) != DESIGNER:
        problems.append("name table")

    # Rebuild every mapped glyph's bitmap from its stored outline and compare.
    for cp, gn in sorted(cmap.items()):
        key = spec.lookup(chr(cp))
        bm = spec.bitmaps[key]
        adv, lsb = hmtx[gn]
        if adv != (bm.shape[1] + 1) * PX:
            problems.append(f"{gn}: advance {adv}")
        g = glyf[gn]
        got = np.zeros_like(bm)
        if g.numberOfContours > 0:
            coords, ends, _ = g.getCoordinates(glyf)
            start = 0
            for end in ends:
                pts = coords[start : end + 1]
                start = end + 1
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                x0, x1 = min(xs) // PX, max(xs) // PX
                r0, r1 = spec.cap - max(ys) // PX, spec.cap - min(ys) // PX
                if any(v % PX for v in xs + ys):
                    problems.append(f"{gn}: off-grid point")
                got[r0:r1, x0:x1] = True
            if lsb != g.xMin:
                problems.append(f"{gn}: lsb {lsb} != xMin {g.xMin}")
        if not np.array_equal(got, bm):
            problems.append(f"{gn}: outline does not match bitmap")
    return problems


# =====================================================================================
#  Rendering (specimens + TTF pixel comparison)
# =====================================================================================

SAMPLES = [
    "BARNYARD BAASH!",
    "The quick brown fox jumps over the lazy dog 0123456789",
    "PLAYER 2 WINS THE ROUND!",
    "Press A to join ← → ★ ♥",
]
BG = (30, 26, 38)
HEAD = (40, 44, 66)  # headroom above cap height
DESC = (66, 38, 42)  # below the baseline
INK = (250, 238, 200)


def layout(spec: FontSpec, text: str) -> np.ndarray:
    """Render text from the bitmap definitions: 1 px per font pixel, line box height."""
    keys = [spec.lookup(c) for c in text]
    width = sum(spec.bitmaps[k].shape[1] + 1 for k in keys)
    out = np.zeros((spec.ascent + spec.descent, width), dtype=bool)
    top = spec.ascent - spec.cap
    x = 0
    for k in keys:
        bm = spec.bitmaps[k]
        out[top : top + spec.rows, x : x + bm.shape[1]] |= bm
        x += bm.shape[1] + 1
    return out


def colorize(spec: FontSpec, mask: np.ndarray, scale: int = 1) -> np.ndarray:
    """Mask -> RGB with metric zones tinted. `scale` = font px size of the mask pixels."""
    h, w = mask.shape
    img = np.empty((h, w, 3), dtype=np.uint8)
    img[:] = BG
    head = (spec.ascent - spec.cap) * scale
    base = spec.ascent * scale
    img[:head] = HEAD
    img[base:] = DESC
    img[mask] = INK
    return img


def upscale(img: np.ndarray, k: int) -> np.ndarray:
    return img.repeat(k, axis=0).repeat(k, axis=1)


def stack(blocks: list[np.ndarray], gap: int = 3, pad: int = 3) -> np.ndarray:
    w = max(b.shape[1] for b in blocks) + 2 * pad
    h = sum(b.shape[0] for b in blocks) + gap * (len(blocks) - 1) + 2 * pad
    out = np.zeros((h, w, 3), dtype=np.uint8)
    out[:] = (14, 12, 18)
    y = pad
    for b in blocks:
        out[y : y + b.shape[0], pad : pad + b.shape[1]] = b
        y += b.shape[0] + gap
    return out


def glyph_grid(spec: FontSpec, per_row: int = 16) -> list[np.ndarray]:
    keys = [".notdef"] + sorted((k for k in spec.bitmaps if k != ".notdef"), key=ord)
    cell_w = max(spec.bitmaps[k].shape[1] for k in keys) + 2
    h = spec.ascent + spec.descent
    rows = []
    for i in range(0, len(keys), per_row):
        row = np.zeros((h, per_row * (cell_w + 1), 3), dtype=np.uint8)
        row[:] = (14, 12, 18)
        for j, k in enumerate(keys[i : i + per_row]):
            bm = spec.bitmaps[k]
            mask = np.zeros((h, cell_w), dtype=bool)
            top = spec.ascent - spec.cap
            mask[top : top + spec.rows, 1 : 1 + bm.shape[1]] = bm
            x = j * (cell_w + 1)
            row[:, x : x + cell_w] = colorize(spec, mask)
        rows.append(row)
    return rows


def ttf_mask(spec: FontSpec, text: str, size: int) -> tuple[np.ndarray, tuple[int, int]]:
    from PIL import Image, ImageDraw, ImageFont

    k = size // 8
    font = ImageFont.truetype(str(spec.path), size)
    ref_w = layout(spec, text).shape[1] * k
    img = Image.new("L", (ref_w + 8 * k, (spec.ascent + spec.descent) * k), 0)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"  # no antialiasing
    draw.text((0, 0), text, font=font, fill=255)  # anchor "la": top of the line box
    return np.array(img) > 127, font.getmetrics()


def write_specimens(out_dir: Path) -> list[str]:
    from PIL import Image

    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*_diff_*.png"):
        stale.unlink()
    problems = []
    for spec in SPECS:
        stem = spec.filename.removesuffix(".ttf")
        blocks = glyph_grid(spec) + [np.zeros((4, 1, 3), np.uint8)]
        blocks += [colorize(spec, layout(spec, s)) for s in SAMPLES]
        Image.fromarray(upscale(stack(blocks), 4)).save(out_dir / f"{stem}_bitmap_4x.png")

        # The TTF check covers the sample lines plus every mapped character (aliases too).
        chars = sorted(set(spec.bitmaps) - {".notdef"} | set(spec.aliases), key=ord)
        every = ["".join(chars[i : i + 32]) for i in range(0, len(chars), 32)]
        for size in (8, 16):
            k = size // 8
            ttf_blocks = []
            for n, s in enumerate(SAMPLES + every):
                ref = layout(spec, s)
                ref = ref.repeat(k, 0).repeat(k, 1)
                got, (asc, dsc) = ttf_mask(spec, s, size)
                if (asc, dsc) != (spec.ascent * k, spec.descent * k):
                    problems.append(f"{spec.family} size {size}: Pillow metrics {asc},{dsc}")
                pad = np.zeros((ref.shape[0], got.shape[1] - ref.shape[1]), dtype=bool)
                ref_full = np.hstack([ref, pad])
                diff = int(np.count_nonzero(ref_full != got))
                if diff:
                    problems.append(f"{spec.family} size {size} {s!r}: {diff} px differ")
                    dimg = colorize(spec, got, k)
                    dimg[ref_full & ~got] = (255, 0, 0)
                    dimg[got & ~ref_full] = (0, 255, 255)
                    Image.fromarray(upscale(dimg, 4)).save(out_dir / f"{stem}_diff_{size}_{n}.png")
                ttf_blocks.append(colorize(spec, got, k))
            Image.fromarray(upscale(stack(ttf_blocks), 4)).save(out_dir / f"{stem}_ttf_{size}px_4x.png")
    return problems


# =====================================================================================


def main() -> int:
    sys.stdout.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--specimens", type=Path, help="write specimen PNGs + pixel check here")
    args = ap.parse_args()

    ok = True
    for spec in SPECS:
        path = build_font(spec)
        problems = verify_font(spec)
        n = len(spec.bitmaps) - 1
        print(f"{path.relative_to(ROOT)}: {n} glyphs, {path.stat().st_size} bytes", end="")
        print("  OK" if not problems else "")
        for p in problems:
            ok = False
            print("   PROBLEM:", p)
    if args.specimens:
        problems = write_specimens(args.specimens)
        print(f"specimens -> {args.specimens}")
        print("TTF vs bitmap render: pixel-identical" if not problems else "TTF vs bitmap render:")
        for p in problems:
            ok = False
            print("   PROBLEM:", p)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
