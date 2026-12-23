import pygame

from data.definitions import (
    ABILITY_DEFINITIONS,
    MONSTER_DEFINITIONS,
    RARITIES,
    monster_display_name,
)
from settings import MONSTER_COLOR, MONSTER_OUTLINE, WINDOW_HEIGHT, WINDOW_WIDTH


REST_HEAL_RATE = 0.03
PASSIVE_HEAL_RATE = 0.006
MELEE_PASSIVE_HEAL_RATE = 0.018


class Monster(pygame.sprite.Sprite):
    def __init__(self, name: str, x: float, y: float, rarity: str = "Common") -> None:
        super().__init__()
        self.species_id = name
        self.rarity = rarity
        self.name = monster_display_name(name, rarity)
        definition = MONSTER_DEFINITIONS[name]
        rarity_data = RARITIES[rarity]
        multiplier = rarity_data["stat_multiplier"]
        self.radius = 18
        self.image = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))
        self.pos = pygame.Vector2(self.rect.center)

        self.max_hp = definition["hp"] * multiplier
        self.hp = self.max_hp
        self.attack_damage = definition["damage"] * multiplier
        self.attack_speed = definition["attack_speed"] * multiplier
        self.attack_range = definition["range"]
        self.ability_damage_multiplier = 1.0
        self.ability_range_multiplier = 1.0
        self.ability_cooldown_multiplier = 1.0
        self.damage_reduction = 0.0
        self.healing_received_multiplier = 1.0
        self.base_is_melee = definition["attack_style"] == "melee"
        self.melee_damage_reduction = 0.08 if self.base_is_melee else 0.0
        self.passive_healing_rate = (
            MELEE_PASSIVE_HEAL_RATE if self.base_is_melee else PASSIVE_HEAL_RATE
        )
        self.is_melee = self.base_is_melee
        self.range_growth_bonus = 0.0
        self.ranged_evolved = False
        self.movement_speed = definition["movement"]
        self.level = 1
        self.max_level = rarity_data["max_level"]
        self.inherited_slots = rarity_data["inherited_slots"]
        self.inherited_abilities = []
        natural_ability = (
            definition.get("legendary_ability", definition["ability"])
            if rarity == "Legendary"
            else definition["ability"]
        )
        if rarity != "Legendary" and ABILITY_DEFINITIONS[natural_ability].get("legendary_only"):
            raise ValueError(f"{natural_ability} is reserved for Legendary monsters.")
        self.natural_ability = {
            "name": natural_ability,
            "tier": 1 if rarity == "Legendary" else rarity_data["starting_ability_tier"],
        }
        self.ability_cooldowns = {natural_ability: 0.0}
        self.definition = definition
        max_range_gain = definition["growth"]["range"] * (self.max_level - 1)
        evolution_gain = min(max_range_gain, max(8.0, max_range_gain * 0.7))
        self.ranged_evolution_threshold = self.attack_range + evolution_gain

        self.attack_cooldown = 0.0
        self.held_position = False
        self.dragging = False
        self.alive = True
        self.sleeping = False
        self.resting_at_center = False
        self.rest_target: pygame.Vector2 | None = None
        self.shield_timer = 0.0
        self.guard_amount = 0.0
        self.attack_damage_buffs: list[dict[str, float]] = []
        self.hunter_mark_timer = 0.0
        self.hex_curse_timer = 0.0

    @property
    def attack_style_label(self) -> str:
        if self.ranged_evolved:
            return "Evolved melee/ranged"
        return "Melee" if self.is_melee else "Ranged"

    def refresh_attack_style(self) -> None:
        if self.base_is_melee and self.attack_range >= self.ranged_evolution_threshold:
            self.is_melee = False
            self.ranged_evolved = True

    def take_damage(self, damage: float) -> None:
        damage *= 1.0 - self.melee_damage_reduction
        damage *= 1.0 - self.damage_reduction
        if self.shield_timer > 0:
            damage *= 1.0 - self.guard_amount
        self.hp = max(0.0, self.hp - damage)
        if self.hp <= 0:
            self.alive = False

    def start_resting(self) -> None:
        self.sleeping = True
        self.rest_target = pygame.Vector2(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2)
        self.resting_at_center = self.pos.distance_to(self.rest_target) <= 4
        self.dragging = False
        self.held_position = False

    def wake(self) -> None:
        self.sleeping = False
        self.resting_at_center = False
        self.rest_target = None

    def add_attack_damage_buff(self, fraction: float, duration: float) -> None:
        bonus = self.attack_damage * fraction
        self.attack_damage += bonus
        self.attack_damage_buffs.append({"duration": duration, "bonus": bonus})

    def update_image(self) -> None:
        self.image.fill((0, 0, 0, 0))
        monster_color = self.definition.get("color", MONSTER_COLOR)
        pygame.draw.circle(
            self.image,
            monster_color,
            (self.radius, self.radius),
            self.radius,
        )
        pygame.draw.circle(
            self.image,
            MONSTER_OUTLINE,
            (self.radius, self.radius),
            self.radius,
            3,
        )

        if self.shield_timer > 0:
            pygame.draw.circle(
                self.image,
                (180, 220, 255),
                (self.radius, self.radius),
                self.radius + 5,
                3,
            )

        if self.sleeping:
            sleep_color = (130, 195, 235) if self.resting_at_center else (155, 175, 205)
            pygame.draw.circle(
                self.image,
                sleep_color,
                (self.radius, self.radius),
                self.radius + 8,
                2,
            )

        if self.hex_curse_timer > 0:
            pygame.draw.circle(
                self.image,
                (205, 150, 255),
                (self.radius, self.radius),
                self.radius + 7,
                3,
            )
            rune = (
                (self.radius, 3),
                (self.radius + 9, self.radius),
                (self.radius, self.radius * 2 - 3),
                (self.radius - 9, self.radius),
            )
            pygame.draw.polygon(
                self.image,
                (235, 205, 255),
                rune,
                2,
            )

        hp_ratio = self.hp / self.max_hp if self.max_hp else 0
        pygame.draw.rect(
            self.image,
            (55, 55, 55),
            pygame.Rect(2, self.radius * 2 - 7, self.radius * 2 - 4, 4),
        )
        if hp_ratio > 0:
            pygame.draw.rect(
                self.image,
                (86, 204, 112),
                pygame.Rect(2, self.radius * 2 - 7, int((self.radius * 2 - 4) * hp_ratio), 4),
            )

    def update(self, dt: float) -> None:
        if not self.alive:
            return
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        self.hunter_mark_timer = max(0.0, self.hunter_mark_timer - dt)
        self.hex_curse_timer = max(0.0, self.hex_curse_timer - dt)
        for buff in list(self.attack_damage_buffs):
            buff["duration"] -= dt
            if buff["duration"] <= 0:
                self.attack_damage -= buff["bonus"]
                self.attack_damage_buffs.remove(buff)

        if self.sleeping:
            if self.rest_target is None:
                self.rest_target = pygame.Vector2(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2)
            target = self.rest_target
            if not self.resting_at_center:
                offset = target - self.pos
                distance = offset.length()
                step = self.movement_speed * dt
                if distance <= max(4, step):
                    self.pos = target.copy()
                    self.resting_at_center = True
                elif distance > 0:
                    self.pos += offset.normalize() * step
            else:
                self.hp = min(
                    self.max_hp,
                    self.hp
                    + self.max_hp
                    * REST_HEAL_RATE
                    * self.healing_received_multiplier
                    * dt,
                )
            self.pos.x = max(self.radius, min(WINDOW_WIDTH - self.radius, self.pos.x))
            self.pos.y = max(self.radius, min(WINDOW_HEIGHT - self.radius, self.pos.y))
            self.rect.center = self.pos
            self.update_image()
            return

        self.hp = min(
            self.max_hp,
            self.hp
            + self.max_hp
            * self.passive_healing_rate
            * self.healing_received_multiplier
            * dt,
        )
        self.pos.x = max(self.radius, min(WINDOW_WIDTH - self.radius, self.pos.x))
        self.pos.y = max(self.radius, min(WINDOW_HEIGHT - self.radius, self.pos.y))
        self.rect.center = self.pos
        self.update_image()
