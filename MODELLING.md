# Modelling a photoreal place in Blender

The brief for whoever (person or agent) builds the scene that `setwright.sh` bakes. It takes the scene from
`scenes/<id>/finish/authored.blend`.

The bar: rendered in Cycles from the photo's camera the room is very hard to tell from the photo, it still looks real when a
visitor walks around, and nothing looks like a cartoon, up close included.

## Inputs

The photo, its prompt, and the camera and coloured 3D points MapAnything estimates from it (when it is installed; lens and tilt can be 5 to 20 degrees off). Fit the camera to the photo's vanishing
lines first; place and size things from the points, or without them from things of known size, not by guess.

## The scene

- Every object in the photo is real geometry, with thickness, bevels, seams, folds and joints. Cloth creases and sags; plants have
  individual, curved, veined leaves of varied size, age and angle; books have covers, page blocks and rounded spines.
- Indoors the room is closed: four walls, floor, ceiling, and furniture on the side the photo does not show. Outdoors see
  "Under the open sky". What people walk on is `floor_structure`, also outdoors (paving, grass, a street); nothing else is
  called "floor...".
- Materials are physically based and at true scale, with varied roughness, bump and wear. The photo is never projected on the scene.
- Light comes from real sources (sun, World, lamps) that match the photo's direction, softness and warmth, through AgX.
- The view outside is the World. Window panes are one thin clear object.
- The scene camera is `Source video camera`; lens shift is fine.

## Objects with a picture of their own

`plan.sh` leaves a picture of each important object in `refs/<id>.png`: that object alone, in plain light. It decides how the
object looks; the photo decides where it stands and how it is lit.

- Before modelling one, open its picture and name its parts, joints, materials and wear. Model those parts, not a likeness.
- Real size comes from `refs.json` and the 3D points, not from the picture.
- Give every mesh of that object the custom property `ref` = its id, and one of them `ref_front` = the direction its front looks in
  the room, in degrees (0 is +X, 90 is +Y, -90 is -Y). Then put it beside its picture:

      blender -b SCENE.blend --python tools/compare_refs.py -- refs compare ["regex of ids"]

  Each sheet shows the picture, the object in the same soft light, and the object in clay. Judge the clay first: a seam, knob or
  fold that is missing there is only painted. Go on until the first two would pass for two photographs of the same thing.
- Pictures are never projected on the model, and brand names never copied. A picture that contradicts the photo is wrong: follow
  the photo.

## Build it as a set dresser would

- Work from large to small: shell, furniture, the objects people look at, then the small things. Real rooms are full; what people
  leave lying about sells a room more than its size.
- Set things down by casting rays from an object's lowest points, starting below whatever hangs over it, and again after anything
  moved. A floating chair is plain from 30 cm above the floor and hidden in a wide view: render the furniture from there.
- Repeated things differ: turn, tint and wear each copy a little. Edges wear, corners gather dirt, hands leave marks at handles.
- Light the sources a real place has first, one after another. Any fill comes last and weak.
- Name a fault exactly ("the shade has no seam"), fix it in the build script, and look again from a view that shows it. A script
  that ran proves nothing.

## Under the open sky

For a street, a courtyard, a garden, a terrace or a shop front. The rest of this guide holds; where it speaks of a room, read the place.

- Build a stage people can walk in, about 25 m across at most, and close every view out of it: buildings with real openings,
  a wall, a hedge, a bend in the street. What lies beyond is the World.
- Nothing is called "ceiling": the checker takes a scene without one as open.
- Sun and World are the sources by day; by night street lamps, lit windows, signs and the moon. No daylight fill.
- The ground is never one flat plane of one material: kerbs, slopes to a drain, joints, patches, puddles, leaves, weeds at the
  foot of walls.
- Fronts have depth: recessed windows with sashes, sills, gutters, pipes, cables, meters, stains below what drips.
- Plants are the first thing to give a garden away: several species, ages and sizes, real branching, dead leaves too. Split them
  to stay in the triangle budget, and model far ones simply.
- Detail follows distance. What nobody can reach gets a lower `bake_px`, or the bake takes a day and the page is too heavy.

## Rules that the bake needs

- One texture is baked per object: roughly 100 to 500 objects, under about 1.5 million triangles in all. An object over 60,000
  triangles is reduced, so split it (a plant's leaves in groups, one object per cushion).
- About 400 texture pixels per metre. An object with small print or a very fine weave can ask for more: custom property `bake_px`
  (512, 1024, 2048 or 4096), its texture's size. Use it sparingly; every step up is four times the download.
- Closed meshes with outward normals. No hair, no volumes. Images packed.
- Light is captured from the photo's camera, so reflections do not move.

## Night

The room is baked twice, for day and for night. Every light, the World and every emissive material carries a custom property
`night`: what its energy or strength is multiplied by at night (0 off, 1 unchanged, above 1 for a lamp that is faint by day). At
night it is dark blue outside, the sun and any daylight fill are off, and the lamps or the fire carry the room.

## Checking

1. Compare with the photo side by side, then in enlarged crops. Fix the largest difference first; repeat at least six times.
2. Render two views from other standing places at eye height.
3. Check every object on its own: `closeups.py` renders each one from close by onto contact sheets. List what looks fake (flat
   or repeated shapes, faceted outlines, plain surfaces, edges too clean, floating or intersecting parts), fix it, render it
   again, until each object passes when seen alone.
4. Say plainly what still differs from the photo.

## What gives a room away

Seen in the rooms made so far; look for each of them.

- Flower heads and leaves made of flat cards. Petals and leaves are cupped, veined, of mixed size and colour; heads need hundreds of
  small florets.
- Patterned cloth from procedural noise, which reads as marbled paper. Use a real repeat (paisley, floral, tartan, stripe) with the
  weave visible, on a plump shape with seams and corner dimples.
- Leather and wood whose texture is stretched along one axis, or grain that crosses the board.
- Books as plain boxes: no covers, page block, spine curve or wear.
- Wood too orange, colours too saturated, edges too sharp, everything too clean and evenly spaced.
- Cloth corners that stand out as stiff cones; throws without thickness or separate fringe threads.
- Fire as smooth tongues. Use thin layered sheets, glow mixed with transparency, over charred logs and embers.
- The side the photo does not show left bare or black.
- Clear glass baked like any other object is a solid picture and looks like metal from the side. Give the material of tumblers,
  carafes, bottles and bulbs the custom property `glass` = (r, g, b, opacity), linear: about 0.1 for clear glass, 0.3 for tinted,
  0.7 for dark green. It is then seen through in the browser, with its own reflections by day and by night.
- Transparent BSDF bakes black where it is mixed with a surface (water in a bath, a tinted jar). Use Refraction instead, with
  Transparent for shadow rays only, so what lies below stays lit; `fix_glass.py` converts a scene.
  Keep that Refraction at an IOR of 1: a bent picture is frozen into the texture and makes a clear tumbler look like metal.
- A night view that is the day's picture dimmed reads as a grey afternoon. Give the World a dark sky of its own at night, with lit
  windows or a moon where they belong.
- Give turned, pleated and draped things (paper lanterns, hanging clothes, candles) a flat UV layout of their own in real
  proportions, nothing overlapping: the bake uses it when the shape cannot be cut flat, and otherwise such parts speckle.
- Textiles stay calm unless the user asks for a pattern: plain linen or wool with a visible weave, at most one slim border line.

## Light and shots

Judge the light on its own, by day and by night, from every shot, before calling a room finished:

- Every light has a visible source (a window, a lamp, a flame), and its brightness, colour and falloff fit that source. No
  invisible fill that a viewer could notice.
- Exposure: detail in the brightest wall and in the darkest corner. Nothing burnt out except the sky, a bulb or a flame.
- Whites stay believable: daylight neutral to slightly warm, lamps 2700 to 3000 K. White linen under a lamp is warm, not orange.
- Shadows touch the objects that cast them; soft light gives soft shadows, sun gives sharp ones. No light leaks at wall, floor
  and ceiling joints or round window frames, no blotches, fireflies or banding.
- Lampshades glow through, with the bulb's hot spot hidden; the wall behind shows the lamp's pool.
- By night the whole room still reads: two or three pools of light, not one lamp in a black room. Windows show dusk or night.

Render at least 8 shots into `shots/`, by day and by night: the opening view, the two opposite corners, the wall behind the
opening view, eye height in the middle of the room, and three or more details (textiles, plants, a tabletop, the lamp), and one from 30 cm above the floor along the furniture. List
them in `shots.json` as `[{"name", "position", "target", "fov"}]` in Blender coordinates (metres, Z up; vertical fov in degrees).

An area light shines only forward: one hung in mid-room to brighten a scene draws a hard line across the ceiling and walls at
its own plane. Keep area lights in the plane of a window or inside a fitting. Keep the room a closed box (every wall, floor and
ceiling casts shadows and blocks diffuse light), even behind the camera, and render the ceiling and its joints as a check.

## Physically accurate

Everything in a room must be possible in a real one. Run the checker and work through its list until what is left is meant:

    blender -b SCENE.blend --python-exit-code 1 --python tools/physical.py -- ["regex of allowed names"]

- `HIDDEN LIGHT` and `OPEN SHELL`: always fix. Light comes from windows, lamps and flames, at the strength those have.
- `FLOATING`: always fix. Things rest on, hang from or are fixed to something; a bulb has its socket.
- `INTERSECTS`: fine for joinery (a tenon, a stem in soil, a cornice let into a wall). Everything else rests on, bends round
  or is moved clear of its neighbour; soft things dent where something heavy sits on them.
- The checker does not see these, so check them by eye: real sizes (seat 430-460 mm, table 720-760, door 2000-2100, worktop 900,
  socket 300 above the floor), weight (cushions sag, throws hang straight down, books lean on something), glass with thickness, mirrors that show the room, no pure black or pure white surfaces, one sun with parallel
  shadows, and lamps with a cable or a believable supply.

Two textile and plant faults that passed a wide view and failed close up: knit, boucle or wool made from cell noise reads as
pebbled skin (model the stitch, twill or yarn loop and let it follow the cloth's UVs); and leaves hung straight down read as a
wilted plant (hold them out on arching stalks, tilted to the window, with the species' own leaf shape).
