"""A small stage for a mob: it walks along a garden path at the speed that fits its feet, stops, and plays its first ON_TOP clip. python mob.py my_mob.py --scene

A post beside the path has a mark at every block, so you can see how big the mob is. With WATER = True in the mob's file everything is under water, and it
moves with its clip "swimming".

The stage is made of cubes like the mob, and both go through the same renderer. The idea to judge a mob in a scene comes from moblab by killlilwinters,
https://github.com/killlilwinters/moblab. The code and the stage are our own.
"""
import itertools, math, random, sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageChops, ImageEnhance, ImageFilter

import blockbench, clash, mob as tools

FRAME, BLEND, PAUSE, WALK = .08, .25, .6, 4.5                                  # seconds
SIDE = 8                                                                       # pictures rendered side by side
SKY, SEA, DEEP = (205, 221, 219), (74, 158, 184), (24, 84, 120)                 # the sea is lighter at the top


# ---- how it moves

def smooth(keys, t):
    """The value between keys, on the curve that the game draws through them (Catmull-Rom)."""
    i = max((i for i, (at, _) in enumerate(keys[:-1]) if at <= t), default=0)
    (t0, b), (t1, c) = keys[i], keys[i + 1]
    a, d, k = keys[max(i - 1, 0)][1], keys[min(i + 2, len(keys) - 1)][1], (t - t0) / (t1 - t0)
    return b + .5 * k * (c - a + k * (2 * a - 5 * b + 4 * c - d + k * (3 * (b - c) + d - a)))


def values(tracks, t):
    """What a clip does to each bone at part t of it: (bone, channel) -> three numbers."""
    return {key: [smooth(axes[a], t) if a in axes else float(key[1] == "scale") for a in range(3)] for key, axes in tracks.items()}


def join(a, b, how):
    """Two moments in one. A part that only one of them moves is at rest in the other."""
    return {key: [how(key[1], x, y) for x, y in zip(*(m.get(key, [float(key[1] == "scale")] * 3) for m in (a, b)))] for key in a.keys() | b.keys()}


def pace(mob, clip):
    """How fast it has to move, in blocks per second, so that a foot on the ground stays where it is. 0 if no foot shows it."""
    length, tracks, *_ = mob.CLIPS[clip]
    n, seen = 48, []
    where = [clash.pose(mob.BONES, tracks, i / n) for i in range(n + 1)]
    for _, bone, a, b, _ in mob.CUBES:
        corners = np.array(list(itertools.product(*zip(a, b))), float)
        way = [corners @ w[bone][0].T + w[bone][1] for w in where]
        for p, q in zip(way, way[1:]):
            low = p[:, 1].argmin()
            if max(p[low, 1], q[low, 1]) < .1:
                seen.append((q[low, 2] - p[low, 2]) * n / length / 16)
    return max(0., round(float(np.median(seen)), 2)) if seen else 0.


def play(mob, clip, speed):
    """Every frame of the film: (what the bones do, how far it has come in pixels)."""
    long = max(c[3][2] for c in mob.CUBES) - min(c[2][2] for c in mob.CUBES)
    way = min(speed * 16 * WALK, max(32, 3 * long))                                # or a quick one would be tiny on a long stage
    stop = PAUSE + way / speed / 16
    top = next(iter(getattr(mob, "ON_TOP", ())), None)
    end = stop + BLEND + (mob.CLIPS[top][0] if top else 0) + PAUSE

    def now(name, t):
        return values(mob.CLIPS[name][1], t / mob.CLIPS[name][0] % 1) if name in mob.CLIPS else {}

    frames = []
    for i in range(round(end / FRAME) + 1):
        t = i * FRAME
        k = max(0, min(1, (t - PAUSE) / BLEND)) * max(0, min(1, (stop + BLEND - t) / BLEND))       # 0 standing, 1 walking; the game blends clips the same way
        moment = join(now("idle", t), now(clip, max(0, t - PAUSE)), lambda _, a, b: a + (b - a) * k)
        if top and 0 < t - stop - BLEND < mob.CLIPS[top][0]:
            moment = join(moment, now(top, t - stop - BLEND), lambda channel, a, b: a * b if channel == "scale" else a + b)
        frames.append((moment, max(0, min(way, (t - PAUSE) * speed * 16))))
    return frames, way


# ---- the stage

def stones(x, z, size, seed):
    """Flat stones that fit into each other: (which stone, how far from its edge)."""
    near = []
    for i, j in itertools.product((-1, 0, 1), repeat=2):
        r = random.Random(f"{seed} {x // size + i} {z // size + j}")
        near.append((math.dist((x, z), ((x // size + i + r.random()) * size, (z // size + j + r.random()) * size)), r.random()))
    (a, stone), (b, _) = sorted(near)[:2]
    return stone, b - a


def paint(kind, face, p, u, v, w, h):
    x, y, z = p
    n, m = tools.noise(x, y, z), tools.noise(x // 3, y // 3, z // 3, 1)
    shade, side = lambda a, b, k=.7 * n + .3 * m: tools.mix(a, b, k), face not in ("up", "down")
    if kind in ("grass", "path"):
        if side:
            fringe = kind == "grass" and v < 2 + 2 * tools.noise(x, 0, z, 2)
            return shade((96, 132, 66), (120, 158, 80)) if fringe else shade((112, 82, 58), (140, 106, 76)) if n < .93 else (158, 140, 118)
        if kind == "grass":
            return shade((104, 144, 70), (136, 172, 88))
        stone, edge = stones(x, z, 7, "path")
        return shade((122, 128, 82), (142, 140, 92)) if edge < 1.1 else tools.mix((168, 160, 148), (200, 192, 176), .7 * stone + .3 * n)
    if kind == "sand":
        if face != "up" or n > min(u + 1, v + 1, w - u, h - v) / 12:                   # it ends in single pixels, so the sea has no edge
            return None
        return tools.mix(shade((206, 188, 142), (226, 210, 166)), (186, 166, 122), .5 if not side and math.sin(x * .9 + 1.6 * math.sin(z * .16)) > .75 else 0)
    if kind == "wall":
        stone, edge = stones(x + z, y * 1.6, 5, "wall")
        c = tools.mix((118, 116, 118), (164, 160, 154), .7 * stone + .3 * n)
        return tools.mix(c, (78, 76, 78), .75 if edge < .9 else 0)
    if kind == "wood":
        if side and y > 1 and y % 16 > 15:
            return 246, 238, 214                                                   # the mark at every block
        return shade((112, 80, 50), (146, 108, 70), .6 * tools.noise(x, y // 5, z) + .4 * n)
    if kind == "weed":
        return tools.mix((46, 112, 84), (108, 168, 96), y / 16 + .3 * n)
    a, b = {"moss": ((92, 124, 58), (126, 156, 74)), "stem": ((84, 124, 62), (108, 150, 74)), "yellow": ((236, 186, 70), (250, 214, 110)), "white": ((236, 232, 222), (252, 250, 244)), "blue": ((104, 124, 206), (140, 160, 232)),
            "pink": ((226, 118, 134), (244, 154, 162)), "orange": ((230, 134, 74), (246, 168, 104)), "bubble": ((206, 236, 246), (236, 250, 255))}.get(kind, (None, None))
    return a and shade(a, b)


def stage(mob, low, high, way, water):
    """Bones, cubes and what sways. low and high are the corners of the room the mob needs at its start, it walks towards -z. The camera looks from +x and -z."""
    r = random.Random(mob.NAME)                                                    # every mob gets a stage of its own, and always the same one
    half = math.ceil(max(-low[0], high[0])) + 4                           # of the path
    front, back = math.floor(low[2] - way) - 10, math.ceil(high[2]) + 6
    left, right = half + 14, -half - 22                                            # its left is where the camera is
    bones, cubes, sway = [("scene", None, (0, 0, 0))], [], {}

    def put(kind, a, b, bone="scene"):
        cubes.append((f"scene_{len(cubes)}", bone, a, b, "scene " + kind))

    def plant(x, z, parts, size):
        """Something small that sways: parts are (kind, from, to) around the point where it stands."""
        bone = f"scene_plant_{len(bones)}"
        bones.append((bone, "scene", (x, 0, z)))
        for kind, a, b in parts:
            put(kind, (x + a[0], a[1], z + a[2]), (x + b[0], b[1], z + b[2]), bone)
        sway[bone] = size, r.random()

    if water:
        put("sand", (right - 12, -8, front - 12), (left + 12, 0, back + 12))
    else:
        put("path", (-half, -8, front), (half, 0, back))
        put("grass", (half, -8, front), (left, 1, back))
        put("grass", (right, -8, front), (-half, 1, back))
    tall = max(2, math.ceil(high[1] / 16)) * 16
    post = -half - 4, front + 10
    put("wood", (post[0] - 1.5, 0, post[1] - 1.5), (post[0] + 1.5, tall, post[1] + 1.5))
    free = [(x, z) for x in (*range(right + 14, -half - 2, 4), *range(half + 4, left - 2, 4)) for z in range(front + 4, back - 3, 5) if math.dist((x, z), post) > 6]
    r.shuffle(free)
    if water:
        for x, z in free[:len(free) // 3]:
            blades = [(r.randint(-2, 1), r.randint(-2, 1), r.randint(5, 14)) for _ in range(3)] if x < 0 else [(r.randint(-2, 1), r.randint(-2, 1), r.randint(2, 4)) for _ in range(2)]
            plant(x, z, [("weed", (i, -1, j), (i + 1, high_, j + 1)) for i, j, high_ in {(i, j): (i, j, k) for i, j, k in blades}.values()], 9)
        for k, z in enumerate(range(front + 8, back - 6, 14)):                     # coral at the back
            c, x, t = ("pink", "orange")[k % 2], right + 6 + r.randint(0, 3), r.randint(7, 13)
            put(c, (x - 1, -1, z - 1), (x + 1, t, z + 1)), put(c, (x - 1, t // 2, z + 1), (x + 1, t // 2 + 2, z + 4)), put(c, (x - 1, t // 2 + 2, z + 2), (x + 1, t - 1, z + 4))
            put(c, (x - 1, t // 2 - 2, z - 4), (x + 1, t // 2, z - 1)), put(c, (x - 1, t // 2, z - 4), (x + 1, t // 2 + 3, z - 2))
    else:
        z = front + 2
        while z < back - 6:                                                        # a low wall at the back, laid by hand
            long, t = min(r.randint(9, 15), back - 2 - z), r.randint(9, 12)
            put("wall", (right + 2, 0, z), (right + 9, t, z + long))
            if r.random() < .6:
                put("moss", (right + 4 + r.randint(0, 2), t - 1, z + 2), (right + 9.5, t + 1, z + long - 2))
            z += long
        for k, (x, z) in enumerate(free[:len(free) // 2]):
            if k % 5 < 2:
                t, c = r.randint(3, 6), r.choice(("yellow", "white", "blue"))
                plant(x, z, [("stem", (-.5, 0, -.5), (.5, t, .5)), (c, (-1.5, t, -1.5), (1.5, t + 2, 1.5))], 5)
            else:
                plant(x, z, [("stem", (i, 0, j), (i + 1, t, j + 1)) for i, j, t in ((-2, 0, r.randint(2, 4)), (0, -1, r.randint(3, 5)), (1, 1, r.randint(2, 3)))], 7)
    edge = 12 if water else 0
    return bones, cubes, sway, (right - edge, front - edge, left + edge, back + edge)


# ---- the film

def as_gif(pictures, file):
    """A GIF has 256 colours: the same ones in every frame, or still parts would shimmer. A frequent shade counts more, but not in full, or the sky would leave none for the mob."""
    shades, often = np.unique(np.concatenate([np.asarray(im).reshape(-1, 3) // 4 * 4 + 2 for im in pictures[::8]]), axis=0, return_counts=True)
    colours = Image.fromarray(np.repeat(shades, np.ceil(often ** .7).astype(int), axis=0)[None].astype("uint8")).quantize(256)
    first, *rest = [im.quantize(palette=colours, dither=Image.Dither.NONE) for im in pictures]
    first.save(file, save_all=True, append_images=rest, duration=round(FRAME * 1000), loop=0)


def film(mob, out, clip=None):
    water = getattr(mob, "WATER", False)
    clip = clip or ("swimming" if water else "walking")
    if clip not in mob.CLIPS:
        sys.exit(f"the scene needs a clip {clip}, or the name of the one it moves with: python mob.py {mob.NAME}.py <clip> --scene")
    fits, speed = pace(mob, clip), getattr(mob, "SPEED", 0)
    if not (speed or fits):
        sys.exit(f"no foot shows how fast {clip} is: write SPEED = 0.5 (blocks per second) into the mob's file")
    if speed and fits and abs(speed / fits - 1) > .1:
        print(f"the feet slide: the clip {clip} fits {fits} blocks per second, SPEED is {speed}")
    speed = speed or fits
    frames, way = play(mob, clip, speed)

    corners = np.array([(bone, *c) for _, bone, a, b, _ in mob.CUBES for c in itertools.product(*zip(a, b))], object)

    def room(moment):
        where = clash.pose(mob.BONES, {key: {a: [(0, v), (1, v)] for a, v in enumerate(three)} for key, three in moment.items()}, 0)
        points = np.array([where[bone][0] @ np.array(c, float) + where[bone][1] for bone, *c in corners])
        return points.min(0), points.max(0)

    lows, highs = zip(*(room(moment) for moment, _ in frames))
    low, high = np.min(lows, 0), np.max(highs, 0)
    up = 9 - low[1] if clip == "swimming" else 0                                   # it swims above the ground
    bones, cubes, sway, (x0, z0, x1, z1) = stage(mob, low, high + (0, up, 0), way, water)

    n = len(frames) - 1
    tracks = {("scene_walker", "position"): {1: [(0, up), (1, up)], 2: [(i / n, -far) for i, (_, far) in enumerate(frames)]}}
    for key in {key for moment, _ in frames for key in moment}:
        tracks[key] = {a: [(i / n, moment.get(key, [float(key[1] == "scale")] * 3)[a]) for i, (moment, _) in enumerate(frames)] for a in range(3)}
    for bone, (size, late) in sway.items():
        tracks[bone, "rotation"] = {a: [(i / n, size * math.sin(2 * math.pi * (i * FRAME / 3 + late + a / 8))) for i in range(n + 1)] for a in (0, 2)}
    r = random.Random(1)
    top = max(high[1] + up, max(c[3][1] for c in cubes))
    for k in range(9 if water else 0):                                             # bubbles
        x, z, late, size = r.uniform(x0 + 4, x1 - 4), r.uniform(z0 + 4, z1 - 4), r.random(), r.choice((1, 1.5, 2))
        bones.append((f"scene_bubble_{k}", "scene", (x, 0, z)))
        cubes.append((f"scene_bubble_{k}", f"scene_bubble_{k}", (x, 0, z), (x + size, size, z + size), "scene bubble"))
        rise = [(i * FRAME / 5 + late) % 1 for i in range(n + 1)]
        tracks[f"scene_bubble_{k}", "position"] = {1: [(i / n, (top - size) * p) for i, p in enumerate(rise)]}
    # the camera frames whatever it sees, so see-through specks at the corners of the whole room keep it still
    for k, (x, y, z) in enumerate(itertools.product((x0, x1 - .1), (-8, top - .1), (z0, z1 - .1))):
        cubes.append((f"scene_corner_{k}", "scene", (x, y, z), (x + .1, y + .1, z + .1), "scene nothing"))

    both = SimpleNamespace(
        NAME=f"{mob.NAME}-scene", BONES=[*bones, ("scene_walker", "scene", (0, 0, 0)), *((name, parent or "scene_walker", *more) for name, parent, *more in mob.BONES)],
        CUBES=[*cubes, *clash.spread(mob.BONES, mob.CUBES, mob.CLIPS)], CLIPS={"scene": (n * FRAME, tracks)})
    image, faces = tools.build_faces(both.CUBES, lambda kind, *more: paint(kind[6:], *more) if kind.startswith("scene ") else mob.paint(kind, *more), 1024)

    (out / "look").mkdir(exist_ok=True)
    with blockbench.Blockbench(out) as b:
        tools.write(b, both, both.CUBES, image, faces)

    def shoot(part):
        with blockbench.Blockbench(out) as b:
            return [tools.shoot(b, both, out, f"scene-{part}", 900, clip="scene", time=round(i * FRAME, 4), transparent=True) for i in range(part, n + 1, SIDE)]

    with ThreadPoolExecutor(SIDE) as pool:
        parts = list(pool.map(shoot, range(SIDE)))
    pictures = [parts[i % SIDE][i // SIDE] for i in range(n + 1)]
    for file in (out / f"{both.NAME}.bbmodel", *out.glob("look/scene-?-part.png")):
        file.unlink()

    boxes = np.array([im.getchannel("A").point(lambda a: 255 * (a > 200)).getbbox() for im in pictures])
    box = [int(v) for v in (*(boxes[:, :2].min(0) - 30), *(boxes[:, 2:].max(0) + 30))]
    height, done = box[3] - box[1], []
    back = Image.new("RGB", (box[2] - box[0], height), SKY)
    if water:
        back.paste(Image.fromarray(np.array([tools.mix(SEA, DEEP, y / height) for y in range(height)], "uint8")[:, None]).resize(back.size))
    for im in pictures:
        im = im.crop(box)
        solid = im.getchannel("A").point(lambda a: 255 * (a > 200)).filter(ImageFilter.MaxFilter(3))      # without the shadow that falls past the stage into the sky
        seen = ImageEnhance.Color(im.convert("RGB")).enhance(1.2)                   # the renderer's light is a bit pale
        if water:
            seen = Image.blend(ImageChops.multiply(seen, Image.new("RGB", im.size, (190, 234, 244))), back, .1)
        flat = back.copy()
        flat.paste(seen, (0, 0), ImageChops.darker(im.getchannel("A"), solid))
        done.append(flat)
    tools.sheet([done[i] for i in (0, round(PAUSE / FRAME) + 14, round((PAUSE + way / speed / 16) / FRAME), n - round(PAUSE / FRAME) - 6)], 2).save(out / "look/scene.png")
    as_gif(done, out / "look/scene.gif")
    print(f"scene: {clip} at {speed} blocks per second, {n * FRAME:.1f} seconds: {out / 'look' / 'scene.gif'}")
