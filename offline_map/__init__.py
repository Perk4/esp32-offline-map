from dataclasses import dataclass

MAGIC = b"MAP565\n\0"
HEADER_SIZE = 16


def pack_rgb565(r: int, g: int, b: int) -> int:
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


@dataclass(frozen=True)
class GridHeader:
    tile_size: int
    cols: int
    rows: int
    HEADER_SIZE = HEADER_SIZE

    @property
    def world_w(self) -> int:
        return self.cols * self.tile_size

    @property
    def world_h(self) -> int:
        return self.rows * self.tile_size


@dataclass
class Camera:
    x: float
    y: float
    zoom: float
