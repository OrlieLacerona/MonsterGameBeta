import pygame


class InputManager:
    def __init__(self) -> None:
        self.dragged_monster = None
        self.drag_offset = pygame.Vector2()

    def handle_event(self, event: pygame.event.Event, monsters: list) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = pygame.Vector2(event.pos)
            for monster in reversed(monsters):
                if (
                    monster.alive
                    and not monster.sleeping
                    and not getattr(monster, "hex_curse_timer", 0.0) > 0
                    and monster.rect.collidepoint(event.pos)
                ):
                    self.dragged_monster = monster
                    self.drag_offset = mouse_pos - monster.pos
                    monster.dragging = True
                    break

        elif event.type == pygame.MOUSEMOTION and self.dragged_monster is not None:
            mouse_pos = pygame.Vector2(event.pos)
            target_pos = mouse_pos - self.drag_offset
            desired_pos = target_pos - self.dragged_monster.pos
            self.dragged_monster.pos += desired_pos
            self.dragged_monster.pos.x = max(
                18,
                min(1262, self.dragged_monster.pos.x),
            )
            self.dragged_monster.pos.y = max(
                18,
                min(702, self.dragged_monster.pos.y),
            )
            self.dragged_monster.rect.center = self.dragged_monster.pos

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragged_monster is not None:
                self.dragged_monster.dragging = False
                self.dragged_monster.held_position = False
                self.dragged_monster.pos.update(
                    max(18, min(1262, self.dragged_monster.pos.x)),
                    max(18, min(702, self.dragged_monster.pos.y)),
                )
                self.dragged_monster.rect.center = self.dragged_monster.pos
                self.dragged_monster = None
