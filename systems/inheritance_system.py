from data.definitions import ABILITY_DEFINITIONS


class InheritanceSystem:
    """Transfers a summoned monster's natural ability to an eligible ally."""

    @staticmethod
    def can_inherit(receiving_monster, summoned_monster, replacing_index: int | None = None) -> bool:
        ability_name = summoned_monster.natural_ability["name"]
        legendary_only = ABILITY_DEFINITIONS[ability_name].get("legendary_only", False)
        if legendary_only and receiving_monster.rarity != "Legendary":
            return False
        inherited = receiving_monster.inherited_abilities
        if any(ability["name"] == ability_name for ability in inherited):
            return False
        if receiving_monster.natural_ability["name"] == ability_name:
            return False
        if replacing_index is None:
            return len(inherited) < receiving_monster.inherited_slots
        return 0 <= replacing_index < len(inherited)

    @staticmethod
    def inherit(
        receiving_monster,
        summoned_monster,
        replacing_index: int | None = None,
    ) -> bool:
        if not InheritanceSystem.can_inherit(receiving_monster, summoned_monster, replacing_index):
            return False
        ability = dict(summoned_monster.natural_ability)
        if replacing_index is None:
            receiving_monster.inherited_abilities.append(ability)
        else:
            replaced = receiving_monster.inherited_abilities[replacing_index]
            old_key = f"{id(receiving_monster)}:{replaced['name']}"
            receiving_monster.ability_cooldowns.pop(old_key, None)
            receiving_monster.inherited_abilities[replacing_index] = ability
        receiving_monster.ability_cooldowns[f"{id(receiving_monster)}:{ability['name']}"] = 0.0
        return True
