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


# Limits for the "Custom" text option of the Typing Test.
MIN_CUSTOM_LEN = 20
MAX_CUSTOM_LEN = 500

# Fancy characters (often found in pasted text) and the plain keyboard ones that replace them.
_CHAR_FIXES = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
               "\u2013": "-", "\u2014": "-", "\u2026": "..."}


def clean_custom_text(raw):
    """Make text typed or pasted by the player ready for the typing test.

- newlines, tabs and repeated spaces become single spaces
- fancy quotes and dashes become plain keyboard characters
- characters that cannot be typed on a normal keyboard are removed
- the result is cut to MAX_CUSTOM_LEN characters
    """
    text = " ".join(str(raw).split())
    for fancy, plain in _CHAR_FIXES.items():
        text = text.replace(fancy, plain)
    text = "".join(c for c in text if c.isascii() and c.isprintable())
    text = " ".join(text.split())
    return text[:MAX_CUSTOM_LEN].rstrip()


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


class Typer:
    def __init__(s, text, strict=False):
        s.text = text
        s.strict = strict
        s.i = 0
        s.ok = [None] * len(text)
        s.keys = 0
        s.good = 0
        s.first = None
        s.recent = deque()

    @property
    def t(s):
        return s.text

    @property
    def pos(s):
        return s.i

    @property
    def done(s):
        return s.i >= len(s.text)

    @property
    def acc(s):
        return 100.0 if not s.keys else s.good / s.keys * 100

    def wpm(s, el):
        return 0.0 if el < 0.5 else (s.good / 5) / (el / 60)

    def live_wpm(s, now):
        while s.recent and now - s.recent[0] > 4:
            s.recent.popleft()
        return len(s.recent) / 5 * 15

    def rolling(s, now):
        return s.live_wpm(now)

    def type(s, ch, now=0.0):
        if s.done:
            return None
        if s.first is None:
            s.first = now
        s.keys += 1
        right = ch == s.text[s.i]
        if right:
            s.ok[s.i] = True
            s.i += 1
            s.good += 1
            s.recent.append(now)
        elif not s.strict:
            s.ok[s.i] = False
            s.i += 1
        return right

    def back(s):
        if s.i > 0:
            s.i -= 1
            s.ok[s.i] = None


def wrap(text, cols):
    lines, i, n = [], 0, len(text)
    while i < n:
        j = min(n, i + cols)
        if j < n:
            sp = text.rfind(" ", i, j + 1)
            if sp > i:
                j = sp + 1
        lines.append((i, j))
        i = j
    return lines


def text_block(ty, rect, size=32, max_lines=None):
    S = get_surface()
    f = font(size, True)
    cw, lh = f.size("M")[0], f.get_linesize() + 6
    cols = max(10, rect.w // cw)
    vis = max(1, rect.h // lh)
    if max_lines is not None:
        vis = min(vis, max_lines)
    lines = wrap(ty.text, cols)
    cur = next((k for k, (a, b) in enumerate(lines) if a <= ty.i < b), max(0, len(lines) - 1))
    top = max(0, min(cur - vis // 2, len(lines) - vis))
    for row, (a, b) in enumerate(lines[top:top + vis]):
        y = rect.y + row * lh
        for k in range(a, b):
            x = rect.x + (k - a) * cw
            if k == ty.i:
                pygame.draw.rect(S, C["accent"], (x, y + lh - 7, cw, 3))
            col = C["dim"] if ty.ok[k] is None else (GOOD if ty.ok[k] else BAD)
            S.blit(f.render(ty.text[k], True, col), (x, y))
