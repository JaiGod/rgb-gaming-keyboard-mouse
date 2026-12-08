# JaKing RGB Gaming Set

A rainbow-backlit gaming **keyboard**, crackle-glow **mouse** and gift **mousepad**, modeled in Blender by Jaineil Rana (JaKing Studios).

**Live 3D viewer:** https://jaigod.github.io/rgb-gaming-keyboard-mouse/

![Preview render](renders/preview.png)

## What's in the model

- **Keyboard** - full 104-key layout (function row, navigation cluster, numpad), floating beveled keycaps, glowing legends, 16-zone rainbow backlight under the keys, three indicator LEDs, braided cable.
- **Mouse** - sculpted ergonomic shell with a glowing rainbow crackle pattern, light-up scroll wheel, DPI button, two side buttons, cable.
- **Mousepad** - rounded pad with a low-poly teal print and JaKing branding.

## Web viewer

Open the live link above (or serve this folder and open `index.html`). Controls:

- Lighting modes: **Wave**, **Static**, **Breathe**, **Off**
- Camera presets: **Full set**, **Keyboard**, **Mouse**
- Drag to orbit, scroll to zoom, toggle auto-rotate
- **Music** button: plays a real royalty-free track and the lights pulse with it

## Music credit

- Track: The Nymph's Quest by Shane Ivers - https://www.silvermansound.com, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- `audio/the-nymphs-quest.mp3`: the music track

## Files

| Path | What it is |
| --- | --- |
| `RGB_Gaming_Set.blend` | Blender scene (made in Blender 5.3, EEVEE) |
| `model/gaming_set.glb` | Game-ready export used by the web viewer |
| `textures/` | Procedurally generated mouse crackle + mousepad print |
| `renders/preview.png` | Preview render |
| `scripts/build_scene.py` | Python script that builds the whole scene from scratch |
| `scripts/build_and_export.py` | Rebuilds, saves, exports the GLB and renders the preview |
| `index.html` | three.js viewer (GitHub Pages site) |

## Rebuild from script

```
blender --background --factory-startup --python scripts/build_and_export.py
```

(c) Jaineil Rana - JaKing Studios
