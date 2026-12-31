"""Shows that the checks still catch what they are for: python tools/test.py (a second, needs no Blockbench)"""
import contextlib, io
from types import SimpleNamespace

import clash, mob

BONES = [("root", None, (0, 0, 0)), ("body", "root", (0, 4, 0)), ("leg", "root", (0, 5, -6))]
BODY, LEG = ("body", "body", (-4, 4, -4), (4, 10, 4), "x"), ("leg", "leg", (-1, 0, -7), (1, 5, -5), "x")
still = {"idle": (1., {})}


def says(cubes, clips, **more):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        clash.check(SimpleNamespace(BONES=BONES, CUBES=cubes, CLIPS=clips, **more))
    return out.getvalue()


assert "nothing found" in says([BODY, LEG], still)
assert "through: body and leg" in says([BODY, LEG], {"walking": (1., {("leg", "position"): {1: mob.hold(2), 2: mob.wave(3)}})}), "a leg that swings into the body"
assert "through: body and leg" in says([BODY, LEG], still, LOOK=(10, 0), head_turned=lambda side, up: {("leg", "position"): {1: mob.hold(2), 2: mob.hold(3)}}), "only when it looks at a player"

patch = ("patch", "body", (-2, 5, -4), (2, 8, 0), "x")                             # its front lies in the front of the body
where = clash.pose(BONES, {}, 0)
assert list(clash.flickers([BODY, patch], where)), "two surfaces in one place"
assert not list(clash.flickers(clash.spread(BONES, [BODY, patch], still), where)), "spread() must part them"

tracks = mob.step([LEG], "leg", (0, 5, -6), 4, 1, 10, stance=.6)
for i, (t, _) in enumerate(tracks["leg", "position"][1]):
    m, o = clash.pose(BONES, tracks, t)["leg"]
    low = min((m @ (x, y, z) + o)[1] for x in (-1, 1) for y in (0, 5) for z in (-7, -5))
    assert low > -1e-6 and (t > .6 or abs(low) < 1e-6), f"the foot is at {low:.2f} at {t}"
ground = [z for t, z in tracks["leg", "position"][2] if t <= .6]
assert len({round(b - a, 6) for a, b in zip(ground, ground[1:])}) == 1, "a foot on the ground must go back at one speed"

try:
    mob.spelling(SimpleNamespace(BONES=BONES, CUBES=[BODY, ("tail", "tial", (0, 0, 0), (1, 1, 1), "x")], CLIPS={"idle": (1., {("haed", "rotation"): {}})}, GLOWS=["lamp"]))
except SystemExit as e:
    assert all(word in str(e) for word in ("tial", "haed", "lamp")), e
else:
    raise AssertionError("wrong names went through")
print("all good")
