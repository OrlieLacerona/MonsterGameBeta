import json
import sys
from pathlib import Path
from typing import Any


def _build_upgrade_costs(
    max_ranks: dict[str, int],
    curves: dict[str, tuple[int, int]],
) -> dict[str, tuple[int, ...]]:
    return {
        name: tuple(
            base_cost + rank * rank_growth
            for rank in range(max_ranks[name])
        )
        for name, (base_cost, rank_growth) in curves.items()
    }


def _build_upgrade_pages(
    pages: tuple[tuple[str, tuple[str, ...]], ...],
) -> dict[str, int]:
    return {
        name: page_index
        for page_index, (_, names) in enumerate(pages)
        for name in names
    }


class MetaProgression:
    BROWSER_STORAGE_KEY = "monster-squad-meta-progress-v1"
    BASE_SQUAD_CAPACITY = 2
    MAX_RANKS = {
        "double_speed": 2,
        "squad_capacity": 3,
        "fortune": 15,
        "starting_formation": 3,
        "veteran_recruits": 5,
        "heirloom_abilities": 2,
        "inheritance_slots": 2,
        "extra_summon_choice": 1,
        "tempered_blades": 10,
        "ironblood": 10,
        "swiftwind": 8,
        "keen_senses": 8,
        "battle_tempo": 8,
        "arcane_conduit": 8,
        "cooldown_sigils": 8,
        "ward_runes": 8,
        "healing_grace": 8,
        "essence_cache": 10,
        "salvagers_mark": 10,
        "alchemists_touch": 10,
        "boss_bounty": 10,
        "legacy_tithe": 10,
        "xp_scholar": 10,
        "phoenix_sigil": 1,
        "ascendant_training": 5,
        "arcane_reach": 8,
        "essence_scavenger": 10,
        "boss_bane": 10,
        "legendary_resonance": 8,
        "ancient_blood": 8,
        "mythic_velocity": 8,
        "starfall_pity": 10,
        "hard_mode": 1,
    }
    UPGRADES = {
        "double_speed": "2x and 3x Game Speed",
        "squad_capacity": "Extra Squad Slot",
        "fortune": "Higher Rarity Chance",
        "starting_formation": "Extra Starting Monsters",
        "veteran_recruits": "Extra Starting Levels",
        "heirloom_abilities": "Stronger Starting Abilities",
        "inheritance_slots": "Extra Inheritance Slots",
        "extra_summon_choice": "Extra Summon Choice",
        "tempered_blades": "More Attack Damage",
        "ironblood": "More Maximum Health",
        "swiftwind": "Squad Movement Speed",
        "keen_senses": "Squad Attack Range",
        "battle_tempo": "Faster Basic Attacks",
        "arcane_conduit": "More Ability Damage",
        "cooldown_sigils": "Faster Ability Cooldowns",
        "ward_runes": "Less Incoming Damage",
        "healing_grace": "Stronger Healing",
        "essence_cache": "Extra Starting Essence",
        "salvagers_mark": "More Essence from Choices",
        "alchemists_touch": "More Essence from Conversion",
        "boss_bounty": "More Essence from Bosses",
        "legacy_tithe": "Bonus Legacy Shards",
        "xp_scholar": "More Enemy Experience",
        "phoenix_sigil": "Revive One Monster",
        "ascendant_training": "Epic and Legendary Starting Levels",
        "arcane_reach": "More Ability Range",
        "essence_scavenger": "Essence from Ten Enemy Kills",
        "boss_bane": "Boss Damage Bonus",
        "legendary_resonance": "Legendary Ability Damage",
        "ancient_blood": "Legendary Damage Resistance",
        "mythic_velocity": "Legendary Speed",
        "starfall_pity": "Faster Legendary Pity",
        "hard_mode": "Hard Mode",
    }
    UPGRADE_DESCRIPTIONS = {
        "double_speed": "Rank 1 unlocks 2x speed. Rank 2 adds 3x speed as the next cycle.",
        "squad_capacity": "Adds one permanent squad slot each rank.",
        "fortune": "Greatly improves odds of finding higher monster rarities.",
        "starting_formation": "Begin each run with more Common allies.",
        "veteran_recruits": "New monsters arrive with two extra levels per rank.",
        "heirloom_abilities": "New monsters start with stronger natural abilities.",
        "inheritance_slots": "Adds inherited-ability slots to every monster.",
        "extra_summon_choice": "See one extra monster at every level-up.",
        "tempered_blades": "All squad attacks deal more damage.",
        "ironblood": "All squad monsters gain maximum health.",
        "swiftwind": "Increase squad movement speed.",
        "keen_senses": "Increase squad attack range.",
        "battle_tempo": "Increase squad basic attack speed.",
        "arcane_conduit": "All abilities deal more damage.",
        "cooldown_sigils": "Abilities recover faster.",
        "ward_runes": "Reduce all incoming damage.",
        "healing_grace": "All healing received is stronger.",
        "essence_cache": "Start every run with extra Essence.",
        "salvagers_mark": "Successful level-up choices grant significantly more Essence.",
        "alchemists_touch": "Convert unwanted monsters for substantially more Essence.",
        "boss_bounty": "Boss defeats grant more Essence.",
        "legacy_tithe": "Earn bonus Legacy Shards after each run.",
        "xp_scholar": "Gain more experience from defeated enemies.",
        "phoenix_sigil": "Once per run, revive one fallen squad member.",
        "ascendant_training": "Epic and Legendary recruits start with substantially more levels.",
        "arcane_reach": "Abilities can target enemies from farther away.",
        "essence_scavenger": "Every ten kills grant substantial bonus Essence.",
        "boss_bane": "Bosses take increased damage from all sources.",
        "legendary_resonance": "Legendary monsters deal even more ability damage.",
        "ancient_blood": "Legendary monsters take substantially less damage.",
        "mythic_velocity": "Legendary monsters move and attack faster.",
        "starfall_pity": "Makes Legendary pity arrive much sooner.",
        "hard_mode": "Unlocks hard mode, starting runs near late-game pressure.",
    }
    PAGES = (
        ("FOUNDATIONS", (
            "double_speed",
            "squad_capacity",
            "fortune",
            "starting_formation",
            "veteran_recruits",
            "heirloom_abilities",
            "inheritance_slots",
            "extra_summon_choice",
        )),
        ("SQUAD TRAINING", (
            "tempered_blades",
            "ironblood",
            "swiftwind",
            "keen_senses",
            "battle_tempo",
            "arcane_conduit",
            "cooldown_sigils",
            "ward_runes",
        )),
        ("RUN ECONOMY & SURVIVAL", (
            "healing_grace",
            "essence_cache",
            "salvagers_mark",
            "alchemists_touch",
            "boss_bounty",
            "legacy_tithe",
            "xp_scholar",
            "phoenix_sigil",
        )),
        ("MYTHIC ASCENSION", (
            "ascendant_training",
            "arcane_reach",
            "essence_scavenger",
            "boss_bane",
            "legendary_resonance",
            "ancient_blood",
            "mythic_velocity",
            "starfall_pity",
            "hard_mode",
        )),
    )
    UPGRADE_COST_CURVES = {
        "double_speed": (12, 30),
        "squad_capacity": (5, 4),
        "fortune": (4, 1),
        "starting_formation": (6, 8),
        "veteran_recruits": (3, 2),
        "heirloom_abilities": (10, 12),
        "inheritance_slots": (8, 10),
        "extra_summon_choice": (10, 0),
        "tempered_blades": (3, 1),
        "ironblood": (3, 1),
        "swiftwind": (3, 1),
        "keen_senses": (3, 1),
        "battle_tempo": (4, 1),
        "arcane_conduit": (4, 1),
        "cooldown_sigils": (4, 1),
        "ward_runes": (4, 1),
        "healing_grace": (4, 1),
        "essence_cache": (2, 1),
        "salvagers_mark": (3, 1),
        "alchemists_touch": (3, 1),
        "boss_bounty": (4, 1),
        "legacy_tithe": (4, 1),
        "xp_scholar": (3, 1),
        "phoenix_sigil": (25, 0),
        "ascendant_training": (8, 5),
        "arcane_reach": (7, 3),
        "essence_scavenger": (5, 2),
        "boss_bane": (8, 3),
        "legendary_resonance": (10, 5),
        "ancient_blood": (10, 5),
        "mythic_velocity": (8, 4),
        "starfall_pity": (18, 8),
        "hard_mode": (80, 0),
    }
    UPGRADE_COSTS = _build_upgrade_costs(MAX_RANKS, UPGRADE_COST_CURVES)
    UPGRADE_PAGES = _build_upgrade_pages(PAGES)
    LEGACY_UPGRADE_KEYS = {
        "tempered_blades": "damage",
        "ironblood": "vitality",
        "keen_senses": "reach",
    }

    def __init__(self, save_path: Path | None = None) -> None:
        self.save_path = save_path or Path(__file__).resolve().parents[1] / "meta_progress.json"
        self.legacy_shards = 0
        self.upgrades = {name: 0 for name in self.UPGRADES}
        self.last_failure = ""
        self.last_save_succeeded = True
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
            if storage is None:
                raw_data = self.save_path.read_text(encoding="utf-8")
            else:
                raw_data = storage.getItem(self.BROWSER_STORAGE_KEY)
                if raw_data is None:
                    return
            data = json.loads(raw_data)
        except FileNotFoundError:
            return
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
            print(f"Could not load meta progression from {location}: {error}")
            return

        if not isinstance(data, dict):
            location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
            print(f"Invalid meta progression data in {location}: expected an object.")
            return

        shards = data.get("legacy_shards", 0)
        if isinstance(shards, int) and not isinstance(shards, bool) and shards >= 0:
            self.legacy_shards = shards
        elif "legacy_shards" in data:
            location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
            print(f"Invalid Legacy Shards value in {location}; using 0.")

        saved_upgrades = data.get("upgrades", {})
        if isinstance(saved_upgrades, dict):
            for name in self.UPGRADES:
                legacy_name = self.LEGACY_UPGRADE_KEYS.get(name)
                rank = saved_upgrades.get(
                    name,
                    saved_upgrades.get(legacy_name, 0) if legacy_name else 0,
                )
                if isinstance(rank, int) and not isinstance(rank, bool):
                    self.upgrades[name] = min(self.MAX_RANKS[name], max(0, rank))
                elif name in saved_upgrades:
                    location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
                    print(f"Invalid {name} rank in {location}; using 0.")
        elif "upgrades" in data:
            location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
            print(f"Invalid upgrades value in {location}; using rank 0.")

    def save(self) -> bool:
        data = {
            "legacy_shards": self.legacy_shards,
            "upgrades": self.upgrades,
        }
        storage = self._browser_storage()
        try:
            serialized = json.dumps(data, indent=2)
            if storage is None:
                self.save_path.parent.mkdir(parents=True, exist_ok=True)
                self.save_path.write_text(serialized + "\n", encoding="utf-8")
            else:
                storage.setItem(self.BROWSER_STORAGE_KEY, serialized)
        except OSError as error:
            location = self.save_path if storage is None else self.BROWSER_STORAGE_KEY
            print(f"Could not save meta progression to {location}: {error}")
            self.last_save_succeeded = False
            return False
        self.last_save_succeeded = True
        return True

    def upgrade_cost(self, name: str) -> int | None:
        if name not in self.UPGRADES:
            raise KeyError(f"Unknown meta upgrade: {name}")
        rank = self.upgrades[name]
        if rank >= self.MAX_RANKS[name]:
            return None
        return self.UPGRADE_COSTS[name][rank]

    @property
    def max_squad_capacity(self) -> int:
        return self.BASE_SQUAD_CAPACITY + self.upgrades["squad_capacity"]

    @property
    def double_speed_unlocked(self) -> bool:
        return self.upgrades["double_speed"] > 0

    @property
    def triple_speed_unlocked(self) -> bool:
        return self.upgrades["double_speed"] >= 2

    @property
    def hard_mode_unlocked(self) -> bool:
        return self.upgrades["hard_mode"] > 0

    def purchase_upgrade(self, name: str) -> bool:
        cost = self.upgrade_cost(name)
        if cost is None:
            self.last_failure = "max_rank"
            return False
        if self.legacy_shards < cost:
            self.last_failure = "insufficient_shards"
            return False

        self.legacy_shards -= cost
        self.upgrades[name] += 1
        if not self.save():
            self.legacy_shards += cost
            self.upgrades[name] -= 1
            self.last_failure = "save_failed"
            return False
        self.last_failure = ""
        return True

    def reset_progress(self) -> bool:
        previous_shards = self.legacy_shards
        previous_upgrades = self.upgrades.copy()
        self.legacy_shards = 0
        self.upgrades = {name: 0 for name in self.UPGRADES}
        if not self.save():
            self.legacy_shards = previous_shards
            self.upgrades = previous_upgrades
            self.last_failure = "save_failed"
            return False
        self.last_failure = ""
        return True

    def award_run(
        self,
        elapsed: float,
        bosses_defeated: int,
        level: int,
        bonus_shards: int = 0,
    ) -> int:
        reward = max(
            1,
            int(elapsed // 60)
            + bosses_defeated * 2
            + max(0, level - 1) // 8
            + bonus_shards,
        )
        self.legacy_shards += reward
        self.save()
        return reward
