"""Offline browser check; requires system Chromium and three short playable MP4s.

uv run --no-project --with playwright python tests/player.py /path/to/clip-directory
The directory must contain a1.mp4, a2.mp4 and a3.mp4. No files are served or copied.
"""

import argparse
import shutil
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import expect, sync_playwright

PLAYER = (
    Path(__file__).resolve().parents[1]
    / "custom_components/santa_mission_control/www"
    / "cctv.html"
)
BASE = "http://localhost/santa_mission_control/"
LOCAL = "http://localhost/local/santa/"
CLIPS = [f"a{i}.mp4" for i in range(1, 4)]


def check(browser, media, screenshots):
    page = browser.new_page(viewport={"width": 720, "height": 540})
    errors, requests, missing = [], [], set()
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    def serve(route):
        url = route.request.url
        if route.request.resource_type == "document" and url.startswith(player_url):
            return route.fulfill(path=PLAYER, content_type="text/html")
        name = url.removeprefix(clip_base)
        if name not in CLIPS:
            errors.append(f"Unexpected request: {url}")
            return route.abort()
        requests.append(name)
        if name in missing:
            return route.fulfill(status=404, body="Missing")
        return route.fulfill(path=media / name, content_type="video/mp4")

    page.route("**/*", serve)
    page.add_init_script("""
        window.events = [];
        for (const type of ['playing', 'ended']) {
          document.addEventListener(type, e => {
            // Buffering can resume playback without changing clips.
            const name = e.target.src.split('/').pop();
            const previous = events.at(-1);
            if (type === 'playing' && previous?.[0] === type && previous[1] === name) return;
            events.push([type, name]);
          }, true);
        }
    """)

    player_url = clip_base = BASE

    def load(count, *, base=BASE, clips=None, safe="", **params):
        nonlocal player_url, clip_base
        player_url = base + "cctv.html"
        clip_base = clips or base
        requests.clear()
        query = urlencode({"count": count, **params}, doseq=True, safe=safe)
        page.goto(player_url + "?" + query)

    def capture(name):
        assert page.evaluate(
            "document.documentElement.scrollWidth <= innerWidth && "
            "document.documentElement.scrollHeight <= innerHeight"
        )
        if screenshots:
            page.screenshot(path=screenshots / f"{name}.png")

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    video = page.locator("video")
    load(3, clips=LOCAL, folder="/local/santa/", lang="fr", safe="/")
    expect(page.locator("html")).to_have_attribute("lang", "fr")
    expect(page.get_by_role("status")).to_have_text("En lecture")
    expect(video).to_have_accessible_name("Images de la caméra du pôle Nord")
    assert video.get_attribute("src") in ["/local/santa/" + name for name in CLIPS]
    button("Pause").click()
    expect(button("Lire")).to_be_visible()
    button("Passer").click()
    expect(button("Pause")).to_be_visible()
    assert requests[0] != requests[-1], requests
    page.set_viewport_size({"width": 320, "height": 240})
    capture("french")

    load(1, clips=LOCAL + "cams_2-A/", folder="/local/santa/cams_2-A", lang="el")
    expect(page.locator("html")).to_have_attribute("lang", "el")
    expect(page.get_by_role("status")).to_have_text("Αναπαραγωγή")
    expect(video).to_have_accessible_name("Πλάνα κάμερας του Βόρειου Πόλου")
    expect(button("Παράλειψη")).to_be_disabled()
    button("Παύση").click()
    expect(button("Αναπαραγωγή")).to_be_visible()
    capture("greek")
    load(1, base=LOCAL, lang="constructor")
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(button("Pause")).to_be_visible()
    assert video.get_attribute("src") == "a1.mp4"
    print(
        "PASS custom clip directories, standalone relative files, French, Greek and English fallback"
    )

    for folder in (
        "",
        "santa/",
        "//example.org/",
        "https://example.org/",
        "/other/",
        "/local/../private/",
        "/local/%2e%2e/",
        "/local/a//b/",
        "/local/./",
        "/local/a\\b/",
        "/local/é/",
        "/local/a?b",
        "/local/a#b",
        "/local/a b/",
        ["/local/santa/", "//example.org/"],
    ):
        load(3, folder=folder, lang="fr")
        expect(page.get_by_role("alert")).to_contain_text("/local/")
        expect(button("Réessayer")).to_be_disabled()
        expect(button("Passer")).to_be_disabled()
        assert video.get_attribute("src") is None and not requests, folder
    assert not errors, errors
    print("PASS invalid folders fail closed without requesting clips")
    page.set_viewport_size({"width": 720, "height": 540})
    load(3)
    assert video.get_attribute("src") in CLIPS
    page.wait_for_function(
        "events.length && document.querySelector('video').currentTime > 0"
    )
    assert video.evaluate(
        "v => v.muted && v.autoplay && v.playsInline && !v.loop && v.videoWidth > 0"
    )
    capture("playing")
    button("Pause").press("Space")
    expect(button("Play")).to_be_visible()
    paused = video.evaluate("v => [v.currentSrc, v.currentTime]")
    page.wait_for_timeout(350)
    assert video.evaluate("v => v.paused && [v.currentSrc, v.currentTime]") == paused
    page.set_viewport_size({"width": 320, "height": 240})
    capture("paused")
    button("Play").press("Enter")
    expect(button("Pause")).to_be_visible()
    button("Skip").press("Enter")
    page.wait_for_function(
        "src => document.querySelector('video').currentSrc !== src", arg=paused[0]
    )
    expect(button("Pause")).to_be_visible()
    expect(button("Skip")).to_be_focused(timeout=1000)
    print("PASS muted inline autoplay, responsive layout, keyboard pause/play and skip")

    # Accelerate real decoding, without synthesizing ended events or seeking.
    load(3)
    video.evaluate("v => { v.defaultPlaybackRate = v.playbackRate = 4; }")
    page.wait_for_function("events.length >= 7")
    events = page.evaluate("events.slice(0, 7)")
    assert [kind for kind, _ in events] == ["playing", "ended"] * 3 + ["playing"], (
        events
    )
    for i in range(0, 6, 2):
        assert events[i][1] == events[i + 1][1] != events[i + 2][1], events
    print("PASS natural transitions:", events)

    load(1)
    video.evaluate("v => { v.defaultPlaybackRate = v.playbackRate = 4; }")
    page.wait_for_function("events.length >= 3")
    assert page.evaluate("events.slice(0, 3)") == [
        [k, "a1.mp4"] for k in ("playing", "ended", "playing")
    ]
    print("PASS single clip replay")

    # Force the first selection to be missing, then exhaust all sources.
    page.add_init_script("Math.random = () => 0")
    missing.add("a1.mp4")
    load(3)
    expect(button("Pause")).to_be_visible()
    assert requests[0] == "a1.mp4" and requests[-1] in CLIPS[1:], requests
    missing.update(CLIPS)
    for count, expected in [(2, CLIPS[:2]), (3, CLIPS), ("999999999", CLIPS)]:
        load(count)
        expect(button("Retry")).to_be_visible()
        page.wait_for_timeout(350)
        assert sorted(requests) == expected, requests
    capture("missing")
    missing.clear()
    button("Retry").click()
    expect(button("Pause")).to_be_visible()
    print(
        "PASS missing clip recovery, invalid count fallback, bounded failure and retry"
    )

    # Simulate a restrictive WebView for the initial play attempt only.
    page.add_init_script("""
        const nativePlay = HTMLMediaElement.prototype.play;
        HTMLMediaElement.prototype.play = function () {
          this.autoplay = false;
          HTMLMediaElement.prototype.play = nativePlay;
          return Promise.reject(new DOMException('Autoplay blocked', 'NotAllowedError'));
        };
    """)
    load(3)
    expect(button("Play")).to_be_visible()
    expect(video).to_have_js_property("controls", True)
    capture("blocked")
    button("Play").click()
    expect(button("Pause")).to_be_visible()
    load(3)
    expect(video).to_have_js_property("controls", True)
    button("Skip").click()
    expect(button("Pause")).to_be_visible()
    assert requests[0] != requests[-1], requests
    assert not errors, errors
    print("PASS autoplay fallback, local-only requests, no page errors")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    assert PLAYER.is_file(), f"Missing player: {PLAYER}"
    for clip in CLIPS:
        assert (args.media / clip).is_file(), f"Missing test fixture: {clip}"
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", chromium.version)
        check(chromium, args.media, args.screenshots)
        chromium.close()
