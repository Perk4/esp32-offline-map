import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import os
import struct
import subprocess
import tempfile
import unittest

from offline_map import HEADER_SIZE, MAGIC, Camera, pack_rgb565
from offline_map.blit import rgb565_to_rgb888, write_ppm
from offline_map.pack import pack_rgb888_tiles
from offline_map.panzoom import zoom_at, pan
from offline_map.sim import SCREEN_H, SCREEN_W
from offline_map.viewport import open_header, read_viewport


def _solid_tile(r: int, g: int, b: int, tile_size: int) -> bytes:
    return bytes((r, g, b)) * (tile_size * tile_size)


def _pixel(buf: bytes, x: int = 0, y: int = 0, width: int = 4) -> int:
    o = (y * width + x) * 2
    return buf[o] | (buf[o + 1] << 8)


class TestPack(unittest.TestCase):
    def test_file_size_and_magic(self) -> None:
        tile_size = 8
        tiles = {
            (0, 0): _solid_tile(255, 0, 0, tile_size),
            (1, 0): _solid_tile(0, 255, 0, tile_size),
            (0, 1): _solid_tile(0, 0, 255, tile_size),
            (1, 1): _solid_tile(255, 255, 0, tile_size),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "grid.map"
            pack_rgb888_tiles(tiles, tile_size, path)
            data = path.read_bytes()
            header = open_header(path)
            self.assertEqual(data[:8], MAGIC)
            self.assertEqual(
                path.stat().st_size,
                HEADER_SIZE + header.world_w * header.world_h * 2,
            )
            self.assertEqual(header.tile_size, tile_size)
            self.assertEqual(header.cols, 2)
            self.assertEqual(header.rows, 2)


class TestViewport(unittest.TestCase):
    def test_pan_changes_sampled_origin(self) -> None:
        tile_size = 8
        tiles = {
            (0, 0): _solid_tile(255, 0, 0, tile_size),
            (1, 0): _solid_tile(0, 255, 0, tile_size),
            (0, 1): _solid_tile(0, 0, 255, tile_size),
            (1, 1): _solid_tile(255, 255, 0, tile_size),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "grid.map"
            pack_rgb888_tiles(tiles, tile_size, path)
            cam = Camera(0.0, 0.0, 1.0)
            before = read_viewport(path, cam, 4, 4)
            self.assertEqual(_pixel(before), pack_rgb565(255, 0, 0))
            pan(cam, -float(tile_size), 0.0)
            self.assertEqual(cam.x, float(tile_size))
            after = read_viewport(path, cam, 4, 4)
            self.assertEqual(_pixel(after), pack_rgb565(0, 255, 0))
            self.assertNotEqual(before, after)

    def test_out_of_bounds_is_zero(self) -> None:
        tile_size = 8
        tiles = {(0, 0): _solid_tile(255, 128, 64, tile_size)}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "grid.map"
            pack_rgb888_tiles(tiles, tile_size, path)
            cam = Camera(-4.0, -4.0, 1.0)
            buf = read_viewport(path, cam, 4, 4)
            self.assertEqual(buf, bytes(4 * 4 * 2))


class TestBlit(unittest.TestCase):
    def test_rgb565_roundtrip_quantized(self) -> None:
        r, g, b = 200, 100, 50
        packed = pack_rgb565(r, g, b)
        buf = struct.pack("<H", packed)
        rgb = rgb565_to_rgb888(buf, 1, 1)
        self.assertLessEqual(abs(rgb[0] - r), 7)
        self.assertLessEqual(abs(rgb[1] - g), 3)
        self.assertLessEqual(abs(rgb[2] - b), 7)

    def test_write_ppm(self) -> None:
        rgb = bytes((10, 20, 30, 40, 50, 60))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tiny.ppm"
            write_ppm(path, rgb, 2, 1)
            body = path.read_bytes()
            self.assertTrue(body.startswith(b"P6\n2 1\n255\n"))
            self.assertTrue(body.endswith(rgb))


class TestPanZoom(unittest.TestCase):
    def test_zoom_at_keeps_pivot_world_point(self) -> None:
        cam = Camera(10.0, 20.0, 1.0)
        pivot_sx, pivot_sy = 40.0, 30.0
        wx = cam.x + pivot_sx / cam.zoom
        wy = cam.y + pivot_sy / cam.zoom
        zoom_at(cam, 2.0, pivot_sx, pivot_sy)
        self.assertEqual(cam.zoom, 2.0)
        self.assertAlmostEqual(cam.x + pivot_sx / cam.zoom, wx)
        self.assertAlmostEqual(cam.y + pivot_sy / cam.zoom, wy)
        zoom_at(cam, 100.0, pivot_sx, pivot_sy)
        self.assertEqual(cam.zoom, 8.0)
        self.assertAlmostEqual(cam.x + pivot_sx / cam.zoom, wx)
        self.assertAlmostEqual(cam.y + pivot_sy / cam.zoom, wy)


def _ppm_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        magic = f.readline()
        if magic.strip() != b"P6":
            raise AssertionError(f"bad ppm magic {magic!r}")
        line = f.readline()
        while line.startswith(b"#"):
            line = f.readline()
        w_s, h_s = line.split()
        return int(w_s), int(h_s)


class TestSim(unittest.TestCase):
    def test_headless_dump_matches_window(self) -> None:
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("pygame missing")
        tile_size = 8
        tiles = {
            (0, 0): _solid_tile(255, 0, 0, tile_size),
            (1, 0): _solid_tile(0, 255, 0, tile_size),
            (0, 1): _solid_tile(0, 0, 255, tile_size),
            (1, 1): _solid_tile(255, 255, 0, tile_size),
        }
        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp) / "grid.map"
            dump_path = Path(tmp) / "view.ppm"
            pack_rgb888_tiles(tiles, tile_size, map_path)
            env = os.environ.copy()
            env["SDL_VIDEODRIVER"] = "dummy"
            env["SDL_AUDIODRIVER"] = "dummy"
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "offline_map.sim",
                    "--map",
                    str(map_path),
                    "--frames",
                    "1",
                    "--dump",
                    str(dump_path),
                ],
                cwd=Path(__file__).resolve().parents[1],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(dump_path.is_file())
            w, h = _ppm_size(dump_path)
            self.assertEqual((w, h), (SCREEN_W, SCREEN_H))
            raw = dump_path.read_bytes()
            header, _, pixels = raw.partition(b"255\n")
            self.assertEqual(len(pixels), SCREEN_W * SCREEN_H * 3)


if __name__ == "__main__":
    unittest.main()
