"""Check the built API reference for horizontal overflow in Chrome."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, nargs="+", help="Sphinx HTML output directories")
    roots = parser.parse_args().html
    failures = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page()
        # Local assets only. Analytics and external widgets are not part of this check.
        page.route("http*://**/*", lambda route: route.abort())
        for root in roots:
            api = root.resolve() / "api"
            if not (api / "index.html").is_file():
                parser.error(f"Missing API index in {root}")
            paths = sorted(api.rglob("*.html"))
            for path in paths:
                page.goto(path.as_uri())
                page.locator('[role="main"] h1').first.wait_for(state="attached")
                for width in (320, 375):
                    page.set_viewport_size({"width": width, "height": 800})
                    page.evaluate("document.fonts.ready")
                    actual = page.evaluate("document.documentElement.scrollWidth")
                    if actual > width:
                        failures.append(f"{path} at {width}px: {actual}px")
            print(f"Checked {len(paths)} API pages in {root} at 320 and 375 px")
        browser.close()
    if failures:
        raise SystemExit("Horizontal overflow:\n" + "\n".join(failures))


if __name__ == "__main__":
    main()
