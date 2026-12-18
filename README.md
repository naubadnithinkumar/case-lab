# CaseLab
A browser-local detective game and no-code case editor. Original fictional content and AI-generated environment artwork.

## Run
`npm ci`, then `npm run dev`. Production: `npm run build`. Type check: `npx tsc --noEmit`.

## Prototype scope
React + TypeScript/Vite. The player and editor both use a shared case object containing scenes, interactive hotspots, evidence, characters, password/dependency rules and solution requirements. Cases are saved in browser localStorage and may be exported as JSON. Publishing adds a case to the local archive. There is no backend, login, sharing, actual device access or arbitrary scripts. The scene engine is DOM-based for this prototype rather than Phaser/Konva. All digital devices are fictional simulations. Visual assets are original AI-generated still images.

## Scene Studio V2
The shared scene model supports layered sprites, legacy hotspots, evidence, decorations, scene links, hidden layers, editor position locks, rotation, dimensions, opacity, horizontal flip and per-location color grading and vignette. Creator edits are saved in the same browser-local storage format, with defaults for V1 scenes. The canvas includes pointer-based drag and resize/rotation handles, a snap grid, undo/redo, layer ordering and a furnished starter room. Player rendering uses the same transform and lighting data. Custom images are stored locally (2 MB per upload; browser storage quota applies). Published-local cases are checked for missing evidence, circular dependencies, invalid exits and missing solutions.

`node --test tests/scene-model.test.mjs` runs the scene model unit tests on Node 24+. The scene compositor uses React and CSS for the current fixed-camera prototype; it does not yet use Phaser or Konva.
