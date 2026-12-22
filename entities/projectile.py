import pygame

from settings import PROJECTILE_COLOR


class Projectile(pygame.sprite.Sprite):
    def __init__(self, start: pygame.Vector2, target: pygame.Vector2, damage: float) -> None:
        super().__init__()
        self.image = pygame.Surface((8, 8), pygame.SRCALPHA)
        pygame.draw.circle(self.image, PROJECTILE_COLOR, (4, 4), 4)
        self.rect = self.image.get_rect(center=start)
        self.pos = pygame.Vector2(start)
        direction = target - self.pos
        self.velocity = direction.normalize() * 420.0 if direction.length() > 0 else pygame.Vector2()
        self.damage = damage
        self.alive = True

    def update(self, dt: float) -> None:
        self.pos += self.velocity * dt
        self.rect.center = self.pos
        if (
            self.rect.right < 0
            or self.rect.left > 1280
            or self.rect.bottom < 0
            or self.rect.top > 720
        ):
            self.alive = False
