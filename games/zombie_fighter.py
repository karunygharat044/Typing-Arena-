import math, random
from collections import deque
import pygame
from core.config import W, H, GOOD, BAD, C
from core.display import get_surface, font, txt, box
from core.scene import Scene
from core.typing_engine import WORDS


def figure(x, y, t, d=1, sc=1.0, atk=0.0, kind=0, zombie=False):
    S = get_surface()
    if zombie:
        col = (110, 190, 110)
    else:
        col = C["text"]

    w = max(2, int(4 * sc))

    def draw_line(start, end):
        pygame.draw.line(S, col, start, end, w)

    sw = math.sin(t) * 12 * sc
    if atk > 0:
        ext = math.sin(math.pi * atk)
    else:
        ext = 0

    hip = (x, y - 30 * sc)
    sh = (x + d * 2 * sc, hip[1] - 28 * sc)
    f1 = (x + d * sw, y)
    f2 = (x - d * sw, y)

    if kind == 1 and ext:
        f1 = (x + d * (10 + 34 * ext) * sc, y - 16 * sc * ext)

    draw_line(hip, f1)
    draw_line(hip, f2)
    draw_line(hip, sh)

    if zombie:
        a = (sh[0] + d * 26 * sc, sh[1] + (4 + ext * 12 + math.sin(t * 2) * 3) * sc)
        b = (sh[0] + d * 22 * sc, sh[1] + (10 + ext * 10) * sc)
    else:
        a = (sh[0] + d * (10 + (32 * ext if kind == 0 else 0)) * sc, sh[1] + (14 - 10 * ext) * sc)
        b = (sh[0] - d * 10 * sc, sh[1] + 14 * sc + math.sin(t + 3) * 4 * sc)

    draw_line(sh, a)
    draw_line(sh, b)

    hc = (sh[0] + d * 3 * sc, sh[1] - 11 * sc)
    pygame.draw.circle(S, col, hc, int(10 * sc))

    if zombie:
        eye_position = (hc[0] - d * 4 * sc, hc[1] - 2 * sc)
        pygame.draw.circle(S, (200, 30, 30), eye_position, max(2, int(2.5 * sc)))


class Zombies(Scene):
    themes, GY, PX = False, 600, 230

    def __init__(s, app):
        super().__init__(app)
        s.state, s.t = "intro", 0.0
        s.reset()

    def reset(s):
        s.z, s.blood, s.hp, s.score, s.kills, s.combo, s.time, s.spawn, s.target, s.atk, s.kind, s.flash, s.keys, s.good, s.stamps = (
            [], [], 100.0, 0, 0, 0, 0.0, 1.0, None, 0.0, 0, 0.0, 0, 0, deque()
        )

    def begin(s):
        s.reset()
        s.state = "play"

    def word(s, lo, hi):
        used = {z["words"][z["wi"]][0] for z in s.z}
        pool = [w for w in WORDS if lo <= len(w) <= hi]
        for _ in range(30):
            w = random.choice(pool)
            if w[0] not in used:
                return w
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
        for _ in range(n):
            a = random.uniform(-math.pi, 0)
            v = random.uniform(80, 380) * big
            s.blood.append([x, y, math.cos(a) * v, math.sin(a) * v, random.uniform(.8, 1.6), random.randint(2, 5)])

    def hurt(s, d):
        s.hp -= d
        s.flash, s.combo = .35, 0
        if s.hp <= 0 and s.state == "play":
            s.state = "over"
            b = s.app.save["best"]
            s.new_best = s.score > b["zombie"]
            b["zombie"] = max(b["zombie"], s.score)
            s.app.persist()

    def key(s, e):
        if e.key == pygame.K_ESCAPE:
            return s.app.go_menu()
        if s.state == "intro" and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            return s.begin()
        if s.state == "over" and e.key == pygame.K_RETURN:
            return s.begin()
        if s.state != "play" or not (e.unicode and e.unicode.isprintable()):
            return
        c = e.unicode
        s.keys += 1
        z = s.target if s.target in s.z else None
        s.target = z
        if z is None:
            cand = [q for q in s.z if q["words"][q["wi"]][0] == c]
            z = min(cand, key=lambda q: q["x"]) if cand else None
        elif z["words"][z["wi"]][z["i"]] != c:
            z = None
        if z is None:
            if s.target:
                s.target["i"] = 0
            s.target = None
            s.hurt(5)
            s.app.sound.play("error")
            if s.z:
                n = min(s.z, key=lambda q: q["x"])
                n["sw"] = 1.0
                n["x"] = max(s.PX + 60, n["x"] - 30)
            return
        s.target, s.good = z, s.good + 1
        s.stamps.append(s.time)
        z["i"] += 1
        s.atk, s.kind = 1.0, 1 - s.kind
        s.blood_at(z["x"], s.GY - 60 * z["sc"], 3)
        if z["i"] >= len(z["words"][z["wi"]]):
            z["wi"], z["i"], z["hp"], s.target = z["wi"] + 1, 0, z["hp"] - 1, None
            if z["hp"] <= 0:
                s.z.remove(z)
                s.kills += 1
                s.combo += 1
                s.score += 10 * z["mx"] * (1 + s.combo // 5)
                s.blood_at(z["x"], s.GY - 50 * z["sc"], 70 if z["mx"] > 1 else 40, 1.4)
            else:
                z["x"] += 45
                s.blood_at(z["x"], s.GY - 60 * z["sc"], 18, 1.2)

    def update(s, dt):
        s.t += dt
        s.flash, s.atk = max(0, s.flash - dt), max(0, s.atk - dt * 5)
        for b in s.blood:
            b[4] -= dt
            if b[1] < s.GY:
                b[3] += 900 * dt
                b[0] += b[2] * dt
                b[1] = min(s.GY, b[1] + b[3] * dt)
        s.blood = [b for b in s.blood if b[4] > 0]
        if s.state != "play":
            return
        s.time += dt
        s.spawn -= dt
        if s.spawn <= 0:
            s.do_spawn()
            s.spawn = max(.9, 2.8 - s.time * .025)
        for z in s.z:
            z["sw"] = max(0, z["sw"] - dt * 3)
            if z["x"] > s.PX + 55 * z["sc"]:
                z["x"] -= z["spd"] * dt
            else:
                z["cd"] -= dt
                if z["cd"] <= 0:
                    z["cd"] = 1.0
                    z["sw"] = 1.0
                    s.hurt(15 if z["sc"] > 1 else 8)

    def draw(s):
        S = get_surface()
        S.fill((14, 12, 28))
        GY = s.GY
        pygame.draw.circle(S, (230, 230, 210), (1050, 110), 40)
        for i in range(40):
            pygame.draw.circle(S, (150, 150, 180), ((i * 337) % W, (i * 91) % 300), 1)
        pygame.draw.rect(S, (30, 38, 30), (0, GY, W, H - GY))
        for z in s.z:
            figure(z["x"], GY, s.t * 6 + z["ph"], -1, z["sc"], 1 - z["sw"] if z["sw"] > 0 else 0, 0, True)
            w = z["words"][z["wi"]]
            f = font(24, True)
            wd = f.size(w)[0]
            r = pygame.Rect(z["x"] - wd / 2 - 10, GY - 120 * z["sc"] - 20, wd + 20, 34)
            box(r, (20, 20, 30))
            box(r, C["accent"] if z is s.target else (90, 90, 110), 8, 2)
            txt(w[:z["i"]], 24, GOOD, (r.x + 10, r.y + 4), mono=True)
            txt(w[z["i"]:], 24, (240, 240, 245), (r.x + 10 + f.size(w[:z["i"]])[0], r.y + 4), mono=True)
            for k in range(z["hp"]):
                pygame.draw.rect(S, BAD, (r.x + k * 14, r.y - 10, 11, 6))
        figure(s.PX, GY, s.t * 6 if s.state == "over" else s.t * 2, 1, 1.0, 1 - s.atk if s.atk > 0 else 0, s.kind)
        for b in s.blood:
            pygame.draw.circle(S, (170, 20, 25), (b[0], b[1]), b[5])
        if s.flash > 0:
            fl = pygame.Surface((W, H))
            fl.fill((200, 0, 0))
            fl.set_alpha(int(150 * s.flash / .35))
            S.blit(fl, (0, 0))
        el = max(1.0, min(8.0, s.time))
        while s.stamps and s.stamps[0] < s.time - 8:
            s.stamps.popleft()
        box((30, 20, 300, 24), (50, 20, 25), 8)
        box((30, 20, 300 * max(0, s.hp) / 100, 24), BAD, 8)
        txt("HEALTH", 16, (255, 255, 255), (40, 23))
        txt(f"Score {s.score}", 28, (255, 255, 255), (360, 16))
        txt(f"Kills {s.kills}   Combo x{s.combo}   {len(s.stamps) / 5 * 60 / el:0.0f} WPM", 20, (200, 200, 220), (360, 52))
        s.menu_btn_zombie()
        if s.state in ("intro", "over"):
            dim = pygame.Surface((W, H))
            dim.set_alpha(170)
            S.blit(dim, (0, 0))
            box((340, 170, 600, 360), C["panel"], 20)
            over = s.state == "over"
            txt("YOU DIED" if over else "Zombie Fighter", 52, BAD if over else C["accent"], (W // 2, 225), "center")
            lines = (
                [f"Score {s.score}   Kills {s.kills}", f"Accuracy {100 * s.good / s.keys if s.keys else 100:0.0f}%", "NEW HIGH SCORE!" if s.new_best else f"High score {s.app.save['best']['zombie']}"]
                if over else
                ["Type the word above a zombie to smash it.", "A wrong key hurts you. Giants carry several words.", "How long can you survive?"]
            )
            for i, l in enumerate(lines):
                txt(l, 22, C["text"], (W // 2, 290 + i * 38), "center")
            s.button((W // 2 - 150, 430, 300, 58), "Fight again (Enter)" if over else "Start fighting (Enter)", s.begin, size=24)

    def menu_btn_zombie(s):
        s.button((30, 56, 120, 36), "< Menu", s.app.go_menu, False, 16)