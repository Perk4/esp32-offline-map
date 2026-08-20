from __future__ import annotations

import mmap
import struct
from pathlib import Path

from offline_map import HEADER_SIZE, MAGIC, Camera, GridHeader


def open_header(path: str | Path) -> GridHeader:
    with open(path, "rb") as f:
        hdr = f.read(HEADER_SIZE)
    if len(hdr) != HEADER_SIZE or hdr[:8] != MAGIC:
        raise ValueError("not a MAP565 file")
    tile_size, cols, rows, _pad = struct.unpack_from("<HHHH", hdr, 8)
    return GridHeader(tile_size=tile_size, cols=cols, rows=rows)


def read_viewport(path: str | Path, cam: Camera, screen_w: int, screen_h: int) -> bytes:
    header = open_header(path)
    world_w = header.world_w
    world_h = header.world_h
    out = bytearray(screen_w * screen_h * 2)
    with open(path, "rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            for sy in range(screen_h):
                wy = int(cam.y + sy / cam.zoom)
                if wy < 0 or wy >= world_h:
                    continue
                row_off = HEADER_SIZE + wy * world_w * 2
                for sx in range(screen_w):
                    wx = int(cam.x + sx / cam.zoom)
                    if wx < 0 or wx >= world_w:
                        continue
                    src = row_off + wx * 2
                    dst = (sy * screen_w + sx) * 2
                    out[dst] = mm[src]
                    out[dst + 1] = mm[src + 1]
        finally:
            mm.close()
    return bytes(out)
