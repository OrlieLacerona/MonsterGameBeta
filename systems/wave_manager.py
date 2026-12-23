import pygame
import random

from entities.enemy import Enemy
from settings import ARENA_MARGIN, WINDOW_HEIGHT, WINDOW_WIDTH


BOSS_PRESSURE_INTERVAL = 20.0
BOSS_PRESSURE_MAX_SECONDS = 120.0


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
        self.boss_arrival_message = ""

    def update(self, dt: float) -> None:
        self.elapsed += dt
        self.difficulty = self._difficulty_for_elapsed(
            self.elapsed
        ) * self.difficulty_multiplier
        self.spawn_pressure = 1.0 + self.elapsed / 720.0
        self.spawn_interval = max(
            0.4,
            (1.8 - self.elapsed / 320.0) / self.spawn_pressure,
        )
        self.spawn_timer -= dt

        active_boss = any(enemy.alive and enemy.boss for enemy in self.enemies)
        boss_milestone = int(self.elapsed // 60)
        if (
            not active_boss
            and boss_milestone in (1, 2)
            and boss_milestone not in self.boss_spawned_for_milestone
        ):
            self.spawn_boss(boss_milestone)
            self.boss_spawned_for_milestone.add(boss_milestone)
            self.boss_arrival_message = "BOSS ARRIVED"
        elif (
            not active_boss
            and int(self.elapsed // 180) == 1
            and "final" not in self.boss_spawned_for_milestone
        ):
            self.spawn_boss(3)
            self.boss_spawned_for_milestone.add("final")
            self.boss_arrival_message = "FINAL BOSS ARRIVED"

        active_boss = any(enemy.alive and enemy.boss for enemy in self.enemies)
        if active_boss:
            self._update_boss_pressure(dt)
        elif self.spawn_timer <= 0:
            self.spawn_enemy()
            self.spawn_timer = self.spawn_interval

        for enemy in list(self.enemies):
            if not enemy.alive:
                self.enemies.remove(enemy)

    def _update_boss_pressure(self, dt: float) -> None:
        for boss in self.enemies:
            if not boss.alive or not boss.boss:
                continue
            boss.boss_pressure_elapsed += dt
            next_stage = boss.boss_pressure_stage + 1
            while (
                boss.boss_pressure_stage < 6
                and boss.boss_pressure_elapsed >= next_stage * BOSS_PRESSURE_INTERVAL
            ):
                boss.max_hp *= 1.15
                boss.hp *= 1.15
                boss.attack_damage *= 1.2
                boss.movement_speed *= 1.12
                boss.boss_pressure_stage += 1
                next_stage = boss.boss_pressure_stage + 1
            boss.boss_pressure_overdue = (
                boss.boss_pressure_elapsed >= BOSS_PRESSURE_MAX_SECONDS
            )

    def increase_difficulty(self) -> None:
        self.difficulty_spikes += 1
        self.difficulty_multiplier *= 2.5
        self.difficulty = self._difficulty_for_elapsed(
            self.elapsed
        ) * self.difficulty_multiplier
        self.spawn_pressure = 1.0 + self.elapsed / 720.0
        self.spawn_interval = max(
            0.4,
            (1.8 - self.elapsed / 320.0) / self.spawn_pressure,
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

    def _difficulty_for_elapsed(self, elapsed: float) -> float:
        late_game = max(0.0, elapsed - 300.0)
        return 1.0 + elapsed / 240.0 + late_game * late_game / 18000.0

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
        self.boss_arrival_message = "FINAL BOSS ARRIVED" if milestone == 3 else "BOSS ARRIVED"
