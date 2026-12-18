# The Whispering Museum

**A 2D mystery action-adventure game built with Python and Pygame.**

![The Whispering Museum — title artwork](assets/museum/approved_menu.jpg)

Enter a mysterious museum, recover the three fragments of the Heart of Eternity, defeat the Keeper, and escape. Each chapter introduces a different style of play, from stealth and puzzles to timed traversal and side-scrolling action.

## Features

- Three playable agents: Elara, Vera and Raven, each with a distinct ability and playstyle.
- Three difficulty modes: Explorer, Adventurer and Nightmare.
- Top-down exploration, stealth, ranged and melee combat, and interactive puzzles.
- Timed mechanisms, moving bridges and pendulums.
- Side-scrolling platforming and a three-phase final boss.
- Directional sprite animation, atmospheric audio, journal, minimap and chapter checkpoints.

## Chapters

| Chapter | Experience |
| --- | --- |
| The Gallery of Secrets | Avoid guards and security cameras, discover curator notes, use Whisper Vision and solve the archive lock. |
| The Hall of Time | Activate three stations, cross extending bridges and evade pendulums before the overload timer expires. |
| The Forbidden Collection | Traverse platforms and laser wards, collect relic keys, activate seals and defeat the Keeper. |

## Quick start

Requires Python 3.10 or later and a graphical desktop environment. The project uses pygame-ce (imported as `pygame`).

```bash
git clone https://github.com/Zaineb-Gharib/the-whispering-museum.git
cd the-whispering-museum
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

## Controls

| Input | Action |
| --- | --- |
| WASD / arrow keys | Move |
| Hold C | Sneak |
| Mouse / left click | Aim / shoot |
| Space | Melee in chapters I–II; jump in chapter III |
| X | Melee in chapter III |
| Q | Agent ability |
| Shift | Dodge |
| V | Whisper Vision (hold V + E at chapter III seals) |
| E / F | Interact |
| J / M / H | Journal / minimap / help |
| P / Esc | Pause |
| Enter / Space | Continue a scene |

## Architecture

The game separates chapter-specific systems from its main runtime, shared rules, puzzles and narrative scenes. It uses a real-time game loop, game-state transitions, grid-based A* navigation, collision checks and delta-time physics.

| Module | Responsibility |
| --- | --- |
| `main.py` | Entry point, game state, rendering, resources, audio, input, combat and enemy navigation |
| `levels.py` | Agent configuration, world layouts and seeded level generation |
| `rules.py` | Shared gameplay rules, difficulty, detection, Whisper Vision and animation helpers |
| `puzzles.py` | Sliding-tile and symbol puzzles |
| `chapter2.py` | Stations, bridges, pendulums and timed escape |
| `chapter3.py` | Platform physics, guardians, final boss and rendering |
| `scenes.py` | Narrative, defeat, revival and victory scenes |
| `immersion.py` | Dialogue, music lookup and environmental effects |
| `assets/` | Game artwork, sprites and audio |

Local progress is stored in `museum_final_checkpoint.json` and is excluded from version control.

## Tests

Run the lightweight gameplay-rule and puzzle tests with:

```bash
python -m unittest discover -s tests -v
```

These tests cover isolated logic, not a complete graphical playthrough.

## Credits

Project by Zineb Gharib. Project artwork, backgrounds, sprites and sound effects were created with AI assistance. Music by Kevin MacLeod, licensed under CC BY 4.0. See [Third-party notices](THIRD_PARTY_NOTICES.md) for track credits and asset licensing information.

No blanket open-source license is asserted for the game or its artwork.
