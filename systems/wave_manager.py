import pygame
import random

from entities.enemy import Enemy
from settings import ARENA_MARGIN, WINDOW_HEIGHT, WINDOW_WIDTH


class WaveManager:
    def __init__(self) -> None:
        self.elapsed = 0.0
        self.spawn_interval = 2.0
        self.spawn_timer = 0.0
        self.difficulty = 1.0
        self.difficulty_multiplier = 1.0
        self.spawn_pressure = 1.0
        self.difficulty_spikes = 0
        self.enemies: list[Enemy] = []
        self.bosses_defeated = 0
        self.boss_spawned_for_milestone = set()
        self.final_boss_defeated = False

    def update(self, dt: float) -> None:
        self.elapsed += dt
        self.difficulty = (1.0 + self.elapsed / 80.0) ** 1.08 * self.difficulty_multiplier
        self.spawn_pressure = 1.0 + self.elapsed / 720.0
        self.spawn_interval = max(
            0.4,
            (2.0 - self.elapsed / 320.0) / self.spawn_pressure,
        )
        self.spawn_timer -= dt

        boss_milestone = int(self.elapsed // 60)
        if boss_milestone in (1, 2) and boss_milestone not in self.boss_spawned_for_milestone:
            self.spawn_boss(boss_milestone)
            self.boss_spawned_for_milestone.add(boss_milestone)
        elif int(self.elapsed // 180) == 1 and "final" not in self.boss_spawned_for_milestone:
            self.spawn_boss(3)
            self.boss_spawned_for_milestone.add("final")

        if self.spawn_timer <= 0:
            self.spawn_enemy()
            self.spawn_timer = self.spawn_interval

        for enemy in list(self.enemies):
            if not enemy.alive:
                self.enemies.remove(enemy)

    def increase_difficulty(self) -> None:
        self.difficulty_spikes += 1
        self.difficulty_multiplier *= 2.5
        self.difficulty = (1.0 + self.elapsed / 80.0) ** 1.08 * self.difficulty_multiplier
        self.spawn_pressure = 1.0 + self.elapsed / 720.0
        self.spawn_interval = max(
            0.4,
            (2.0 - self.elapsed / 320.0) / self.spawn_pressure,
        )
        self.spawn_timer = min(self.spawn_timer, self.spawn_interval)

        for enemy in self.enemies:
            if enemy.alive:
                enemy.max_hp *= 2.5
                enemy.hp *= 2.5
                enemy.attack_damage *= 2.5
                enemy.movement_speed *= 1.15

        for _ in range(3):
            self.spawn_enemy()

    def spawn_enemy(self) -> None:
        side = random.choice(("top", "right", "bottom", "left"))
        if side == "top":
            pos = pygame.Vector2(random.uniform(ARENA_MARGIN, WINDOW_WIDTH - ARENA_MARGIN), -20)
        elif side == "right":
            pos = pygame.Vector2(WINDOW_WIDTH + 20, random.uniform(ARENA_MARGIN, WINDOW_HEIGHT - ARENA_MARGIN))
        elif side == "bottom":
            pos = pygame.Vector2(random.uniform(ARENA_MARGIN, WINDOW_WIDTH - ARENA_MARGIN), WINDOW_HEIGHT + 20)
        else:
            pos = pygame.Vector2(-20, random.uniform(ARENA_MARGIN, WINDOW_HEIGHT - ARENA_MARGIN))

        enemy = Enemy(pos.x, pos.y, self.difficulty)
        self.enemies.append(enemy)

    def spawn_boss(self, milestone: int) -> None:
        side = random.choice(("top", "right", "bottom", "left"))
        if side == "top":
            pos = pygame.Vector2(WINDOW_WIDTH // 2, -40)
        elif side == "right":
            pos = pygame.Vector2(WINDOW_WIDTH + 40, WINDOW_HEIGHT // 2)
        elif side == "bottom":
            pos = pygame.Vector2(WINDOW_WIDTH // 2, WINDOW_HEIGHT + 40)
        else:
            pos = pygame.Vector2(-40, WINDOW_HEIGHT // 2)
        boss = Enemy(pos.x, pos.y, self.difficulty * (1.8 if milestone == 3 else 1.4), boss=True)
        self.enemies.append(boss)
