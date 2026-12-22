import random

from data.definitions import MONSTER_DEFINITIONS, RARITIES, monster_display_name


class SummoningSystem:
    RARITY_PROFILES = (
        (96.5, 3, 0.4, 0.09, 0.01),
        (93.85, 4.5, 1.16, 0.381, 0.109),
        (91.2, 6, 1.92, 0.672, 0.208),
        (88.55, 7.5, 2.68, 0.963, 0.307),
        (85.9, 9, 3.44, 1.254, 0.406),
        (83.25, 10.5, 4.2, 1.545, 0.505),
        (80.6, 12, 4.96, 1.836, 0.604),
        (77.95, 13.5, 5.72, 2.127, 0.703),
        (75.3, 15, 6.48, 2.418, 0.802),
        (72.65, 16.5, 7.24, 2.709, 0.901),
        (70, 18, 8, 3, 1),
    )

    def __init__(self) -> None:
        self.guaranteed_min_rarity = None

    def set_milestone_guarantee(self, rarity: str) -> None:
        self.guaranteed_min_rarity = rarity

    def generate_options(
        self,
        fortune_rank: int = 0,
        option_count: int = 3,
    ) -> list[dict]:
        options = []
        for index in range(max(1, option_count)):
            rarity = self._roll_rarity(fortune_rank)
            if index == 0 and self.guaranteed_min_rarity:
                rarity = self.guaranteed_min_rarity
            name = random.choice(list(MONSTER_DEFINITIONS))
            options.append({
                "name": name,
                "display_name": monster_display_name(name, rarity),
                "rarity": rarity,
            })
        self.guaranteed_min_rarity = None
        return options

    @classmethod
    def _roll_rarity(cls, fortune_rank: int = 0) -> str:
        rank = min(max(fortune_rank, 0), len(cls.RARITY_PROFILES) - 1)
        weights = cls.RARITY_PROFILES[rank]
        total_weight = sum(weights)
        roll = random.uniform(0, total_weight)
        cumulative = 0
        for rarity, weight in zip(RARITIES, weights):
            cumulative += weight
            if roll < cumulative:
                return rarity
        return "Common"
