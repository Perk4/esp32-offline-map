from offline_map import Camera

ZOOM_MIN = 0.25
ZOOM_MAX = 8.0


def pan(cam: Camera, dx_screen: float, dy_screen: float) -> None:
    cam.x -= dx_screen / cam.zoom
    cam.y -= dy_screen / cam.zoom


def zoom_at(cam: Camera, factor: float, pivot_sx: float, pivot_sy: float) -> None:
    wx = cam.x + pivot_sx / cam.zoom
    wy = cam.y + pivot_sy / cam.zoom
    z = cam.zoom * factor
    if z < ZOOM_MIN:
        z = ZOOM_MIN
    elif z > ZOOM_MAX:
        z = ZOOM_MAX
    cam.zoom = z
    cam.x = wx - pivot_sx / cam.zoom
    cam.y = wy - pivot_sy / cam.zoom
