import asyncio
import sys

import pygame

from game.game_manager import GameManager
from settings import FPS, TITLE, WINDOW_HEIGHT, WINDOW_WIDTH


_browser_canvas_size: tuple[int, int] | None = None


def _configure_browser_canvas() -> None:
    global _browser_canvas_size
    if sys.platform != "emscripten":
        return

    import platform

    canvas = platform.window.canvas
    width = platform.window.innerWidth
    height = platform.window.innerHeight
    size = (width, height)
    if size == _browser_canvas_size:
        return
    _browser_canvas_size = size

    style = canvas.style
    if width < height:
        style.setProperty("width", f"{width * 16 / 9}px", "important")
        style.setProperty("height", f"{width}px", "important")
        style.setProperty("position", "absolute", "important")
        style.setProperty("left", "50%", "important")
        style.setProperty("top", "50%", "important")
        style.setProperty("margin", "0", "important")
        style.setProperty(
            "transform",
            "translate(-50%, -50%) rotate(90deg)",
            "important",
        )
    else:
        for property_name in ("width", "height", "position", "left", "top", "margin", "transform"):
            style.removeProperty(property_name)


async def main() -> None:
    pygame.init()
    pygame.display.set_caption(TITLE)
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()
    game = GameManager(screen)
    await asyncio.sleep(0)
    _configure_browser_canvas()

    running = True
    canvas_check_elapsed = 0.0
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        canvas_check_elapsed += dt
        if canvas_check_elapsed >= 0.25:
            _configure_browser_canvas()
            canvas_check_elapsed = 0.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                game.handle_event(event)

        game.update(dt)
        game.draw()
        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
