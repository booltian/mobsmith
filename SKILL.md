---
name: mobsmith
description: Makes Minecraft mobs from one Python file each - shape, painted pixel texture, glow and animations - without opening Blockbench, checks every clip for flickering surfaces and parts that poke through each other, and looks at rendered pictures before showing anything. Exports .bbmodel for Blockbench and the geometry, animation and texture files for GeckoLib 5 mods. Use whenever the user wants a Minecraft creature, mob, animal, monster, pet or animated model, wants one changed, animated or fixed ("the eyes flicker", "the feet slide", "the leg goes through the body"), or needs GeckoLib files for a mod, even if they don't say "skill" or "Blockbench".
---

# Minecraft mobs from a Python file

You write one Python file per mob. `tools/mob.py` turns it into a model, a texture and animations, checks them, and renders
pictures that you look at. The user says what the mob should be and looks at results; they never have to open a program.

`tools/` and `examples/` are in this skill's folder (where this file is). The user's mobs belong in their own folder, not in here.

## Once per computer

1. It needs Python 3.10 or newer with Pillow and numpy (`python -m pip install pillow numpy`; on Linux in a virtual environment, as in the readme), and Node.js 23.6 or newer.
2. Tell the user that about 320 MB get downloaded into this skill's folder, and ask. Then `python tools/mob.py setup`. The first picture downloads the renderer.
3. `python tools/test.py` must say "all good", and `python tools/mob.py examples/geode_tortoise.py` must find nothing.

## How to make one

1. **Agree on one sentence**: what it is, what makes it special, how big. If the user has only a vague wish, offer two or three ideas and take one. Make up your own
   creature: don't rebuild one from a film, a game or another mod.
2. **Copy the shape of `examples/geode_tortoise.py`** into `<name>.py` in the user's folder. First only `idle`, then the rest.
3. **Build it**: `python <skill>/tools/mob.py <name>.py`. Around 15 seconds. Fix what it finds, in this order: spelling, `validate`, `clash`.
4. **Look at the pictures** in `<name>/look/`, all of them, every time. The checks don't see ugly. Ask yourself: do I know at once what it is? Has it one clear outline? Are the eyes easy
   to find? Is anything a single flat colour? Does a line or gap show where two parts meet?
5. **See it in its scene**: `<name>.py --scene`, about 35 seconds. It walks along a path at the speed that fits its feet, beside a post with a mark at every block. Look at `look/scene.png`: is it as big as
   it should be? Does the pace suit it?
6. **Show the user** the picture of the mob at rest before you animate much, and `look/scene.gif` before you call it done. A single clip up close: `walking --gif`.
7. **Hand it over**: `<name>.bbmodel` opens in Blockbench. For a mod, `--mod src/main/resources/assets/<modid>` puts the files where GeckoLib 5 looks for them.

Say honestly what you haven't seen: a rendered picture isn't the game.

## What stands in the file

Pixels, 16 to a block. The mob looks towards **-z**, its right is **+x**, it stands on **y = 0**. `NAME`, `BONES`, `CUBES`, `paint` and `CLIPS` are needed, the rest can be left out.

| Name | What it is |
|---|---|
| `NAME` | Small letters and `_`. All files get this name |
| `BONES` | `(name, parent, joint)` and maybe a resting turn in degrees. Parents first. `*bones("leg_{}", "body", (5, 5, 0))` makes right and left. With a resting turn, write both by hand |
| `CUBES` | `(name, bone, from, to, kind)`. `*pair(...)` makes both sides from the right one. `kind` is any word that your `paint` knows |
| `paint(kind, face, p, u, v, w, h)` | The colour of one pixel: `p` is the point on the mob, `u, v` count from the top left of a face of `w` x `h`. `face` is north (its front), south, east, west, up or down. `None` is see-through |
| `CLIPS` | `{clip: (seconds, {(bone, channel): {axis: keys}})}`, with a third part `"once"` if it doesn't loop. Channels: `position`, `rotation`, `scale`; axes 0, 1, 2; keys are `(part of the clip from 0 to 1, value)` |
| `GLOWS` | Bones or cubes that shine in the dark: they go into the glow texture |
| `LOOK` | How far the head turns to a player, `(to the side, up)`. The check tries it on top of every clip. Turns the bone `head`; for a neck or eyestalks that turn along, write `head_turned(side, up)` that returns tracks |
| `SPEED`, `WATER` | For `--scene`: how fast it moves, in blocks per second, if no foot on the ground shows it; `True` puts everything under water, and it moves with the clip `swimming` |
| `ON_TOP`, `ALONE` | Clips that play over the others, such as being happy; clips during which the head doesn't turn, such as sleeping |

Helpers from `mob.py`: `mix`, `noise` (colours), `wave`, `hold`, `curve`, `eased`, `blink`, `step` (movement). Each says in its first line what it does.

A rotation of more than 0 lifts the front (axis 0), turns the front to its left (axis 1), or lifts its right side (axis 2).

## What the checks say

- **clash, flicker**: two surfaces in one place. The builder already moves such surfaces apart by 0.05 pixels, so this is rare; move one of the cubes.
- **clash, through**: a moving part enters another one that it doesn't touch at rest. Look at the clip and the moment it names. A real mistake: make the movement smaller or move the joint.
  On purpose (a head that goes into a shell): leave it, and say so.
- **validate_animations**: a foot under the ground, or a part that comes off. Its ground is the mob's lowest point at rest, so whatever swims or flies "sinks" when it bobs: that is fine.
- **validate**: a left part without its mirror image, or a part in the air. Things that shouldn't mirror mustn't be called left and right, and the two sides mustn't overlap in the middle.

## What makes it look right

- **Outline first**: one big shape, one odd thing on it. 15 to 40 cubes are plenty. Nothing thinner than one pixel.
- **Colour**: every material needs at least two shades mixed by `noise`, lighter on top, and a few spots of a third one. A flat face looks unfinished.
- **Eyes**: they carry the character. At least 2 x 2, dark, with one light pixel towards the top, standing out of the head by half a pixel. Cheeks and a small mouth help.
- **Joints**: put parts one to three pixels into each other, or a gap opens when they move. A leg turns around its top, a head around the point where it meets the neck.
- **Undersides** are drawn much darker than tops: a dark underside behind a light edge shows as a line. Paint it lighter or make it `None`.
- **See-through edges**: where a ragged edge (moss, hair) has a gap, the underside of the same cube shows. Make that underside `None`.

## What makes it move right

- **Feet don't slide** if the game moves the mob at the clip's speed: `step` gives stride / (stance x length) pixels per second. `--scene` measures it and prints it in blocks per second: tell the user that number. When you change the one, change the other.
- Four legs: start them at 0 and .5 in front, and at .15 and .65 behind on the other side, as the tortoise does. Slow mobs keep a foot on the ground longer (`stance` .7), quick ones shorter (.5).
- **Nothing starts at the same moment.** Give ears, tail and head the same wave as the body, a bit later (`late`).
- A breathing body lifts what hangs on it: hang the feet on `root`, not on `body`.
- Loops must end where they began. A clip that plays once and on top of others begins and ends at rest.
- **GeckoLib drops resting turns** while a clip plays over others (`additiveAnimations()`, seen in 5.5.7): every bone with a track in that clip loses its resting turn from `BONES`,
  even if the track only shifts or scales it. Leave such bones out of the `ON_TOP` clips, or let the mod's renderer put the turn back, only while the clip plays. The lighthouse calf's flippers
  need this when it is happy:
  ```java
  @Override
  public void adjustModelBonesForRender(RenderPassInfo<LivingEntityRenderState> pass, BoneSnapshots bones) {
      for (ControllerState clip : pass.getGeckolibData(DataTickets.ANIMATION_CONTROLLER_STATES)) {
          if (!clip.additive()) continue;
          for (BoneAnimation part : clip.animationPoint().animation().boneAnimations())
              bones.ifPresent(part.boneName(), bone -> bone.setRotation(bone.getRotX() + bone.getBone().baseRotX(),
                      bone.getRotY() + bone.getBone().baseRotY(), bone.getRotZ() + bone.getBone().baseRotZ()));
      }
  }
  ```
- Keys at uneven distances swing past their values in the game: use `eased`.
- **Blinking**: lids as big as the eyes, inside them, kind `"lid"`, on bones `lid_left` and `lid_right` with the joint in the middle of the eye. Then `**blink(.48)` in a clip: at that moment the sheet of pictures shows the closed eyes.
- **Swimmers and flyers** have no foot that shows their speed: write `SPEED`. `examples/lighthouse_calf.py` is one.
