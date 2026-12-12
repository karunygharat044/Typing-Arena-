import math
import pygame
from core.config import W, H, BAD, C

S = None  # screen surface
_f = {}
MONO_FONTS = "consolas,couriernew,dejavusansmono,liberationmono,monospace"
UI_FONTS = "segoeui,arial,dejavusans,liberationsans"


def init_canvas():
    global S
    S = pygame.Surface((W, H))
    return S


def get_surface():
    return S


def view_rect(size):
    """Largest 16:9 area that fits, centred in the window (black bars around it)."""
    scale = min(size[0] / W, size[1] / H)
    view = pygame.Rect(0, 0, max(1, round(W * scale)), max(1, round(H * scale)))
    view.center = (size[0] // 2, size[1] // 2)
    return view


def to_canvas(pos):
    """Convert a window position (mouse) into a canvas position."""
    view = view_rect(pygame.display.get_surface().get_size())
    return (math.floor((pos[0] - view.x) * W / view.w), math.floor((pos[1] - view.y) * H / view.h))


def font(sz, mono=False):
    key = (sz, mono)
    if key not in _f:
        names = MONO_FONTS if mono else UI_FONTS
        _f[key] = pygame.font.SysFont(names, sz, bold=not mono)
    return _f[key]


def txt(s, sz, col, pos, anchor="topleft", mono=False):
    image = font(sz, mono).render(str(s), True, col)
    rect = image.get_rect(**{anchor: pos})
    S.blit(image, rect)
    return rect


def box(r, col, rad=12, w=0):
    pygame.draw.rect(S, col, r, w, border_radius=rad)


def ink(c):
    red, green, blue = c[0], c[1], c[2]
    brightness = 0.299 * red + 0.587 * green + 0.114 * blue
    if brightness > 150:
        return (15, 15, 20)
    return (255, 255, 255)


def graph(r, pts, errs, maxx):
    box(r, C["panel"])
    top = max(20, max([p[1] for p in pts] or [0])) * 1.15
    x0, y0, gw, gh = r.x + 55, r.bottom - 32, r.w - 80, r.h - 60
    for g in range(5):
        y = y0 - gh * g / 4
        pygame.draw.line(S, C["dim"], (x0, y), (x0 + gw, y), 1)
        txt(int(top * g / 4), 15, C["dim"], (x0 - 8, y), "midright")
    txt("WPM", 15, C["dim"], (r.x + 10, r.y + 8))
    txt("seconds", 15, C["dim"], (r.centerx, r.bottom - 6), "midbottom")
    for e in errs:
        pygame.draw.circle(S, BAD, (x0 + gw * e / maxx, y0 - 4), 4)
    if len(pts) > 1:
        pygame.draw.lines(S, C["accent"], False, [(x0 + gw * x / maxx, y0 - gh * y / top) for x, y in pts], 3)