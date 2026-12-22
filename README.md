# Monster Squad

A Pygame monster-squad survival game, packaged for desktop browsers and mobile
browsers with Pygbag.

## Play online

The GitHub Pages build is deployed from the `main` branch by the workflow in
`.github/workflows/deploy-pages.yml`.

Play now: <https://orlielacerona.github.io/MonsterGameBeta/>

## Run locally

For desktop:

```powershell
python -m pip install -r requirements.txt
python main.py
```

For a browser build:

```powershell
python -m pip install -r requirements-web.txt
python -m pygbag --build main.py
```

The browser output is generated in `build/web`.

## Controls and saves

- Open **Optional New Player Tutorial** from the main menu for a walkthrough.
- **Controls** cycles through Auto, PC, and Mobile; Auto detects touch pointers.
- Desktop: drag monsters to move them; right-click to inspect.
- Mobile: tap **Tap inspect**, then a monster; drag a monster to move it. The
  inspect button is hidden in PC mode.
- The game rotates the playfield in portrait mode to keep its landscape layout.
- Desktop progression is stored in `meta_progress.json`.
- Browser progression is stored in that site's local storage and is not synced
  with desktop saves or other devices.
