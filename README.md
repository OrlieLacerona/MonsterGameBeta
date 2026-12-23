# Monster Squad

A Pygame monster-squad survival game, packaged for desktop browsers and mobile
browsers with Pygbag.

## Run locally

For desktop:

```powershell
python -m pip install -r requirements.txt
python main.py
```

On Windows, double-click `run_game.bat`. It finds Python, installs dependencies
when needed, and starts the game.

On macOS, open Terminal and run the launcher once to mark it executable:

```sh
chmod +x run_game.command
./run_game.command
```

After that, double-click `run_game.command` in Finder. macOS requires Python 3
and may ask you to allow the terminal application to run the launcher.

For a browser build:

```powershell
python -m pip install -r requirements-web.txt
python -m pygbag --build main.py
```

The browser output is generated in `build/web`.

## Controls and saves

- Open **Optional New Player Tutorial** from the main menu for a walkthrough.
- Open **Enemy Encyclopedia** from the main menu to view discovered enemies.
- **Controls** cycles through Auto, PC, and Mobile; Auto detects touch pointers.
- Desktop: drag monsters to move them; right-click to inspect.
- Mobile: tap **Tap inspect**, then a monster; drag a monster to move it. The
  inspect button is hidden in PC mode.
- The game rotates the playfield in portrait mode to keep its landscape layout.
- Desktop progression is stored in `meta_progress.json`.
- Browser progression is stored in that site's local storage and is not synced
  with desktop saves or other devices.
