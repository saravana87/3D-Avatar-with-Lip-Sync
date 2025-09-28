# Avatar Web Client

React + Three.js front-end that renders a 3D avatar and applies lip-sync blendshape animations based on keyframes returned from the FastAPI backend.

## Scripts

- `npm run dev` – launch Vite dev server (defaults to <http://localhost:5173>)
- `npm run build` – production build
- `npm run preview` – serve the built assets locally

## Environment variables

Copy `.env.example` to `.env` and adjust as needed:

```ini
VITE_API_BASE_URL=http://localhost:8000
```

## Avatar asset

Place a GLB file (with ARKit-compatible morph targets) at `public/avatar.glb`. If omitted, a simple fallback head is rendered so you can still validate the audio/viseme pipeline.

## Useful references

- [React Three Fiber documentation](https://docs.pmnd.rs/react-three-fiber/getting-started/introduction)
- [ARKit blendshape names](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation)
