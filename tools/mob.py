"""Makes a Minecraft mob from one Python file: its shape, its painted texture and its animations.

python mob.py setup                      once: installs the Blockbench tool that needs no window
python mob.py my_mob.py                  builds the mob, checks it, and renders pictures of every clip
python mob.py my_mob.py walking          only the pictures of these clips
python mob.py my_mob.py walking --gif    a moving picture of a clip
python mob.py my_mob.py --scene          a moving picture of it walking through a small scene, at the speed that fits its feet
python mob.py my_mob.py --quick          builds and checks, no pictures
python mob.py my_mob.py --mod src/main/resources/assets/mymod      also copies the files to where GeckoLib 5 looks for them

Everything goes into a folder beside my_mob.py: my_mob.bbmodel opens in Blockbench, the rest is for the game, look/ has the pictures.
SKILL.md says what stands in my_mob.py. Sizes are in pixels, 16 to a block. A mob looks towards -z, its right is +x, and it stands on y = 0.
"""
import argparse, base64, importlib.util, io, json, math, random, shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import blockbench, clash

__all__ = "math pair bones mix noise wave hold curve eased blink side turned step".split()      # what a mob's file gets from here

# ---- shape

def pair(name, bone, a, b, kind):
    """The same cube on both sides, written for the right one (+x): {} in the names becomes left or right."""
    return [(name.format("right"), bone.format("right"), a, b, kind), (name.format("left"), bone.format("left"), (-b[0], *a[1:]), (-a[0], *b[1:]), kind)]


def bones(name, parent, at):
    """The same bone on both sides, written for the right one."""
    return [(name.format(s), parent.format(s), (k * at[0], *at[1:])) for s, k in (("right", 1), ("left", -1))]


# ---- paint

def mix(a, b, k):
    """A colour between a (k = 0) and b (k = 1)."""
    return tuple(a[i] + (b[i] - a[i]) * max(0, min(1, k)) for i in range(3))


def noise(*p):
    """0 to 1, and always the same for the same place."""
    return random.Random(hash(tuple(round(v * 4) for v in p))).random()


# ---- movement: a track is a list of (part of the clip from 0 to 1, value)

def wave(size, turns=1, late=0., steps=8, base=0.):
    """A loop: base + size * sin, late by a part of the loop. More than two turns need more steps, about 8 for each."""
    return [(i / steps, base + size * math.sin(2 * math.pi * (turns * i / steps - late))) for i in range(steps + 1)]


def hold(value):
    return [(0, value), (1, value)]


def curve(ks, t):
    """The value at t, eased from one key to the next."""
    for (t0, a), (t1, b) in zip(ks, ks[1:]):
        if t <= t1:
            return a + (b - a) * (.5 - .5 * math.cos(math.pi * (t - t0) / (t1 - t0)))
    return ks[-1][1]


def eased(ks, k=1, steps=20):
    """k times the keys, in small steps. For keys at uneven distances: the game's own smoothing would swing past them."""
    return [(i / steps, k * curve(ks, i / steps)) for i in range(steps + 1)]


def blink(at, grow=1.2):
    """Lids grow around the eyes for a moment. They are cubes of the kind "lid", as big as the eyes and hidden inside them, on bones lid_left and lid_right whose joint is the middle of the eye."""
    return {(f"lid_{s}", "scale"): {axis: [(0, 1), (at, 1), (at + .015, grow), (at + .045, grow), (at + .06, 1), (1, 1)] for axis in range(3)} for s in ("left", "right")}


def side(cubes, bone):
    """The corners of a bone's cubes as seen from the side: (y, z)."""
    return [(y, z) for _, b, p, q, _ in cubes if b == bone for y in (p[1], q[1]) for z in (p[2], q[2])]


def turned(points, at, degrees):
    """Points (y, z) turned around a joint. More than 0 lifts the front."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(at[0] + (y - at[0]) * c - (z - at[1]) * s, at[1] + (y - at[0]) * s + (z - at[1]) * c) for y, z in points]


def step(cubes, bone, at, stride, lift, tilt, late=0., stance=.55, steps=20):
    """A foot that walks: flat on the ground and going back at one speed, then lifted and forward again. It never goes below the ground.

    at is the bone's joint. The feet don't slide if the mob moves stride / (stance * length of the clip) pixels per second.
    """
    ys, zs, turns = [], [], []
    for i in range(steps + 1):
        p = (i / steps + late) % 1
        q = max(0, (p - stance) / (1 - stance))                                # 0 on the ground, up to 1 in the air
        turn = -tilt * math.sin(2 * math.pi * q)
        turns.append((i / steps, turn))
        zs.append((i / steps, stride * (.5 * math.cos(math.pi * q) if q else p / stance - .5)))
        ys.append((i / steps, lift * math.sin(math.pi * q) - min(y for y, _ in turned(side(cubes, bone), at[1:], turn))))
    return {(bone, "position"): {1: ys, 2: zs}, (bone, "rotation"): {0: turns}}


# ---- building

def build_faces(cubes, paint, most=512):
    """One patch of texture for every face, packed in rows, on the smallest square that has room. Each has a rim of its own colours: the game sometimes reads a hair past the edge, and a neighbour would show there as a thin line."""
    todo = []
    for name, _, a, b, kind in cubes:
        (x0, y0, z0), (x1, y1, z1) = a, b
        for face, w, h, at in (
                ("north", x1 - x0, y1 - y0, lambda i, j: (x1 - i, y1 - j, z0)), ("south", x1 - x0, y1 - y0, lambda i, j: (x0 + i, y1 - j, z1)),
                ("east", z1 - z0, y1 - y0, lambda i, j: (x1, y1 - j, z1 - i)), ("west", z1 - z0, y1 - y0, lambda i, j: (x0, y1 - j, z0 + i)),
                ("up", x1 - x0, z1 - z0, lambda i, j: (x0 + i, y1, z0 + j)), ("down", x1 - x0, z1 - z0, lambda i, j: (x0 + i, y0, z1 - j))):
            w, h = math.ceil(w), math.ceil(h)
            todo.append((h, w, name, face, {(i, j): paint(kind, face, at(i + .5, j + .5), i, j, w, h) for i in range(w) for j in range(h)}))
    todo.sort(key=lambda t: (-t[0], -t[1]))
    for size in (s for s in (32, 64, 128, 256, 512, 1024) if s <= most):
        image, faces, x, y, row = Image.new("RGBA", (size, size)), {}, 0, 0, 0
        for h, w, name, face, pixels in todo:
            if x + w + 2 > size:
                x, y, row = 0, y + row, 0
            row = max(row, h + 2)
            if y + h + 2 > size or w + 2 > size:
                break
            for i in range(w + 2):
                for j in range(h + 2):
                    c = pixels[min(max(i - 1, 0), w - 1), min(max(j - 1, 0), h - 1)]
                    if c:
                        image.putpixel((x + i, y + j), (*(round(k) for k in c), 255))
            faces.setdefault(name, {})[face] = {"uv": [x + 1, y + 1, x + 1 + w, y + 1 + h], "texture": 0}
            x += w + 2
        else:
            return image, faces
    sys.exit(f"This is too big for a texture of {most} x {most} pixels: make the mob smaller or use fewer cubes")


def glowmask(image, faces, cubes, glows):
    """The texture again with only the pixels that shine in the dark."""
    glow = Image.new("RGBA", image.size)
    for name, bone, *_ in cubes:
        if bone in glows or name in glows:
            for face in faces[name].values():
                u0, v0, u1, v1 = face["uv"]
                box = u0 - 1, v0 - 1, u1 + 1, v1 + 1                           # with the rim
                glow.paste(image.crop(box), box[:2])
    return glow


def operations(mob, cubes, image, faces):
    png = io.BytesIO()
    image.save(png, "PNG")
    ops = [{"op": "add_texture", "name": f"{mob.NAME}.png", "source": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode(), "width": image.width, "height": image.height}]
    ops += [{"op": "add_group", "name": n, "parent": parent, "origin": at, "rotation": turn[0] if turn else (0, 0, 0)} for n, parent, at, *turn in mob.BONES]
    ops += [{"op": "add_cube", "name": f"{n}_cube", "parent": bone, "from": a, "to": b, "origin": a, "box_uv": False, "faces": faces[n]} for n, bone, a, b, _ in cubes]
    for clip, (length, tracks, *once) in mob.CLIPS.items():
        ops.append({"op": "add_animation", "name": clip, "length": length, "loop": once[0] if once else "loop", "snapping": 100})      # the export rounds key times to this grid; without it, to 24 a second
        for (bone, channel), axes in tracks.items():
            # one key holds all three axes, so an axis without a key of its own there gets the value it has at that moment
            values = {round(t * length, 4): [round(curve(axes[axis], t), 3) if axis in axes else int(channel == "scale") for axis in range(3)] for t in sorted({t for ks in axes.values() for t, _ in ks})}
            ops += [{"op": "set_keyframe", "animation": clip, "bone": bone, "channel": channel, "time": t, "value": v, "interpolation": "catmullrom"} for t, v in sorted(values.items())]
    return ops


def spelling(mob):
    """Names that don't exist would be left out without a word, so stop here."""
    names = [b[0] for b in mob.BONES]
    known, parts = set(names), {c[0] for c in mob.CUBES}
    wrong = [f"bone {n}: parent {p} must stand before it" for i, (n, p, *_) in enumerate(mob.BONES) if p and p not in names[:i]]
    wrong += [f"cube {c[0]}: no bone {c[1]}" for c in mob.CUBES if c[1] not in known] + [f"cube {c[0]}: each 'from' must be smaller than its 'to'" for c in mob.CUBES if not all(a < b for a, b in zip(c[2], c[3]))]
    wrong += [f"clip {clip}: no bone {bone}" for clip, (_, tracks, *_) in mob.CLIPS.items() for bone, _ in tracks if bone not in known]
    wrong += [f"GLOWS: no bone or cube {n}" for n in getattr(mob, "GLOWS", ()) if n not in known | parts]
    wrong += [f"the name {n} is used twice" for n in {n for n in names if names.count(n) > 1} | {c[0] for c in mob.CUBES if [d[0] for d in mob.CUBES].count(c[0]) > 1}]
    if wrong:
        sys.exit("\n".join(wrong))


def write(b, mob, cubes, image, faces):
    file = f"{mob.NAME}.bbmodel"
    b("bbmodel_create", file=file, format="bedrock", name=mob.NAME, box_uv=False, resolution={"width": image.width, "height": image.height}, overwrite=True)
    todo = operations(mob, cubes, image, faces)
    for i in range(0, len(todo), 500):                                         # it takes 500 at a time
        b("bbmodel_edit", file=file, operations=todo[i:i + 500])


def build(b, mob, out):
    """Writes the model, its texture and its clips. False if a check found something that is surely wrong."""
    file, exports = f"{mob.NAME}.bbmodel", {"geometry": f"{mob.NAME}.geo.json", "animation": f"{mob.NAME}.animation.json"}
    image, faces = build_faces(mob.CUBES, mob.paint)
    cubes = clash.spread(mob.BONES, mob.CUBES, mob.CLIPS)
    image.save(out / f"{mob.NAME}.png")
    if getattr(mob, "GLOWS", ()):
        glowmask(image, faces, cubes, mob.GLOWS).save(out / f"{mob.NAME}_glowmask.png")
    write(b, mob, cubes, image, faces)
    b("bbmodel_export_bedrock_geometry", file=file, output=exports["geometry"], identifier=f"geometry.{mob.NAME}", overwrite=True)
    b("bbmodel_export_bedrock_animation", file=file, output=exports["animation"], overwrite=True)
    print(f"{mob.NAME}: {len(cubes)} cubes, {len(mob.BONES)} bones, texture {image.width} x {image.height}, clips: {', '.join(mob.CLIPS)}")
    for check, extra in (("bbmodel_validate", {}), ("bbmodel_validate_animations", {"sink_tolerance": .1, "sample_rate": 60})):
        report = json.loads(b(check, file=file, **extra))
        found = [v["message"] for g in report["gates"] if g["id"] != "interpenetration" for v in g["violations"]]      # parts that overlap at rest are how a mob is built
        print(f"{check[8:]}: {'nothing found' if not found else ''}", *found, sep="\n   " if found else "")
    return clash.check(mob)


def shoot(b, mob, out, name, size, **view):
    b("bbmodel_render", **{"file": f"{mob.NAME}.bbmodel", "lighting": "studio", "output": f"look/{name}-part.png", "overwrite": True, "width": size, "height": size, **view})
    with Image.open(out / f"look/{name}-part.png") as im:
        return im.convert("RGBA" if view.get("transparent") else "RGB")


def sheet(pictures, columns):
    w, h = pictures[0].size
    all_ = Image.new("RGB", (columns * w, math.ceil(len(pictures) / columns) * h))
    for i, im in enumerate(pictures):
        all_.paste(im, (i % columns * w, i // columns * h))
    return all_


def look(mob, out, clips, gif):
    """look/<name>.png is the mob at rest from four sides, look/<clip>.png six moments of a clip: above from the side, below from the front."""
    (out / "look").mkdir(exist_ok=True)

    def one(clip):
        with blockbench.Blockbench(out) as b:                                   # each has a tool of its own, so they run side by side
            if clip == mob.NAME:
                sheet([shoot(b, mob, out, clip, 600, view=view) for view in ("three-quarter", "front", "left", "back")], 2).save(out / f"look/{clip}.png")
                return
            length = mob.CLIPS[clip][0]
            if gif:
                frames = [shoot(b, mob, out, clip, 400, clip=clip, time=i * .08) for i in range(round(length / .08))]
                frames[0].save(out / f"look/{clip}.gif", save_all=True, append_images=frames[1:], duration=80, loop=0)
            else:
                sheet([shoot(b, mob, out, clip, 400, view=view, clip=clip, time=length * i / 6) for view in ("left", "three-quarter") for i in range(6)], 6).save(out / f"look/{clip}.png")

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, clips or [*([] if gif else [mob.NAME]), *mob.CLIPS]))
    for part in out.glob("look/*-part.png"):
        part.unlink()
    print(f"pictures: {out / 'look'}")


def install(mob, out, assets):
    """Copies the files to where GeckoLib 5 looks for them."""
    for file, folder in ((f"{mob.NAME}.geo.json", "geckolib/models/entity"), (f"{mob.NAME}.animation.json", "geckolib/animations/entity"), (f"{mob.NAME}.png", "textures/entity"), (f"{mob.NAME}_glowmask.png", "textures/entity")):
        if (out / file).exists():
            (assets / folder).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(out / file, assets / folder / file)
    print(f"copied into {assets}")


def main():
    if sys.argv[1:] == ["setup"]:
        return blockbench.setup()
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("file", type=Path)
    ask.add_argument("clips", nargs="*")
    ask.add_argument("--gif", action="store_true")
    ask.add_argument("--scene", action="store_true")
    ask.add_argument("--quick", action="store_true")
    ask.add_argument("--mod", type=Path)
    args = ask.parse_args()
    spec = importlib.util.spec_from_file_location(args.file.stem, args.file)
    mob = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mob)
    spelling(mob)
    if unknown := set(args.clips) - mob.CLIPS.keys():
        sys.exit(f"no clip {', '.join(unknown)}; there are: {', '.join(mob.CLIPS)}")
    out = args.file.resolve().parent / mob.NAME
    out.mkdir(exist_ok=True)
    with blockbench.Blockbench(out) as b:
        fine = build(b, mob, out)
    if args.scene:
        import scene
        scene.film(mob, out, *args.clips[:1])
    elif not args.quick:
        look(mob, out, args.clips, args.gif)
    if args.mod:
        install(mob, out, args.mod)
    sys.exit(not fine)


if __name__ == "__main__":
    main()
