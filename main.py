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
        canvas_width = width * 16 / 9
        canvas_height = width
        style.setProperty("margin", "0", "important")
        style.setProperty(
            "transform",
            "translate(calc(50vw - 50%), calc(50vh - 50%)) rotate(90deg)",
            "important",
        )
    else:
        scale = min(width / WINDOW_WIDTH, height / WINDOW_HEIGHT)
        canvas_width = WINDOW_WIDTH * scale
        canvas_height = WINDOW_HEIGHT * scale
        style.setProperty("margin", "auto", "important")
        style.removeProperty("transform")

    style.setProperty("width", f"{canvas_width}px", "important")
    style.setProperty("height", f"{canvas_height}px", "important")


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
