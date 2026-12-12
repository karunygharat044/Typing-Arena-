# Typing Arena

A 3-in-1 arcade typing game built with Python and Pygame, organized into modular `core/` and `games/` packages with dynamic window resizing and fullscreen support.

## Game Modes
1. **Typing Test** — Practice words, sentences, or paragraphs across 5 unlockable levels with custom timers, live WPM, accuracy tracking, and a post-run performance graph.
2. **Typing Race** — Race against 4 AI rivals across 4 difficulty tiers. Your vehicle dynamically upgrades from a **Cycle** to a **Rocket Ship** as your WPM increases.
3. **Zombie Fighter** — Endless survival mode where typing words defeats incoming zombies, including multi-word Giants and Boss waves.

## Features
- **Modular Architecture** (`core/` engine & `games/` scenes)
- **Responsive Display** — 16:9 aspect-ratio window resizing and `F11` fullscreen toggle
- **6 Color Themes** — Ocean, Sunset, Forest, Violet, Crimson, and Paper
- **Multi-Player Profiles & Save System** — Local JSON persistence (`~/.typing_arena.json`) for high scores and unlocked levels
- **Procedural Audio** — Built-in synthesized sound effects with no external audio files required

## Project Structure
```text
Typing-Arena-/
├── main.py                  # Entry point, 3D animated menu, settings, and player profiles
├── core/
│   ├── config.py            # Constants, color themes, and theme manager
│   ├── display.py           # Virtual 1280x720 canvas, scaling, fonts, and UI drawing helpers
│   ├── audio_save.py        # Synthesized sound effects and JSON profile persistence
│   ├── typing_engine.py     # Word/sentence generators and WPM/accuracy tracking
│   └── scene.py             # Base scene class and UI button controls
└── games/
    ├── typing_test.py       # Timed Typing Test mode
    ├── typing_race.py       # Typing Race mode and vehicle upgrades
    └── zombie_fighter.py    # Zombie Fighter survival mode
```

## How to Run
1. Install Pygame:
   ```bash
   pip install pygame
   ```
2. Run the game from the root folder:
   ```bash
   python main.py
   ```

## Controls
- **Type** — Match displayed letters/words
- **Backspace** — Fix mistakes (Typing Test mode)
- **Arrow Keys / 1, 2, 3 / Mouse** — Navigate menus
- **F11** — Toggle fullscreen
- **Esc** — Return to main menu
