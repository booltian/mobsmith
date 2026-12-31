"""Shows that the checks still catch what they are for: python tools/test.py (a second, needs no Blockbench)"""
import contextlib, io
from types import SimpleNamespace

import clash, mob, scene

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

walker = SimpleNamespace(BONES=BONES, CUBES=[BODY, LEG], CLIPS={"walking": (1., tracks), "nod": (1., {("body", "scale"): {1: [(0, 1), (.5, 2), (1, 1)]}})}, ON_TOP=["nod"])
assert abs(scene.pace(walker, "walking") - 4 / .6 / 16) < .01, "the feet show how fast it has to move"
assert scene.pace(walker, "nod") == 0, "nothing walks, so nothing shows a speed"
frames, way = scene.play(walker, "walking", 4 / .6 / 16)
feet = []
for moment, far in frames:
    m, o = clash.pose(BONES, {key: {a: mob.hold(v) for a, v in enumerate(three)} for key, three in moment.items()}, 0)["leg"]
    feet.append(((m @ (0, 0, -6) + o)[1], (m @ (0, 0, -6) + o)[2] - far))
slips = [abs(b[1] - a[1]) for i, (a, b) in enumerate(zip(feet, feet[1:])) if max(a[0], b[0]) < .01 and .9 < i * scene.FRAME < 4.5]
assert len(slips) > 15 and max(slips) < .02, f"a foot on the ground slides {max(slips):.2f} pixels in the scene"
assert frames[0][1] == 0 and frames[-1][1] == way and max(m.get(("body", "scale"), (1, 1))[1] for m, _ in frames) > 1.9, "it goes all the way, and plays its ON_TOP clip there"

try:
    mob.spelling(SimpleNamespace(BONES=BONES, CUBES=[BODY, ("tail", "tial", (0, 0, 0), (1, 1, 1), "x")], CLIPS={"idle": (1., {("haed", "rotation"): {}})}, GLOWS=["lamp"]))
except SystemExit as e:
    assert all(word in str(e) for word in ("tial", "haed", "lamp")), e
else:
    raise AssertionError("wrong names went through")
print("all good")
