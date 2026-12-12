import pygame
from core.config import W, GOOD, BAD, C
from core.display import get_surface, font, txt, box, graph
from core.scene import Scene
from core.typing_engine import Typer, make_text, text_block, wrap, clean_custom_text, MIN_CUSTOM_LEN, MAX_CUSTOM_LEN


def read_clipboard():
    """Return the text on the clipboard, or "" if it cannot be read on this computer."""
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        data = pygame.scrap.get(pygame.SCRAP_TEXT)
    except (pygame.error, AttributeError, TypeError):
        return ""
    if not data:
        return ""
    if isinstance(data, bytes):
        data = data.decode("utf-8", errors="ignore")
    return data.replace("\x00", "")


class TypingTest(Scene):
    """Typing Test game with four screens, tracked in s.state:
    "setup"  -> choose text type, level and time
    "custom" -> type or paste your own text (only for the "Custom" text type)
    "play"   -> type the text before the timer runs out
    "result" -> show WPM, accuracy and the speed graph
    (In this file "s" means "self": the current TypingTest object.)
    """
    # Theme colour swatches are shown on every screen except while typing.
    themes = property(lambda s: s.state != "play")
    # GOAL: WPM needed to pass each level (needs 90% accuracy as well).
    # INFO: short description of each level, shown on the setup screen.
    GOAL, INFO = [15, 25, 35, 45, 60], ["Simple lowercase text", "Capitals and full stops", "Longer words", "Numbers appear", "Long, mixed, punctuated text"]
    TEXT_TYPES = ["Words", "Sentences", "Paragraphs", "Custom"]
    CUSTOM = 3  # position of "Custom" in TEXT_TYPES

    def __init__(s, app):
        super().__init__(app)
        # Current choices, stored as button positions:
        # cat = text type, lvl = level (0 = Level 1), time = time option.
        s.sel = {"cat": 0, "lvl": 0, "time": 1}
        s.state = "setup"
        # Custom text: what the player has entered, a message for the player,
        # and whether the current test uses custom text.
        s.custom_text, s.custom_msg, s.is_custom = "", "", False

    def begin(s):
        # Called by the setup screen's start button. Custom text needs the text entry screen first.
        if s.sel["cat"] == s.CUSTOM:
            s.state, s.custom_msg = "custom", ""
        else:
            s.start()

    def start_custom(s):
        # Clean the entered text and start, but only if there is enough of it.
        text = clean_custom_text(s.custom_text)
        if len(text) < MIN_CUSTOM_LEN:
            s.custom_msg = f"Type or paste at least {MIN_CUSTOM_LEN} characters."
            return
        s.custom_text, s.custom_msg = text, ""
        s.start()

    def clear_custom(s):
        s.custom_text, s.custom_msg = "", ""

    def start(s):
        # Turn the chosen buttons into real values: level number and time limit in seconds.
        s.lvl, s.limit = s.sel["lvl"] + 1, (30, 60, 90, 120)[s.sel["time"]]
        # Custom tests use the player's own text. Other tests build text for the chosen level
        # (enough characters to last the whole time limit).
        s.is_custom = s.sel["cat"] == s.CUSTOM
        text = s.custom_text if s.is_custom else make_text(s.sel["cat"], s.lvl, s.limit * 12)
        s.ty = Typer(text)
        # Reset the test:
        # now = time passed, t0 = time of the first key (None until then),
        # pts = (second, WPM) points for the graph, errs = times of mistakes,
        # last = last whole second recorded.
        s.now, s.t0, s.pts, s.errs, s.last, s.state = 0.0, None, [], [], 0, "play"

    def key_custom(s, e):
        # Keys on the custom text screen.
        if e.key == pygame.K_ESCAPE:
            s.state = "setup"
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            s.start_custom()
        elif e.key == pygame.K_BACKSPACE:
            s.custom_text, s.custom_msg = s.custom_text[:-1], ""
        elif e.key == pygame.K_v and e.mod & (pygame.KMOD_CTRL | pygame.KMOD_META):
            # Ctrl+V (Windows) or Cmd+V (Mac): add the clipboard text after what is already typed.
            pasted = read_clipboard()
            if pasted:
                s.custom_text = clean_custom_text(s.custom_text + " " + pasted)
                s.custom_msg = f"Text was cut to {MAX_CUSTOM_LEN} characters." if len(s.custom_text) >= MAX_CUSTOM_LEN else ""
            else:
                s.custom_msg = "Nothing to paste (or paste does not work here). Please type your text."
        elif e.unicode and e.unicode.isprintable() and len(s.custom_text) < MAX_CUSTOM_LEN:
            s.custom_text += e.unicode
            s.custom_msg = ""

    def key(s, e):
        # On the custom text screen, Esc goes back to setup instead of the menu.
        if s.state == "custom":
            return s.key_custom(e)
        # Esc always goes back to the main menu.
        if e.key == pygame.K_ESCAPE:
            return s.app.go_menu()
        # On the setup screen, Enter starts the test.
        if s.state == "setup" and e.key == pygame.K_RETURN:
            s.begin()
        elif s.state == "play":
            if e.key == pygame.K_BACKSPACE:
                s.ty.back()
            # Only react to keys that produce a visible character.
            elif e.unicode and e.unicode.isprintable():
                # The timer starts on the first key pressed.
                if s.t0 is None:
                    s.t0 = s.now
                # type() returns False for a wrong key: remember when it happened
                # (red dot on the graph) and play the error sound.
                if s.ty.type(e.unicode, s.now) is False:
                    s.errs.append(s.now - s.t0)
                    s.app.sound.play("error")
                # All the text is typed: finish early.
                if s.ty.done:
                    s.finish()

    def finish(s):
        # Time used (at least 1 second, at most the time limit) and the final WPM.
        el = max(1.0, min(s.limit, s.now - s.t0))
        w = s.ty.wpm(el)
        s.pts.append((el, w))
        sv = s.app.save
        # Save the result numbers and switch to the result screen.
        s.res, s.state = dict(wpm=w, acc=s.ty.acc, good=s.ty.good, bad=s.ty.keys - s.ty.good, el=el), "result"
        # The level is cleared with enough WPM and at least 90% accuracy.
        # Custom text has no level, so it never clears a level, unlocks one or sets a best score.
        s.cleared = not s.is_custom and w >= s.GOAL[s.lvl - 1] and s.ty.acc >= 90
        if s.cleared:
            # Unlock the next level (the highest level is 5) and play the win sound.
            sv["unlocked"] = max(sv["unlocked"], min(5, s.lvl + 1))
            s.app.sound.play("win")
        if not s.is_custom:
            # Keep the best WPM and write the save file.
            sv["best"]["test"] = max(sv["best"]["test"], round(w))
            s.app.persist()

    def update(s, dt):
        # Runs every frame (dt = seconds since the last frame). Only the play screen needs it.
        if s.state != "play":
            return
        s.now += dt
        if s.t0 is not None:
            el = s.now - s.t0
            # Once per second, add a (second, WPM) point for the graph.
            if int(el) > s.last:
                s.last = int(el)
                s.pts.append((s.last, s.ty.wpm(el)))
            # Time is up.
            if el >= s.limit:
                s.finish()

    def draw(s):
        # Runs every frame: clear the screen, add the menu button,
        # then draw the screen that matches s.state.
        S = get_surface()
        S.fill(C["bg"])
        s.menu_btn()
        if s.state == "setup":
            s.draw_setup()
        elif s.state == "custom":
            s.draw_custom()
        elif s.state == "play":
            s.draw_play()
        else:
            s.draw_result()

    def draw_setup(s):
        # Setup screen: three choices and a start button.
        custom = s.sel["cat"] == s.CUSTOM
        txt("Typing Test", 48, C["text"], (W // 2, 60), "center")
        txt("1. Choose text type", 22, C["dim"], (140, 180))
        s.pick(140, 215, s.TEXT_TYPES, "cat", 190)
        txt("2. Choose level", 22, C["dim"], (140, 290))
        # Levels above the unlocked one are shown as "(locked)".
        s.pick(140, 325, [f"Level {i}" for i in range(1, 6)], "lvl", 130, s.app.save["unlocked"])
        if custom:
            txt("Custom text: the level is ignored and results are not saved.", 18, C["dim"], (140, 380))
        else:
            txt(f"{s.INFO[s.sel['lvl']]}  -  pass: {s.GOAL[s.sel['lvl']]} WPM at 90% accuracy", 18, C["dim"], (140, 380))
        txt("3. Choose time", 22, C["dim"], (140, 430))
        s.pick(140, 465, ["30s", "60s", "90s", "120s"], "time", 130)
        s.button((140, 550, 300, 60), "Enter your text (Enter)" if custom else "Start typing (Enter)", s.begin, size=24)
        txt(f"Best: {s.app.save['best']['test']} WPM", 24, C["accent"], (W - 140, 580), "midright")

    def draw_custom(s):
        # Custom text screen: a text box showing what has been typed or pasted, and three buttons.
        txt("Custom Text", 48, C["text"], (W // 2, 60), "center")
        txt("Type or paste your own text (Ctrl+V or Cmd+V), then press Enter.", 20, C["dim"], (W // 2, 115), "center")
        box((100, 150, W - 200, 300), C["panel"], 16)
        size = 24
        cols = (W - 260) // font(size, True).size("M")[0]
        shown = s.custom_text + "_"
        # Show the last 7 lines, so the part being typed is always visible.
        for n, (a, b) in enumerate(wrap(shown, cols)[-7:]):
            txt(shown[a:b], size, C["text"], (130, 168 + n * 36), mono=True)
        txt(s.custom_msg, 18, BAD, (100, 465))
        txt(f"{len(s.custom_text)} / {MAX_CUSTOM_LEN} characters", 18, C["dim"], (W - 100, 465), "topright")
        s.button((100, 520, 260, 56), "Start typing (Enter)", s.start_custom)
        s.button((380, 520, 200, 56), "Clear", s.clear_custom, False)
        s.button((600, 520, 200, 56), "Back", lambda: setattr(s, "state", "setup"), False)

    def draw_play(s):
        # Play screen: time left, live WPM and accuracy, then the text.
        el = 0 if s.t0 is None else s.now - s.t0
        left = max(0, s.limit - el)
        for i, (lab, val) in enumerate([("TIME", f"{left:0.0f}s"), ("WPM", f"{s.ty.wpm(el):0.0f}"), ("ACCURACY", f"{s.ty.acc:0.0f}%")]):
            r = pygame.Rect(240 + i * 290, 70, 260, 100)
            box(r, C["panel"])
            txt(lab, 16, C["dim"], (r.centerx, r.y + 18), "center")
            txt(val, 46, C["accent"], (r.centerx, r.y + 62), "center")
        # Time bar: an empty track with a filled part that shrinks as time runs out.
        box((140, 200, W - 280, 8), C["panel"], 4)
        box((140, 200, (W - 280) * left / s.limit, 8), C["accent"], 4)
        # The text box (green = correct, red = wrong).
        box((100, 240, W - 200, 250), C["panel"], 16)
        text_block(s.ty, pygame.Rect(130, 270, W - 260, 200), 32)
        txt("Green = correct, red = wrong. Backspace fixes mistakes. Timer starts on your first key." if s.t0 is None else "Esc = quit to menu", 18, C["dim"], (W // 2, 540), "center")

    def draw_result(s):
        # Result screen: pass or fail message, four stat cards, graph, buttons.
        r_, ok = s.res, s.cleared
        if s.is_custom:
            txt("Custom text finished!", 46, C["accent"], (W // 2, 80), "center")
            txt("Custom text has no level goal and the result is not saved.", 20, C["dim"], (W // 2, 125), "center")
        else:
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
        # "Next level" only appears after clearing a level below 5.
        if ok and s.lvl < 5:
            s.button((590, 610, 220, 56), "Next level", lambda: (s.sel.__setitem__("lvl", s.lvl), s.start()))
