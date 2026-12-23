import pygame
import random

from entities.enemy import Enemy
from settings import ARENA_MARGIN, WINDOW_HEIGHT, WINDOW_WIDTH


BOSS_PRESSURE_INTERVAL = 18.0
BOSS_PRESSURE_MAX_SECONDS = 108.0
BOSS_REPEAT_INTERVAL = 90.0


class WaveManager:
    def __init__(self) -> None:
        self.elapsed = 0.0
        self.spawn_interval = 1.65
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
        self.next_recurring_boss_elapsed = 270.0
        self.recurring_boss_cycle = 4

    def update(self, dt: float) -> None:
        self.elapsed += dt
        self.difficulty = self._difficulty_for_elapsed(
            self.elapsed
        ) * self.difficulty_multiplier
        self.spawn_pressure = 1.0 + self.elapsed / 600.0
        self.spawn_interval = max(
            0.12,
            (1.45 - self.elapsed / 250.0) / self.spawn_pressure,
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
            and boss_milestone == 3
            and "final" not in self.boss_spawned_for_milestone
        ):
            self.spawn_boss(3)
            self.boss_spawned_for_milestone.add("final")
            self.boss_arrival_message = "FINAL BOSS ARRIVED"
        elif (
            not active_boss
            and self.elapsed >= self.next_recurring_boss_elapsed
        ):
            self.spawn_boss(self.recurring_boss_cycle)
            self.recurring_boss_cycle += 1
            self.next_recurring_boss_elapsed += BOSS_REPEAT_INTERVAL
            self.boss_arrival_message = "BOSS ARRIVED"

        active_boss = any(enemy.alive and enemy.boss for enemy in self.enemies)
        if active_boss:
            self._update_boss_pressure(dt)
        elif self.spawn_timer <= 0:
            for _ in range(self._spawn_batch_size()):
                if len([
                    enemy for enemy in self.enemies
                    if enemy.alive and not enemy.boss
                ]) < self.max_regular_enemies:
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
                boss.max_hp *= 1.18
                boss.hp *= 1.18
                boss.attack_damage *= 1.25
                boss.movement_speed *= 1.14
                boss.boss_pressure_stage += 1
                next_stage = boss.boss_pressure_stage + 1
            boss.boss_pressure_overdue = (
                boss.boss_pressure_elapsed >= BOSS_PRESSURE_MAX_SECONDS
            )

    def increase_difficulty(self) -> None:
        self.difficulty_spikes += 1
        self.difficulty_multiplier *= 3.0
        self.difficulty = self._difficulty_for_elapsed(
            self.elapsed
        ) * self.difficulty_multiplier
        self.spawn_pressure = 1.0 + self.elapsed / 600.0
        self.spawn_interval = max(
            0.12,
            (1.45 - self.elapsed / 250.0) / self.spawn_pressure,
        )
        self.spawn_timer = min(self.spawn_timer, self.spawn_interval)

        for enemy in self.enemies:
            if enemy.alive:
                enemy.max_hp *= 3.0
                enemy.hp *= 3.0
                enemy.attack_damage *= 3.0
                enemy.movement_speed *= 1.20

        for _ in range(3):
            self.spawn_enemy()

    def _difficulty_for_elapsed(self, elapsed: float) -> float:
        elapsed = max(0.0, elapsed)
        if elapsed <= 120.0:
            return 1.0 + elapsed / 240.0
        if elapsed <= 300.0:
            mid_progress = (elapsed - 120.0) / 180.0
            return 1.5 + mid_progress * 0.75
        late_game = elapsed - 300.0
        return (
            2.25
            + late_game / 32.0
            + late_game * late_game / 6000.0
        )

    @property
    def max_regular_enemies(self) -> int:
        elapsed = self.elapsed
        late_game = max(0.0, elapsed - 300.0)
        return min(
            120,
            int(14 + elapsed / 16.0 + late_game * late_game / 12000.0),
        )

    @property
    def max_chain_hunters(self) -> int:
        if self.elapsed >= 600:
            return 7
        if self.elapsed >= 300:
            return 5
        return 3

    def _spawn_batch_size(self) -> int:
        if self.elapsed >= 720:
            return 4
        if self.elapsed >= 420:
            return 3
        if self.elapsed >= 180:
            return 2
        return 1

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

        variant = self._choose_special_variant()
        hunter_count = len([
            enemy for enemy in self.enemies
            if enemy.alive and enemy.variant == "HUNTER"
        ])
        hunter_limit = self.max_chain_hunters
        if variant == "HUNTER" and hunter_count >= hunter_limit:
            variant = "STANDARD"
        enemy = Enemy(pos.x, pos.y, self.difficulty, variant=variant)
        self.enemies.append(enemy)

    def _choose_special_variant(self) -> str:
        if self.elapsed < 60:
            return "STANDARD"
        roll = random.random()
        if self.elapsed >= 600 and roll < 0.08:
            return "COLOSSUS"
        elite_chance = min(0.30, 0.10 + self.elapsed / 2400.0)
        if roll < elite_chance:
            return "ELITE"
        if self.elapsed >= 120:
            roll = random.random()
            if roll < 0.20:
                return "SWIFT"
        if self.elapsed >= 180:
            roll = random.random()
            if roll < 0.18:
                return "BRUTE"
        if self.elapsed >= 210:
            roll = random.random()
            if roll < 0.12:
                return "ANCHOR"
        if self.elapsed >= 300:
            roll = random.random()
            if roll < 0.16:
                return "RANGER"
        if self.elapsed >= 60:
            roll = random.random()
            hunter_chance = min(0.24, 0.10 + self.elapsed / 3600.0)
            if roll < hunter_chance:
                return "HUNTER"
        return "STANDARD"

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
        if milestone <= 3:
            boss_role = "TYRANT" if milestone == 3 else (
                "WARDEN" if milestone == 2 else "RAVAGER"
            )
            boss_scale = 2.1 if milestone == 3 else (1.6 if milestone == 2 else 1.6)
        else:
            recurring_role_index = (milestone - 4) % 3
            boss_role = ("RAVAGER", "WARDEN", "TYRANT")[recurring_role_index]
            boss_scale = 1.7 + (milestone - 3) * 0.18
        boss_scale *= 1.5
        boss = Enemy(
            pos.x,
            pos.y,
            self.difficulty * boss_scale,
            boss=True,
            boss_role=boss_role,
        )
        self.enemies.append(boss)
        self.boss_arrival_message = "FINAL BOSS ARRIVED" if milestone == 3 else "BOSS ARRIVED"
