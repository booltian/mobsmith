"""A whale calf with a small lighthouse on its back, whose lamp turns: python tools/mob.py examples/lighthouse_calf.py --scene"""
from mob import *

NAME = "lighthouse_calf"

BONES = [("root", None, (0, 0, 0)), ("body", "root", (0, 5, -3)), *bones("lid_{}", "body", (3.5, 6, -7.5)),
         ("flipper_right", "body", (3.5, 4, -3.5), (0, 0, -20)), ("flipper_left", "body", (-3.5, 4, -3.5), (0, 0, 20)),
         ("tail", "body", (0, 5, 1)), ("tail_tip", "tail", (0, 5, 3)), ("fluke_right", "tail_tip", (.5, 5, 3.5), (0, -22, 0)), ("fluke_left", "tail_tip", (-.5, 5, 3.5), (0, 22, 0)),
         ("tower", "body", (0, 8, -3)), ("lamp", "tower", (0, 16, -3))]

CUBES = [
    ("body", "body", (-4, 2, -8), (4, 8, 1), "whale"), ("tail", "tail", (-3, 3, 0), (3, 7, 3), "whale"), ("tail_tip", "tail_tip", (-1.5, 4, 2), (1.5, 6, 5), "whale"),
    *pair("fluke_{}", "fluke_{}", (1.5, 4.5, 3), (5.5, 5.5, 6), "fin"), *pair("flipper_{}", "flipper_{}", (3, 3.5, -5), (8, 4.5, -2), "fin"),
    *pair("eye_{}", "body", (2.5, 5, -8.5), (4.5, 7, -6.5), "eye"), *pair("lid_{}", "lid_{}", (2.5, 5, -8.5), (4.5, 7, -6.5), "lid"),
    ("rock", "body", (-3, 7.5, -6), (3, 9, 0), "rock"), ("tower", "tower", (-2, 8.5, -5), (2, 12, -1), "tower"), ("tower_top", "tower", (-1.5, 11.5, -4.5), (1.5, 14, -1.5), "tower"),
    ("gallery", "tower", (-2, 14, -5), (2, 15, -1), "iron"), ("lamp", "lamp", (-1, 15, -4), (1, 17, -2), "lamp"),
    ("roof", "tower", (-2, 17, -5), (2, 18, -1), "roof"), ("knob", "tower", (-1, 18, -4), (1, 19, -2), "roof")]

GLOWS = ["lamp"]


def paint(kind, face, p, u, v, w, h):
    x, y, z = p
    n, side = noise(x, y, z), face not in ("up", "down")
    if kind in ("whale", "fin", "lid"):
        c = mix((52, 86, 126), (92, 138, 172), (y - 3) / 7 + .4 * n)
        c = mix(c, (140, 184, 204), .6 if n > .9 else 0)                               # light spots
        if kind == "lid" and v == h - 1:
            return 34, 54, 84                                                         # a closed eye
        if kind == "fin":
            return mix(c, (140, 184, 204), .5 if w > h and u in (0, w - 1) and face in ("up", "down") else 0)
        if kind == "whale" and (y < 5 if face == "north" else y < 4):                  # a pale belly with grooves
            c = mix((206, 218, 216), (238, 242, 234), n)
            if face == "north" and v == 3 and u in (3, 4):
                return 74, 84, 108                                                    # a smile
            if face == "north" and v == 3 and u in (1, w - 2):
                return 240, 158, 150                                                  # cheeks
            groove = (v == h - 1 and u % 2 or face == "down" and u % 2) if face in ("north", "down") else v == h - 1
            return mix(c, (150, 176, 188), .6 if groove else 0)
        return c
    if kind == "eye":
        return (250, 250, 255) if face == "north" and (u, v) == (1, 0) else (26, 26, 44)
    if kind == "lamp":
        return mix((255, 236, 140), (255, 252, 224), n) if face in ("north", "south") else mix((240, 170, 60), (255, 200, 90), n)     # bleft on two sides, so one sees it turn
    if kind == "rock":
        c = mix((104, 108, 116), (138, 142, 146), n)
        return mix(c, (96, 158, 96), .8 if noise(x, z, 5) > .45 and (face == "up" or v == 0) else 0)                                 # weed on the stone
    if kind == "tower":
        if face == "north" and y < 11 and u in (1, 2):
            return 84, 58, 46                                                         # the door
        c = mix((236, 232, 222), (252, 250, 242), n) if int(y - 8.5) // 2 % 2 else mix((196, 48, 46), (224, 74, 62), n)
        return c
    if kind == "iron":
        return mix((58, 62, 76), (88, 94, 108), n)
    return mix((170, 38, 40), (214, 62, 54), n + (0 if side else .3))                   # the roof


WATER, SPEED = True, .8                                                               # the scene is under water, and it swims 0.8 blocks per second
ON_TOP = ["happy"]                                                                    # it has no neck, so no LOOK: the head doesn't turn

FULL_TURN = [(0, 0), (1, 360)]
FLAP = lambda size, turns, late=0., steps=8: {("flipper_right", "rotation"): {2: wave(size, turns, late, steps)}, ("flipper_left", "rotation"): {2: wave(-size, turns, late, steps)}}

CLIPS = {
    "idle": (4., {("body", "position"): {1: wave(.5, 1)}, ("body", "rotation"): {0: wave(1.5, 1, .2)}, ("tail", "rotation"): {0: wave(5, 1, .25)}, ("tail_tip", "rotation"): {0: wave(8, 1, .35)},
                  ("tower", "rotation"): {2: wave(1.5, 1, .3)}, ("lamp", "rotation"): {1: FULL_TURN}, **FLAP(8, 1, .1), **blink(.6)}),
    "swimming": (1.6, {("body", "position"): {1: wave(.6, 1, .25)}, ("body", "rotation"): {0: wave(4, 1)}, ("tail", "rotation"): {0: wave(14, 1, .15)}, ("tail_tip", "rotation"): {0: wave(20, 1, .28)},
                       ("tower", "rotation"): {0: wave(2.5, 1, .2)}, ("lamp", "rotation"): {1: FULL_TURN}, **FLAP(14, 1, .1)}),
    "happy": (1.4, {("body", "position"): {1: eased([(0, 0), (.25, 2.5), (.5, .5), (.7, 1.5), (1, 0)])}, ("body", "rotation"): {0: eased([(0, 0), (.2, 16), (.5, -8), (.75, 5), (1, 0)])},
                    ("tail", "rotation"): {0: eased([(0, 0), (.2, -14), (.45, 14), (.7, -8), (1, 0)])}, ("lamp", "scale"): {a: eased([(0, 1), (.2, 1.4), (.45, 1), (.65, 1.4), (1, 1)]) for a in (0, 2)},
                    **{(f"flipper_{s}", "rotation"): {2: eased([(0, 0), (.15, 30), (.3, -20), (.45, 30), (.6, -20), (.8, 15), (1, 0)], k)} for s, k in (("right", 1), ("left", -1))}}, "once")}
