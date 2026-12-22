"""A Chrome window with its own profile, kept in .browser-profile/.

You log in to Facebook and X in it once (`househunt login`); later runs reuse
those sessions. It is separate from your everyday Chrome profile.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import BrowserContext, sync_playwright

PROFILE_DIR = Path(__file__).resolve().parent.parent / ".browser-profile"


@contextmanager
def open_browser(headless: bool = False):
    PROFILE_DIR.mkdir(exist_ok=True)
    with sync_playwright() as p:
        ctx: BrowserContext = p.chromium.launch_persistent_context(
            str(PROFILE_DIR),
            channel="chrome",  # the installed Google Chrome, not a test build
            headless=headless,
            viewport={"width": 1280, "height": 900},
            locale="en-IN",
            timezone_id="Asia/Kolkata",
        )
        try:
            yield ctx
        finally:
            ctx.close()


def _logged_in(ctx: BrowserContext) -> tuple[bool, bool]:
    names = {(c["name"], c["domain"].lstrip(".")) for c in ctx.cookies()}
    fb = ("c_user", "facebook.com") in names  # Facebook's logged-in user cookie
    x = ("auth_token", "x.com") in names       # X's session cookie
    return fb, x


def login(timeout_min: float = 15) -> bool:
    """Open Facebook and X login pages; return once Facebook is logged in.

    Waits for Facebook's session cookie (and gives X a short extra wait once
    Facebook is in), so it needs no terminal input. Returns False on timeout.
    """
    import time

    with open_browser(headless=False) as ctx:
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        fb, x = _logged_in(ctx)
        if not fb:
            page.goto("https://www.facebook.com/login")
        if not x:
            ctx.new_page().goto("https://x.com/i/flow/login")
        print("A Chrome window is open. Log in to Facebook (required) and X (optional).", flush=True)
        end = time.time() + timeout_min * 60
        fb_since = None
        while time.time() < end:
            fb, x = _logged_in(ctx)
            if fb and fb_since is None:
                fb_since = time.time()
                print("Facebook: logged in." + ("" if x else " Waiting up to 3 min for X…"), flush=True)
            if fb and (x or time.time() - fb_since > 180):
                print(f"Done. Facebook: yes, X: {'yes' if x else 'no'}. Sessions saved in .browser-profile/", flush=True)
                page.wait_for_timeout(3000)  # let the site finish writing its cookies
                return True
            time.sleep(2)
        print(f"!!! Timed out after {timeout_min} min. Facebook: {'yes' if fb else 'NO'}, X: {'yes' if x else 'NO'}", flush=True)
        return fb
