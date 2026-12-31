"""Finds what looks broken up close, at rest and in every clip. mob.py runs it for you.

flicker   two surfaces in the same place that face the same way (the game can't decide which one to draw)
through   a moving part that enters a part it doesn't touch at rest, such as a foot in a shell

It also tries what the game puts on top of a clip: the head turned towards a player (LOOK in the mob's file) and clips that play over others (ON_TOP).
"""
import collections, itertools

import numpy as np

STEPS = 24                                                                     # moments per clip
FLICKER, HAIR, DEEP = .04, .05, .25                                            # pixels
GRID = np.array([g for g in itertools.product(np.linspace(0, 1, 7), repeat=3) if {0., 1.} & set(g)])


def turn(degrees):
    (cx, cy, cz), (sx, sy, sz) = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def pose(bones, tracks, t):
    """Where every bone is at part t of a clip: bone -> (matrix, offset)."""
    out = {}
    for name, parent, at, *rest in bones:
        now = {c: np.array([np.interp(t, *zip(*axes[a])) if a in axes else float(c == "scale") for a in range(3)]) for c in ("position", "rotation", "scale") for axes in [tracks.get((name, c), {})]}
        m = turn(now["rotation"] + (rest[0] if rest else 0)) * np.maximum(now["scale"], .001)      # a hidden part has scale 0
        offset = np.array(at) + now["position"] - m @ np.array(at, float)
        pm, po = out.get(parent, (np.eye(3), np.zeros(3)))
        out[name] = pm @ m, pm @ offset + po
    return out


def inside(points, cube, where, margin=0.):
    """Which points are in a cube, at least margin deep."""
    m, o = where[cube[1]]
    p = (points - o) @ np.linalg.inv(m).T
    return ((p > np.array(cube[2]) + margin) & (p < np.array(cube[3]) - margin)).all(1)


def surface(cube, where):
    a, b = np.array(cube[2], float), np.array(cube[3], float)
    m, o = where[cube[1]]
    return (a + GRID * (b - a)) @ m.T + o


def on_top(a, b):
    """Two clips at once, as the game adds them up."""
    value = lambda tracks, key, axis, t: np.interp(t, *zip(*tracks[key][axis])) if axis in tracks.get(key, {}) else float(key[1] == "scale")
    add = lambda key: float.__mul__ if key[1] == "scale" else float.__add__
    return {key: {axis: [(i / STEPS, add(key)(float(value(a, key, axis, i / STEPS)), float(value(b, key, axis, i / STEPS)))) for i in range(STEPS + 1)]
                  for axis in a.get(key, {}).keys() | b.get(key, {}).keys()} for key in a.keys() | b.keys()}


def look(mob, side, up):
    """The head turned by so many degrees: more than 0 is to its left, and up. A mob whose neck or eyes turn along has a head_turned() of its own."""
    if hasattr(mob, "head_turned"):
        return mob.head_turned(side, up)
    return {("head", "rotation"): {0: [(0, up), (1, up)], 1: [(0, side), (1, side)]}}


def together(mob):
    """The clips, and what can come on top of them."""
    over, alone = getattr(mob, "ON_TOP", ()), getattr(mob, "ALONE", ())
    side, up = getattr(mob, "LOOK", (0, 0))
    turns = {f"{x} {y}": look(mob, k * side, v) for x, k in (("left", 1), ("right", -1)) for y, v in (("up", up), ("down", -up / 2))} if side or up else {}
    for clip, (length, tracks, *_) in mob.CLIPS.items():
        yield clip, length, tracks
        if clip in alone:
            continue
        for name, turned in turns.items():
            yield f"{clip} + looking {name}", length, on_top(tracks, turned)
        for other in over:
            if other != clip:
                yield f"{clip} + {other}", length, on_top(tracks, mob.CLIPS[other][1])


def flickers(cubes, where):
    """Pairs of cubes with a surface in the same place: (the one behind, the one in front, side, visible area)."""
    planes = []
    for cube in cubes:
        a, b, (m, o) = np.array(cube[2], float), np.array(cube[3], float), where[cube[1]]
        for axis, end in itertools.product(range(3), (0, 1)):
            normal = np.linalg.inv(m)[axis] * (1 if end else -1)                   # upright on the side, also where a breathing body skews what hangs on it
            normal /= np.linalg.norm(normal)
            planes.append((*normal, normal @ (m @ (b if end else a) + o)))
    planes = np.array(planes)
    same = (planes[:, :3] @ planes[:, :3].T > .9999) & (abs(planes[:, 3:] - planes[:, 3]) < FLICKER)
    for f, g in zip(*np.nonzero(np.triu(same, 1))):
        c1, c2, axis, end = cubes[f // 6], cubes[g // 6], f % 6 // 2, f % 2
        if c1 is c2:
            continue
        flat = [k for k in range(3) if k != axis]
        (m1, o1), corners = where[c1[1]], []
        for c, side in ((c1, f % 6), (c2, g % 6)):                             # both as c1 sees them, so two cubes of one bone that only touch never seem to overlap
            m, o = where[c[1]]
            corners.append((np.array([[c[2 + (side % 2 if k == side // 2 else e[k])][k] for k in range(3)] for e in itertools.product((0, 1), repeat=3) if e[side // 2] == side % 2], float) @ m.T + o - o1) @ np.linalg.inv(m1).T)
        q1, q2 = corners[0][:, flat], corners[1][:, flat]
        low, high = np.maximum(q1.min(0), q2.min(0)), np.minimum(q1.max(0), q2.max(0))
        if (high - low < .05).any() or planes[f, 1] < -.9 and abs(planes[f, 3]) < .5:    # the soles of the feet are never seen
            continue
        # a surface buried in another part is never seen either
        spots = np.repeat(corners[0][:1], 25, 0)
        spots[:, flat] = low + (high - low) * np.array(list(itertools.product((.1, .3, .5, .7, .9), repeat=2)))
        spots = spots @ m1.T + o1 + planes[f, :3] * .06
        seen = ~np.any([inside(spots, c, where) for c in cubes], axis=0)
        if seen.any():
            yield f // 6, g // 6, "xyz"[axis] + "-+"[end], float(np.prod(high - low) * seen.mean())


def moments(clips):
    yield "rest", 0, {}
    for clip, (_, tracks, *_) in clips.items():
        for t in sorted({i / STEPS for i in range(STEPS)} | {k[0] for axes in tracks.values() for ks in axes.values() for k in ks}):
            yield clip, t, tracks


def spread(bones, cubes, clips):
    """The same cubes, a hair bigger on the sides where two surfaces would flicker, and only there: anywhere else the hair would stick out and catch the light as a thin line. The later cube ends up in front; lids shrink there, so they stay hidden in the eye."""
    poses, rivals, new, grown = [pose(bones, tracks, t) for _, t, tracks in moments(clips)], set(), True, cubes
    while new:                                                                 # grown cubes can meet new ones
        new = {(a, b, side) for where in poses for a, b, side, _ in flickers(grown, where)} - rivals
        rivals |= new
        size = []
        for i, cube in enumerate(cubes):
            taken = {side: {size[a][side] for a, b, s in rivals if (b, s) == (i, side)} for side in ("x-", "y-", "z-", "x+", "y+", "z+")}
            size.append({side: -1 if ks and cube[4] == "lid" else next(k for k in range(9) if k not in ks) for side, ks in taken.items()})
        grown = [(n, bone, tuple(v - HAIR * k[f"{x}-"] for x, v in zip("xyz", a)), tuple(v + HAIR * k[f"{x}+"] for x, v in zip("xyz", b)), kind) for (n, bone, a, b, kind), k in zip(cubes, size)]
    return grown


def check(mob):
    """Prints what is wrong. True if nothing flickers; whether a part may go through another is for you to judge."""
    bones, cubes = mob.BONES, spread(mob.BONES, mob.CUBES, mob.CLIPS)
    touching = lambda a, b, where, margin: inside(surface(a, where), b, where, margin).any() or inside(surface(b, where), a, where, margin).any()
    found, rubbing = {}, {}
    for clip, t, tracks in moments({clip: (length, tracks) for clip, length, tracks in together(mob)}):
        where = pose(bones, tracks, t)
        corners = {c[0]: np.array(list(itertools.product(*zip(c[2], c[3])))) @ where[c[1]][0].T + where[c[1]][1] for c in cubes}
        low, high = {n: p.min(0) for n, p in corners.items()}, {n: p.max(0) for n, p in corners.items()}
        for a, b, side, area in flickers(cubes, where):
            rubbing.setdefault(("flicker", f"{cubes[a][0]} and {cubes[b][0]} ({side} side)"), []).append((clip, t))
        if clip == "rest":
            apart = [(a, b) for a, b in itertools.combinations(cubes, 2) if a[1] != b[1] and not touching(a, b, where, 2 * HAIR)]
            continue
        for a, b in apart:
            if (low[a[0]] < high[b[0]]).all() and (low[b[0]] < high[a[0]]).all() and touching(a, b, where, DEEP):
                found.setdefault(("through", f"{a[0]} and {b[0]}"), []).append((clip, t))
    found |= {k: hits for k, hits in rubbing.items() if max(collections.Counter(h[0] for h in hits).values()) > 2 or hits[0][0] == "rest"}      # one passing the other is over in a blink
    print(f"clash: {'nothing found' if not found else ''}")
    for (what, pair), hits in sorted(found.items()):
        print(f"   {what}: {pair}, {len(hits)} moments in {', '.join(sorted({h[0] for h in hits}))}, from {hits[0][1]:.2f} to {hits[-1][1]:.2f}")
    return not any(what == "flicker" for what, _ in found)

