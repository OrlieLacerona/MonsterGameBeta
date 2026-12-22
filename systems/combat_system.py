import pygame

from entities.enemy import Enemy
from entities.monster import Monster
from entities.projectile import Projectile


class CombatSystem:
    def __init__(self) -> None:
        self.projectiles: pygame.sprite.Group = pygame.sprite.Group()
        self.hit_effects: list[tuple[float, float, float]] = []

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
            if monster.is_melee:
                contact_range = monster.radius + nearest_enemy.radius + 2
                if distance <= contact_range:
                    if monster.attack_cooldown <= 0:
                        nearest_enemy.take_damage(monster.attack_damage)
                        self.hit_effects.append(
                            (nearest_enemy.pos.x, nearest_enemy.pos.y, 0.12)
                        )
                        monster.attack_cooldown = 1.0 / monster.attack_speed
                else:
                    direction = nearest_enemy.pos - monster.pos
                    if direction.length() > 0:
                        monster.pos += direction.normalize() * monster.movement_speed * dt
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
                    monster.pos += direction.normalize() * monster.movement_speed * dt
                    monster.rect.center = monster.pos

        for enemy in enemies:
            if not enemy.alive or enemy.stun_timer > 0:
                continue
            nearest_monster = self._nearest(enemy.pos, [m for m in monsters if m.alive])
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
                    enemy.pos += direction.normalize() * enemy.movement_speed * dt
                    enemy.rect.center = enemy.pos

        self.projectiles.update(dt)
        for projectile in list(self.projectiles):
            if not projectile.alive:
                projectile.kill()
                continue
            for enemy in enemies:
                if enemy.alive and projectile.rect.colliderect(enemy.rect):
                    enemy.take_damage(projectile.damage)
                    self.hit_effects.append((enemy.pos.x, enemy.pos.y, 0.12))
                    projectile.kill()
                    break

        self.hit_effects = [
            (x, y, remaining - dt)
            for x, y, remaining in self.hit_effects
            if remaining - dt > 0
        ]

    @staticmethod
    def _nearest(position: pygame.Vector2, entities: list) -> object | None:
        candidates = [entity for entity in entities if getattr(entity, "alive", True)]
        if not candidates:
            return None
        return min(candidates, key=lambda entity: position.distance_to(entity.pos))
