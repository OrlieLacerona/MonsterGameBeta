import json
import sys
from pathlib import Path
from typing import Any

class Encyclopedia:
    BROWSER_STORAGE_KEY = "monster-squad-encyclopedia-v1"
    ENEMY_REQUIREMENTS = {
        "STANDARD": 10,
        "ELITE": 5,
        "SWIFT": 5,
        "BRUTE": 5,
        "RANGER": 5,
        "HUNTER": 5,
        "ANCHOR": 5,
        "COLOSSUS": 3,
        "RAVAGER": 1,
        "WARDEN": 1,
        "TYRANT": 1,
    }
    ENEMY_ENTRIES = {
        "STANDARD": (
            "Strider",
            "Normal enemy. Moves toward the nearest monster and attacks on contact.",
        ),
        "ELITE": (
            "Crowned Elite",
            "Gold enemy with above-average health and damage.",
        ),
        "SWIFT": (
            "Skirmisher",
            "Fast cyan enemy. Moves and pursues monsters more quickly.",
        ),
        "BRUTE": (
            "Bulwark",
            "Slow orange enemy with very high health and damage.",
        ),
        "RANGER": (
            "Hexcaster",
            "Purple enemy that curses nearby monsters, preventing them from being dragged for a while.",
        ),
        "HUNTER": (
            "Chain Hunter",
            "Orange enemy. Marks one nearby or dragged monster, slows it, deals damage, and pulls it a short distance.",
        ),
        "ANCHOR": (
            "Control Anchor",
            "Green enemy with very high stun, root, and pull resistance.",
        ),
        "COLOSSUS": (
            "Dread Colossus",
            "Slow, very large enemy with extremely high health and damage. Stun and damage-over-time effects are heavily reduced.",
        ),
        "RAVAGER": (
            "Rift Ravager",
            "Red boss. Temporarily enters Hunt mode, accelerating pursuit.",
        ),
        "WARDEN": (
            "Iron Warden",
            "A blue boss that uses close-range shock pulses against nearby monsters.",
        ),
        "TYRANT": (
            "Doom Tyrant",
            "A purple boss that uses larger battlefield-damage pulses.",
        ),
    }

    def __init__(self, save_path: Path | None = None) -> None:
        self.save_path = save_path or (
            Path(__file__).resolve().parents[1] / "encyclopedia_progress.json"
        )
        self.enemy_kills: dict[str, int] = {
            name: 0 for name in self.ENEMY_REQUIREMENTS
        }
        self.load()

    @staticmethod
    def _browser_storage() -> Any | None:
        if sys.platform != "emscripten":
            return None
        import platform

        return platform.window.localStorage

    def load(self) -> None:
        storage = self._browser_storage()
        try:
            raw_data = (
                self.save_path.read_text(encoding="utf-8")
                if storage is None
                else storage.getItem(self.BROWSER_STORAGE_KEY)
            )
            if raw_data is None:
                return
            data = json.loads(raw_data)
        except FileNotFoundError:
            return
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
            print(f"Could not load encyclopedia progress from {location}: {error}")
            return
        if not isinstance(data, dict):
            return

        saved_kills = data.get("enemy_kills", {})
        if isinstance(saved_kills, dict):
            for name in self.ENEMY_REQUIREMENTS:
                kills = saved_kills.get(name, 0)
                if isinstance(kills, int) and not isinstance(kills, bool):
                    self.enemy_kills[name] = max(0, kills)

    def save(self) -> bool:
        data = {
            "enemy_kills": self.enemy_kills,
        }
        storage = self._browser_storage()
        try:
            serialized = json.dumps(data, indent=2)
            if storage is None:
                self.save_path.parent.mkdir(parents=True, exist_ok=True)
                self.save_path.write_text(serialized + "\n", encoding="utf-8")
            else:
                storage.setItem(self.BROWSER_STORAGE_KEY, serialized)
            return True
        except OSError as error:
            print(f"Could not save encyclopedia progress: {error}")
            return False

    def reset(self) -> bool:
        self.enemy_kills = {
            name: 0 for name in self.ENEMY_REQUIREMENTS
        }
        return self.save()


    def record_enemy_kill(self, enemy: Any) -> bool:
        if getattr(enemy, "boss", False):
            key = getattr(enemy, "boss_role", "RAVAGER")
        else:
            key = getattr(enemy, "variant", "STANDARD")
        if key not in self.ENEMY_REQUIREMENTS:
            key = "STANDARD"
        self.enemy_kills[key] += 1
        return self.save()

    def is_enemy_unlocked(self, key: str) -> bool:
        return (
            self.enemy_kills.get(key, 0)
            >= self.ENEMY_REQUIREMENTS[key]
        )

    def enemy_progress(self, key: str) -> tuple[int, int]:
        required = self.ENEMY_REQUIREMENTS[key]
        return min(required, self.enemy_kills.get(key, 0)), required
