"""Typing Arena (compact) - three typing games in one file.   Run:  python typing_arena_compact.py
Requires:  pip install pygame
  1. Typing Test    - words / sentences / paragraphs, 5 levels, timer, WPM + accuracy + graph
  2. Typing Race    - type to drive; your vehicle upgrades Cycle -> Rocket Ship as your WPM grows
  3. Zombie Fighter - endless stickman vs. zombies survival
Esc returns to the menu.  F11 = fullscreen.  Colour themes: click the swatches (top-right) on menu / setup / result screens.
"""
import json, math, random, sys
from array import array
from collections import deque
from pathlib import Path
import pygame

W, H, FPS = 1280, 720, 60
SAVE = Path.home() / ".typing_arena.json"
GOOD, BAD = (34, 197, 94), (239, 68, 68)
THEMES = {  # bg, panel, accent, text, dim
    "Ocean": ((10, 16, 30), (22, 33, 56), (56, 189, 248), (226, 232, 240), (120, 138, 170)),
    "Sunset": ((30, 15, 22), (50, 27, 40), (251, 146, 60), (254, 240, 232), (176, 132, 136)),
    "Forest": ((10, 24, 18), (20, 42, 32), (52, 211, 153), (225, 245, 235), (112, 152, 132)),
    "Violet": ((20, 12, 36), (34, 22, 58), (167, 139, 250), (237, 233, 254), (142, 130, 178)),
    "Crimson": ((24, 10, 12), (42, 19, 23), (248, 81, 73), (254, 236, 232), (168, 122, 122)),
    "Paper": ((240, 242, 247), (255, 255, 255), (37, 99, 235), (17, 24, 39), (107, 114, 128)),
}
C, S = {}, None  # current theme colours, screen surface


def set_theme(n):
    C.update(zip(("bg", "panel", "accent", "text", "dim"), THEMES[n])); C["name"] = n


# ------------------------------------------------------------------ text banks
WORDS = ("the of and to in is you that it he was for on are as with his they at be this from have or by one had not but what all "
         "were when we there can an your which their said if do will each about how up out them then she many some so these would "
         "other into has more her two like him see time could no make than first been its who now people my made over did down "
         "only way find use may water long little very after words called just where most know get through back much before go "
         "good new write our me man too any day same right look think also around another came come work three word must because "
         "does part even place well such here take why things help put years different away again off went old number great tell "
         "men say small every found still between name should home big give air line set own under read last never us left end "
         "along while might next sound below saw something thought both few those always looked show large often together asked "
         "house world going want school important until form food keep children feet land side without once animals life enough "
         "took sometimes four head above kind began almost live page got earth need far hand high year mother light country "
         "father night picture being study second soon story since white ever paper hard near sentence better best across during "
         "today however sure knew try told young sun thing whole hear example heard several change answer room sea against top "
         "turned learn point city play toward five using himself usually keyboard elephant mountain adventure tomorrow beautiful "
         "everything wonderful challenge dangerous knowledge impossible celebration temperature").split()
SENT = ["The quick brown fox jumps over the lazy dog.", "Practice makes perfect, so keep your fingers on the home row.",
        "A journey of a thousand miles begins with a single step.", "Rain fell softly on the old stone bridge at dawn.",
        "Typing fast is easy when you stop looking at the keys.", "She sells sea shells by the sea shore, every sunny day.",
        "Great software is built one small, careful change at a time.", "The river wound through the valley, quiet and silver.",
        "Curiosity is the engine of achievement, said the old teacher.", "Every expert was once a beginner who refused to quit.",
        "Zebras, quilts and jazzy rhythms vex many quiet wizards.", "Slow is smooth, and smooth is fast, if you keep going."]
PARA = ["The library was silent except for the soft turning of pages. Outside, the evening sun painted the windows gold, and "
        "students packed their bags one by one. Only a single lamp remained lit, where a young writer worked on her first novel.",
        "Space travel once seemed like a dream, yet today rockets lift off on a regular schedule. Engineers test each part "
        "carefully, because even a tiny mistake can have huge consequences. Patience, teamwork and precision make the impossible routine.",
        "A good typist does not hurry; she finds a steady rhythm and lets speed grow naturally. Accuracy comes first, because "
        "correcting mistakes costs far more time than careful typing ever will. Over weeks, the fingers simply learn the map."]


def make_text(cat, lvl, minlen):
    pool = [w for w in WORDS if len(w) <= 3 + 2 * lvl and (lvl < 3 or len(w) > 3)]
    out, n = [], 0
    while n < minlen:
        if cat == 0: p = " ".join(random.choice(pool) for _ in range(10))
        elif cat == 1: p = " ".join(random.sample(SENT, 3))
        else: p = random.choice(PARA)
        if lvl == 1: p = "".join(c for c in p.lower() if c not in ".,;:!?\"'")
        ws = p.split()
        for i in range(len(ws)):
            if cat == 0 and random.random() < (0, .15, .3, .35, .4)[lvl - 1]: ws[i] = ws[i].capitalize()
            if lvl >= 4 and i % 7 == 6: ws[i] = str(random.randint(10, 9999))
            if lvl == 5 and i % 5 == 3: ws[i] += random.choice(",.;:!?")
        out.append(" ".join(ws)); n += len(out[-1]) + 1
    return " ".join(out)


# ------------------------------------------------------------------ [NEW] window scaling
# Scenes draw on a 1280 x 720 canvas, which is then scaled to fit the window.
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


# ------------------------------------------------------------------ [NEW] sound effects
class Sound:
    """Short beeps made in code, so no audio files are needed."""

    def __init__(self):
        self.enabled, self.sounds = True, {}
        try:
            pygame.mixer.init(); rate, bits, channels = pygame.mixer.get_init()
            if bits != -16: return  # the samples below are 16-bit
            for name, pitch, length in (("click", 660, .05), ("error", 180, .09), ("win", 880, .22)):  # Hz, seconds
                count, samples = int(rate * length), array("h")
                for i in range(count):  # sine wave that fades out
                    value = 8000 * (1 - i / count) * math.sin(2 * math.pi * pitch * i / rate)
                    samples.extend([int(value)] * channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=samples.tobytes())
        except pygame.error:  # no audio device: stay silent
            pass

    def play(self, name):
        if self.enabled and name in self.sounds: self.sounds[name].play()


# ------------------------------------------------------------------ [NEW] save data
def default_profile():
    return {"theme": "Ocean", "sound": True, "unlocked": 1, "best": {"test": 0, "race": 0, "zombie": 0}}


def clean_profile(raw):
    """Default profile updated with the valid values found in raw."""
    p = default_profile(); raw = raw if isinstance(raw, dict) else {}
    best = raw.get("best") if isinstance(raw.get("best"), dict) else {}
    if raw.get("theme") in list(THEMES): p["theme"] = raw["theme"]
    if isinstance(raw.get("unlocked"), int): p["unlocked"] = max(1, min(5, raw["unlocked"]))
    p["sound"] = raw.get("sound") is not False
    p["best"].update({k: v for k, v in best.items() if k in p["best"] and isinstance(v, (int, float))})
    return p


def load_data():
    """Return {"current": name, "profiles": {name: profile}}. Never crashes."""
    try:
        raw = json.loads(SAVE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict): raise ValueError("not a save file")
        if "profiles" not in raw:  # old single-player save
            raw = {"profiles": {"Player 1": raw}}
        profiles = {n: clean_profile(p) for n, p in raw["profiles"].items()}
        current = raw.get("current")
        if current not in list(profiles): current = next(iter(profiles))
        return {"current": current, "profiles": profiles}
    except (OSError, ValueError, AttributeError, StopIteration):
        return {"current": "Player 1", "profiles": {"Player 1": default_profile()}}


# ------------------------------------------------------------------ drawing helpers
# Cache of fonts already loaded. Key: (size, mono), value: Font object.
_f = {}

# Font names to try, in order. pygame uses the first one it finds.
MONO_FONTS = "consolas,couriernew,dejavusansmono,liberationmono,monospace"
UI_FONTS = "segoeui,arial,dejavusans,liberationsans"


# Return a font of the given size, loading it only the first time.
# mono=True  -> equal-width font (used for the text you type)
# mono=False -> bold UI font (used for titles, labels, buttons)
def font(sz, mono=False):
    key = (sz, mono)
    if key not in _f:
        names = MONO_FONTS if mono else UI_FONTS
        _f[key] = pygame.font.SysFont(names, sz, bold=not mono)
    return _f[key]


# Draw text on the screen S and return the rectangle it covers.
# s: value to show, sz: font size, col: RGB colour, pos: (x, y)
# anchor: which point of the text is placed at pos ("topleft", "center", ...)
def txt(s, sz, col, pos, anchor="topleft", mono=False):
    image = font(sz, mono).render(str(s), True, col)  # text -> image
    rect = image.get_rect(**{anchor: pos})            # position it
    S.blit(image, rect)                               # paste on screen
    return rect


# Draw a rounded rectangle.
# r: rectangle, col: colour, rad: corner radius
# w: 0 fills the shape, above 0 draws an outline of that thickness
def box(r, col, rad=12, w=0):
    pygame.draw.rect(S, col, r, w, border_radius=rad)


# Choose a readable text colour for background colour c (red, green, blue).
def ink(c):
    red, green, blue = c[0], c[1], c[2]
    brightness = 0.299 * red + 0.587 * green + 0.114 * blue
    if brightness > 150:
        return (15, 15, 20)     # dark text on light background
    return (255, 255, 255)      # white text on dark background


def graph(r, pts, errs, maxx):
    box(r, C["panel"]); top = max(20, max([p[1] for p in pts] or [0])) * 1.15
    x0, y0, gw, gh = r.x + 55, r.bottom - 32, r.w - 80, r.h - 60
    for g in range(5):
        y = y0 - gh * g / 4; pygame.draw.line(S, C["dim"], (x0, y), (x0 + gw, y), 1); txt(int(top * g / 4), 15, C["dim"], (x0 - 8, y), "midright")
    txt("WPM", 15, C["dim"], (r.x + 10, r.y + 8)); txt("seconds", 15, C["dim"], (r.centerx, r.bottom - 6), "midbottom")
    for e in errs: pygame.draw.circle(S, BAD, (x0 + gw * e / maxx, y0 - 4), 4)
    if len(pts) > 1: pygame.draw.lines(S, C["accent"], False, [(x0 + gw * x / maxx, y0 - gh * y / top) for x, y in pts], 3)


def wrap(t, cols):
    out, i = [], 0
    while i < len(t):
        j = min(i + cols, len(t))
        if j < len(t) and t[j] != " ":
            k = t.rfind(" ", i, j)
            if k > i: j = k + 1
        out.append((i, j)); i = j
    return out


def text_block(ty, r, size=30, rows=3):
    f = font(size, True); cw = f.size("M")[0]; ls = wrap(ty.t, r.w // cw)
    cur = next((i for i, (a, b) in enumerate(ls) if ty.pos < b), len(ls) - 1); top = max(0, min(cur - 1, len(ls) - rows))
    for n, (a, b) in enumerate(ls[top:top + rows]):
        y = r.y + n * int(size * 1.55)
        for k in range(a, b):
            x, st = r.x + (k - a) * cw, ty.st[k]
            col = GOOD if st == 1 else BAD if st == 2 else (C["text"] if k <= ty.pos else C["dim"])
            if st == 2 and ty.t[k] == " ": pygame.draw.rect(S, BAD, (x, y + 2, cw, int(size * 1.2)))
            if k == ty.pos: pygame.draw.rect(S, C["accent"], (x, y + int(size * 1.15), cw, 3))
            if ty.t[k] != " ": txt(ty.t[k], size, col, (x, y), mono=True)


class Typer:
    """Tracks typed text. strict=True: a wrong key does not advance (race); otherwise it is marked red and passed."""
    def __init__(s, text, strict=False): s.t, s.strict, s.pos, s.st, s.keys, s.good, s.first, s.stamps = text, strict, 0, [0] * len(text), 0, 0, None, deque()
    done = property(lambda s: s.pos >= len(s.t))
    acc = property(lambda s: 100.0 * s.good / s.keys if s.keys else 100.0)

    def type(s, ch, now):
        if s.done: return None
        if s.first is None: s.first = now
        ok = ch == s.t[s.pos]; s.keys += 1; s.good += ok; s.st[s.pos] = 1 if ok else 2
        if ok or not s.strict: s.pos += 1
        if ok: s.stamps.append(now)
        return ok

    def back(s):
        if s.pos and not s.strict: s.pos -= 1; s.st[s.pos] = 0

    def wpm(s, el): return s.st.count(1) / 5 / (el / 60) if el >= 1 else 0.0

    def rolling(s, now, win=5.0):
        while s.stamps and s.stamps[0] < now - win: s.stamps.popleft()
        return len(s.stamps) / 5 * 60 / max(1.5, min(win, now - (s.first or now)))


# ------------------------------------------------------------------ vehicles & stick figures
TH = [0, 15, 25, 35, 45, 60, 80, 100]
VNAMES = ["Cycle", "Scooter", "Motorbike", "Rickshaw", "Car", "Super Car", "Formula 1", "Rocket Ship"]
tier_of = lambda w: max(i for i, t in enumerate(TH) if w >= t)


def vehicle(tier, col, t=0.0):
    s = pygame.Surface((140, 90), pygame.SRCALPHA); G, dark, glass, wh = 76, (30, 30, 38), (170, 215, 240), (205, 205, 215)
    def wheel(cx, r):
        cy = G - r; pygame.draw.circle(s, dark, (cx, cy), r); pygame.draw.circle(s, wh, (cx, cy), max(2, r - 4), 2)
        pygame.draw.line(s, wh, (cx, cy), (cx + math.cos(t * 9) * (r - 3), cy + math.sin(t * 9) * (r - 3)), 2)
    def man(x, y): pygame.draw.line(s, (235, 235, 240), (x, y), (x + 4, y - 18), 3); pygame.draw.circle(s, (245, 205, 170), (x + 5, y - 25), 6)
    poly = lambda pts, c=col: pygame.draw.polygon(s, c, pts)
    if tier == 0: wheel(38, 14); wheel(102, 14); pygame.draw.lines(s, col, False, [(38, 62), (66, 38), (102, 62)], 4); man(64, 40)
    elif tier == 1: wheel(34, 9); wheel(106, 9); pygame.draw.rect(s, col, (34, 52, 72, 6), 0, 3); pygame.draw.line(s, col, (106, 67), (98, 24), 4); man(62, 50)
    elif tier == 2: wheel(38, 14); wheel(102, 14); pygame.draw.rect(s, col, (46, 36, 46, 18), 0, 6); pygame.draw.line(s, dark, (102, 62), (92, 34), 4); man(64, 38)
    elif tier == 3: wheel(40, 12); wheel(108, 12); poly([(26, 20), (86, 20), (96, 46), (26, 46)]); pygame.draw.rect(s, dark, (26, 46, 76, 8)); man(96, 44)
    elif tier == 4: wheel(36, 13); wheel(104, 13); pygame.draw.rect(s, col, (12, 40, 116, 22), 0, 6); poly([(38, 40), (52, 20), (92, 20), (106, 40)]); poly([(48, 38), (57, 24), (88, 24), (98, 38)], glass)
    elif tier == 5: wheel(34, 12); wheel(106, 12); poly([(8, 62), (132, 62), (128, 46), (92, 34), (54, 34), (8, 48)]); poly([(58, 46), (66, 37), (88, 37), (98, 46)], glass); pygame.draw.rect(s, dark, (6, 28, 22, 4)); pygame.draw.rect(s, dark, (14, 30, 3, 18))
    elif tier == 6:
        wheel(30, 14); wheel(112, 14); poly([(8, 64), (136, 64), (136, 54), (84, 46), (66, 32), (52, 46), (8, 48)]); pygame.draw.circle(s, (250, 250, 250), (66, 38), 7)
        pygame.draw.rect(s, dark, (0, 22, 18, 4)); pygame.draw.rect(s, dark, (6, 24, 4, 24)); pygame.draw.rect(s, dark, (122, 62, 18, 4))
    else:
        d = int(math.sin(t * 6) * 3); pygame.draw.ellipse(s, col, (24, 24 + d, 94, 34)); poly([(112, 28 + d), (136, 41 + d), (112, 54 + d)], (240, 240, 245))
        poly([(34, 52 + d), (18, 70 + d), (54, 54 + d)], dark); poly([(34, 30 + d), (18, 12 + d), (54, 28 + d)], dark); pygame.draw.circle(s, glass, (84, 41 + d), 8)
        fl = 16 + int(random.random() * 14); poly([(26, 34 + d), (26 - fl, 41 + d), (26, 48 + d)], (255, 190, 60))
    return s


def figure(x, y, t, d=1, sc=1.0, atk=0.0, kind=0, zombie=False):
    """
    Draw the player or a zombie stick figure.

    x, y      : Position of the figure
    t         : Animation time
    d         : Direction (1 or -1)
    sc        : Figure size
    atk       : Attack animation progress
    kind      : Attack type
    zombie    : True for zombie, False for player
    """

    # Select the figure colour.
    if zombie:
        col = (110, 190, 110)
    else:
        col = C["text"]

    # Calculate line thickness.
    w = max(2, int(4 * sc))

    # Helper function to draw body parts.
    def draw_line(start, end):
        pygame.draw.line(S, col, start, end, w)

    # Calculate walking and attack animation.
    sw = math.sin(t) * 12 * sc
    if atk > 0:
        ext = math.sin(math.pi * atk)
    else:
        ext = 0

    # Calculate hip and shoulder positions.
    hip = (x, y - 30 * sc)
    sh = (x + d * 2 * sc, hip[1] - 28 * sc)

    # Calculate leg positions.
    f1 = (x + d * sw, y)
    f2 = (x - d * sw, y)

    # Apply kick animation when required.
    if kind == 1 and ext:
        f1 = (
            x + d * (10 + 34 * ext) * sc,
            y - 16 * sc * ext
        )

    # Draw legs and body.
    draw_line(hip, f1)
    draw_line(hip, f2)
    draw_line(hip, sh)

    # Calculate arm positions.
    if zombie:
        a = (
            sh[0] + d * 26 * sc,
            sh[1] + (4 + ext * 12 + math.sin(t * 2) * 3) * sc
        )
        b = (
            sh[0] + d * 22 * sc,
            sh[1] + (10 + ext * 10) * sc
        )
    else:
        a = (
            sh[0] + d * (10 + (32 * ext if kind == 0 else 0)) * sc,
            sh[1] + (14 - 10 * ext) * sc
        )
        b = (
            sh[0] - d * 10 * sc,
            sh[1] + 14 * sc + math.sin(t + 3) * 4 * sc
        )

    # Draw both arms.
    draw_line(sh, a)
    draw_line(sh, b)

    # Calculate and draw the head.
    hc = (
        sh[0] + d * 3 * sc,
        sh[1] - 11 * sc
    )
    pygame.draw.circle(S, col, hc, int(10 * sc))

    # Add a red eye to the zombie.
    if zombie:
        eye_position = (
            hc[0] - d * 4 * sc,
            hc[1] - 2 * sc
        )
        pygame.draw.circle(
            S,
            (200, 30, 30),
            eye_position,
            max(2, int(2.5 * sc))
        )


# ------------------------------------------------------------------ scenes
class Scene:
    themes = True

    def __init__(s, app): s.app, s.btns, s.sel = app, [], {}

    def button(s, rect, label, cb, primary=True, size=22):
        r = pygame.Rect(rect); col = C["accent"] if primary else C["panel"]
        if r.collidepoint(to_canvas(pygame.mouse.get_pos())): col = tuple(min(255, c + 25) for c in col)
        box(r, col); txt(label, size, ink(col), r.center, "center"); s.btns.append((r, cb))

    def pick(s, x, y, labels, key, w=130, unlocked=99):
        for i, l in enumerate(labels):
            r, on, ok = pygame.Rect(x + i * (w + 8), y, w, 44), s.sel[key] == i, i < unlocked
            box(r, C["accent"] if on else C["panel"]); txt(l if ok else l + " (locked)", 18, ink(C["accent"] if on else C["panel"]) if ok else C["dim"], r.center, "center")
            if ok: s.btns.append((r, lambda i=i: s.sel.__setitem__(key, i)))

    def menu_btn(s): s.button((30, 20, 120, 42), "< Menu", lambda: s.app.go(Menu), False, 18)

    def click(s, e):
        for r, cb in s.btns:
            if r.collidepoint(e.pos): s.app.sound.play("click"); cb(); return

    def key(s, e): pass
    def update(s, dt): pass
    def draw(s): pass


# ------------------------------------------------------------------ 3D menu renderer
def proj3d(x, y, z, fov=520, dist=6.5):
    """Project a 3D point (x, y, z) onto the 1280x720 canvas."""
    dz = max(0.4, z + dist)
    s = fov / dz
    return (int(W // 2 + x * s), int(H // 2 - 40 - y * s)), s


def draw_wire_3d(verts, edges, pos, rot, sc, col, w=2):
    """Rotate, translate, and draw a 3D wireframe mesh."""
    rx, ry, rz = rot
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    pts = []
    for vx, vy, vz in verts:
        vx, vy, vz = vx * sc, vy * sc, vz * sc
        # Rotate X -> Y -> Z
        vy, vz = vy * cx - vz * sx, vy * sx + vz * cx
        vx, vz = vx * cy + vz * sy, -vx * sy + vz * cy
        vx, vy = vx * cz - vy * sz, vx * sz + vy * cz
        pts.append(proj3d(vx + pos[0], vy + pos[1], vz + pos[2])[0])
    for a, b in edges:
        pygame.draw.line(S, col, pts[a], pts[b], w)


CUBE_V = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
CUBE_E = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
PYR_V = [(0, 1.3, 0), (-1, -0.9, -1), (1, -0.9, -1), (1, -0.9, 1), (-1, -0.9, 1)]
PYR_E = [(0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (2, 3), (3, 4), (4, 1)]
OCT_V = [(0, 1.35, 0), (0, -1.35, 0), (-1.1, 0, 0), (1.1, 0, 0), (0, 0, -1.1), (0, 0, 1.1)]
OCT_E = [(0, 2), (0, 3), (0, 4), (0, 5), (1, 2), (1, 3), (1, 4), (1, 5), (2, 4), (4, 3), (3, 5), (5, 2)]


class Menu(Scene):
    def __init__(s, app):
        super().__init__(app); s.t = 0.0; s.sel = 0; s.last_mouse = None
        s.items = [
            (TypingTest, "Typing Test", ["Words, sentences, paragraphs", "5 levels with timers", "WPM, accuracy and graph"], "test"),
            (Race, "Typing Race", ["Race 4 rivals, 4 difficulties", "Faster typing = faster car", "Cycle to Rocket Ship"], "race"),
            (Zombies, "Zombie Fighter", ["Endless survival", "Type words to smash zombies", "Giants appear later"], "zombie")
        ]
        s.stars = [(random.uniform(-14, 14), random.uniform(-2, 8), random.uniform(0, 18)) for _ in range(45)]

    def rect(s, i): return pygame.Rect(60 + i * 400, 195, 360, 390)

    def key(s, e):
        if e.key in (pygame.K_1, pygame.K_2, pygame.K_3): s.app.go(s.items[e.key - pygame.K_1][0])
        elif e.key == pygame.K_LEFT: s.sel = (s.sel - 1) % 3
        elif e.key == pygame.K_RIGHT: s.sel = (s.sel + 1) % 3
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER): s.app.go(s.items[s.sel][0])
        elif e.key == pygame.K_ESCAPE: s.app.running = False

    def click(s, e):
        for i, it in enumerate(s.items):
            if s.rect(i).collidepoint(e.pos): return s.app.go(it[0])
        super().click(e)

    def update(s, dt): s.t += dt

    def draw_3d_backdrop(s):
        S.fill(C["bg"])
        grid_col = tuple(max(15, min(255, (a + b) // 2)) for a, b in zip(C["bg"], C["accent"]))
        # 1. Moving 3D perspective floor grid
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
        # 2. Floating 3D depth particles
        for sx, sy, sz in s.stars:
            z = (sz - s.t * 1.8) % 18
            pt, sc = proj3d(sx, sy, z)
            pygame.draw.circle(S, C["accent"], pt, max(1, min(4, int(sc * 0.03))))

    def draw(s):
        s.draw_3d_backdrop()
        txt("TYPING ARENA", 70, C["accent"], (W // 2, 65), "center")
        txt("Three games. One goal: type faster.", 24, C["dim"], (W // 2, 122), "center")
        mp = to_canvas(pygame.mouse.get_pos())
        mouse_moved, s.last_mouse = mp != s.last_mouse, mp
        meshes = [(CUBE_V, CUBE_E), (PYR_V, PYR_E), (OCT_V, OCT_E)]

        for i, (cls, name, lines, k) in enumerate(s.items):
            r = s.rect(i)
            if mouse_moved and r.collidepoint(mp): s.sel = i
            hot = (i == s.sel)
            r = r.move(0, -10 if hot else 0)
            cx = r.centerx

            # Card panel + glowing 3D accent border when active
            box(r, C["panel"], 14)
            if hot: box(r, C["accent"], 14, 2)

            # Floating 3D rotating object above each card
            verts, edges = meshes[i]
            bob = math.sin(s.t * 3 + i) * 0.14
            draw_wire_3d(verts, edges, ((i - 1) * 4.5, 1.35 + bob, 0.2),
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


class TypingTest(Scene):
    themes = property(lambda s: s.state != "play")
    GOAL, INFO = [15, 25, 35, 45, 60], ["Simple lowercase text", "Capitals and full stops", "Longer words", "Numbers appear", "Long, mixed, punctuated text"]

    def __init__(s, app): super().__init__(app); s.sel = {"cat": 0, "lvl": 0, "time": 1}; s.state = "setup"

    def start(s):
        s.lvl, s.limit = s.sel["lvl"] + 1, (30, 60, 90, 120)[s.sel["time"]]; s.ty = Typer(make_text(s.sel["cat"], s.lvl, s.limit * 12))
        s.now, s.t0, s.pts, s.errs, s.last, s.state = 0.0, None, [], [], 0, "play"

    def key(s, e):
        if e.key == pygame.K_ESCAPE: return s.app.go(Menu)
        if s.state == "setup" and e.key == pygame.K_RETURN: s.start()
        elif s.state == "play":
            if e.key == pygame.K_BACKSPACE: s.ty.back()
            elif e.unicode and e.unicode.isprintable():
                if s.t0 is None: s.t0 = s.now
                if s.ty.type(e.unicode, s.now) is False: s.errs.append(s.now - s.t0); s.app.sound.play("error")
                if s.ty.done: s.finish()

    def finish(s):
        el = max(1.0, min(s.limit, s.now - s.t0)); w = s.ty.wpm(el); s.pts.append((el, w)); sv = s.app.save
        s.res, s.state = dict(wpm=w, acc=s.ty.acc, good=s.ty.good, bad=s.ty.keys - s.ty.good, el=el), "result"
        s.cleared = w >= s.GOAL[s.lvl - 1] and s.ty.acc >= 90
        if s.cleared: sv["unlocked"] = max(sv["unlocked"], min(5, s.lvl + 1)); s.app.sound.play("win")
        sv["best"]["test"] = max(sv["best"]["test"], round(w)); s.app.persist()

    def update(s, dt):
        if s.state != "play": return
        s.now += dt
        if s.t0 is not None:
            el = s.now - s.t0
            if int(el) > s.last: s.last = int(el); s.pts.append((s.last, s.ty.wpm(el)))
            if el >= s.limit: s.finish()

    def draw(s):
        S.fill(C["bg"]); s.menu_btn()
        if s.state == "setup":
            txt("Typing Test", 48, C["text"], (W // 2, 60), "center")
            txt("1. Choose text type", 22, C["dim"], (140, 180)); s.pick(140, 215, ["Words", "Sentences", "Paragraphs"], "cat", 190)
            txt("2. Choose level", 22, C["dim"], (140, 290)); s.pick(140, 325, [f"Level {i}" for i in range(1, 6)], "lvl", 130, s.app.save["unlocked"])
            txt(f"{s.INFO[s.sel['lvl']]}  -  pass: {s.GOAL[s.sel['lvl']]} WPM at 90% accuracy", 18, C["dim"], (140, 380))
            txt("3. Choose time", 22, C["dim"], (140, 430)); s.pick(140, 465, ["30s", "60s", "90s", "120s"], "time", 130)
            s.button((140, 550, 300, 60), "Start typing (Enter)", s.start, size=24); txt(f"Best: {s.app.save['best']['test']} WPM", 24, C["accent"], (W - 140, 580), "midright")
        elif s.state == "play":
            el = 0 if s.t0 is None else s.now - s.t0; left = max(0, s.limit - el)
            for i, (lab, val) in enumerate([("TIME", f"{left:0.0f}s"), ("WPM", f"{s.ty.wpm(el):0.0f}"), ("ACCURACY", f"{s.ty.acc:0.0f}%")]):
                r = pygame.Rect(240 + i * 290, 70, 260, 100); box(r, C["panel"]); txt(lab, 16, C["dim"], (r.centerx, r.y + 18), "center"); txt(val, 46, C["accent"], (r.centerx, r.y + 62), "center")
            box((140, 200, W - 280, 8), C["panel"], 4); box((140, 200, (W - 280) * left / s.limit, 8), C["accent"], 4)
            box((100, 240, W - 200, 250), C["panel"], 16); text_block(s.ty, pygame.Rect(130, 270, W - 260, 200), 32)
            txt("Green = correct, red = wrong. Backspace fixes mistakes. Timer starts on your first key." if s.t0 is None else "Esc = quit to menu", 18, C["dim"], (W // 2, 540), "center")
        else:
            r_, ok = s.res, s.cleared; txt("Level cleared!" if ok else "Keep practising!", 46, GOOD if ok else C["accent"], (W // 2, 80), "center")
            txt(f"Goal: {s.GOAL[s.lvl - 1]} WPM at 90% accuracy", 20, C["dim"], (W // 2, 125), "center")
            for i, (lab, val) in enumerate([("WPM", f"{r_['wpm']:0.0f}"), ("ACCURACY", f"{r_['acc']:0.0f}%"), ("CORRECT CHARS", r_["good"]), ("ERRORS", r_["bad"])]):
                c = pygame.Rect(90 + i * 285, 160, 260, 90); box(c, C["panel"]); txt(lab, 15, C["dim"], (c.centerx, c.y + 18), "center"); txt(val, 40, C["accent"], (c.centerx, c.y + 56), "center")
            graph(pygame.Rect(90, 270, W - 180, 300), s.pts, s.errs, max(1, r_["el"])); txt("red dots = mistakes", 15, BAD, (W - 110, 285), "topright")
            s.button((90, 610, 220, 56), "Try again", s.start); s.button((340, 610, 220, 56), "Setup", lambda: setattr(s, "state", "setup"), False)
            if ok and s.lvl < 5: s.button((590, 610, 220, 56), "Next level", lambda: (s.sel.__setitem__("lvl", s.lvl), s.start()))


class Race(Scene):
    LV = [("Beginner", .7), ("Intermediate", .9), ("Hard", 1.1), ("Extreme", 1.3)]
    RIV = [("Blaze", (239, 68, 68)), ("Zippy", (250, 204, 21)), ("Turbo", (34, 197, 94)), ("Nova", (168, 85, 247))]
    LANE, TOP, FIN = 90, 70, W - 190

    themes = property(lambda s: s.state == "pick")

    def __init__(s, app): super().__init__(app); s.state, s.t, s.banner, s.wob = "pick", 0.0, 0.0, 0.0

    def start(s, lv):
        s.lv, s.state, s.cd, s.now, s.wpm, s.off, s.wob, s.banner, s.placed = lv, "count", 3.0, 0.0, 0.0, 0.0, 0.0, 0.0, []
        s.ty = Typer(make_text(1, lv + 1, 180 + 40 * lv), True); s.n = len(s.ty.t)
        s.cars = [dict(name="You", col=C["accent"], prog=0.0, tier=0, pop=0.0, chars=0.0)] + [dict(name=n, col=c, prog=0.0, tier=0, pop=0.0, chars=0.0,
                  f=random.uniform(.85, 1.15), ph=random.random() * 6, done=False) for n, c in s.RIV]

    def upgrade(s, car, w):
        t = tier_of(w)
        if t > car["tier"]: car["tier"], car["pop"] = t, 1.0; s.banner = 2.2 if car is s.cars[0] else s.banner

    def key(s, e):
        if e.key == pygame.K_ESCAPE: return s.app.go(Menu)
        if s.state == "race" and e.unicode and e.unicode.isprintable():
            if s.ty.type(e.unicode, s.now) is False: s.wob = .3; s.app.sound.play("error")
            if s.ty.done: s.finish()

    def finish(s):
        el = max(1.0, s.now - s.ty.first); s.res = dict(wpm=s.ty.wpm(el), acc=s.ty.acc, place=1 + len(s.placed), el=el, tier=s.cars[0]["tier"]); s.state = "result"
        b = s.app.save["best"]; b["race"] = max(b["race"], round(s.res["wpm"])); s.app.persist()

    def update(s, dt):
        s.t += dt
        for c in getattr(s, "cars", []): c["pop"] = max(0, c["pop"] - dt)
        s.banner = max(0, s.banner - dt); s.wob = max(0, s.wob - dt)
        if s.state == "count":
            s.cd -= dt
            if s.cd <= 0: s.state = "race"
        elif s.state == "race":
            s.now += dt; s.wpm += (s.ty.rolling(s.now) - s.wpm) * min(1, dt * 2.5); s.off += (60 + s.wpm * 8) * dt
            you = s.cars[0]; you["prog"] = s.ty.pos / s.n; s.upgrade(you, s.wpm); eff = max(s.wpm, 14.0)
            for c in s.cars[1:]:
                w = eff * s.LV[s.lv][1] * c["f"] * (1 + .1 * math.sin(s.now * .8 + c["ph"])); c["chars"] += w * 5 / 60 * dt; c["prog"] = min(1.0, c["chars"] / s.n); s.upgrade(c, w)
                if c["prog"] >= 1 and not c["done"]: c["done"] = True; s.placed.append(c["name"])

    def draw(s):
        S.fill(C["bg"]); s.menu_btn()
        if s.state == "pick":
            txt("Typing Race", 48, C["text"], (W // 2, 60), "center"); txt("Pick a difficulty - rivals speed up as you do", 22, C["dim"], (W // 2, 105), "center")
            for i, (n, m) in enumerate(s.LV):
                r = pygame.Rect(70 + i * 300, 150, 270, 150); box(r, C["panel"]); txt(n, 30, C["text"], (r.centerx, r.y + 40), "center"); txt(f"Rival speed x{m}", 18, C["dim"], (r.centerx, r.y + 78), "center"); s.button((r.x + 50, r.y + 95, 170, 42), "Race!", lambda i=i: s.start(i))
            txt("Your vehicle upgrades as your speed grows:", 22, C["dim"], (W // 2, 350), "center")
            for i in range(8): x = 60 + i * 150; S.blit(pygame.transform.smoothscale(vehicle(i, C["accent"], s.t), (126, 81)), (x, 395)); txt(VNAMES[i], 18, C["text"], (x + 63, 490), "center"); txt(f"{TH[i]}+ WPM", 16, C["dim"], (x + 63, 515), "center")
            return
        for i, ci in enumerate([1, 2, 0, 3, 4]):
            c, y = s.cars[ci], s.TOP + i * s.LANE; box((0, y, W, s.LANE), C["panel"] if i % 2 else C["bg"], 0)
            for x in range(-int(s.off) % 80 - 80, W, 80): pygame.draw.line(S, C["dim"], (x, y + s.LANE - 2), (x + 36, y + s.LANE - 2), 2)
            cx = 90 + c["prog"] * (s.FIN - 70 - 90); sc = 1 + .5 * math.sin(math.pi * (1 - c["pop"])) if c["pop"] > 0 else 1.0; img = vehicle(c["tier"], c["col"], s.t)
            if sc != 1: img = pygame.transform.smoothscale(img, (int(140 * sc), int(90 * sc)))
            S.blit(img, (cx - 70 * sc, y + s.LANE - 10 - 76 * sc + (math.sin(s.t * 60) * 2 if ci == 0 and s.wob > 0 else 0)))
            if c["pop"] > 0: pygame.draw.circle(S, c["col"], (cx, y + 45), int((1 - c["pop"]) * 90), 3); txt("UP!", 22, c["col"], (cx, y + 8 - (1 - c["pop"]) * 10), "center")
            txt(f"{c['name']} - {VNAMES[c['tier']]}", 16, C["text"] if ci == 0 else C["dim"], (10, y + 4))
        for k in range(10): pygame.draw.rect(S, (255, 255, 255) if k % 2 else (20, 20, 20), (s.FIN, s.TOP + k * 45, 14, 45))
        box((40, 535, W - 80, 175), C["panel"], 16); txt(f"{s.wpm:0.0f} WPM", 24, C["accent"], (W - 60, 545), "topright"); txt(f"Accuracy {s.ty.acc:0.0f}%", 18, C["dim"], (60, 545))
        text_block(s.ty, pygame.Rect(70, 580, W - 140, 120), 28, 2)
        if s.banner > 0: txt(f"UPGRADE!  {VNAMES[s.cars[0]['tier']]}", int(40 + 8 * math.sin(s.t * 12)), C["accent"], (W // 2, 40), "center")
        if s.state == "count": txt(str(max(1, math.ceil(s.cd))), 140, C["text"], (W // 2, 300), "center")
        if s.state == "result":
            dim = pygame.Surface((W, H)); dim.set_alpha(190); S.blit(dim, (0, 0)); r_ = s.res; box((340, 150, 600, 420), C["panel"], 20)
            txt(f"You finished {('1st', '2nd', '3rd', '4th', '5th')[r_['place'] - 1]}!", 44, C["accent"], (W // 2, 205), "center")
            for i, l in enumerate([f"Speed: {r_['wpm']:0.0f} WPM", f"Accuracy: {r_['acc']:0.0f}%", f"Time: {r_['el']:0.1f}s", f"Final vehicle: {VNAMES[r_['tier']]}"]): txt(l, 26, C["text"], (W // 2, 270 + i * 46), "center")
            s.button((370, 480, 260, 56), "Race again", lambda: s.start(s.lv)); s.button((650, 480, 260, 56), "Change level", lambda: setattr(s, "state", "pick"), False)


class Zombies(Scene):
    # Zombie Fighter game scene: endless survival, type words to smash zombies.
    # GY = ground y position, PX = player's x position
    themes, GY, PX = False, 600, 230

    def __init__(s, app): super().__init__(app); s.state, s.t = "intro", 0.0; s.reset()

    def reset(s):
        # Start a fresh game. In order: zombie list, blood particles, hp, score,
        # kills, combo, survival time, spawn timer, current target, attack animation,
        # attack kind (punch/kick), red flash, keys pressed, correct keys, timestamps for WPM
        s.z, s.blood, s.hp, s.score, s.kills, s.combo, s.time, s.spawn, s.target, s.atk, s.kind, s.flash, s.keys, s.good, s.stamps = [], [], 100.0, 0, 0, 0, 0.0, 1.0, None, 0.0, 0, 0.0, 0, 0, deque()

    # Reset everything and switch to the "play" state
    def begin(s): s.reset(); s.state = "play"

    def word(s, lo, hi):
        # Pick a random word of length lo..hi.
        # "used" = first letters of words already on screen.
        # Try up to 30 times to find a word with a new first letter,
        # so one key press targets exactly one zombie.
        used = {z["words"][z["wi"]][0] for z in s.z}; pool = [w for w in WORDS if lo <= len(w) <= hi]
        for _ in range(30):
            w = random.choice(pool)
            if w[0] not in used: return w
        return random.choice(pool)

    def do_spawn(s):
        hi = min(9, 4 + int(s.time // 25))
        is_boss = s.kills >= 10 and s.kills % 10 == 0 and not any(z.get("boss") for z in s.z)
        big = not is_boss and s.kills >= 6 and random.random() < min(0.35, 0.08 + s.kills * 0.01)

        if is_boss:
            ws = [s.word(6, 10) for _ in range(5)]
            sc = 2.0
            spd = 24.0
        elif big:
            ws = [s.word(5, 10) for _ in range(random.randint(3, min(6, 3 + s.kills // 15)))]
            sc = 1.6
            spd = (38 + min(60, s.time * 0.6)) * 0.55
        else:
            ws = [s.word(3, hi)]
            sc = 1.0
            spd = 38 + min(60, s.time * 0.6)

        s.z.append(dict(
            x=W + 60,
            words=ws,
            wi=0,
            i=0,
            hp=len(ws),
            mx=len(ws),
            sc=sc,
            spd=spd,
            cd=0.0,
            sw=0.0,
            ph=random.random() * 6,
            boss=is_boss,
        ))

    def blood_at(s, x, y, n, big=1.0):
        # Make n blood particles at (x, y) flying upward in random directions.
        # Each particle: [x, y, speed x, speed y, life time, size]. "big" = stronger spray
        for _ in range(n): a = random.uniform(-math.pi, 0); v = random.uniform(80, 380) * big; s.blood.append([x, y, math.cos(a) * v, math.sin(a) * v, random.uniform(.8, 1.6), random.randint(2, 5)])

    def hurt(s, d):
        # Player loses d hp, screen flashes red, combo resets
        s.hp -= d; s.flash, s.combo = .35, 0
        if s.hp <= 0 and s.state == "play":
            # Game over: check for a new high score and save it
            s.state = "over"; b = s.app.save["best"]; s.new_best = s.score > b["zombie"]; b["zombie"] = max(b["zombie"], s.score); s.app.persist()

    def key(s, e):
        # Esc goes back to the menu
        if e.key == pygame.K_ESCAPE: return s.app.go(Menu)
        # Enter/Space starts the game from the intro, Enter restarts after game over
        if s.state == "intro" and e.key in (pygame.K_RETURN, pygame.K_SPACE): return s.begin()
        if s.state == "over" and e.key == pygame.K_RETURN: return s.begin()
        # Ignore everything except printable keys while playing
        if s.state != "play" or not (e.unicode and e.unicode.isprintable()): return
        # c = key pressed, z = zombie we are already typing on (if it is still alive)
        c = e.unicode; s.keys += 1; z = s.target if s.target in s.z else None; s.target = z
        if z is None:
            # No target yet: pick the nearest zombie whose word starts with this key
            cand = [q for q in s.z if q["words"][q["wi"]][0] == c]; z = min(cand, key=lambda q: q["x"]) if cand else None
        elif z["words"][z["wi"]][z["i"]] != c: z = None
        if z is None:  # wrong key: the nearest zombie lunges, you take damage and lose the combo
            if s.target: s.target["i"] = 0
            s.target = None; s.hurt(5); s.app.sound.play("error")
            if s.z: n = min(s.z, key=lambda q: q["x"]); n["sw"] = 1.0; n["x"] = max(s.PX + 60, n["x"] - 30)
            return
        # Correct key: move to the next letter, attack animation (punch/kick alternate), small blood
        s.target, s.good = z, s.good + 1; s.stamps.append(s.time); z["i"] += 1; s.atk, s.kind = 1.0, 1 - s.kind
        s.blood_at(z["x"], s.GY - 60 * z["sc"], 3)
        # Word finished: zombie loses 1 hp and moves to its next word
        if z["i"] >= len(z["words"][z["wi"]]):
            z["wi"], z["i"], z["hp"], s.target = z["wi"] + 1, 0, z["hp"] - 1, None
            if z["hp"] <= 0:
                # Zombie dead: remove it, add kill, combo and score, big blood splash
                s.z.remove(z); s.kills += 1; s.combo += 1; s.score += 10 * z["mx"] * (1 + s.combo // 5); s.blood_at(z["x"], s.GY - 50 * z["sc"], 70 if z["mx"] > 1 else 40, 1.4)
            else: z["x"] += 45; s.blood_at(z["x"], s.GY - 60 * z["sc"], 18, 1.2)

    def update(s, dt):
        # Run every frame. dt = seconds since the last frame.
        # Red flash and attack animation fade out
        s.t += dt; s.flash, s.atk = max(0, s.flash - dt), max(0, s.atk - dt * 5)
        # Blood particles: shorten life, fall with gravity until they hit the ground
        for b in s.blood:
            b[4] -= dt
            if b[1] < s.GY: b[3] += 900 * dt; b[0] += b[2] * dt; b[1] = min(s.GY, b[1] + b[3] * dt)
        # Remove particles whose life is over
        s.blood = [b for b in s.blood if b[4] > 0]
        if s.state != "play": return
        # Spawn a new zombie when the timer runs out; spawning gets faster over time
        s.time += dt; s.spawn -= dt
        if s.spawn <= 0: s.do_spawn(); s.spawn = max(.9, 2.8 - s.time * .025)
        for z in s.z:
            z["sw"] = max(0, z["sw"] - dt * 3)
            # Walk towards the player; once close, attack every 1 second
            if z["x"] > s.PX + 55 * z["sc"]: z["x"] -= z["spd"] * dt
            else:
                z["cd"] -= dt
                if z["cd"] <= 0: z["cd"] = 1.0; z["sw"] = 1.0; s.hurt(15 if z["sc"] > 1 else 8)

    def draw(s):
        # Sky, moon, stars and ground
        S.fill((14, 12, 28)); GY = s.GY; pygame.draw.circle(S, (230, 230, 210), (1050, 110), 40)
        for i in range(40): pygame.draw.circle(S, (150, 150, 180), ((i * 337) % W, (i * 91) % 300), 1)
        pygame.draw.rect(S, (30, 38, 30), (0, GY, W, H - GY))
        # Each zombie: stick figure, word box above it (typed part green), hp bars
        for z in s.z:
            figure(z["x"], GY, s.t * 6 + z["ph"], -1, z["sc"], 1 - z["sw"] if z["sw"] > 0 else 0, 0, True); w = z["words"][z["wi"]]; f = font(24, True); wd = f.size(w)[0]
            r = pygame.Rect(z["x"] - wd / 2 - 10, GY - 120 * z["sc"] - 20, wd + 20, 34); box(r, (20, 20, 30)); box(r, C["accent"] if z is s.target else (90, 90, 110), 8, 2)
            txt(w[:z["i"]], 24, GOOD, (r.x + 10, r.y + 4), mono=True); txt(w[z["i"]:], 24, (240, 240, 245), (r.x + 10 + f.size(w[:z["i"]])[0], r.y + 4), mono=True)
            for k in range(z["hp"]): pygame.draw.rect(S, BAD, (r.x + k * 14, r.y - 10, 11, 6))
        # The player (stands still, runs only when dead), then blood particles
        figure(s.PX, GY, s.t * 6 if s.state == "over" else s.t * 2, 1, 1.0, 1 - s.atk if s.atk > 0 else 0, s.kind)
        for b in s.blood: pygame.draw.circle(S, (170, 20, 25), (b[0], b[1]), b[5])
        # Red flash over the whole screen when hurt
        if s.flash > 0: fl = pygame.Surface((W, H)); fl.fill((200, 0, 0)); fl.set_alpha(int(150 * s.flash / .35)); S.blit(fl, (0, 0))
        # WPM over the last 8 seconds: drop old key timestamps
        el = max(1.0, min(8.0, s.time))
        while s.stamps and s.stamps[0] < s.time - 8: s.stamps.popleft()
        # HUD: health bar, score, kills, combo, WPM
        box((30, 20, 300, 24), (50, 20, 25), 8); box((30, 20, 300 * max(0, s.hp) / 100, 24), BAD, 8); txt("HEALTH", 16, (255, 255, 255), (40, 23))
        txt(f"Score {s.score}", 28, (255, 255, 255), (360, 16)); txt(f"Kills {s.kills}   Combo x{s.combo}   {len(s.stamps) / 5 * 60 / el:0.0f} WPM", 20, (200, 200, 220), (360, 52))
        s.menu_btn_zombie()
        # Intro / game over popup
        if s.state in ("intro", "over"):
            dim = pygame.Surface((W, H)); dim.set_alpha(170); S.blit(dim, (0, 0)); box((340, 170, 600, 360), C["panel"], 20); over = s.state == "over"
            txt("YOU DIED" if over else "Zombie Fighter", 52, BAD if over else C["accent"], (W // 2, 225), "center")
            lines = [f"Score {s.score}   Kills {s.kills}", f"Accuracy {100 * s.good / s.keys if s.keys else 100:0.0f}%", "NEW HIGH SCORE!" if s.new_best else f"High score {s.app.save['best']['zombie']}"] if over else \
                ["Type the word above a zombie to smash it.", "A wrong key hurts you. Giants carry several words.", "How long can you survive?"]
            for i, l in enumerate(lines): txt(l, 22, C["text"], (W // 2, 290 + i * 38), "center")
            s.button((W // 2 - 150, 430, 300, 58), "Fight again (Enter)" if over else "Start fighting (Enter)", s.begin, size=24)

    # Small "< Menu" button in the top-left, below the health bar
    def menu_btn_zombie(s): s.button((30, 56, 120, 36), "< Menu", lambda: s.app.go(Menu), False, 16)


# ------------------------------------------------------------------ [NEW] settings
class Settings(Scene):
    themes = False  # this screen has its own theme buttons

    def __init__(self, app): super().__init__(app); self.confirm = False  # True while asking "Reset progress?"

    def key(self, e):
        if e.key == pygame.K_ESCAPE and self.confirm: self.confirm = False
        elif e.key == pygame.K_ESCAPE: self.app.go(Menu)

    def reset(self): self.app.reset_progress(); self.confirm = False

    def draw(self):
        S.fill(C["bg"]); self.menu_btn()
        txt("Settings", 48, C["text"], (W // 2, 60), "center")
        txt(f"Player: {self.app.data['current']}", 22, C["dim"], (W // 2, 110), "center")
        for i, name in enumerate(THEMES):  # 3 theme buttons per row
            rect = (260 + i % 3 * 260, 180 + i // 3 * 70, 240, 55)
            self.button(rect, name, lambda n=name: self.app.change_theme(n), name == C["name"])
        on = self.app.save["sound"]
        self.button((260, 360, 240, 55), f"Sound: {'ON' if on else 'OFF'}", self.app.toggle_sound, on)
        self.button((520, 360, 240, 55), "Fullscreen (F11)", self.app.toggle_fullscreen, False)
        self.button((780, 360, 240, 55), "Switch player", lambda: self.app.go(Profiles), False)
        self.button((490, 480, 300, 55), "Reset progress", lambda: setattr(self, "confirm", True), False)
        if self.confirm:
            self.btns = []  # buttons underneath can no longer be clicked
            box((340, 210, 600, 300), C["panel"], 20); box((340, 210, 600, 300), BAD, 20, 3)
            txt("Reset progress?", 40, BAD, (W // 2, 270), "center")
            txt("Levels and best scores will be erased.", 22, C["text"], (W // 2, 345), "center")
            self.button((370, 420, 260, 56), "Cancel", lambda: setattr(self, "confirm", False))
            self.button((650, 420, 260, 56), "Yes, reset", self.reset, False)


# ------------------------------------------------------------------ [NEW] player profiles
class Profiles(Scene):
    def __init__(self, app): super().__init__(app); self.name, self.message = "", ""

    def key(self, e):
        if e.key == pygame.K_ESCAPE: self.app.go(Menu)
        elif e.key == pygame.K_RETURN: self.create()
        elif e.key == pygame.K_BACKSPACE: self.name = self.name[:-1]
        elif (e.unicode.isalnum() or e.unicode == " ") and len(self.name) < 12: self.name += e.unicode

    def create(self):
        name, players = self.name.strip(), self.app.data["profiles"]
        if not name: self.message = "Type a name first."
        elif name.lower() in [n.lower() for n in players]: self.message = "That name is already used."
        elif len(players) >= 5: self.message = "You can have at most 5 players."
        else:
            players[name] = default_profile(); self.choose(name)

    def choose(self, name): self.app.select_profile(name); self.app.go(Menu)

    def draw(self):
        S.fill(C["bg"]); self.menu_btn()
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
        global S
        pygame.init(); pygame.display.set_caption("Typing Arena"); S = pygame.Surface((W, H)); s.clock, s.running = pygame.time.Clock(), True
        s.fullscreen, s.size = False, (W, H)  # [NEW] window, sound, profiles
        pygame.display.set_mode(s.size, pygame.RESIZABLE); s.sound, s.data = Sound(), load_data()
        s.select_profile(s.data["current"]); s.go(Menu)

    def go(s, cls): s.scene = cls(s)
    def persist(s):
        try: SAVE.write_text(json.dumps(s.data), encoding="utf-8")
        except OSError: pass

    # [NEW] profiles, settings and display
    def select_profile(self, name):
        self.data["current"] = name
        self.save = self.data["profiles"][name]  # games keep using app.save as before
        set_theme(self.save["theme"]); self.sound.enabled = self.save["sound"]
        self.persist()

    def reset_progress(self):
        fresh = default_profile()  # theme and sound choices are kept
        self.save.update(unlocked=fresh["unlocked"], best=fresh["best"]); self.persist()

    def change_theme(self, name): set_theme(name); self.save["theme"] = name; self.persist()

    def toggle_sound(self): self.save["sound"] = self.sound.enabled = not self.save["sound"]; self.persist()

    def toggle_fullscreen(self):
        if self.fullscreen: pygame.display.set_mode(self.size, pygame.RESIZABLE)
        else:
            self.size = pygame.display.get_surface().get_size()
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)  # (0, 0) = monitor size
        self.fullscreen = not self.fullscreen

    def present(self):
        window = pygame.display.get_surface(); view = view_rect(window.get_size())
        window.fill((0, 0, 0)); window.blit(pygame.transform.smoothscale(S, view.size), view)
        pygame.display.flip()

    def swatches(s): return [((W - 30 - (len(THEMES) - 1 - i) * 32, 28), n) for i, n in enumerate(THEMES)]

    def run(s):
        while s.running:
            dt = min(s.clock.tick(FPS) / 1000, .05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT: s.running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11: s.toggle_fullscreen()
                elif e.type == pygame.KEYDOWN: s.scene.key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    pos = to_canvas(e.pos)  # [NEW] window position -> canvas position
                    hit = [n for (cx, cy), n in s.swatches() if s.scene.themes and (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 <= 169]
                    if hit: s.change_theme(hit[0])
                    else: s.scene.click(pygame.event.Event(e.type, pos=pos, button=1))
            sc = s.scene; sc.update(dt); sc.btns = []; sc.draw()
            if sc.themes:
                for (cx, cy), n in s.swatches():
                    pygame.draw.circle(S, THEMES[n][2], (cx, cy), 11)
                    if n == C["name"]: pygame.draw.circle(S, C["text"], (cx, cy), 14, 2)
            s.present()
        s.persist(); pygame.quit()


if __name__ == "__main__":
    App().run(); sys.exit(0)