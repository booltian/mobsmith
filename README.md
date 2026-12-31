# Minecraft mobs, made by Claude

A [Claude Code](https://claude.com/claude-code) skill that makes Minecraft mobs: you say what it should be, and Claude writes one Python file with its
shape, its painted texture and its animations. No program opens on your screen.

| Walking | Happy |
|:---:|:---:|
| ![The geode tortoise walks](docs/walking.gif) | ![It is happy: its head nods, its crystals grow, its tail wags](docs/happy.gif) |

*The geode tortoise, the example that comes with it. All of it is in one file: [`geode_tortoise.py`](examples/geode_tortoise.py).*

## ✨ What it does

- **One text file per mob:** bones, cubes, a function that paints every pixel, and the clips
- **Looks for mistakes all through every clip:** surfaces that flicker because two are in the same place (z-fighting), and legs, heads or tails that
  go through another part, also while the head turns to a player
- **Moves flickering surfaces apart by itself**, and gives every painted part a rim, so no thin lines show in the game
- **Feet that don't slide:** a walk keeps the foot flat on the ground, and you know how fast the mob has to move
- **Claude looks at it before you do:** every clip becomes a sheet of pictures, or a moving one
- **Ready for the game:** a `.bbmodel` for [Blockbench](https://www.blockbench.net), and the model, animations, texture and glow texture for
  [GeckoLib 5](https://wiki.geckolib.com/docs/geckolib5/)

While the tortoise was made, the check found its legs in its shell, and later its head too, but only while it turned to look at a player. That is easy to
miss in a preview.

![The tortoise from four sides](docs/four-sides.png)

## ⚙️ Install

You need Claude Code, Python 3.10 or newer, [Node.js](https://nodejs.org) 23.6 or newer, Git, a graphics card, and about 320 MB of free disk space.
In PowerShell:

```powershell
git clone https://github.com/booltian/claude-mc-mobs "$HOME\.claude\skills\minecraft-mobs"
```

```powershell
python -m pip install pillow numpy
```

Then ask Claude for a mob, for example: *"Make me a small crab that carries a teacup."* It sets up the rest, and asks before it downloads anything.

## 🐢 By hand

It works without Claude too. From this folder:

```powershell
python tools/mob.py setup
```

```powershell
python tools/mob.py examples/geode_tortoise.py
```

| Add | What you get |
|---|---|
| `walking happy` | Only the pictures of these clips |
| `walking --gif` | A moving picture |
| `--quick` | Build and check, no pictures |
| `--mod src/main/resources/assets/mymod` | The files also go to where GeckoLib looks for them |

What stands in a mob's file is explained in [`SKILL.md`](SKILL.md).

## 🔎 Good to know

- Made and tested on Windows 11. Nobody has tried it on a Mac or Linux yet
- The files are made the same way as those of [Cozoa](https://github.com/booltian/cozoa), which run in the game. The tortoise itself has only been rendered
- It makes the files, not the mod: the Java code that puts a mob into the game is up to you, or to Claude
- Mobs are built from cubes, as Minecraft's own are
- This skill was made with Claude too. The checks come from making a mod with four creatures, where a person saw flickering eyes and feet in a ledge that Claude had missed

## 🙏 Built on

- [blockbench-mcp](https://github.com/jasonjgardner/blockbench-mcp-plugin) by Jason J. Gardner (GPL-3.0) writes, exports and renders the models without a
  window. It isn't part of this repository: the setup downloads a fixed version from its own page, and it runs as a program of its own
- [Blockbench](https://www.blockbench.net) and [GeckoLib](https://github.com/bernie-g/geckolib), whose file formats these are

Others work on the same idea, and one of them may fit you better: [pelamodeleitor](https://github.com/Pela-Factory/pelamodeleitor) (Python, repairs
overlaps), [bbmodel-maker](https://github.com/Kizunad/bbmodel-maker) (Python, GeckoLib), [si-mob](https://github.com/Grokeador/si-mob) (a Claude skill
for Bedrock) and [moblab](https://github.com/killlilwinters/moblab) (checks finished GeckoLib mobs).

## Licence

[MIT](LICENSE). The mobs you make with it are yours.

*Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.*
