import asyncio
import sys

import pygame

from game.game_manager import GameManager
from settings import FPS, TITLE, WINDOW_HEIGHT, WINDOW_WIDTH


_browser_canvas_size: tuple[int, int] | None = None


def _create_display() -> pygame.Surface:
    flags = pygame.RESIZABLE
    if sys.platform != "emscripten":
        flags |= pygame.SCALED
    return pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), flags)


def _display_blit_rect(display_size: tuple[int, int]) -> pygame.Rect:
    display_width, display_height = display_size
    scale = min(
        display_width / WINDOW_WIDTH,
        display_height / WINDOW_HEIGHT,
    )
    width = max(1, int(WINDOW_WIDTH * scale))
    height = max(1, int(WINDOW_HEIGHT * scale))
    return pygame.Rect(
        (display_width - width) // 2,
        (display_height - height) // 2,
        width,
        height,
    )


def _draw_scaled(display: pygame.Surface, canvas: pygame.Surface) -> None:
    display.fill((10, 16, 14))
    blit_rect = _display_blit_rect(display.get_size())
    scaled = pygame.transform.smoothscale(canvas, blit_rect.size)
    display.blit(scaled, blit_rect)


def _scale_mouse_event(event: pygame.event.Event, display: pygame.Surface) -> pygame.event.Event:
    if not hasattr(event, "pos"):
        return event
    blit_rect = _display_blit_rect(display.get_size())
    x, y = event.pos
    if not blit_rect.collidepoint(x, y):
        return pygame.event.Event(event.type, {**event.dict, "pos": (-1, -1)})
    canvas_x = int((x - blit_rect.x) * WINDOW_WIDTH / blit_rect.width)
    canvas_y = int((y - blit_rect.y) * WINDOW_HEIGHT / blit_rect.height)
    return pygame.event.Event(event.type, {**event.dict, "pos": (canvas_x, canvas_y)})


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
    display = _create_display()
    canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)).convert_alpha()
    clock = pygame.time.Clock()
    game = GameManager(canvas)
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
                if event.type in (
                    pygame.MOUSEMOTION,
                    pygame.MOUSEBUTTONDOWN,
                    pygame.MOUSEBUTTONUP,
                ):
                    event = _scale_mouse_event(event, display)
                game.handle_event(event)

        game.update(dt)
        game.draw()
        _draw_scaled(display, canvas)
        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
