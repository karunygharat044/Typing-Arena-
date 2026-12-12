import random
from collections import deque
import pygame
from core.config import GOOD, BAD, C
from core.display import get_surface, font, txt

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
        if cat == 0:
            p = " ".join(random.choice(pool) for _ in range(10))
        elif cat == 1:
            p = " ".join(random.sample(SENT, 3))
        else:
            p = random.choice(PARA)
        if lvl == 1:
            p = "".join(c for c in p.lower() if c not in ".,;:!?\"'")
        ws = p.split()
        for i in range(len(ws)):
            if cat == 0 and random.random() < (0, .15, .3, .35, .4)[lvl - 1]:
                ws[i] = ws[i].capitalize()
            if lvl >= 4 and i % 7 == 6:
                ws[i] = str(random.randint(10, 9999))
            if lvl == 5 and i % 5 == 3:
                ws[i] += random.choice(",.;:!?")
        out.append(" ".join(ws))
        n += len(out[-1]) + 1
    return " ".join(out)


def wrap(t, cols):
    out, i = [], 0
    while i < len(t):
        j = min(i + cols, len(t))
        if j < len(t) and t[j] != " ":
            k = t.rfind(" ", i, j)
            if k > i:
                j = k + 1
        out.append((i, j))
        i = j
    return out


def text_block(ty, r, size=30, rows=3):
    S = get_surface()
    f = font(size, True)
    cw = f.size("M")[0]
    ls = wrap(ty.t, r.w // cw)
    cur = next((i for i, (a, b) in enumerate(ls) if ty.pos < b), len(ls) - 1)
    top = max(0, min(cur - 1, len(ls) - rows))
    for n, (a, b) in enumerate(ls[top:top + rows]):
        y = r.y + n * int(size * 1.55)
        for k in range(a, b):
            x, st = r.x + (k - a) * cw, ty.st[k]
            col = GOOD if st == 1 else BAD if st == 2 else (C["text"] if k <= ty.pos else C["dim"])
            if st == 2 and ty.t[k] == " ":
                pygame.draw.rect(S, BAD, (x, y + 2, cw, int(size * 1.2)))
            if k == ty.pos:
                pygame.draw.rect(S, C["accent"], (x, y + int(size * 1.15), cw, 3))
            if ty.t[k] != " ":
                txt(ty.t[k], size, col, (x, y), mono=True)


class Typer:
    """Tracks typed text. strict=True: a wrong key does not advance (race); otherwise it is marked red and passed."""
    def __init__(s, text, strict=False):
        s.t, s.strict, s.pos, s.st, s.keys, s.good, s.first, s.stamps = text, strict, 0, [0] * len(text), 0, 0, None, deque()

    done = property(lambda s: s.pos >= len(s.t))
    acc = property(lambda s: 100.0 * s.good / s.keys if s.keys else 100.0)

    def type(s, ch, now):
        if s.done:
            return None
        if s.first is None:
            s.first = now
        ok = ch == s.t[s.pos]
        s.keys += 1
        s.good += ok
        s.st[s.pos] = 1 if ok else 2
        if ok or not s.strict:
            s.pos += 1
        if ok:
            s.stamps.append(now)
        return ok

    def back(s):
        if s.pos and not s.strict:
            s.pos -= 1
            s.st[s.pos] = 0

    def wpm(s, el):
        return s.st.count(1) / 5 / (el / 60) if el >= 1 else 0.0

    def rolling(s, now, win=5.0):
        while s.stamps and s.stamps[0] < now - win:
            s.stamps.popleft()
        return len(s.stamps) / 5 * 60 / max(1.5, min(win, now - (s.first or now)))