# m2mcollectibles.com

Website for M2M Collectibles LLC (Pittsburgh, PA). We buy Magic: The Gathering, Pokémon, One Piece and Disney Lorcana cards.

- `src/` page content (HTML fragments with a few header lines)
- `tools/build.py` wraps each page in the shared header and footer and writes `docs/`
- `docs/` the finished site, served by GitHub Pages
- `archive/shopify-site/` word-for-word copy of the old Shopify site (Dec 25, 2026)

To change a page: edit it in `src/`, run `python3 -I tools/build.py`, commit `src/` and `docs/` together.
