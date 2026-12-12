import pygame
from core.config import C
from core.display import to_canvas, box, txt, ink


class Scene:
    themes = True

    def __init__(s, app):
        s.app, s.btns, s.sel = app, [], {}

    def button(s, rect, label, cb, primary=True, size=22):
        r = pygame.Rect(rect)
        col = C["accent"] if primary else C["panel"]
        if r.collidepoint(to_canvas(pygame.mouse.get_pos())):
            col = tuple(min(255, c + 25) for c in col)
        box(r, col)
        txt(label, size, ink(col), r.center, "center")
        s.btns.append((r, cb))

    def pick(s, x, y, labels, key, w=130, unlocked=99):
        for i, l in enumerate(labels):
            r, on, ok = pygame.Rect(x + i * (w + 8), y, w, 44), s.sel[key] == i, i < unlocked
            box(r, C["accent"] if on else C["panel"])
            txt(l if ok else l + " (locked)", 18, ink(C["accent"] if on else C["panel"]) if ok else C["dim"], r.center, "center")
            if ok:
                s.btns.append((r, lambda i=i: s.sel.__setitem__(key, i)))

    def menu_btn(s):
        s.button((30, 20, 120, 42), "< Menu", s.app.go_menu, False, 18)

    def click(s, e):
        for r, cb in s.btns:
            if r.collidepoint(e.pos):
                s.app.sound.play("click")
                cb()
                return

    def key(s, e): pass
    def update(s, dt): pass
    def draw(s): pass