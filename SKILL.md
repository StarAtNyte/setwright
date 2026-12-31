---
name: setwright
description: Make a photoreal, walkable 3D place in Blender from a description or a picture, indoors (room, shop, hall, showroom) or outdoors (street, courtyard, garden, terrace), with light baked by day and by night; or refine one step by step until it looks real, or publish it. Use when the user asks for a photoreal or Blender scene, wants a photo turned into a 3D place, or wants a Blender scene or object improved until it looks real.
---

# Setwright

Everything runs through `setwright.sh` in this skill's own folder (follow the link if the skill is installed as one); below, run it with
that folder's full path. The bar: photographic, never cartoonish, for every object seen alone from close by.

    ./setwright.sh --check                                     what is missing on this computer
    ./setwright.sh <id> "<description>"                        make a scene; the same command goes on after a stop
    SCENE_PHOTO=picture.jpg ./setwright.sh <id> "<what matters in it>"     from the user's picture
    ./setwright.sh --refine <id> "<what the user wants better, in their words>"
    NO_PUSH=1 ./setwright.sh --publish <id>                    into the Aether studio on this computer, to walk in it

1. Run `--check` first. `./setup.sh` gets Python and Pi3X (12 GB; ask first). Pi3X is optional but
   recommended: it measures the camera and distances in the picture, for a closer match. Its weights are for non-commercial use
   only: for commercial work install with `--no-pi3x`, or set `PI3X_CHECKPOINT=` (empty) for the run. For the rest see "What you need" in [README.md](README.md); paths of this computer go in
   `local.env` (copy `local.env.example`), nowhere else.
2. Choose a short new id. A scene takes hours and uses the graphics card and the user's Claude Code or Codex plan: say so, ask
   first when something else is using the card, and start it so that it outlives your session:

       mkdir -p <full path>/scenes/<id>
       setsid -f <full path>/setwright.sh <id> "<description>" >> <full path>/scenes/<id>/scene.log 2>&1 < /dev/null

3. Report from that log and from `scenes/<id>/`: `photo.png`, `finish/plan.md`, `finish/refs/` (pictures of single objects),
   `finish/review_<n>.json` (what still looks fake), `finish/review.png`, `web/look_<n>/` (the baked scene). Look at the pictures
   yourself before you call a scene finished.
4. Outdoors, keep to a place about 25 m across. A whole town or landscape is too much for one bake.
5. A picture shows one side of a scene; say that the rest is invented.

## Refine until it looks real

Nothing is good at the first try. A new scene goes through this loop by itself (up to `SCENE_ROUNDS` reviews, then the baked scene
is reviewed too), and each `--refine` runs it again. After every run read the last `finish/review_<n>.json` and look at the
pictures. While something in them would still give the scene away, offer the user another `--refine` that names it; each takes hours.

Do the same loop yourself when the user wants one thing better now, or brings any other `.blend`, a single object included:

1. **Copy** the scene and work on the copy. Get the tools' paths with `. <this folder>/tools/settings.sh` (`$BLENDER`, `$here`).
2. **See** each object alone: `"$BLENDER" -b COPY.blend --python "$here/closeups.py" -- OUT "<name regex>"` (the scene needs a camera).
   No picture of what it should be? Make one: `"$here/gen_image.sh" "<the object>" refs/<id>.png object [photo.png]`. Give the
   object's meshes the custom property `ref` = `<id>`, then `"$BLENDER" -b COPY.blend --python "$here/compare_refs.py" -- refs OUT`
   shows picture, object and bare shape side by side.
3. **Judge** as a stranger would, best in a fresh session or subagent that did not build it: shape, joints, surface, edges, scale,
   light, repeats, floating parts. Run `physical.py` too. Write the faults down, worst first, each one exact ("the shade has
   no seam"), never "looks fake".
4. **Repair** the worst one in the build script or the scene, by MODELLING.md.
5. **See again** from the same view, beside the picture from before. Keep the change only if it is better; otherwise go back.
6. Repeat from 2 until a fresh look finds nothing that gives the object away, then the next object, then the entire scene by day and
   by night. If the same fault survives three repairs, build that object anew another way. Stop when the user's limit is reached,
   and say plainly what is still wrong.

Afterwards only what changed needs new light: `BAKE_ONLY='<name regex>' "$here/bake_scene.sh" COPY.blend scenes/<id>/web`.

## Rules

- `--publish` without `NO_PUSH=1` commits and pushes the scene to Aether's public gallery: only when the user asks for that.
- One bake at a time. Stop only processes you started.
- To model or repair by hand, follow [MODELLING.md](MODELLING.md), keep a copy of the scene, and use the tools listed in README.md
  ("Make it better by hand"). Add what a new scene teaches to its "What gives a room away".
- One agent is enough. Without Codex nothing can draw: ask the user for their own photo and pass it as `SCENE_PHOTO`. Without Claude
  Code, Codex models and reviews too; tell the user that this uses much more of their Codex plan.
- No paid services: pictures come from Codex (`tools/gen_image.sh`) or the user, models from the agent.
