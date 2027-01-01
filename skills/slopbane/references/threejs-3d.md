# Three.js 3D: one real object, one honest budget

3D earns its place when depth carries information a flat image
cannot: a product the buyer turns over, spatial data with a real
third axis, a hero built around one physical object from the
product's own world. Three.js is the tool for that job, loaded
only on the surface that needs it. The existing stack wins (see
`references/universal-stack.md`): vanilla Three.js in a vanilla
project, React Three Fiber only when the project already runs
React. Never migrate a stack to get a canvas.

## Anti-slop budget (hard)

- One 3D scene per page, named with its job in DESIGN.md:
  "turn the shoe over", "show the warehouse layout". "Feels
  premium" and "looks modern" are not jobs. No job, no canvas.
- Reject decorative particle fields, rotating wireframe globes,
  floating abstract blobs, and torus knots as hero filler. They
  are the 3D centroid: instantly readable as generated, silent
  about the product.
- The scene is the signature. A page with a 3D hero does not
  also stack magnetic buttons, spotlight cards, and a custom
  cursor on top (see `references/interaction-effects.md`).
- Important information lives in the DOM, never only in the
  canvas: name, price, specs, status, and every action are real
  text and real controls beside or over the scene. Canvas text
  is texture, not content.
- The page works with WebGL missing, blocked, or slow: a poster
  image of the same object, same layout slot, same copy. The
  fallback is designed, not an error box.
- `prefers-reduced-motion: reduce` means no auto-rotation, no
  camera drift, no scroll-driven camera. The object sits at its
  best angle; user-driven orbit still works.
- The canvas never traps scroll. Wheel over the scene scrolls
  the page unless the user has explicitly engaged the viewer
  (clicked or focused it); touch drag on the scene rotates only
  inside a dedicated viewer, never on a hero the user is
  scrolling past.

## When 3D earns it, when it is refused

Use:

- Product viewer: rotate, zoom, and variant-swap a real product
  model where shape or finish decides the purchase.
- Spatial data: floor plans, site layouts, sensor placement,
  anything whose meaning is position in three dimensions.
- One physical hero object from the product's ritual, modeled
  or scanned, lit like the page around it.
- Configurator: material, color, and parts change on the model
  and the price in the DOM updates with it.

Reject:

- Dashboard backgrounds, login pages, and docs. Operate and
  Read surfaces stay flat and fast.
- A model nobody can identify, bought or generated to fill the
  hero. If the object is not the product, it is costume.
- 3D text, 3D charts, and 3D icons. Text and data belong in
  the DOM and in `references/dashboard-charts.md`.
- Scenes that need a loading bar longer than the content they
  decorate. If the model cannot arrive fast, ship the poster.

## Loading and bundle discipline

- Lazy load: dynamic `import()` when the scene scrolls near or
  the user opens the viewer. Three.js never rides in the main
  bundle for pages without a scene.
- Tree-shake imports (`import { Scene, PerspectiveCamera } from
  'three'`), import addons by path (`three/addons/...`), and
  record the added gzip size in DESIGN.md. A hero that costs
  more than the rest of the page needs a written reason.
- Models: glTF/GLB with Draco or Meshopt compression, textures
  capped at 1024px for hero use (2048px only for a full-screen
  viewer), KTX2/Basis where the pipeline supports it. One
  model, one job; no scene graph full of unused props.
- Show the poster first, swap to canvas when the first frame
  renders. No blank rectangle, no spinner over empty space.

## Scene recipe (vanilla)

```js
const canvas = document.querySelector('#viewer canvas');
const calm = matchMedia('(prefers-reduced-motion: reduce)');

async function mount() {
  const THREE = await import('three');
  const { OrbitControls } = await import(
    'three/addons/controls/OrbitControls.js');
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
  camera.position.set(2.4, 1.6, 3.2);

  // Light like the page: one key, one fill, no neon rim trio.
  scene.add(new THREE.HemisphereLight(0xffffff, 0x444455, 0.9));
  const key = new THREE.DirectionalLight(0xffffff, 2.2);
  key.position.set(3, 5, 2);
  scene.add(key);

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.enablePan = false;
  controls.minDistance = 2; controls.maxDistance = 6;
  controls.minPolarAngle = 0.35; controls.maxPolarAngle = 1.45;
  controls.autoRotate = !calm.matches;
  controls.autoRotateSpeed = 0.6;

  // ... load model, add to scene, hide poster on first frame

  let running = true, raf = 0;
  const frame = () => {
    if (!running) return;
    controls.update();
    renderer.render(scene, camera);
    raf = requestAnimationFrame(frame);
  };
  const setRunning = (on) => {
    if (on === running) return;
    running = on;
    if (on) frame(); else cancelAnimationFrame(raf);
  };
  new IntersectionObserver(([e]) => setRunning(e.isIntersecting))
    .observe(canvas);
  document.addEventListener('visibilitychange', () =>
    setRunning(!document.hidden));

  new ResizeObserver(([e]) => {
    const { width, height } = e.contentRect;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  }).observe(canvas.parentElement);

  return () => {           // teardown: route change, unmount
    setRunning(false);
    controls.dispose();
    scene.traverse((o) => {
      o.geometry?.dispose();
      const mats = Array.isArray(o.material) ? o.material
        : o.material ? [o.material] : [];
      mats.forEach((m) => {
        Object.values(m).forEach((v) => v?.isTexture && v.dispose());
        m.dispose();
      });
    });
    renderer.dispose();
  };
}
```

Rules the recipe encodes:

- `pixelRatio` capped at 2 (1.5 on low-end mobile if frame time
  demands it). Uncapped retina rendering is a battery tax with
  no visible gain past 2.
- Render only while visible: IntersectionObserver for
  offscreen, `visibilitychange` for hidden tabs. A scene
  rendering behind another tab is pure waste.
- Resize through ResizeObserver on the container, update size
  and aspect together. Fixed-height slot in CSS so the poster
  and canvas swap without layout shift.
- Dispose on teardown: geometry, material, texture, controls,
  renderer. SPA route changes without disposal leak GPU memory
  until the tab dies.
- Orbit limits set on purpose: distance and polar angle clamped
  so the user cannot get lost under the floor or inside the
  model. Pan off unless the data is spatial.
- Damping on, auto-rotate slow (0.5-0.8) and stopped by first
  interaction or reduced motion. Fast spin is a screensaver.

## Lighting and material economy

- Two lights beat six: hemisphere or environment for fill, one
  directional for shape. An HDRI environment map is one texture
  doing the work of a light rig; keep it small (1k) and blurred.
- `MeshStandardMaterial` with honest roughness/metalness from
  the real material. Chrome everything and glass everything are
  costume, same as flat glass cards.
- Shadows: one shadow-casting light, tight shadow camera,
  1024px map. Contact shadow or a soft radial gradient under
  the object often reads better and costs nothing.
- Tone mapping ACESFilmic, output color space sRGB, exposure
  set once against the page ground so the object sits in the
  page instead of glowing out of it.
- Mobile GPU budget: under roughly 100k triangles and 50 draw
  calls for a hero, merged geometry and instancing past that.
  Test on a mid-range Android, not only the dev machine.

## Accessibility contract

- Canvas gets `role="img"` and an `aria-label` naming the
  object and its state ("Trail shoe, side view, drag to
  rotate"), or `aria-hidden="true"` when the same information
  is already in adjacent DOM text. Never both silent and
  essential.
- Keyboard: the viewer is focusable, arrow keys orbit, +/-
  zoom, R resets. Focus ring visible on the canvas frame.
  Every variant and action is also a DOM button, so keyboard
  users never need the canvas to buy or configure.
- Reduced motion: static best angle, no auto-rotate, no
  scroll-linked camera, poster acceptable as the whole
  experience.
- WebGL failure, context loss, or slow load: poster stays,
  copy and actions unchanged, no console-error page. Listen
  for `webglcontextlost` and fall back instead of freezing.
- Touch targets for viewer controls (reset, fullscreen,
  variant) are DOM buttons at 44px minimum, outside the canvas.

## React Three Fiber note

Only when the project already runs React. Same budget, same
contracts; the idioms change, the discipline does not:

```jsx
const Viewer = lazy(() => import('./Viewer')); // code-split scene

<Canvas dpr={[1, 2]} camera={{ fov: 40, position: [2.4, 1.6, 3.2] }}
        frameloop={visible && !calm ? 'always' : 'demand'}>
  <hemisphereLight intensity={0.9} />
  <directionalLight position={[3, 5, 2]} intensity={2.2} />
  <Suspense fallback={null}><Model /></Suspense>
  <OrbitControls enablePan={false} minDistance={2} maxDistance={6}
                 autoRotate={!calm} autoRotateSpeed={0.6} />
</Canvas>
```

- `dpr={[1, 2]}` is the pixelRatio cap; `frameloop="demand"`
  plus `invalidate()` on interaction is the pause discipline.
- Dispose still applies: R3F disposes on unmount by default,
  but manually created geometries, materials, and textures are
  yours to release.
- Poster fallback wraps the lazy scene in the same fixed-height
  slot; the DOM copy never waits for the model.

## Verify before shipping

- Poster-only run: block WebGL, page still complete and calm.
- Reduced-motion run: no auto-rotate, no camera drift.
- Scroll run: wheel and touch scroll past the hero without
  capture; viewer captures only after engagement.
- Hidden-tab and offscreen run: frame loop stopped, GPU idle.
- Route-change run (SPA): mount, leave, return five times;
  memory flat, no duplicate canvases.
- Mid-range Android run: frame time holds, model arrives
  before patience ends, or the poster ships instead.
