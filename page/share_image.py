"""Draw the 1200 x 630 share picture from src/share.html and homepage-card.html.

python3 -B page/share_image.py                writes page/share-counted-three-times.png
python3 -B page/share_image.py --also FILE    also writes the picture to FILE

This is the only step that needs a package and a browser: Playwright and Google Chrome.
The page, the replay and the tests do not need it.
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
NAME = "share-counted-three-times.png"

if __name__ == "__main__":
    options = argparse.ArgumentParser(description="Draw the share picture.")
    options.add_argument("--also", type=Path, metavar="FILE", help="write a second copy here")
    also = options.parse_args().also
    card = (HERE / "homepage-card.html").read_text(encoding="utf-8")
    html = (HERE / "src" / "share.html").read_text(encoding="utf-8").replace("{{CARD}}", card)
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1200, "height": 630})
        page.set_content(html)
        picture = page.screenshot(path=HERE / NAME)
        browser.close()
    if also:
        also.write_bytes(picture)
    print(f"{NAME}: {len(picture):,} bytes")
