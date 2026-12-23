import pygame
import random

from settings import ENEMY_COLOR, ENEMY_OUTLINE


class Enemy(pygame.sprite.Sprite):
    def __init__(self, x: float, y: float, difficulty: float = 1.0, boss: bool = False) -> None:
        super().__init__()
        self.boss = boss
        self.boss_damage_taken_multiplier = 1.0
        self.boss_pressure_elapsed = 0.0
        self.boss_pressure_stage = 0
        self.boss_pressure_overdue = False
        self.radius = 28 if boss else 14
        self.image = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))
        self.pos = pygame.Vector2(self.rect.center)

        self.max_hp = (180.0 if boss else 55.0) * difficulty
        self.hp = self.max_hp
        self.attack_damage = 7.5 * difficulty
        self.attack_speed = 0.75
        self.attack_range = 34.0
        self.movement_speed = random.uniform(42.0, 52.0) * min(difficulty, 1.25)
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
        self.alive = True
        self.total_damage_received = 0.0

    def take_damage(self, damage: float) -> None:
        if self.boss:
            damage *= self.boss_damage_taken_multiplier
        actual_damage = min(self.hp, max(0.0, damage))
        self.hp -= actual_damage
        self.total_damage_received += actual_damage
        if self.hp <= 0:
            self.alive = False

    def apply_burning(self, duration: float, damage_per_tick: float) -> None:
        self.burn_timer = max(self.burn_timer, duration)
        self.burn_damage = max(self.burn_damage, damage_per_tick)
        self.burn_tick = min(self.burn_tick, 0.5) if self.burn_tick > 0 else 0.0

    def apply_poison(self, duration: float, damage_per_tick: float) -> None:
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
        if not self.boss:
            return duration
        self.control_resistance = min(0.85, self.control_resistance + 0.15)
        self.control_decay_timer = 3.0
        return min(1.0, duration * (1.0 - self.control_resistance))

    def update_image(self) -> None:
        self.image.fill((0, 0, 0, 0))
        pygame.draw.circle(
            self.image,
            ENEMY_COLOR,
            (self.radius, self.radius),
            self.radius,
        )
        pygame.draw.circle(
            self.image,
            ENEMY_OUTLINE,
            (self.radius, self.radius),
            self.radius,
            3,
        )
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
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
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
