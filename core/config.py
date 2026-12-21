from pathlib import Path

W, H, FPS = 1280, 720, 60
SAVE = Path.home() / ".typing_arena.json"
GOOD, BAD = (34, 197, 94), (239, 68, 68)
THEMES = {  # bg, panel, accent, text, dim
    "Arcade Cabinet": ((26, 28, 44), (41, 54, 111), (255, 205, 117), (244, 244, 244), (148, 176, 194)),
    "Game Boy": ((15, 56, 15), (48, 98, 48), (155, 188, 15), (224, 248, 208), (178, 210, 96)),
    "Sunset Cart": ((45, 27, 61), (93, 39, 93), (239, 125, 87), (255, 241, 232), (200, 170, 190)),
    "Forest Cart": ((18, 42, 34), (30, 70, 58), (167, 240, 112), (233, 250, 232), (130, 175, 150)),
    "Pocket Paper": ((244, 239, 220), (255, 252, 240), (177, 62, 83), (26, 28, 44), (86, 108, 134)),
    "Candy Cart": ((253, 232, 240), (255, 247, 250), (214, 63, 138), (60, 20, 50), (140, 90, 120)),
}
C = {}  # current theme colours


def set_theme(n):
    C.update(zip(("bg", "panel", "accent", "text", "dim"), THEMES[n]))
    C["name"] = n