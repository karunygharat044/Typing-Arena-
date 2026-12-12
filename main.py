"""Typing Arena (compact) - three typing games in one file.
1. Typing Test    - words / sentences / paragraphs, 5 levels, timer, WPM + accuracy + graph
2. Typing Race    - type to drive; your vehicle upgrades Cycle -> Rocket Ship as your WPM grows
3. Zombie Fighter - endless stickman vs. zombies survival
Esc returns to the menu.  F11 = fullscreen.  Colour themes: click the swatches (top-right) on menu / setup / result screens.
"""
import json, math, random, sys
import pygame

from core.config import W, H, FPS, SAVE, BAD, THEMES, C, set_theme
from core.display import init_canvas, view_rect, to_canvas, txt, box
from core.audio_save import Sound, default_profile, load_data
from core.scene import Scene
from games.typing_test import TypingTest
from games.typing_race import Race
from games.zombie_fighter import Zombies


# ------------------------------------------------------------------ 3D menu renderer
def proj3d(x, y, z, fov=520, dist=6.5):
    """Project a 3D point (x, y, z) onto the 1280x720 canvas."""
    dz = max(0.4, z + dist)
    s = fov / dz
    return (int(W // 2 + x * s), int(H // 2 - 40 - y * s)), s


def draw_wire_3d(surface, verts, edges, pos, rot, sc, col, w=2):
    """Rotate, translate, and draw a 3D wireframe mesh."""
    rx, ry, rz = rot
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    pts = []
    for vx, vy, vz in verts:
        vx, vy, vz = vx * sc, vy * sc, vz * sc
        vy, vz = vy * cx - vz * sx, vy * sx + vz * cx
        vx, vz = vx * cy + vz * sy, -vx * sy + vz * cy
        vx, vy = vx * cz - vy * sz, vx * sz + vy * cz
        pts.append(proj3d(vx + pos[0], vy + pos[1], vz + pos[2])[0])
    for a, b in edges:
        pygame.draw.line(surface, col, pts[a], pts[b], w)


CUBE_V = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
CUBE_E = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
PYR_V = [(0, 1.3, 0), (-1, -0.9, -1), (1, -0.9, -1), (1, -0.9, 1), (-1, -0.9, 1)]
PYR_E = [(0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (2, 3), (3, 4), (4, 1)]
OCT_V = [(0, 1.35, 0), (0, -1.35, 0), (-1.1, 0, 0), (1.1, 0, 0), (0, 0, -1.1), (0, 0, 1.1)]
OCT_E = [(0, 2), (0, 3), (0, 4), (0, 5), (1, 2), (1, 3), (1, 4), (1, 5), (2, 4), (4, 3), (3, 5), (5, 2)]


class Menu(Scene):
    def __init__(s, app):
        super().__init__(app)
        s.t = 0.0
        s.sel = 0
        s.last_mouse = None
        s.items = [
            (TypingTest, "Typing Test", ["Words, sentences, paragraphs", "5 levels with timers", "WPM, accuracy and graph"], "test"),
            (Race, "Typing Race", ["Race 4 rivals, 4 difficulties", "Faster typing = faster car", "Cycle to Rocket Ship"], "race"),
            (Zombies, "Zombie Fighter", ["Endless survival", "Type words to smash zombies", "Giants appear later"], "zombie")
        ]
        s.stars = [(random.uniform(-14, 14), random.uniform(-2, 8), random.uniform(0, 18)) for _ in range(45)]

    def rect(s, i):
        return pygame.Rect(60 + i * 400, 195, 360, 390)

    def key(s, e):
        if e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            s.app.go(s.items[e.key - pygame.K_1][0])
        elif e.key == pygame.K_LEFT:
            s.sel = (s.sel - 1) % 3
        elif e.key == pygame.K_RIGHT:
            s.sel = (s.sel + 1) % 3
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            s.app.go(s.items[s.sel][0])
        elif e.key == pygame.K_ESCAPE:
            s.app.running = False

    def click(s, e):
        for i, it in enumerate(s.items):
            if s.rect(i).collidepoint(e.pos):
                return s.app.go(it[0])
        super().click(e)

    def update(s, dt):
        s.t += dt

    def draw_3d_backdrop(s):
        S = s.app.surface
        S.fill(C["bg"])
        grid_col = tuple(max(15, min(255, (a + b) // 2)) for a, b in zip(C["bg"], C["accent"]))
        z_off = (s.t * 2.5) % 1.5
        for gz in range(16):
            z = gz * 1.5 - z_off
            p1, _ = proj3d(-16, -2.5, z)
            p2, _ = proj3d(16, -2.5, z)
            pygame.draw.line(S, grid_col, p1, p2, 1)
        for gx in range(-14, 15, 2):
            p1, _ = proj3d(gx, -2.5, -1)
            p2, _ = proj3d(gx, -2.5, 22)
            pygame.draw.line(S, grid_col, p1, p2, 1)
        for sx, sy, sz in s.stars:
            z = (sz - s.t * 1.8) % 18
            pt, sc = proj3d(sx, sy, z)
            pygame.draw.circle(S, C["accent"], pt, max(1, min(4, int(sc * 0.03))))

    def draw(s):
        S = s.app.surface
        s.draw_3d_backdrop()
        txt("TYPING ARENA", 70, C["accent"], (W // 2, 65), "center")
        txt("Three games. One goal: type faster.", 24, C["dim"], (W // 2, 122), "center")
        mp = to_canvas(pygame.mouse.get_pos())
        mouse_moved, s.last_mouse = mp != s.last_mouse, mp
        meshes = [(CUBE_V, CUBE_E), (PYR_V, PYR_E), (OCT_V, OCT_E)]

        for i, (cls, name, lines, k) in enumerate(s.items):
            r = s.rect(i)
            if mouse_moved and r.collidepoint(mp):
                s.sel = i
            hot = (i == s.sel)
            r = r.move(0, -10 if hot else 0)
            cx = r.centerx

            box(r, C["panel"], 14)
            if hot:
                box(r, C["accent"], 14, 2)

            verts, edges = meshes[i]
            bob = math.sin(s.t * 3 + i) * 0.14
            draw_wire_3d(S, verts, edges, ((i - 1) * 4.5, 1.35 + bob, 0.2),
                         (s.t * 0.9, s.t * (1.7 if hot else 0.9), s.t * 0.5),
                         0.82 if hot else 0.65, C["accent"] if hot else C["dim"], 2)

            txt(f"{i + 1}. {name}", 32, C["text"], (cx, r.y + 185), "center")
            for j, l in enumerate(lines):
                txt(l, 18, C["dim"], (cx, r.y + 235 + j * 26), "center")
            b = s.app.save["best"][k]
            txt(f"Best: {b} WPM" if i < 2 else f"High score: {b}", 20, C["accent"], (cx, r.bottom - 38), "center")

        txt("Click a game, use Left/Right + Enter, or press 1 / 2 / 3", 18, C["dim"], (W // 2, 625), "center")
        s.button((30, H - 64, 150, 42), "Settings", lambda: s.app.go(Settings), False, 18)
        s.button((195, H - 64, 270, 42), f"Player: {s.app.data['current']}", lambda: s.app.go(Profiles), False, 18)
        s.button((W - 180, H - 64, 150, 42), "Quit", lambda: setattr(s.app, "running", False), False, 18)


class Settings(Scene):
    themes = False

    def __init__(self, app):
        super().__init__(app)
        self.confirm = False

    def key(self, e):
        if e.key == pygame.K_ESCAPE and self.confirm:
            self.confirm = False
        elif e.key == pygame.K_ESCAPE:
            self.app.go(Menu)

    def reset(self):
        self.app.reset_progress()
        self.confirm = False

    def draw(self):
        S = self.app.surface
        S.fill(C["bg"])
        self.menu_btn()
        txt("Settings", 48, C["text"], (W // 2, 60), "center")
        txt(f"Player: {self.app.data['current']}", 22, C["dim"], (W // 2, 110), "center")
        for i, name in enumerate(THEMES):
            rect = (260 + i % 3 * 260, 180 + i // 3 * 70, 240, 55)
            self.button(rect, name, lambda n=name: self.app.change_theme(n), name == C["name"])
        on = self.app.save["sound"]
        self.button((260, 360, 240, 55), f"Sound: {'ON' if on else 'OFF'}", self.app.toggle_sound, on)
        self.button((520, 360, 240, 55), "Fullscreen (F11)", self.app.toggle_fullscreen, False)
        self.button((780, 360, 240, 55), "Switch player", lambda: self.app.go(Profiles), False)
        self.button((490, 480, 300, 55), "Reset progress", lambda: setattr(self, "confirm", True), False)
        if self.confirm:
            self.btns = []
            box((340, 210, 600, 300), C["panel"], 20)
            box((340, 210, 600, 300), BAD, 20, 3)
            txt("Reset progress?", 40, BAD, (W // 2, 270), "center")
            txt("Levels and best scores will be erased.", 22, C["text"], (W // 2, 345), "center")
            self.button((370, 420, 260, 56), "Cancel", lambda: setattr(self, "confirm", False))
            self.button((650, 420, 260, 56), "Yes, reset", self.reset, False)


class Profiles(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.name, self.message = "", ""

    def key(self, e):
        if e.key == pygame.K_ESCAPE:
            self.app.go(Menu)
        elif e.key == pygame.K_RETURN:
            self.create()
        elif e.key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        elif (e.unicode.isalnum() or e.unicode == " ") and len(self.name) < 12:
            self.name += e.unicode

    def create(self):
        name, players = self.name.strip(), self.app.data["profiles"]
        if not name:
            self.message = "Type a name first."
        elif name.lower() in [n.lower() for n in players]:
            self.message = "That name is already used."
        elif len(players) >= 5:
            self.message = "You can have at most 5 players."
        else:
            players[name] = default_profile()
            self.choose(name)

    def choose(self, name):
        self.app.select_profile(name)
        self.app.go(Menu)

    def draw(self):
        S = self.app.surface
        S.fill(C["bg"])
        self.menu_btn()
        txt("Choose Player", 48, C["text"], (W // 2, 60), "center")
        for i, (name, p) in enumerate(self.app.data["profiles"].items()):
            self.button((390, 120 + i * 62, 500, 52), f"{name}  -  level {p['unlocked']}",
                        lambda n=name: self.choose(n), name == self.app.data["current"])
        txt("New player: type a name, then press Enter", 20, C["dim"], (W // 2, 465), "center")
        box((390, 490, 500, 52), C["accent"], 12, 2)
        txt(self.name + "_", 26, C["text"], (406, 516), "midleft", True)
        txt(self.message, 18, BAD, (W // 2, 570), "center")


class App:
    def __init__(s):
        pygame.init()
        pygame.display.set_caption("Typing Arena")
        s.surface = init_canvas()
        s.clock, s.running = pygame.time.Clock(), True
        s.fullscreen, s.size = False, (W, H)
        pygame.display.set_mode(s.size, pygame.RESIZABLE)
        s.sound, s.data = Sound(), load_data()
        s.select_profile(s.data["current"])
        s.go(Menu)

    def go(s, cls):
        s.scene = cls(s)

    def go_menu(s):
        s.go(Menu)

    def persist(s):
        try:
            SAVE.write_text(json.dumps(s.data), encoding="utf-8")
        except OSError:
            pass

    def select_profile(self, name):
        self.data["current"] = name
        self.save = self.data["profiles"][name]
        set_theme(self.save["theme"])
        self.sound.enabled = self.save["sound"]
        self.persist()

    def reset_progress(self):
        fresh = default_profile()
        self.save.update(unlocked=fresh["unlocked"], best=fresh["best"])
        self.persist()

    def change_theme(self, name):
        set_theme(name)
        self.save["theme"] = name
        self.persist()

    def toggle_sound(self):
        self.save["sound"] = self.sound.enabled = not self.save["sound"]
        self.persist()

    def toggle_fullscreen(self):
        if self.fullscreen:
            pygame.display.set_mode(self.size, pygame.RESIZABLE)
        else:
            self.size = pygame.display.get_surface().get_size()
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.fullscreen = not self.fullscreen

    def present(self):
        window = pygame.display.get_surface()
        view = view_rect(window.get_size())
        window.fill((0, 0, 0))
        window.blit(pygame.transform.smoothscale(self.surface, view.size), view)
        pygame.display.flip()

    def swatches(s):
        return [((W - 30 - (len(THEMES) - 1 - i) * 32, 28), n) for i, n in enumerate(THEMES)]

    def run(s):
        while s.running:
            dt = min(s.clock.tick(FPS) / 1000, .05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    s.running = False
                elif e.type == pygame.VIDEORESIZE and not s.fullscreen:
                    s.size = e.size
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    s.toggle_fullscreen()
                elif e.type == pygame.KEYDOWN:
                    s.scene.key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    pos = to_canvas(e.pos)
                    hit = [n for (cx, cy), n in s.swatches() if s.scene.themes and (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 <= 169]
                    if hit:
                        s.change_theme(hit[0])
                    else:
                        s.scene.click(pygame.event.Event(e.type, pos=pos, button=1))
            sc = s.scene
            sc.update(dt)
            sc.btns = []
            sc.draw()
            if sc.themes:
                for (cx, cy), n in s.swatches():
                    pygame.draw.circle(s.surface, THEMES[n][2], (cx, cy), 11)
                    if n == C["name"]:
                        pygame.draw.circle(s.surface, C["text"], (cx, cy), 14, 2)
            s.present()
        s.persist()
        pygame.quit()


if __name__ == "__main__":
    App().run()
    sys.exit(0)