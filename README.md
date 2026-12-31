# Mobsmith

Mobsmith makes a Minecraft mob from one Python file: its shape, its painted texture and its animations. It checks the mob, and shows it to you without opening
Blockbench or Minecraft.

Write the file yourself, or let an AI write it. [`SKILL.md`](SKILL.md) explains everything, for people and for AIs.

| On land | Under water |
|:---:|:---:|
| ![The geode tortoise walks along a garden path and is happy at the end](docs/on-land.gif) | ![The lighthouse calf swims over the sea floor and flaps its flippers](docs/under-water.gif) |

*The two examples that come with it. Each is one file: [`geode_tortoise.py`](examples/geode_tortoise.py) and [`lighthouse_calf.py`](examples/lighthouse_calf.py).*

## ✨ What it does

- **One text file per mob:** bones, cubes, a function that paints every pixel, and the clips
- **Looks for mistakes all through every clip:** surfaces that flicker because two are in the same place (z-fighting), and legs, heads or tails that
  go through another part, also while the head turns to a player
- **Moves flickering surfaces apart by itself**, and gives every painted part a rim, so no thin lines show in the game
- **Feet that don't slide:** a walk keeps the foot flat on the ground, and you know how fast the mob has to move
- **A small scene for every mob:** it walks through at the speed that fits its feet, beside a post with a mark at every block. Water mobs get a scene that is all water
- **Pictures of everything:** every clip becomes a sheet of pictures, or a moving one
- **Ready for the game:** a `.bbmodel` for [Blockbench](https://www.blockbench.net), and the model, animations, texture and glow texture for
  [GeckoLib 5](https://wiki.geckolib.com/docs/geckolib5/)

While the tortoise was made, the check found its legs in its shell, and later its head too, but only while it turned to look at a player. That is easy to
miss in a preview.

![The tortoise from four sides](docs/four-sides.png)

| Walking | Happy |
|:---:|:---:|
| ![The tortoise walks](docs/walking.gif) | ![It is happy: its head nods, its crystals grow, its tail wags](docs/happy.gif) |

## ⚙️ Install

You need Python 3.10 or newer, [Node.js](https://nodejs.org) 23.6 or newer, Git, a graphics card, and about 320 MB of free disk space.
In PowerShell:

```powershell
git clone https://github.com/booltian/mobsmith
```

```powershell
cd mobsmith
```

```powershell
python -m pip install pillow numpy
```

```powershell
python tools/mob.py setup
```

On Linux, Python needs a virtual environment for this. Node.js from `apt` is often too old, so take it from [nodejs.org](https://nodejs.org/en/download). Then, on Ubuntu:

```bash
sudo apt install git python3-venv
git clone https://github.com/booltian/mobsmith
cd mobsmith
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pillow numpy
python tools/mob.py setup
```

In every new terminal, run `. .venv/bin/activate` in this folder first.

## 🐢 Make a mob

Build the example first:

```powershell
python tools/mob.py examples/geode_tortoise.py
```

Then copy its file, change it, and build yours the same way.

| Add | What you get |
|---|---|
| `walking happy` | Only the pictures of these clips |
| `walking --gif` | A moving picture |
| `--scene` | The mob in its scene, as above |
| `--quick` | Build and check, no pictures |
| `--mod src/main/resources/assets/mymod` | The files also go to where GeckoLib looks for them |

What stands in a mob's file is explained in [`SKILL.md`](SKILL.md).

## 🤖 Or let an AI make it

Any AI that can read files and run commands on your PC should be able to do it. So far it has only been tried with Claude. Open your AI in this folder and say, for
example:

> Read SKILL.md and make me a small crab that carries a teacup.

[Claude Code](https://claude.com/claude-code) can also load it as a skill. Then you only ask for a mob, in any folder:

```powershell
git clone https://github.com/booltian/mobsmith "$HOME\.claude\skills\mobsmith"
```

## 🔎 Good to know

- Made on Windows 11, and also tried on a laptop with Ubuntu 26.04. Nobody has tried it on a Mac yet
- Both examples run in Minecraft 26.3 with GeckoLib 5.5.7, with the files as they come out. One trap: when a clip plays over others, GeckoLib leaves out the resting turn of the bones in it. So the calf's flippers point up while it is happy, until your mod's code adds the turn back. [`SKILL.md`](SKILL.md) says how
- It makes the files, not the mod: the Java code that puts a mob into the game is up to you, or to your AI
- Mobs are built from cubes, as Minecraft's own are
- I made the tool and its two examples with an AI, Claude. The checks come from making a mod with four creatures, where I saw flickering eyes and feet in a ledge that Claude had missed

## 🙏 Built on

- [blockbench-mcp](https://github.com/jasonjgardner/blockbench-mcp-plugin) by Jason J. Gardner (GPL-3.0) writes, exports and renders the models without a
  window. It isn't part of this repository: the setup downloads a fixed version from its own page, and it runs as a program of its own
- [Blockbench](https://www.blockbench.net) and [GeckoLib](https://github.com/bernie-g/geckolib), whose file formats these are

**The idea for the scene comes from [moblab](https://github.com/killlilwinters/moblab) by killlilwinters.** I saw a picture there of a beetle that walks around a
tree to meet a hare, and adopted the idea because on an empty background you can't judge how big a mob is, how fast it walks, or whether its feet slide. In a scene
you see all that without starting Minecraft. The code and the stages here don't come from moblab. It does more with scenes: several mobs at once, players, sound, and a window
where you turn the mob.

Others work on the same idea, and one of them may fit you better: [pelamodeleitor](https://github.com/Pela-Factory/pelamodeleitor) (Python, repairs
overlaps), [bbmodel-maker](https://github.com/Kizunad/bbmodel-maker) (Python, GeckoLib), [si-mob](https://github.com/Grokeador/si-mob) (a Claude skill
for Bedrock) and [moblab](https://github.com/killlilwinters/moblab) (shows and checks finished GeckoLib mobs).

## Licence

[MIT](LICENSE). The mobs you make with it are yours.

*Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.*
