import asyncio
import sys

import pygame

from game.game_manager import GameManager
from settings import FPS, TITLE, WINDOW_HEIGHT, WINDOW_WIDTH


_browser_canvas_size: tuple[int, int] | None = None


def _create_display() -> pygame.Surface:
    return pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))


def _configure_browser_canvas() -> None:
    global _browser_canvas_size
    if sys.platform != "emscripten":
        return

    import platform

    canvas = platform.window.canvas
    document = platform.window.document
    document.documentElement.style.setProperty("overflow", "hidden", "important")
    document.body.style.setProperty("overflow", "hidden", "important")
    document.body.style.setProperty("background-color", "#18221e", "important")

    width = platform.window.innerWidth
    height = platform.window.innerHeight
    size = (width, height)
    if size == _browser_canvas_size:
        return
    _browser_canvas_size = size

    style = canvas.style
    canvas.width = WINDOW_WIDTH
    canvas.height = WINDOW_HEIGHT
    style.setProperty("position", "fixed", "important")
    style.setProperty("display", "block", "important")
    style.setProperty("object-fit", "contain", "important")
    style.setProperty("image-rendering", "auto", "important")
    style.setProperty("top", "0", "important")
    style.setProperty("left", "0", "important")
    style.setProperty("right", "0", "important")
    style.setProperty("bottom", "0", "important")
    style.setProperty("touch-action", "manipulation", "important")
    canvas.setAttribute("tabindex", "1")
    canvas.focus()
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
        style.setProperty("margin", "0", "important")
        style.removeProperty("transform")

    style.setProperty("width", f"{canvas_width:g}px", "important")
    style.setProperty("height", f"{canvas_height:g}px", "important")


async def main() -> None:
    pygame.init()
    pygame.display.set_caption(TITLE)
    screen = _create_display()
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
