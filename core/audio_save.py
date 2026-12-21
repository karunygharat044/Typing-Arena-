import json, math
from array import array
import pygame
from core.config import SAVE, THEMES


class Sound:
    """Short beeps made in code, so no audio files are needed."""

    def __init__(self):
        self.enabled, self.sounds = True, {}
        try:
            pygame.mixer.init()
            rate, bits, channels = pygame.mixer.get_init()
            if bits != -16:
                return
            for name, pitch, length in (("click", 660, .05), ("error", 180, .09), ("win", 880, .22)):
                count, samples = int(rate * length), array("h")
                for i in range(count):
                    value = 8000 * (1 - i / count) * math.sin(2 * math.pi * pitch * i / rate)
                    samples.extend([int(value)] * channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=samples.tobytes())
        except pygame.error:
            pass

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


def default_profile():
    return {"theme": "Arcade Cabinet", "sound": True, "unlocked": 1, "best": {"test": 0, "race": 0, "zombie": 0}}


def clean_profile(raw):
    """Default profile updated with the valid values found in raw."""
    p = default_profile()
    raw = raw if isinstance(raw, dict) else {}
    best = raw.get("best") if isinstance(raw.get("best"), dict) else {}
    if raw.get("theme") in list(THEMES):
        p["theme"] = raw["theme"]
    if isinstance(raw.get("unlocked"), int):
        p["unlocked"] = max(1, min(5, raw["unlocked"]))
    p["sound"] = raw.get("sound") is not False
    p["best"].update({k: v for k, v in best.items() if k in p["best"] and isinstance(v, (int, float))})
    return p


def load_data():
    """Return {"current": name, "profiles": {name: profile}}. Never crashes."""
    try:
        raw = json.loads(SAVE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("not a save file")
        if "profiles" not in raw:
            raw = {"profiles": {"Player 1": raw}}
        profiles = {n: clean_profile(p) for n, p in raw["profiles"].items()}
        current = raw.get("current")
        if current not in list(profiles):
            current = next(iter(profiles))
        return {"current": current, "profiles": profiles}
    except (OSError, ValueError, AttributeError, StopIteration):
        return {"current": "Player 1", "profiles": {"Player 1": default_profile()}}