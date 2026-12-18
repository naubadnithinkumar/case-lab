# CaseLab
A browser-local detective game and no-code case editor. Original fictional content and AI-generated environment artwork.

## Run
`npm ci`, then `npm run dev`. Production: `npm run build`. Type check: `npx tsc --noEmit`.

## Prototype scope
React + TypeScript/Vite. The player and editor both use a shared case object containing scenes, interactive hotspots, evidence, characters, password/dependency rules and solution requirements. Cases are saved in browser localStorage and may be exported as JSON. Publishing adds a case to the local archive. There is no backend, login, sharing, actual device access or arbitrary scripts. The scene engine is DOM-based for this prototype rather than Phaser/Konva. All digital devices are fictional simulations. Visual assets are original AI-generated still images.

## Scene Studio V2
The shared scene model supports layered sprites, legacy hotspots, evidence, decorations, scene links, hidden layers, editor position locks, rotation, dimensions, opacity, horizontal flip and per-location color grading and vignette. Creator edits are saved in the same browser-local storage format, with defaults for V1 scenes. The canvas includes pointer-based drag and resize/rotation handles, a snap grid, undo/redo, layer ordering and a furnished starter room. Player rendering uses the same transform and lighting data. Custom images are stored locally (2 MB per upload; browser storage quota applies). Published-local cases are checked for missing evidence, circular dependencies, invalid exits and missing solutions.

`node --test tests/scene-model.test.mjs` runs the scene model unit tests on Node 24+. The scene compositor uses React and CSS for the current fixed-camera prototype; it does not yet use Phaser or Konva.

## Crime-scene prop collection

The asset library includes 32 original textured 3D WebP cutouts, nine
photorealistic PNG cutouts, and eight earlier PNG investigation props, alongside
the original ten props. See the [asset gallery](docs/scene-kit.md) for a sample
image of each new item and the [prop guide](docs/props.md) for placement and
rendering instructions. The cap, handgun, and umbrella have been replaced with
realistic cutouts; the stylized shoeprint is no longer offered for new scenes.
Their original WebP files remain available to older saved cases.

Search the **Asset library** by name, or use **Clues**, **Digital**, and
**Furniture**. Personal belongings and scene clues are collectible by default;
set dressing and most investigation tools are decorations. Behavior remains
editable in the inspector. Existing case layouts and clue details are preserved.

`npm test` also checks prop coverage, image transparency flags, dimensions,
sprite paths, scene proportions, and evidence behavior. Blender is only needed
to regenerate artwork, not to develop, test, build, or run the application.

## Additional scene kit

The asset library also includes eight transparent investigation props: a cassette
recorder, access-card lanyard, motel key, film camera, transit map, film canister,
padlock and chain, and evidence tape roll. They share a warm tungsten key and cool
teal fill with eleven ready-scene backgrounds: radio control room, underground
garage, hotel service corridor, executive office, old temple, roadside shop,
IT workspace, harbour, old well, forest path, and house backyard.

In Case Studio, use **Locations → Add a ready scene** to add a background with
editable starter clues, or choose one of the backgrounds in the Scene inspector.
All new props are searchable in the Asset library and can be placed on table,
stone, pavement, concrete, or soil surfaces. New ready scenes include editable
clues placed on those surfaces. Existing saved cap, handgun, and umbrella
sprites are upgraded on load. The artwork is checked into `public/assets`; the
app does not depend on the image generator at runtime.
