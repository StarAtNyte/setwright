# Setwright

Photoreal places from a description or a picture, indoors or outdoors, walkable in the browser by day and by night. One workflow on your own computer:
Claude Code plans, models and reviews in Blender, Codex draws the pictures (one of them is enough), Cycles bakes the light. No other paid service.

    ./setwright.sh tea "a small Japanese tea room at dusk, tatami, paper screens, a garden outside"
    ./setwright.sh alley "a narrow Lisbon alley after rain, tiled fronts, laundry, a cafe with two tables"

Interiors are what it has been proven on. Outdoor places use the same steps and have rules of their own in
[MODELLING.md](MODELLING.md), but none has been taken through a full run yet; keep them to about 25 m across.

It joins two workflows: the photo-matched, reviewed and baked scenes made for Aether with AHA-3D, and the way
[AnyScene](https://github.com/apekshik/anyscene) dresses a set (a plan of props first, a reference picture for each, then
side-by-side checks). AnyScene has its props made by a paid image-to-3D service; here Claude models them from Codex's pictures.

## Examples

These rooms run in the browser; click one to walk in it. They were made with the scripts Setwright grew from: same modelling, review
and bake, but before the object pictures were added.

| The picture that went in | The room that came out |
| --- | --- |
| ![](examples/living-picture.webp) | [![](examples/living-room.webp)](https://aether-studio-lyart.vercel.app/play#t=sunlit-living-room) |
| *"a bright Scandinavian living room in late-afternoon sun"* | [Walk in it](https://aether-studio-lyart.vercel.app/play#t=sunlit-living-room) |
| ![](examples/kitchen-picture.webp) | [![](examples/kitchen-room.webp)](https://aether-studio-lyart.vercel.app/play#t=golden-hour-kitchen) |
| *"a warm modern kitchen and dining room at golden hour"* | [Walk in it](https://aether-studio-lyart.vercel.app/play#t=golden-hour-kitchen) |
| ![](examples/library-picture.webp) | [![](examples/library-room.webp)](https://aether-studio-lyart.vercel.app/play#t=winter-library) |
| *"a cosy home library and reading room on a winter evening"* | [Walk in it](https://aether-studio-lyart.vercel.app/play#t=winter-library) |
| ![](examples/bedroom-picture.webp) | [![](examples/bedroom-room.webp)](https://aether-studio-lyart.vercel.app/play#t=sage-hotel-bedroom) |
| *"a calm boutique-hotel bedroom in soft morning light"* | [Walk in it](https://aether-studio-lyart.vercel.app/play#t=sage-hotel-bedroom) |

Longer descriptions work too:

| | |
| --- | --- |
| [![](examples/bathroom-room.webp)](https://aether-studio-lyart.vercel.app/play#t=bathroom-room) | [![](examples/conservatory-room.webp)](https://aether-studio-lyart.vercel.app/play#t=conservatory-room) |
| Japanese-influenced bathroom on a courtyard garden | Victorian glasshouse against a brick house |
| [![](examples/studio-room.webp)](https://aether-studio-lyart.vercel.app/play#t=studio-room) | [![](examples/dining-room.webp)](https://aether-studio-lyart.vercel.app/play#t=dining-room) |
| Painter's studio under an old roof | Dining room in a stone house by the Mediterranean |

New in Setwright: each important object gets a picture of its own to be modelled from. Codex drew these two from the living room above:

| ![](examples/object-leather_armchair.webp) | ![](examples/object-fiddle_leaf_fig.webp) |
| --- | --- |

### Things to ask for

```bash
# a room, a shop, a hall
./setwright.sh bakery "a small Paris bakery just before opening, bread on wooden racks, marble counter, warm lamps, blue street outside"
# outdoors
./setwright.sh courtyard "a Marrakech courtyard at noon, zellige fountain, orange trees, carved doors, deep shade under the arches"
# your own photo (this is also the way without Codex)
SCENE_PHOTO=~/Pictures/kitchen.jpg ./setwright.sh kitchen "our kitchen; the blue tiles and the old table matter most"
# make a finished one better
./setwright.sh --refine bakery "the bread looks plastic, and the lamps are too bright"
```

Or in words, to Claude Code or Codex: *"make a photoreal Marrakech courtyard"*, *"turn this photo into a room I can walk in"*,
*"the cushions in sofa.blend look fake, refine them until they look real"*.

## What you need

| | Notes |
| --- | --- |
| An NVIDIA graphics card | The scenes in the gallery were made on an RTX 4090 with 32 GB of RAM, on Linux. Nothing smaller has been tried |
| [Blender](https://www.blender.org/download/) 5.2 | |
| Python with a few packages | `./setup.sh` gets it |
| [Pi3X](https://github.com/yyfz/Pi3), optional but recommended | `./setup.sh` gets it too. It measures where the picture was taken from and how far away things are, so the scene matches the picture more closely. Without it (`./setup.sh --no-pi3x`) the agent works that out from the lines of the picture. Its weights are licensed for **non-commercial use only** (CC BY-NC 4.0): leave it out for commercial work |
| [Claude Code](https://code.claude.com), signed in | Plans, models and reviews the scene. A scene takes hours of agent work and uses your plan or API credit. Without it Codex does this part |
| Codex, signed in | Optional with your own picture. Draws the picture of a scene from a description, and a picture of each important object to model from. Without it the objects are modelled from your picture alone |

One of the two agents is enough:

| You have | What happens |
| --- | --- |
| Both | Claude Code models and reviews, Codex draws. The way the finished scenes so far were made |
| Only Claude Code | Bring your own picture (`SCENE_PHOTO`). Everything else is the same, without pictures of single objects |
| Only Codex | Codex does everything. No full scene has been made this way yet, and it uses much more of your Codex plan |

`SCENE_AGENT=codex` or `claude` chooses who models when both are there.

```bash
./setup.sh                       # Python and Pi3X, about 12 GB, into .runtime/
cp local.env.example local.env   # where Blender is, if it is not on the PATH
./setwright.sh --check          # what is missing, if anything
```

## Use it from any agent

This folder is an [Agent Skill](https://agentskills.io). Link it into Claude Code and Codex, then ask either of them for a scene
from any folder, for example *"make a photoreal room: a small Japanese tea room at dusk"*:

```bash
./install.sh                    # ~/.claude/skills and ~/.agents/skills
./install.sh ~/other/skills     # also for an agent that keeps its skills elsewhere
```

Whichever agent you ask, Claude Code does the modelling when it is installed, else Codex.

## Make a scene

Ask your agent, or run the command yourself:

```bash
# from a description
./setwright.sh tea "a small Japanese tea room at dusk, tatami, paper screens, a garden outside"
# from a picture
SCENE_PHOTO=~/Pictures/room.jpg ./setwright.sh myroom "keep the green armchair"
```

- `tea` is the scene's id: short, new for each scene.
- Everything about the scene is in `scenes/tea`, which git ignores. Nothing is published.
- It takes hours. Run it in tmux. If it stops, run the same command again: finished steps are kept.
- The agent runs unattended, with its file and shell tools allowed and no sandbox (Codex's sandbox hides the graphics card). Use a computer where that is acceptable.
- A picture shows one side of a scene. The rest is invented.

## Refine a finished scene

```bash
# more rounds of review and repair, a new bake, a review of the bake
./setwright.sh --refine tea
# the same, starting with what you want better
./setwright.sh --refine tea "the plants look plastic, and the cushions need real folds"
```

Run it as often as you like: each run goes on from the last scene and writes its own `web_refined<n>` folder, and the scene
before each repair stays beside it. If it is interrupted, the same command continues.

## Look at it and publish it

`scenes/<id>/web/look_<n>` has pictures of the baked scene by day and by night. To walk in it, put it in the Aether studio
(`AETHER_ROOT`), which also compresses it and makes its thumbnail and tour:

```bash
NO_PUSH=1 ./setwright.sh --publish tea   # only writes the files into Aether: look with `npm run dev`, under Scenes
./setwright.sh --publish tea             # also commits and pushes them to Aether's main branch, which makes the scene public
```

## Settings

| Setting | Default | |
| --- | --- | --- |
| `SCENE_AGENT` | `claude` if installed, else `codex` | Who plans, models and reviews |
| `SCENE_MODEL`, `SCENE_EFFORT` | `opus` (Codex: its default), `high` | The agent's model and how hard it thinks |
| `SCENE_ROUNDS` | 5 | Most rounds of review and repair |
| `SCENE_REFS` | 16 | Most pictures of single objects; each uses some of your Codex plan. 0 for none |
| `BAKE_ROUNDS` | 2 | Most repairs after the bake |
| `SCENE_HOUR` | day | 19 to 24 for a scene that opens in the evening |
| `BAKE_DENSITY` | 400 | Texture pixels per metre |
| `BAKE_SAMPLES` | 400 | Light samples; fewer is faster and noisier |
| `BAKE_PARTS` | 4 | Pieces a bake is cut into; more pieces need less memory each |
| `BAKE_JOBS` | 6 | Most Blender processes at once; each can need 10 GB of RAM, and fewer start when less is free |

## What happens

1. **Picture and camera.** The picture is made or copied, and Pi3X finds where it was taken from.
2. **Plan.** Claude lists what is in the scene, with real sizes, and picks the objects that decide whether it looks real. Codex
   draws each of them alone, as it is in the picture of the scene.
3. **Modelling.** Claude builds every object as real geometry by [MODELLING.md](MODELLING.md), the picked
   ones from their own pictures.
4. **Review.** A second Claude session looks at every object from close by, puts the picked ones beside their pictures, and lists what looks fake. The first one repairs it.
   This repeats until the scene passes or the rounds run out.
5. **Light.** Cycles computes the light twice, by day and by night, and stores it in each object's textures. That is why a scene looks
   like a render and still runs in a browser. The sun is fixed in those textures, so a scene offers Day, Sunset, Dusk and Night, not
   a free slider.
6. **Review of the bake.** A new session compares the baked scene with the scene, by day and by night, and names the objects that
   baking spoiled. They are repaired and only they are baked again.

## Make it better by hand

One run gives a good first version, and `--refine` repeats the rounds. To work on single objects yourself: the scene is
`scenes/<id>/finish/authored.blend`; ask Claude Code to improve a copy of it, or open it in Blender. Then, with
`T=tools` and `F=scenes/<id>/finish`:

```bash
# every object alone, close up (the best way to find what looks fake)
blender -b $F/authored.blend --python $T/closeups.py -- closeups
# each object beside the picture it was modelled from (when the scene has pictures in $F/refs)
blender -b $F/authored.blend --python $T/compare_refs.py -- $F/refs compare
# what cannot be true: hidden lights, floating things, things that pass through each other
blender -b $F/authored.blend --python $T/physical.py
# the views in shots.json, by day and by night
blender -b $F/authored.blend --python $T/shots.py -- $F/shots.json shots
# tinted glass and water that would bake black
blender -b $F/authored.blend --python $T/fix_glass.py -- $F/fixed.blend
# a small trial of the parts that go wrong most, before hours of baking
$T/bake_test.sh $F/authored.blend trial '(?i)glass|bulb|shade|flame|candle|curtain|plant'
# after a full bake: only some objects again, in the same folder
BAKE_ONLY='(?i)tumbler|vase' $T/bake_scene.sh $F/authored.blend $F/../web
# review and repair a baked scene
$T/review_bake.sh $F/.. $F/../photo.png $F/../web
# the full bake
$T/bake_scene.sh $F/authored.blend $F/../web
```

`shots.json` lists the views as `[{"name", "position", "target", "fov"}]`, in metres with Z up; the first twelve become the scene's tour.

## When something looks wrong

| You see | Cause and remedy |
| --- | --- |
| Black glass or water | Transparent mixed with a surface. Run `fix_glass.py` and bake again |
| The page needs too much memory, or a large hall loads slowly | `shrink_textures.py RULES.json scene.glb` cuts textures to the size a visitor can see; stay under about 3 GB on the graphics card |
| Bricks, tiles or mouldings that bake black | They have no backs and their normals point into the wall. The bake turns such parts round and prints `BAKE: turned`; if one is missed, recalculate its normals in Blender |
| Tumblers or bottles that look like metal, or are missing | Give their material the property `glass` (MODELLING.md) and bake again |
| Dark specks on pleated, turned or hanging things | Their texture was cut into tiny pieces. Give them a flat UV layout of their own; the bake uses it |
| A thin dark line across a rug or cloth | Its hem was unwrapped over its own pattern. `mend_textures.py '^rug' scene.glb` repaints such places; name only the objects that show it |
| Blurred small print or weave | Give the object the custom property `bake_px` (1024, 2048 or 4096) |
| A lamp that stays dark at night, or night that looks like day | The light, the World or the glowing material has no `night` property |
| Only the night is wrong | Correct the scene and save it as `source.blend` in the old bake's folder, then `NIGHT_OF=old bake_scene.sh new` bakes the night alone. Only for changes of light: moved or new objects need a full bake |
| A hard line of light across the ceiling | An invisible area light in mid-room. Remove it; use windows and lamps |
| Blender disappears, or the computer runs out of memory | Too many processes. Close other Blender windows and run the same command again with `BAKE_JOBS=1`: it goes on from the last saved batch. For a very large scene also set `BAKE_PARTS=8` from the start |
| The bake stops when you close the terminal | Start it with `systemd-run --user` or in tmux |

Everything the scenes so far have taught is in [MODELLING.md](MODELLING.md). Add to it when a scene teaches
something new.

## Licences

Setwright is [MIT](LICENSE). `tools/camera.py` comes from [AHA-3D](https://github.com/KevinXu02/aha-3d) (Apache 2.0,
[licence](licenses/AHA-3D-LICENSE.txt)). Not included, fetched by `setup.sh`: Pi3X, code BSD 3-Clause, weights CC BY-NC 4.0
(non-commercial). Blender is GPL; what you make with it is yours.
