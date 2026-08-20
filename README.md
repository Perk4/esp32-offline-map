# Tiny offline OSM map

Pack OSM-sized tiles into a raw RGB565 `.map`, blit a camera viewport, and pan/zoom. The idea comes from Shubham Gupta packing OSM tiles to raw RGB565 so the device never decodes JPEG.

## Pack a grid

```
pip install -r requirements.txt
python -m offline_map.pack --out fixtures/demo.map --cols 2 --rows 2 --tile-size 256
```

The file starts with magic `MAP565`, a newline, and a NUL, then `tile_size`, `cols`, `rows` as uint16le, two pad bytes, then row-major little-endian RGB565. World size is `cols*tile_size` by `rows*tile_size`. `fixtures/*.map` is gitignored. Tests write their own tiny maps.

## Run the simulator

```
python -m offline_map.sim
```

If you omit `--map`, the simulator opens `fixtures/demo.map`. When that file is missing, it packs a 2 by 2 grid of 256px synthetic tiles first. The window is 320 by 240 and titled "offline map". Left-drag pans. The map follows the pointer. The wheel zooms at the cursor. Arrow keys pan. `+` and `-` zoom at the center.

Dump one frame without a window:

```
SDL_VIDEODRIVER=dummy python -m offline_map.sim --map fixtures/demo.map --frames 1 --dump /tmp/view.ppm
```

## Four modules

`offline_map/pack.py` writes the `.map`. Missing tiles fill black.

`offline_map/viewport.py` seeks RGB565 for a `Camera`. Nearest world pixel, out of bounds is 0.

`offline_map/blit.py` expands RGB565 to RGB888 and writes a PPM.

`offline_map/panzoom.py` mutates `Camera`. `x` and `y` are the world-pixel origin of the viewport top-left. `zoom` is screen pixels per world pixel.

The `.map` is write-once. `Camera` is the only mutable state.

## Verify

```
python -m unittest discover -s tests -v
```

The pan test packs a 2 by 2 grid, samples the origin, pans one tile right, and checks the sampled pixel belongs to the next tile. The sim test runs the headless dump and checks that the PPM matches the 320 by 240 window.
