from __future__ import annotations

import argparse
import os
from pathlib import Path

from offline_map import Camera
from offline_map.blit import rgb565_to_rgb888, write_ppm
from offline_map.pack import main as pack_main
from offline_map.panzoom import pan, zoom_at
from offline_map.viewport import read_viewport

SCREEN_W = 320
SCREEN_H = 240
DEFAULT_MAP = Path("fixtures/demo.map")


def ensure_map(path: str | None) -> Path:
    if path is not None:
        return Path(path)
    if not DEFAULT_MAP.is_file():
        pack_main(["--out", str(DEFAULT_MAP), "--cols", "2", "--rows", "2", "--tile-size", "256"])
    return DEFAULT_MAP


def run(map_path: Path, frames: int, dump: str | None) -> None:
    import pygame

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("offline map")
    cam = Camera(0.0, 0.0, 1.0)
    clock = pygame.time.Clock()
    dragging = False
    frame = 0
    running = True
    rgb = bytes(SCREEN_W * SCREEN_H * 3)
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                dragging = True
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                pan(cam, event.rel[0], event.rel[1])
            elif event.type == pygame.MOUSEWHEEL:
                if event.y == 0:
                    continue
                mx, my = pygame.mouse.get_pos()
                zoom_at(cam, 1.1 if event.y > 0 else 1.0 / 1.1, mx, my)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    zoom_at(cam, 1.1, SCREEN_W / 2, SCREEN_H / 2)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    zoom_at(cam, 1.0 / 1.1, SCREEN_W / 2, SCREEN_H / 2)
        keys = pygame.key.get_pressed()
        step = 16
        if keys[pygame.K_LEFT]:
            pan(cam, step, 0)
        if keys[pygame.K_RIGHT]:
            pan(cam, -step, 0)
        if keys[pygame.K_UP]:
            pan(cam, 0, step)
        if keys[pygame.K_DOWN]:
            pan(cam, 0, -step)
        buf = read_viewport(map_path, cam, SCREEN_W, SCREEN_H)
        rgb = rgb565_to_rgb888(buf, SCREEN_W, SCREEN_H)
        surf = pygame.image.frombuffer(rgb, (SCREEN_W, SCREEN_H), "RGB")
        screen.blit(surf, (0, 0))
        pygame.display.flip()
        frame += 1
        if frames and frame >= frames:
            running = False
        clock.tick(60)
    if dump is not None:
        write_ppm(dump, rgb, SCREEN_W, SCREEN_H)
    pygame.quit()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Offline RGB565 map simulator")
    parser.add_argument("--map")
    parser.add_argument("--frames", type=int, default=0)
    parser.add_argument("--dump")
    args = parser.parse_args(argv)
    if args.frames and "SDL_VIDEODRIVER" not in os.environ:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    map_path = ensure_map(args.map)
    run(map_path, args.frames, args.dump)


if __name__ == "__main__":
    main()
