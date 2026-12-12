import math, random
import pygame
from core.config import W, H, C
from core.display import get_surface, txt, box
from core.scene import Scene
from core.typing_engine import Typer, make_text, text_block

# Minimum typing speed (WPM) needed to unlock each vehicle.
TH = [0, 15, 25, 35, 45, 60, 80, 100]

# Vehicle names arranged in the same order as the thresholds.
VNAMES = [
    "Cycle",
    "Scooter",
    "Motorbike",
    "Rickshaw",
    "Car",
    "Super Car",
    "Formula 1",
    "Rocket Ship"
]

# Find the highest vehicle tier unlocked by the player's WPM.
def tier_of(wpm):
    tier = 0

    for i, threshold in enumerate(TH):
        if wpm >= threshold:
            tier = i

    return tier
   # Refactor vehicle drawing into separate tier functions

def vehicle(tier, col, t=0.0):
    s = pygame.Surface((140, 90), pygame.SRCALPHA)
    G, dark, glass, wh = 76, (30, 30, 38), (170, 215, 240), (205, 205, 215)

    def wheel(cx, r):
        cy = G - r
        pygame.draw.circle(s, dark, (cx, cy), r)
        pygame.draw.circle(s, wh, (cx, cy), max(2, r - 4), 2)
        pygame.draw.line(s, wh, (cx, cy), (cx + math.cos(t * 9) * (r - 3), cy + math.sin(t * 9) * (r - 3)), 2)

    def man(x, y):
        pygame.draw.line(s, (235, 235, 240), (x, y), (x + 4, y - 18), 3)
        pygame.draw.circle(s, (245, 205, 170), (x + 5, y - 25), 6)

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


class Race(Scene):
    LV = [("Beginner", .7), ("Intermediate", .9), ("Hard", 1.1), ("Extreme", 1.3)]
    RIV = [("Blaze", (239, 68, 68)), ("Zippy", (250, 204, 21)), ("Turbo", (34, 197, 94)), ("Nova", (168, 85, 247))]
    LANE, TOP, FIN = 90, 70, W - 190
    themes = property(lambda s: s.state == "pick")

    def __init__(s, app):
        super().__init__(app)
        s.state, s.t, s.banner, s.wob = "pick", 0.0, 0.0, 0.0

    def start(s, lv):
        s.lv, s.state, s.cd, s.now, s.wpm, s.off, s.wob, s.banner, s.placed = lv, "count", 3.0, 0.0, 0.0, 0.0, 0.0, 0.0, []
        s.ty = Typer(make_text(1, lv + 1, 180 + 40 * lv), True)
        s.n = len(s.ty.t)
        s.cars = [dict(name="You", col=C["accent"], prog=0.0, tier=0, pop=0.0, chars=0.0)] + [
            dict(name=n, col=c, prog=0.0, tier=0, pop=0.0, chars=0.0, f=random.uniform(.85, 1.15), ph=random.random() * 6, done=False)
            for n, c in s.RIV
        ]

    def upgrade(s, car, w):
        t = tier_of(w)
        if t > car["tier"]:
            car["tier"], car["pop"] = t, 1.0
            s.banner = 2.2 if car is s.cars[0] else s.banner

    def key(s, e):
        if e.key == pygame.K_ESCAPE:
            return s.app.go_menu()
        if s.state == "race" and e.unicode and e.unicode.isprintable():
            if s.ty.type(e.unicode, s.now) is False:
                s.wob = .3
                s.app.sound.play("error")
            if s.ty.done:
                s.finish()

    def finish(s):
        el = max(1.0, s.now - s.ty.first)
        s.res = dict(wpm=s.ty.wpm(el), acc=s.ty.acc, place=1 + len(s.placed), el=el, tier=s.cars[0]["tier"])
        s.state = "result"
        b = s.app.save["best"]
        b["race"] = max(b["race"], round(s.res["wpm"]))
        s.app.persist()

    def update(s, dt):
        s.t += dt
        for c in getattr(s, "cars", []):
            c["pop"] = max(0, c["pop"] - dt)
        s.banner = max(0, s.banner - dt)
        s.wob = max(0, s.wob - dt)
        if s.state == "count":
            s.cd -= dt
            if s.cd <= 0:
                s.state = "race"
        elif s.state == "race":
            s.now += dt
            s.wpm += (s.ty.rolling(s.now) - s.wpm) * min(1, dt * 2.5)
            s.off += (60 + s.wpm * 8) * dt
            you = s.cars[0]
            you["prog"] = s.ty.pos / s.n
            s.upgrade(you, s.wpm)
            eff = max(s.wpm, 14.0)
            for c in s.cars[1:]:
                w = eff * s.LV[s.lv][1] * c["f"] * (1 + .1 * math.sin(s.now * .8 + c["ph"]))
                c["chars"] += w * 5 / 60 * dt
                c["prog"] = min(1.0, c["chars"] / s.n)
                s.upgrade(c, w)
                if c["prog"] >= 1 and not c["done"]:
                    c["done"] = True
                    s.placed.append(c["name"])

    def draw(s):
        S = get_surface()
        S.fill(C["bg"])
        s.menu_btn()
        if s.state == "pick":
            txt("Typing Race", 48, C["text"], (W // 2, 60), "center")
            txt("Pick a difficulty - rivals speed up as you do", 22, C["dim"], (W // 2, 105), "center")
            for i, (n, m) in enumerate(s.LV):
                r = pygame.Rect(70 + i * 300, 150, 270, 150)
                box(r, C["panel"])
                txt(n, 30, C["text"], (r.centerx, r.y + 40), "center")
                txt(f"Rival speed x{m}", 18, C["dim"], (r.centerx, r.y + 78), "center")
                s.button((r.x + 50, r.y + 95, 170, 42), "Race!", lambda i=i: s.start(i))
            txt("Your vehicle upgrades as your speed grows:", 22, C["dim"], (W // 2, 350), "center")
            for i in range(8):
                x = 60 + i * 150
                S.blit(pygame.transform.smoothscale(vehicle(i, C["accent"], s.t), (126, 81)), (x, 395))
                txt(VNAMES[i], 18, C["text"], (x + 63, 490), "center")
                txt(f"{TH[i]}+ WPM", 16, C["dim"], (x + 63, 515), "center")
            return
        for i, ci in enumerate([1, 2, 0, 3, 4]):
            c, y = s.cars[ci], s.TOP + i * s.LANE
            box((0, y, W, s.LANE), C["panel"] if i % 2 else C["bg"], 0)
            for x in range(-int(s.off) % 80 - 80, W, 80):
                pygame.draw.line(S, C["dim"], (x, y + s.LANE - 2), (x + 36, y + s.LANE - 2), 2)
            cx = 90 + c["prog"] * (s.FIN - 70 - 90)
            sc = 1 + .5 * math.sin(math.pi * (1 - c["pop"])) if c["pop"] > 0 else 1.0
            img = vehicle(c["tier"], c["col"], s.t)
            if sc != 1:
                img = pygame.transform.smoothscale(img, (int(140 * sc), int(90 * sc)))
            S.blit(img, (cx - 70 * sc, y + s.LANE - 10 - 76 * sc + (math.sin(s.t * 60) * 2 if ci == 0 and s.wob > 0 else 0)))
            if c["pop"] > 0:
                pygame.draw.circle(S, c["col"], (cx, y + 45), int((1 - c["pop"]) * 90), 3)
                txt("UP!", 22, c["col"], (cx, y + 8 - (1 - c["pop"]) * 10), "center")
            txt(f"{c['name']} - {VNAMES[c['tier']]}", 16, C["text"] if ci == 0 else C["dim"], (10, y + 4))
        for k in range(10):
            pygame.draw.rect(S, (255, 255, 255) if k % 2 else (20, 20, 20), (s.FIN, s.TOP + k * 45, 14, 45))
        box((40, 535, W - 80, 175), C["panel"], 16)
        txt(f"{s.wpm:0.0f} WPM", 24, C["accent"], (W - 60, 545), "topright")
        txt(f"Accuracy {s.ty.acc:0.0f}%", 18, C["dim"], (60, 545))
        text_block(s.ty, pygame.Rect(70, 580, W - 140, 120), 28, 2)
        if s.banner > 0:
            txt(f"UPGRADE!  {VNAMES[s.cars[0]['tier']]}", int(40 + 8 * math.sin(s.t * 12)), C["accent"], (W // 2, 40), "center")
        if s.state == "count":
            txt(str(max(1, math.ceil(s.cd))), 140, C["text"], (W // 2, 300), "center")
        if s.state == "result":
            dim = pygame.Surface((W, H))
            dim.set_alpha(190)
            S.blit(dim, (0, 0))
            r_ = s.res
            box((340, 150, 600, 420), C["panel"], 20)
            txt(f"You finished {('1st', '2nd', '3rd', '4th', '5th')[r_['place'] - 1]}!", 44, C["accent"], (W // 2, 205), "center")
            for i, l in enumerate([f"Speed: {r_['wpm']:0.0f} WPM", f"Accuracy: {r_['acc']:0.0f}%", f"Time: {r_['el']:0.1f}s", f"Final vehicle: {VNAMES[r_['tier']]}"]):
                txt(l, 26, C["text"], (W // 2, 270 + i * 46), "center")
            s.button((370, 480, 260, 56), "Race again", lambda: s.start(s.lv))
            s.button((650, 480, 260, 56), "Change level", lambda: setattr(s, "state", "pick"), False)
