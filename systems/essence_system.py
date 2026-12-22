from data.definitions import RARITIES


class EssenceSystem:
    def __init__(self) -> None:
        self.essence = 0

    def conversion_reward(self, rarity: str) -> int:
        return {"Common": 4, "Uncommon": 7, "Rare": 12, "Epic": 20, "Legendary": 35}[rarity]

    def convert(self, rarity: str) -> int:
        reward = self.conversion_reward(rarity)
        self.essence += reward
        return reward

    @staticmethod
    def leveling_cost(monster) -> int | None:
        if monster.level >= monster.max_level:
            return None
        rarity_index = list(RARITIES).index(monster.rarity)
        base_cost = 5 + monster.level * 3
        return base_cost + rarity_index * 4

    def level_monster(self, monster, range_growth_bonus: float | None = None) -> bool:
        cost = self.leveling_cost(monster)
        if cost is None or self.essence < cost:
            return False
        self.essence -= cost
        monster.level += 1
        growth = monster.definition["growth"]
        monster.max_hp += growth["hp"]
        monster.hp = monster.max_hp
        monster.attack_damage += growth["damage"]
        monster.attack_speed += growth["attack_speed"]
        range_bonus = (
            monster.range_growth_bonus
            if range_growth_bonus is None
            else range_growth_bonus
        )
        monster.attack_range += growth["range"] + range_bonus
        monster.refresh_attack_style()
        monster.movement_speed += growth["movement"]
        return True
