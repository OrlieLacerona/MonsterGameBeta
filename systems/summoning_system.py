import random

from data.definitions import MONSTER_DEFINITIONS, RARITIES, monster_display_name


class SummoningSystem:
    RARITY_PROFILES = (
        (98.8, 1.0, 0.15, 0.04, 0.01),
        (95.9, 2.5, 1.1, 0.4, 0.1),
        (93.0, 4.0, 2.05, 0.76, 0.19),
        (90.1, 5.5, 3.0, 1.12, 0.28),
        (87.2, 7.0, 3.95, 1.48, 0.37),
        (84.3, 8.5, 4.9, 1.84, 0.46),
        (81.4, 10.0, 5.85, 2.2, 0.55),
        (78.5, 11.5, 6.8, 2.56, 0.64),
        (75.6, 13.0, 7.75, 2.92, 0.73),
        (72.7, 14.5, 8.7, 3.28, 0.82),
        (70, 16, 9, 3.5, 1.5),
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
