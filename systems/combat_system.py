import pygame

from entities.enemy import Enemy
from entities.monster import Monster
from entities.projectile import Projectile
from settings import WINDOW_HEIGHT, WINDOW_WIDTH


class CombatSystem:
    def __init__(self) -> None:
        self.projectiles: pygame.sprite.Group = pygame.sprite.Group()
        self.hit_effects: list[tuple[float, float, float]] = []
        self.damage_numbers: list[tuple[float, float, float, float]] = []
        self.chain_links: list[tuple[float, float, float, float, float]] = []
        self.boss_effects: list[dict] = []

    def update(
        self,
        dt: float,
        monsters: list[Monster],
        enemies: list[Enemy],
    ) -> None:
        for monster in monsters:
            if not monster.alive or monster.dragging or monster.sleeping:
                continue

            nearest_enemy = self._nearest(monster.pos, enemies)
            if nearest_enemy is None:
                continue

            distance = monster.pos.distance_to(nearest_enemy.pos)
            movement_factor = 1.0
            if monster.hunter_mark_timer > 0:
                movement_factor *= 0.50
            if monster.is_melee:
                contact_range = monster.radius + nearest_enemy.radius + 2
                if distance <= contact_range:
                    if monster.attack_cooldown <= 0:
                        nearest_enemy.take_damage(monster.attack_damage)
                        self.damage_numbers.append(
                            (nearest_enemy.pos.x, nearest_enemy.pos.y - 12, monster.attack_damage, 0.8)
                        )
                        for enemy in enemies:
                            if (
                                enemy is not nearest_enemy
                                and enemy.alive
                                and enemy.pos.distance_to(nearest_enemy.pos) <= 70
                            ):
                                enemy.take_damage(monster.attack_damage * 0.35)
                                self.hit_effects.append(
                                    (enemy.pos.x, enemy.pos.y, 0.12)
                                )
                                break
                        self.hit_effects.append(
                            (nearest_enemy.pos.x, nearest_enemy.pos.y, 0.12)
                        )
                        monster.attack_cooldown = 1.0 / monster.attack_speed
                else:
                    direction = nearest_enemy.pos - monster.pos
                    if direction.length() > 0:
                        monster.pos += (
                            direction.normalize()
                            * monster.movement_speed
                            * movement_factor
                            * dt
                        )
                        monster.pos.x = max(monster.radius, min(WINDOW_WIDTH - monster.radius, monster.pos.x))
                        monster.pos.y = max(monster.radius, min(WINDOW_HEIGHT - monster.radius, monster.pos.y))
                        monster.rect.center = monster.pos
            elif distance <= monster.attack_range:
                if monster.attack_cooldown <= 0:
                    projectile = Projectile(
                        monster.pos,
                        nearest_enemy.pos,
                        monster.attack_damage,
                    )
                    self.projectiles.add(projectile)
                    monster.attack_cooldown = 1.0 / monster.attack_speed
            else:
                direction = (nearest_enemy.pos - monster.pos)
                if direction.length() > 0:
                    monster.pos += (
                        direction.normalize()
                        * monster.movement_speed
                        * movement_factor
                        * dt
                    )
                    monster.pos.x = max(monster.radius, min(WINDOW_WIDTH - monster.radius, monster.pos.x))
                    monster.pos.y = max(monster.radius, min(WINDOW_HEIGHT - monster.radius, monster.pos.y))
                    monster.rect.center = monster.pos

        for enemy in enemies:
            if not enemy.alive or enemy.stun_timer > 0:
                continue
            if enemy.boss:
                if enemy.boss_ability_cooldown <= 0:
                    nearby_monsters = [
                        monster for monster in monsters
                        if monster.alive
                        and monster.pos.distance_to(enemy.pos)
                        <= (220 if enemy.boss_role == "TYRANT"
                            else 170 if enemy.boss_role == "WARDEN"
                            else 120)
                    ]
                    if enemy.boss_role == "RAVAGER":
                        enemy.boss_hunt_duration = 3.5
                        enemy.boss_ability_cooldown = 8.0
                        self.boss_effects.append({
                            "pos": enemy.pos.copy(),
                            "radius": 120,
                            "duration": 1.0,
                            "kind": "HUNT",
                            "color": (255, 95, 95),
                        })
                    elif enemy.boss_role == "WARDEN":
                        for monster in nearby_monsters:
                            monster.take_damage(enemy.attack_damage * 1.15)
                        enemy.boss_ability_cooldown = 7.0
                        self.boss_effects.append({
                            "pos": enemy.pos.copy(),
                            "radius": 170,
                            "duration": 1.1,
                            "kind": "SHOCK",
                            "color": (105, 190, 255),
                        })
                    else:
                        for monster in nearby_monsters:
                            monster.take_damage(enemy.attack_damage * 1.35)
                            monster.damage_reduction = max(0.0, monster.damage_reduction)
                        enemy.boss_ability_cooldown = 6.0
                        self.boss_effects.append({
                            "pos": enemy.pos.copy(),
                            "radius": 220,
                            "duration": 1.25,
                            "kind": "RIFT PULSE",
                            "color": (190, 105, 255),
                        })
            living_monsters = [monster for monster in monsters if monster.alive]
            if enemy.variant == "RANGER":
                for monster in living_monsters:
                    if (
                        monster.pos.distance_to(enemy.pos) <= 150
                        and enemy.attack_cooldown <= 0
                    ):
                        monster.hex_curse_timer = max(monster.hex_curse_timer, 2.5)
                        enemy.attack_cooldown = 2.5
            if enemy.variant == "HUNTER":
                dragging_monsters = [
                    monster for monster in living_monsters if monster.dragging
                ]
                marked_monster = next(
                    (
                        monster for monster in living_monsters
                        if id(monster) == enemy.hunter_target_id
                    ),
                    None,
                )
                if dragging_monsters:
                    hunter_target = dragging_monsters[0]
                    enemy.hunter_target_id = id(hunter_target)
                elif marked_monster is not None:
                    hunter_target = marked_monster
                else:
                    hunter_target = self._nearest(enemy.pos, living_monsters)
                    if hunter_target is not None:
                        enemy.hunter_target_id = id(hunter_target)
                if hunter_target is not None:
                    hunter_distance = enemy.pos.distance_to(hunter_target.pos)
                    if (
                        hunter_distance <= 190
                        and enemy.hunter_cooldown <= 0
                    ):
                        hunter_target.take_damage(enemy.attack_damage * 0.75)
                        hunter_target.hunter_mark_timer = 2.2
                        direction = hunter_target.pos - enemy.pos
                        if direction.length() > 0:
                            hunter_target.pos -= direction.normalize() * 28
                            hunter_target.pos.x = max(hunter_target.radius, min(WINDOW_WIDTH - hunter_target.radius, hunter_target.pos.x))
                            hunter_target.pos.y = max(hunter_target.radius, min(WINDOW_HEIGHT - hunter_target.radius, hunter_target.pos.y))
                            hunter_target.rect.center = hunter_target.pos
                        enemy.hunter_cooldown = 6.5
                        enemy.hunter_mark_timer = 2.2
                        self.hit_effects.append(
                            (hunter_target.pos.x, hunter_target.pos.y, 0.25)
                        )
                        self.chain_links.append(
                            (
                                enemy.pos.x,
                                enemy.pos.y,
                                hunter_target.pos.x,
                                hunter_target.pos.y,
                                0.8,
                            )
                        )
            else:
                hunter_target = None
            nearest_monster = (
                hunter_target
                if enemy.variant == "HUNTER" and hunter_target is not None
                else self._nearest(enemy.pos, living_monsters)
            )
            if nearest_monster is None:
                continue

            distance = enemy.pos.distance_to(nearest_monster.pos)
            if distance <= enemy.attack_range:
                if enemy.attack_cooldown <= 0:
                    nearest_monster.take_damage(enemy.attack_damage)
                    enemy.attack_cooldown = 1.0 / enemy.attack_speed
            elif enemy.root_timer <= 0:
                direction = nearest_monster.pos - enemy.pos
                if direction.length() > 0:
                    enemy.pos += (
                        direction.normalize()
                        * enemy.movement_speed
                        * enemy.boss_speed_multiplier()
                        * dt
                    )
                    enemy.pos.x = max(enemy.radius, min(WINDOW_WIDTH - enemy.radius, enemy.pos.x))
                    enemy.pos.y = max(enemy.radius, min(WINDOW_HEIGHT - enemy.radius, enemy.pos.y))
                    enemy.rect.center = enemy.pos

        self.projectiles.update(dt)
        for projectile in list(self.projectiles):
            if not projectile.alive:
                projectile.kill()
                continue
            for enemy in enemies:
                if enemy.alive and projectile.rect.colliderect(enemy.rect):
                    enemy.take_damage(projectile.damage)
                    self.damage_numbers.append(
                        (
                            enemy.pos.x,
                            enemy.pos.y - 12,
                            projectile.damage,
                            0.8,
                        )
                    )
                    self.hit_effects.append((enemy.pos.x, enemy.pos.y, 0.12))
                    projectile.kill()
                    break

        self.hit_effects = [
            (x, y, remaining - dt)
            for x, y, remaining in self.hit_effects
            if remaining - dt > 0
        ]
        self.damage_numbers = [
            (x, y - dt * 18, damage, remaining - dt)
            for x, y, damage, remaining in self.damage_numbers
            if remaining - dt > 0
        ]
        for effect in self.boss_effects:
            effect["duration"] -= dt
        self.boss_effects = [
            effect for effect in self.boss_effects
            if effect["duration"] > 0
        ]
        self.chain_links = [
            (x1, y1, x2, y2, remaining - dt)
            for x1, y1, x2, y2, remaining in self.chain_links
            if remaining - dt > 0
        ]

    @staticmethod
    def _nearest(position: pygame.Vector2, entities: list) -> object | None:
        candidates = [entity for entity in entities if getattr(entity, "alive", True)]
        if not candidates:
            return None
        return min(candidates, key=lambda entity: position.distance_to(entity.pos))
