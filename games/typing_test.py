import pygame
from core.config import W, GOOD, BAD, C
from core.display import get_surface, txt, box, graph
from core.scene import Scene
from core.typing_engine import Typer, make_text, text_block


class TypingTest(Scene):
    themes = property(lambda s: s.state != "play")
    GOAL, INFO = [15, 25, 35, 45, 60], ["Simple lowercase text", "Capitals and full stops", "Longer words", "Numbers appear", "Long, mixed, punctuated text"]

    def __init__(s, app):
        super().__init__(app)
        s.sel = {"cat": 0, "lvl": 0, "time": 1}
        s.state = "setup"

    def start(s):
        s.lvl, s.limit = s.sel["lvl"] + 1, (30, 60, 90, 120)[s.sel["time"]]
        s.ty = Typer(make_text(s.sel["cat"], s.lvl, s.limit * 12))
        s.now, s.t0, s.pts, s.errs, s.last, s.state = 0.0, None, [], [], 0, "play"

    def key(s, e):
        if e.key == pygame.K_ESCAPE:
            return s.app.go_menu()
        if s.state == "setup" and e.key == pygame.K_RETURN:
            s.start()
        elif s.state == "play":
            if e.key == pygame.K_BACKSPACE:
                s.ty.back()
            elif e.unicode and e.unicode.isprintable():
                if s.t0 is None:
                    s.t0 = s.now
                if s.ty.type(e.unicode, s.now) is False:
                    s.errs.append(s.now - s.t0)
                    s.app.sound.play("error")
                if s.ty.done:
                    s.finish()

    def finish(s):
        el = max(1.0, min(s.limit, s.now - s.t0))
        w = s.ty.wpm(el)
        s.pts.append((el, w))
        sv = s.app.save
        s.res, s.state = dict(wpm=w, acc=s.ty.acc, good=s.ty.good, bad=s.ty.keys - s.ty.good, el=el), "result"
        s.cleared = w >= s.GOAL[s.lvl - 1] and s.ty.acc >= 90
        if s.cleared:
            sv["unlocked"] = max(sv["unlocked"], min(5, s.lvl + 1))
            s.app.sound.play("win")
        sv["best"]["test"] = max(sv["best"]["test"], round(w))
        s.app.persist()

    def update(s, dt):
        if s.state != "play":
            return
        s.now += dt
        if s.t0 is not None:
            el = s.now - s.t0
            if int(el) > s.last:
                s.last = int(el)
                s.pts.append((s.last, s.ty.wpm(el)))
            if el >= s.limit:
                s.finish()

    def draw(s):
        S = get_surface()
        S.fill(C["bg"])
        s.menu_btn()
        if s.state == "setup":
            txt("Typing Test", 48, C["text"], (W // 2, 60), "center")
            txt("1. Choose text type", 22, C["dim"], (140, 180))
            s.pick(140, 215, ["Words", "Sentences", "Paragraphs"], "cat", 190)
            txt("2. Choose level", 22, C["dim"], (140, 290))
            s.pick(140, 325, [f"Level {i}" for i in range(1, 6)], "lvl", 130, s.app.save["unlocked"])
            txt(f"{s.INFO[s.sel['lvl']]}  -  pass: {s.GOAL[s.sel['lvl']]} WPM at 90% accuracy", 18, C["dim"], (140, 380))
            txt("3. Choose time", 22, C["dim"], (140, 430))
            s.pick(140, 465, ["30s", "60s", "90s", "120s"], "time", 130)
            s.button((140, 550, 300, 60), "Start typing (Enter)", s.start, size=24)
            txt(f"Best: {s.app.save['best']['test']} WPM", 24, C["accent"], (W - 140, 580), "midright")
        elif s.state == "play":
            el = 0 if s.t0 is None else s.now - s.t0
            left = max(0, s.limit - el)
            for i, (lab, val) in enumerate([("TIME", f"{left:0.0f}s"), ("WPM", f"{s.ty.wpm(el):0.0f}"), ("ACCURACY", f"{s.ty.acc:0.0f}%")]):
                r = pygame.Rect(240 + i * 290, 70, 260, 100)
                box(r, C["panel"])
                txt(lab, 16, C["dim"], (r.centerx, r.y + 18), "center")
                txt(val, 46, C["accent"], (r.centerx, r.y + 62), "center")
            box((140, 200, W - 280, 8), C["panel"], 4)
            box((140, 200, (W - 280) * left / s.limit, 8), C["accent"], 4)
            box((100, 240, W - 200, 250), C["panel"], 16)
            text_block(s.ty, pygame.Rect(130, 270, W - 260, 200), 32)
            txt("Green = correct, red = wrong. Backspace fixes mistakes. Timer starts on your first key." if s.t0 is None else "Esc = quit to menu", 18, C["dim"], (W // 2, 540), "center")
        else:
            r_, ok = s.res, s.cleared
            txt("Level cleared!" if ok else "Keep practising!", 46, GOOD if ok else C["accent"], (W // 2, 80), "center")
            txt(f"Goal: {s.GOAL[s.lvl - 1]} WPM at 90% accuracy", 20, C["dim"], (W // 2, 125), "center")
            for i, (lab, val) in enumerate([("WPM", f"{r_['wpm']:0.0f}"), ("ACCURACY", f"{r_['acc']:0.0f}%"), ("CORRECT CHARS", r_["good"]), ("ERRORS", r_["bad"])]):
                c = pygame.Rect(90 + i * 285, 160, 260, 90)
                box(c, C["panel"])
                txt(lab, 15, C["dim"], (c.centerx, c.y + 18), "center")
                txt(val, 40, C["accent"], (c.centerx, c.y + 56), "center")
            graph(pygame.Rect(90, 270, W - 180, 300), s.pts, s.errs, max(1, r_["el"]))
            txt("red dots = mistakes", 15, BAD, (W - 110, 285), "topright")
            s.button((90, 610, 220, 56), "Try again", s.start)
            s.button((340, 610, 220, 56), "Setup", lambda: setattr(s, "state", "setup"), False)
            if ok and s.lvl < 5:
                s.button((590, 610, 220, 56), "Next level", lambda: (s.sel.__setitem__("lvl", s.lvl), s.start()))