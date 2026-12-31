"""A tortoise whose shell is a cracked geode: python tools/mob.py examples/geode_tortoise.py"""
from mob import *

NAME = "geode_tortoise"

# ---- bones: name, parent, joint, and for some a resting turn in degrees
BONES = [("root", None, (0, 0, 0)), ("body", "root", (0, 5, 0)), ("tail", "body", (0, 4, 8)), ("head", "body", (0, 8, -11)),
         *bones("lid_{}", "head", (2.5, 9, -16.5)), *bones("front_{}", "root", (5, 5, -4)), *bones("back_{}", "root", (5, 5, 4)),
         ("crystals", "body", (0, 12, 0)), ("crystal_1", "crystals", (2.5, 12, 1), (0, 0, -24)), ("crystal_2", "crystals", (-2.5, 12, -1), (0, 0, 28)),
         ("crystal_3", "crystals", (1, 12, -2.5), (-28, 0, 0)), ("crystal_4", "crystals", (-1, 12, 3), (30, 0, 0))]

# ---- cubes: name, bone, from, to, what it is made of
CUBES = [
    ("belly", "body", (-4, 2, -8), (4, 6, 8), "skin"), ("neck", "body", (-2, 4, -13), (2, 8, -5), "skin"), ("tail", "tail", (-1, 3, 7), (1, 5, 13), "skin"),
    ("head", "head", (-3, 6, -17), (3, 12, -11), "face"), *pair("eye_{}", "head", (1.5, 8, -17.5), (3.5, 10, -15.5), "eye"), *pair("lid_{}", "lid_{}", (1.5, 8, -17.5), (3.5, 10, -15.5), "lid"),
    *pair("front_{}", "front_{}", (3, 0, -6), (7, 6, -2), "leg"), *pair("back_{}", "back_{}", (3, 0, 2), (7, 6, 6), "leg"),
    ("rim", "body", (-8, 5, -9), (8, 7, 9), "rim"), ("dome", "body", (-7, 7, -8), (7, 11, 8), "stone"), ("top", "body", (-5, 11, -5), (5, 13, 5), "geode"),
    ("crystal", "crystals", (-1.5, 12, -1.5), (1.5, 19, 1.5), "crystal"), ("crystal_tip", "crystals", (-1, 19, -1), (1, 20, 1), "crystal"),
    ("crystal_1", "crystal_1", (1.5, 11.5, 0), (3.5, 17, 2), "crystal"), ("crystal_2", "crystal_2", (-3.5, 11.5, -2), (-1.5, 16, 0), "crystal"),
    ("crystal_3", "crystal_3", (0, 11.5, -3.5), (2, 16, -1.5), "crystal"), ("crystal_4", "crystal_4", (-2, 11.5, 2), (0, 15, 4), "crystal")]

# what shines in the dark: bones or cubes
GLOWS = ["crystals", "crystal_1", "crystal_2", "crystal_3", "crystal_4"]


def paint(kind, face, p, u, v, w, h):
    """The colour at the point p of a cube. u, v count pixels from the top left of a face of w x h. None is see-through."""
    x, y, z = p
    n = noise(x, y, z)
    if kind in ("skin", "leg", "face", "lid"):
        c = mix((176, 150, 104), (208, 184, 134), y / 12 + .3 * n)
        c = mix(c, (146, 118, 78), .65 if n > .88 else 0)                             # scales
        if kind == "leg" and face not in ("up", "down") and v == h - 1:
            return (232, 220, 190) if u % 2 == 0 else (112, 90, 62)                   # claws
        if kind == "lid" and v == h - 1:
            return 104, 82, 56                                                        # a closed eye
        if kind == "face" and face == "north":
            if v == 4 and u in (2, 3):
                return 104, 80, 58                                                    # a smile
            if v == 4 and u in (0, 5):
                return 222, 140, 118                                                  # cheeks
        return c
    if kind == "eye":
        return (250, 250, 255) if face == "north" and (u, v) == (1, 0) else (34, 28, 48)
    if kind == "crystal":
        c = mix((214, 156, 255), (122, 62, 206), (v + 2 * n) / h if face not in ("up", "down") else .2)
        return mix(c, (250, 232, 255), .75 if n > .86 else .3 if u == 0 else 0)          # sparks, and light along one edge
    if kind == "geode" and face == "up":
        d = max(abs(x), abs(z)) + n
        return (96, 58, 150) if d < 2.6 else (150, 104, 208) if d < 3.6 else (236, 232, 226) if d < 4.8 else (92, 94, 108)      # purple, a white ring, stone
    c = mix((116, 118, 132), (84, 86, 102), n)
    if kind == "rim":
        return mix(c, (150, 150, 158), .6 if v == 0 and face not in ("up", "down") else 0)
    along = x if face in ("north", "south") else z
    c = mix(c, (58, 58, 74), .7 if face not in ("up", "down") and (round(along - .5) + 7) % 5 == 0 else 0)                          # the plates of a tortoise
    return mix(c, (164, 118, 222), .85 if noise(x // 1, y // 2, z // 1, 3) > .95 else 0)                                             # a little purple in the stone


# how far the head turns to look at a player, in degrees: to the side, and up (down is half of it). The game adds that to every clip
LOOK = (30, 12)
ON_TOP = ["happy"]                                                                    # clips that play once, over whatever else is playing

# ---- animations: clip -> (seconds, {(bone, "position" | "rotation" | "scale"): {axis: keys}})
STRIDE, STANCE, LENGTH = 4.5, .7, 1.6                                                  # walks 4.5 / (.7 * 1.6) = 4 pixels per second, a quarter of a block
FEET = {"front_right": 0, "back_left": .15, "front_left": .5, "back_right": .65}       # who steps when
JOINT = {name: at for name, _, at, *_ in BONES}

CLIPS = {
    "idle": (4., {("body", "position"): {1: wave(.15, 1, 0, 8, .15)}, ("head", "rotation"): {0: wave(2, 1, .2), 1: wave(4, 1, .1)}, ("tail", "rotation"): {1: wave(6)},
                  ("crystals", "scale"): {1: wave(.02, 2, 0, 16, 1.02)}, **blink(.6)}),
    "walking": (LENGTH, {**{key: axes for foot, late in FEET.items() for key, axes in step(CUBES, foot, JOINT[foot], STRIDE, .8, 6, late, STANCE).items()},
                         ("body", "rotation"): {2: wave(1.6, 1, .1)}, ("body", "position"): {1: wave(.2, 2, 0, 16, .2)}, ("head", "position"): {2: wave(.5, 2, 0, 16)}, ("head", "rotation"): {2: wave(-1.6, 1, .1)},
                         ("tail", "rotation"): {1: wave(12)}}),
    "happy": (1.2, {("head", "position"): {1: [(0, 0), (.15, 1), (.35, .2), (.55, 1), (.8, .2), (1, 0)]}, ("head", "rotation"): {0: [(0, 0), (.15, 10), (.35, -6), (.55, 10), (.8, -3), (1, 0)]},
                    ("crystals", "scale"): {1: [(0, 1), (.2, 1.2), (.4, .95), (.6, 1.15), (.8, .98), (1, 1)]}, ("tail", "rotation"): {1: [(0, 0), (.15, 25), (.3, -25), (.45, 25), (.6, -25), (.8, 12), (1, 0)]}}, "once")}
