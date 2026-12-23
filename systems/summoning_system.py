import random

from data.definitions import MONSTER_DEFINITIONS, RARITIES, monster_display_name


class SummoningSystem:
    RARITY_PROFILES = (
        (98.8, 1.0, 0.15, 0.04, 0.01),
        (94.5, 3.2, 1.45, 0.65, 0.2),
        (90.0, 5.2, 3.0, 1.25, 0.55),
        (85.0, 7.5, 4.7, 2.0, 0.8),
        (80.0, 9.5, 6.4, 3.0, 1.1),
        (74.5, 12.0, 8.0, 4.1, 1.4),
        (69.0, 14.5, 9.5, 5.0, 2.0),
        (63.5, 16.5, 11.0, 6.0, 3.0),
        (58.0, 18.5, 12.5, 7.5, 3.5),
        (52.0, 20.5, 14.0, 9.0, 4.5),
        (46.0, 22.0, 15.5, 10.5, 6.0),
        (40.0, 23.0, 17.0, 12.0, 8.0),
        (34.0, 24.0, 18.5, 14.0, 9.5),
        (28.0, 25.0, 20.0, 16.0, 11.0),
        (22.0, 26.0, 21.5, 18.0, 12.5),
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
