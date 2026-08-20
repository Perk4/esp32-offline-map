from __future__ import annotations

from pathlib import Path


def rgb565_to_rgb888(buf: bytes, w: int, h: int) -> bytes:
    expected = w * h * 2
    if len(buf) != expected:
        raise ValueError(f"buffer is {len(buf)} bytes, expected {expected}")
    out = bytearray(w * h * 3)
    for i in range(w * h):
        p = buf[i * 2] | (buf[i * 2 + 1] << 8)
        r5 = (p >> 11) & 31
        g6 = (p >> 5) & 63
        b5 = p & 31
        out[i * 3] = (r5 << 3) | (r5 >> 2)
        out[i * 3 + 1] = (g6 << 2) | (g6 >> 4)
        out[i * 3 + 2] = (b5 << 3) | (b5 >> 2)
    return bytes(out)


def write_ppm(path: str | Path, rgb888: bytes, w: int, h: int) -> None:
    expected = w * h * 3
    if len(rgb888) != expected:
        raise ValueError(f"rgb888 is {len(rgb888)} bytes, expected {expected}")
    with open(path, "wb") as f:
        f.write(f"P6\n{w} {h}\n255\n".encode("ascii"))
        f.write(rgb888)
