from __future__ import annotations

import argparse
import struct
from pathlib import Path

from offline_map import MAGIC, pack_rgb565


def make_synthetic_tile(col: int, row: int, tile_size: int) -> bytes:
    r = 32 + (col * 97 + row * 13) % 224
    g = 32 + (row * 89 + col * 17) % 224
    b = 32 + ((col + 1) * (row + 3) * 53) % 224
    dark = (r // 2, g // 2, b // 2)
    cell = min(32, max(1, tile_size - 2))
    last = tile_size - 1
    out = bytearray(tile_size * tile_size * 3)
    for y in range(tile_size):
        for x in range(tile_size):
            i = (y * tile_size + x) * 3
            if x == 0 or y == 0 or x == last or y == last:
                continue
            color = dark if ((x // cell) + (y // cell)) & 1 else (r, g, b)
            out[i] = color[0]
            out[i + 1] = color[1]
            out[i + 2] = color[2]
    return bytes(out)


def _tile_to_rgb565(rgb888: bytes, tile_size: int) -> bytes:
    n = tile_size * tile_size
    expected = n * 3
    if len(rgb888) != expected:
        raise ValueError(f"tile is {len(rgb888)} bytes, expected {expected}")
    out = bytearray(n * 2)
    for i in range(n):
        p = pack_rgb565(rgb888[i * 3], rgb888[i * 3 + 1], rgb888[i * 3 + 2])
        out[i * 2] = p & 0xFF
        out[i * 2 + 1] = p >> 8
    return bytes(out)


def pack_rgb888_tiles(
    tiles: dict[tuple[int, int], bytes],
    tile_size: int,
    out_path: str | Path,
) -> None:
    if tile_size < 1:
        raise ValueError("tile_size must be >= 1")
    if not tiles:
        cols = 0
        rows = 0
    else:
        cols = max(c for c, _ in tiles) + 1
        rows = max(r for _, r in tiles) + 1
        if min(c for c, _ in tiles) < 0 or min(r for _, r in tiles) < 0:
            raise ValueError("tile keys must be >= 0")
    converted: dict[tuple[int, int], bytes] = {}
    for key, data in tiles.items():
        converted[key] = _tile_to_rgb565(data, tile_size)
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    black_span = bytes(tile_size * 2)
    with path.open("wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<HHHH", tile_size, cols, rows, 0))
        for row in range(rows):
            for ly in range(tile_size):
                parts: list[bytes] = []
                src_off = ly * tile_size * 2
                for col in range(cols):
                    tile = converted.get((col, row))
                    if tile is None:
                        parts.append(black_span)
                    else:
                        parts.append(tile[src_off : src_off + tile_size * 2])
                f.write(b"".join(parts))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Pack synthetic RGB565 map tiles")
    parser.add_argument("--out", required=True)
    parser.add_argument("--cols", type=int, default=2)
    parser.add_argument("--rows", type=int, default=2)
    parser.add_argument("--tile-size", type=int, default=256)
    args = parser.parse_args(argv)
    if args.cols < 1 or args.rows < 1:
        raise SystemExit("cols and rows must be >= 1")
    tiles = {
        (col, row): make_synthetic_tile(col, row, args.tile_size)
        for row in range(args.rows)
        for col in range(args.cols)
    }
    pack_rgb888_tiles(tiles, args.tile_size, args.out)


if __name__ == "__main__":
    main()
