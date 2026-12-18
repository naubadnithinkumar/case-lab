# Crime-scene props

The active library contains 32 original procedural 3D WebP props, nine
photorealistic PNG cutouts, and eight earlier PNG investigation props. The
[procedural contact sheet](prop-contact-sheet.jpg) documents the original 36
renders; the four superseded renders remain only for older saved cases. The
[new asset gallery](scene-kit.md) shows each replacement, new clue, and scene.
All identity details and printed material are fictional. The handgun is an
inert visual prop.

## Collection

| Group | Props |
| --- | --- |
| Personal belongings | Key ring, wallet, wristwatch, broken spectacles, sunglasses, handbag, leather briefcase, visitor ID badge, single glove, baseball cap |
| Everyday objects | Stained coffee mug, drinking glass, water bottle, bottle cap, thermos, flashlight, folded umbrella, tissue box |
| Papers and desk items | Crumpled note, open envelope and letter, newspaper, store receipt, scattered papers, torn photograph, pen, USB drive |
| Scene clues | Inert handgun prop, spent cartridge casing, broken glass cluster, mud trail, overturned wastebasket, stained knife, dried blood smear, torn sleeve fabric, frayed rope, worn crowbar, stained cloth |
| Investigation equipment | Evidence marker 7, labeled evidence bag, fingerprint brush, measuring ruler, cassette recorder, access lanyard, motel key, film camera, transit map, film canister, padlock and chain, evidence tape roll |

The former muddy shoeprint is no longer offered in the asset library. Its file
is retained so cases created with it still display. The cap, handgun, and
umbrella use the new cutouts in the asset library; saved cases using their old
sprites are upgraded when loaded.

## Placement and lighting

- Search by the display names above in the editor's asset library. The USB
  drive is under **Digital**; umbrella, tissue box, and wastebasket are under
  **Furniture**; the other physical clues are under **Clues**.
- The umbrella, tissue box, wastebasket, evidence marker, fingerprint brush,
  ruler, and evidence tape start as decorations. Other new items start as
  inspectable clues. The inspector can change this behavior.
- The scene canvas is 16:9, and each sprite's default height reflects its
  actual pixel aspect ratio. Keep a prop's center on the table, floor, or
  pavement where it belongs. Use layer ordering for furniture in front.
- All new scenes and cutouts use warm practical light from the left and cool
  blue/teal ambient fill from the right. Dimensional props receive a soft
  contact shadow in the compositor; the blood smear is a flat decal with no
  floating shadow. Scene brightness and tint apply to backdrop and props.
- Transparent cutouts have no baked floor plane, allowing placement on a desk,
  stone path, or concrete without an oversized shadow halo.

## Procedural regeneration

Use Blender 4.3 or later. The generator runs inside Blender's Python runtime;
system Python cannot import Blender's `bpy` module. The application itself
does not depend on Blender.

From the app root:

```sh
blender --background --factory-startup --threads 8 --python-exit-code 1 \
  --python scripts/render-props.py -- --samples 64
```

For a single object, add `--only water-bottle`. Other options are `--size 640`
and `--skip-existing`. The generator writes transparent, tightly cropped WebP
images and their dimensions to the render manifest. It regenerates the 32
active procedural props; the nine photorealistic PNG props are separate checked
in assets. Source frames use 640 pixels and 64 samples for the checked in
WebPs. Run `npm test`, `npx tsc --noEmit`, and `npm run build` after changing
assets or registrations.
