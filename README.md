# BAZSET homepage

Static GitHub Pages homepage. Open `index.html` locally to preview. No build step or external dependencies are required.

## Edit links

The project cards and Patreon link are in `index.html`. MiSTer and Analogue Pocket link to BAZSET projects. Game Bub is marked as coming soon and has no link yet. The Core Workshop section shows the four newest Pocket releases, read from `workshop.html`.

The supplied banner is `assets/bazset-banner.png`. The gold logo and workbench art are `assets/bazset-gold.jpg` and `assets/bazset-workbench.png`. Colors and responsive layout are in `styles.css`.

## Core Workshop

The gallery is generated from the public OpenFPGA catalogue and its What’s New dates. The refresh also adds public MiSTer MRA game definitions. Run `python tools/build-workshop-gallery.py` with GitHub CLI authenticated to refresh the cards and game artwork. Review the resulting changes before publishing. Dates reflect matching public updates and may include documentation updates. A multicore gets one card per platform and its sub games get none; MiSTer multicore folders are listed in `MULTICORES` in `tools/build-mister-gallery.py`. MiSTer cards use matched marquees, BAZSET Pocket artwork, or the COMAD marquee for EXPRO-02 games. Artwork sources and unresolved matches are recorded in tools/mister-art-fallbacks.json. The RSS feed is maintained separately in `workshop-feed.xml`.

MiSTer core pages can show their own pictures: add them under `assets/shots/<page id>/` and list them in `assets/shots/shots.json`.

## Pocket Manager

Every released Pocket card and core page promotes BAZSET Pocket Manager automatically (`easyInstall` in `core-view.js`). It links to the Patreon explainer post and to the Pocket Manager download page, not a version, so new versions need no change here.

## Publishing

The site is published from the `main` branch of `bazset/bazset.github.io` using GitHub Pages at `https://bazset.github.io/`.
