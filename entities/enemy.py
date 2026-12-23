import pygame
import random
import math

from settings import ENEMY_COLOR, ENEMY_OUTLINE


class Enemy(pygame.sprite.Sprite):
    def __init__(
        self,
        x: float,
        y: float,
        difficulty: float = 1.0,
        boss: bool = False,
        boss_role: str = "RAVAGER",
        variant: str = "STANDARD",
    ) -> None:
        super().__init__()
        self.boss = boss
        self.variant = variant
        self.special_title = {
            "ELITE": "Elite",
            "SWIFT": "Skirmisher",
            "BRUTE": "Bulwark",
            "RANGER": "Hexcaster",
            "HUNTER": "Chain Hunter",
            "ANCHOR": "Control Anchor",
            "COLOSSUS": "Dread Colossus",
        }.get(variant)
        self.boss_role = boss_role
        self.boss_title = {
            "RAVAGER": "Rift Ravager",
            "WARDEN": "Iron Warden",
            "TYRANT": "Doom Tyrant",
        }.get(boss_role, "Rift Ravager")
        self.boss_damage_taken_multiplier = 1.0
        self.boss_pressure_elapsed = 0.0
        self.boss_pressure_stage = 0
        self.boss_pressure_overdue = False
        if boss:
            self.radius = 28
        elif variant == "ELITE":
            self.radius = 18
        elif variant == "BRUTE":
            self.radius = 20
        elif variant == "SWIFT":
            self.radius = 12
        elif variant == "RANGER":
            self.radius = 16
        elif variant == "HUNTER":
            self.radius = 17
        elif variant == "ANCHOR":
            self.radius = 21
        elif variant == "COLOSSUS":
            self.radius = 32
        else:
            self.radius = 14
        self.image = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))
        self.pos = pygame.Vector2(self.rect.center)

        variant_hp = {
            "ELITE": 1.55,
            "SWIFT": 0.75,
            "BRUTE": 2.25,
            "RANGER": 1.15,
            "HUNTER": 1.15,
            "ANCHOR": 2.0,
            "COLOSSUS": 10.0,
            "STANDARD": 1.0,
        }.get(variant, 1.0)
        variant_damage = {
            "ELITE": 1.25,
            "SWIFT": 1.15,
            "BRUTE": 1.35,
            "RANGER": 1.20,
            "HUNTER": 1.12,
            "ANCHOR": 1.15,
            "COLOSSUS": 2.8,
            "STANDARD": 1.0,
        }.get(variant, 1.0)
        self.max_hp = (210.0 if boss else 62.0) * difficulty * variant_hp
        self.hp = self.max_hp
        self.attack_damage = 9.0 * difficulty * variant_damage
        self.attack_speed = 0.85
        self.attack_range = 34.0
        variant_speed = {
            "ELITE": 1.05,
            "SWIFT": 1.55,
            "BRUTE": 0.72,
            "RANGER": 0.88,
            "HUNTER": 1.18,
            "ANCHOR": 0.68,
            "COLOSSUS": 0.38,
            "STANDARD": 1.0,
        }.get(variant, 1.0)
        self.movement_speed = (
            random.uniform(42.0, 52.0)
            * min(difficulty, 1.25)
            * variant_speed
        )
        self.boss_pursuit_elapsed = 0.0
        self.boss_hunt_timer = 0.0
        self.boss_hunt_duration = 0.0
        self.boss_ability_cooldown = 5.0
        self.attack_cooldown = random.uniform(0.0, 0.5)
        self.stun_timer = 0.0
        self.root_timer = 0.0
        self.control_resistance = 0.0
        self.control_decay_timer = 0.0
        self.burn_timer = 0.0
        self.burn_tick = 0.0
        self.burn_damage = 0.0
        self.poison_timer = 0.0
        self.poison_tick = 0.0
        self.poison_damage = 0.0
        self.hunter_mark_timer = 0.0
        self.hunter_cooldown = 0.0
        self.hunter_target_id: int | None = None
        self.pull_resistance = 0.70 if variant == "ANCHOR" else 0.0
        self.alive = True
        self.total_damage_received = 0.0

    def update_boss_timers(self, dt: float) -> None:
        if not self.boss:
            return
        self.boss_pursuit_elapsed += dt
        self.boss_hunt_timer = max(0.0, self.boss_hunt_timer - dt)
        self.boss_hunt_duration = max(0.0, self.boss_hunt_duration - dt)
        self.boss_ability_cooldown = max(0.0, self.boss_ability_cooldown - dt)

    def boss_speed_multiplier(self) -> float:
        if not self.boss:
            return 1.0
        health_ratio = max(0.0, min(1.0, self.hp / self.max_hp))
        pressure_bonus = min(0.65, self.boss_pursuit_elapsed / 150.0)
        wounded_bonus = min(0.35, (1.0 - health_ratio) * 0.5)
        multiplier = 1.0 + pressure_bonus + wounded_bonus
        if self.boss_hunt_duration > 0:
            multiplier *= 1.65
        return multiplier

    def take_damage(self, damage: float) -> None:
        if self.boss:
            damage *= self.boss_damage_taken_multiplier
        actual_damage = min(self.hp, max(0.0, damage))
        self.hp -= actual_damage
        self.total_damage_received += actual_damage
        if self.hp <= 0:
            self.alive = False

    def apply_burning(self, duration: float, damage_per_tick: float) -> None:
        if self.variant == "COLOSSUS":
            duration *= 0.25
            damage_per_tick *= 0.2
        self.burn_timer = max(self.burn_timer, duration)
        self.burn_damage = max(self.burn_damage, damage_per_tick)
        self.burn_tick = min(self.burn_tick, 0.5) if self.burn_tick > 0 else 0.0

    def apply_poison(self, duration: float, damage_per_tick: float) -> None:
        if self.variant == "COLOSSUS":
            duration *= 0.25
            damage_per_tick *= 0.2
        self.poison_timer = max(self.poison_timer, duration)
        self.poison_damage = max(self.poison_damage, damage_per_tick)
        self.poison_tick = min(self.poison_tick, 0.5) if self.poison_tick > 0 else 0.0

    def apply_stun(self, duration: float) -> None:
        duration = self._resisted_control_duration(duration)
        self.stun_timer = max(self.stun_timer, duration)

    def apply_root(self, duration: float) -> None:
        duration = self._resisted_control_duration(duration)
        self.root_timer = max(self.root_timer, duration)

    def _resisted_control_duration(self, duration: float) -> float:
        if self.variant == "COLOSSUS":
            self.control_resistance = 0.85
            self.control_decay_timer = 4.0
            return duration * 0.15
        if self.variant == "ANCHOR":
            self.control_resistance = 0.65
            self.control_decay_timer = 3.0
            return duration * 0.35
        if not self.boss:
            return duration
        self.control_resistance = min(0.85, self.control_resistance + 0.15)
        self.control_decay_timer = 3.0
        return min(1.0, duration * (1.0 - self.control_resistance))

    def update_image(self) -> None:
        self.image.fill((0, 0, 0, 0))
        enemy_color = ENEMY_COLOR
        enemy_outline = ENEMY_OUTLINE
        if self.boss:
            enemy_color = {
                "RAVAGER": (205, 75, 82),
                "WARDEN": (101, 157, 184),
                "TYRANT": (177, 78, 210),
            }[self.boss_role]
            enemy_outline = (255, 225, 135) if self.boss_hunt_duration > 0 else enemy_outline
        elif self.variant == "ELITE":
            enemy_color = (224, 188, 82)
            enemy_outline = (255, 238, 154)
        elif self.variant == "SWIFT":
            enemy_color = (92, 202, 211)
            enemy_outline = (175, 245, 255)
        elif self.variant == "BRUTE":
            enemy_color = (210, 124, 72)
            enemy_outline = (255, 190, 115)
        elif self.variant == "RANGER":
            enemy_color = (158, 112, 222)
            enemy_outline = (215, 188, 255)
        elif self.variant == "HUNTER":
            enemy_color = (225, 92, 48)
            enemy_outline = (255, 180, 90)
        elif self.variant == "ANCHOR":
            enemy_color = (132, 180, 142)
            enemy_outline = (210, 235, 198)
        elif self.variant == "COLOSSUS":
            enemy_color = (92, 70, 90)
            enemy_outline = (205, 180, 205)

        center = (self.radius, self.radius)
        if self.boss:
            if self.boss_role == "RAVAGER":
                pygame.draw.circle(self.image, enemy_outline, center, self.radius + 4, 2)
                for index in range(8):
                    angle = index * math.tau / 8
                    point = (
                        int(center[0] + math.cos(angle) * (self.radius - 3)),
                        int(center[1] + math.sin(angle) * (self.radius - 3)),
                    )
                    pygame.draw.line(
                        self.image,
                        enemy_outline,
                        center,
                        point,
                        3,
                    )
            elif self.boss_role == "WARDEN":
                pygame.draw.rect(
                    self.image,
                    enemy_outline,
                    pygame.Rect(4, 4, self.radius * 2 - 8, self.radius * 2 - 8),
                    3,
                    border_radius=8,
                )
                pygame.draw.circle(self.image, (220, 236, 255), center, 7)
            else:
                points = [
                    (center[0], 1),
                    (self.radius * 2 - 1, center[1]),
                    (center[0], self.radius * 2 - 1),
                    (1, center[1]),
                ]
                pygame.draw.polygon(self.image, enemy_outline, points, 3)
                pygame.draw.circle(self.image, (245, 180, 255), center, 8)
            pygame.draw.circle(self.image, enemy_color, center, self.radius)
        elif self.variant == "SWIFT":
            points = [
                (center[0], 1),
                (self.radius * 2 - 1, center[1]),
                (center[0], self.radius * 2 - 1),
                (1, center[1]),
            ]
            pygame.draw.polygon(self.image, enemy_color, points)
            pygame.draw.polygon(self.image, enemy_outline, points, 2)
        elif self.variant == "BRUTE":
            pygame.draw.rect(
                self.image,
                enemy_color,
                pygame.Rect(3, 3, self.radius * 2 - 6, self.radius * 2 - 6),
                border_radius=7,
            )
            pygame.draw.rect(
                self.image,
                enemy_outline,
                pygame.Rect(3, 3, self.radius * 2 - 6, self.radius * 2 - 6),
                3,
                border_radius=7,
            )
        elif self.variant == "RANGER":
            points = []
            for index in range(6):
                angle = index * math.tau / 6
                points.append((
                    int(center[0] + math.cos(angle) * self.radius),
                    int(center[1] + math.sin(angle) * self.radius),
                ))
            pygame.draw.polygon(self.image, enemy_color, points)
            pygame.draw.polygon(self.image, enemy_outline, points, 2)
            pygame.draw.circle(self.image, (245, 220, 255), center, 5)
        elif self.variant == "HUNTER":
            pygame.draw.circle(self.image, enemy_color, center, self.radius)
            pygame.draw.circle(self.image, enemy_outline, center, self.radius, 3)
            pygame.draw.line(
                self.image,
                enemy_outline,
                (3, center[1]),
                (self.radius * 2 - 3, center[1]),
                3,
            )
            pygame.draw.line(
                self.image,
                enemy_outline,
                (center[0], 3),
                (center[0], self.radius * 2 - 3),
                3,
            )
        elif self.variant == "ANCHOR":
            pygame.draw.circle(self.image, enemy_color, center, self.radius)
            pygame.draw.circle(self.image, enemy_outline, center, self.radius, 4)
            inner = (
                (center[0], center[1] - 10),
                (center[0] + 10, center[1]),
                (center[0], center[1] + 10),
                (center[0] - 10, center[1]),
            )
            pygame.draw.polygon(self.image, enemy_outline, inner, 3)
        elif self.variant == "COLOSSUS":
            pygame.draw.circle(self.image, enemy_color, center, self.radius)
            pygame.draw.circle(self.image, enemy_outline, center, self.radius, 5)
            for offset in (-12, 0, 12):
                pygame.draw.circle(
                    self.image,
                    enemy_outline,
                    (center[0] + offset, center[1]),
                    5,
                )
        elif self.variant == "ELITE":
            pygame.draw.circle(self.image, enemy_color, center, self.radius)
            pygame.draw.circle(self.image, enemy_outline, center, self.radius, 3)
            for offset_x in (-7, 0, 7):
                pygame.draw.polygon(
                    self.image,
                    enemy_outline,
                    [
                        (center[0] + offset_x - 4, center[1] - 3),
                        (center[0] + offset_x, center[1] - 10),
                        (center[0] + offset_x + 4, center[1] - 3),
                    ],
                )
        else:
            pygame.draw.circle(self.image, enemy_color, center, self.radius)
            pygame.draw.circle(self.image, enemy_outline, center, self.radius, 3)
        if self.stun_timer > 0:
            pygame.draw.circle(
                self.image,
                (150, 225, 255),
                (self.radius, self.radius),
                self.radius + 5,
                2,
            )
            pygame.draw.circle(
                self.image,
                (225, 250, 255),
                (self.radius + 5, self.radius - 6),
                3,
            )
        if self.root_timer > 0:
            pygame.draw.circle(
                self.image,
                (132, 205, 91),
                (self.radius, self.radius),
                self.radius + 3,
                2,
            )
        if self.burn_timer > 0:
            pygame.draw.circle(
                self.image,
                (255, 135, 55),
                (self.radius, self.radius),
                self.radius + 7,
                2,
            )
        if self.poison_timer > 0:
            pygame.draw.circle(
                self.image,
                (120, 225, 95),
                (self.radius + 7, self.radius - 7),
                4,
                2,
            )
        hp_ratio = self.hp / self.max_hp if self.max_hp else 0
        pygame.draw.rect(
            self.image,
            (55, 55, 55),
            pygame.Rect(1, self.radius * 2 - 6, self.radius * 2 - 2, 3),
        )
        if hp_ratio > 0:
            pygame.draw.rect(
                self.image,
                (230, 95, 95),
                pygame.Rect(1, self.radius * 2 - 6, int((self.radius * 2 - 2) * hp_ratio), 3),
            )

    def update(self, dt: float) -> None:
        if not self.alive:
            return
        self.update_boss_timers(dt)
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.hunter_cooldown = max(0.0, self.hunter_cooldown - dt)
        self.stun_timer = max(0.0, self.stun_timer - dt)
        self.root_timer = max(0.0, self.root_timer - dt)
        if self.boss:
            self.control_decay_timer = max(0.0, self.control_decay_timer - dt)
            if self.control_decay_timer <= 0:
                self.control_resistance = max(0.0, self.control_resistance - dt * 0.08)
        self.burn_timer = max(0.0, self.burn_timer - dt)
        self.poison_timer = max(0.0, self.poison_timer - dt)
        self.burn_tick -= dt
        self.poison_tick -= dt
        while self.burn_timer > 0 and self.burn_tick <= 0 and self.alive:
            self.take_damage(self.burn_damage)
            self.burn_tick += 0.5
        if self.burn_timer <= 0:
            self.burn_damage = 0.0
            self.burn_tick = 0.0
        while self.poison_timer > 0 and self.poison_tick <= 0 and self.alive:
            self.take_damage(self.poison_damage)
            self.poison_tick += 0.5
        if self.poison_timer <= 0:
            self.poison_damage = 0.0
            self.poison_tick = 0.0
        self.rect.center = self.pos
        self.update_image()
