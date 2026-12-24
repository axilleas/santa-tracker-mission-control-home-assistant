"""Offline Chromium check: uv run --no-project --with playwright python tests/card.py

Set TINY_SANTA_DIR to a local TinyJettyApps checkout to exercise its real module.
"""

import os
import shutil
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WWW = ROOT / "custom_components/santa_mission_control/www"
CARD = WWW / "santa-mission-control-card.js"
BASE = "http://localhost/"
CAM = BASE + "santa_mission_control/"
TRACKER = BASE + "santa_tracker/"


def check(browser, upstream):
    page = browser.new_page(viewport={"width": 960, "height": 1100})
    page.set_default_timeout(6000)
    errors, loads = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def serve(route):
        url = route.request.url
        if url == BASE:
            return route.fulfill(content_type="text/html", body="<!doctype html><body>")
        if url.startswith(CAM + CARD.name + "?"):
            return route.fulfill(path=CARD, content_type="text/javascript")
        if url.startswith(CAM + "cctv.html?count="):
            loads.append(url)
            name = "cctv.html"
        elif url.startswith(BASE + "local/workshop/a"):
            name = url.rsplit("/", 1)[-1]
        elif url in [CAM + f"a{i}.mp4" for i in range(1, 4)]:
            name = url.removeprefix(CAM)
        elif upstream and url.startswith(TRACKER):
            file = (upstream / url.removeprefix(TRACKER)).resolve()
            if file.is_relative_to(upstream) and file.is_file():
                return route.fulfill(path=file)
            errors.append(url)
            return route.abort()
        else:
            errors.append(url)
            return route.abort()
        return route.fulfill(path=WWW / name)

    page.route("**/*", serve)
    page.goto(BASE)
    page.evaluate("""async () => {
      await import('/santa_mission_control/santa-mission-control-card.js?1');
      await import('/santa_mission_control/santa-mission-control-card.js?2');
      window.card = document.createElement('santa-mission-control-card');
      window.root = card.shadowRoot;
      window.ha = {states: {}, entities: {}};
      for (const key of ['status','location']) {
        const id = 'sensor.santa_' + key;
        ha.entities[id] = {entity_id:id, platform:'santa_tracker', translation_key:key};
        ha.states[id] = {state:'pre_flight', attributes:{clock:{offset_ms:0, speed:1,
          real_anchor_ms:0, virtual_anchor_ms:0}}};
      }
      window.update = values => {
        for (const [k,v] of Object.entries(values))
          ha.states['sensor.santa_mission_control_'+k] = {state:String(v)};
        card.hass = {...ha};
      };
      card.setConfig({});
      update({preview:'on', progress:41, elapsed:3723, speed:123, weight:5, altitude:202,
        homes:1200000000, chimneys:939, laughs:111, cookies:77, milk:12, pies:23,
        carrots:49, recent_stops:'<img src=x>', beer:987654});
      document.body.append(card);
    }""")
    assert page.evaluate("customCards.filter(c=>c.type===card.localName).length") == 1
    panel = page.locator("ha-card").first
    assert page.locator(".dial").count() == 4
    expect(panel).to_have_attribute("data-layout", "hybrid")
    expect(panel).to_contain_text("TinyJettyApps")
    expect(panel).to_contain_text("01:02:03")
    expect(page.locator("#mode")).to_be_visible()
    expect(panel).to_contain_text("<img src=x>")
    assert not page.evaluate("root.querySelector('img')")
    assert "beer" not in panel.inner_text().lower()
    if upstream:
        page.evaluate("import('/santa_tracker/santa-tracker-card.js').then(()=>true)")
        expect(page.locator("santa-village")).to_be_visible()
    else:
        page.evaluate("""customElements.define('santa-tracker-card', class extends HTMLElement {
          setConfig(c){this.config=c; this.calls=(this.calls||0)+1;}
          set hass(h){this.latest=h;}
        })""")
    page.wait_for_function("""() => {
      window.tracker = root.querySelector('santa-tracker-card');
      window.frame = root.querySelector('iframe');
      window.video = frame?.contentDocument?.querySelector('video');
      return tracker && video?.videoWidth && video.currentTime>0;
    }""")
    if upstream and (preview := os.getenv("CARD_SCREENSHOT")):
        page.set_viewport_size({"width": 1440, "height": 1100})
        page.evaluate("""() => {
          document.body.style.background = '#080f1c';
          for (const id of Object.keys(ha.states)) {
            if (id.startsWith('sensor.santa_mission_control_')) ha.states[id].state = '0';
          }
          ha.states['sensor.santa_takeoff'] = {state:new Date(Date.now()+3600000).toISOString()};
          ha.states['sensor.santa_presents_delivered'] = {state:'0'};
          ha.states['sensor.santa_location'].state='North Pole';
          update({preview:'off', distance:0, weight:350000, recent_stops:'—',upcoming_stops:'—'});
        }""")
        page.wait_for_timeout(650)
        page.locator("santa-mission-control-card").screenshot(path=preview)
    for width in [1440, 980, 960, 640, 320, 420, 1440]:
        page.set_viewport_size({"width": width, "height": 1300})
        if width >= 980:
            assert page.evaluate("""() => {
              const rect = id => card.el(id).getBoundingClientRect();
              return rect('overview').right < rect('tracker').left &&
                rect('tracker').right < rect('cctv').left &&
                rect('tracker').top === rect('cctv').top;
            }""")
        page.evaluate('card.setConfig({}); update({speed:321, preview:"off"})')
        assert page.evaluate("""document.documentElement.scrollWidth <= innerWidth &&
          frame.contentDocument.documentElement.scrollHeight <= frame.clientHeight &&
          frame.contentDocument.documentElement.scrollWidth <= frame.clientWidth &&
          tracker.clientHeight >= 200 && frame.clientHeight >= 220 &&
          tracker === root.querySelector('santa-tracker-card') &&
          video === root.querySelector('iframe').contentDocument.querySelector('video')""")
    assert len(loads) == 1
    if not upstream:
        assert page.evaluate("tracker.calls===1 && tracker.latest.states===ha.states")
    expect(panel).to_contain_text("321 km/h")
    expect(page.locator("#mode")).to_be_hidden()
    page.evaluate("card.hidden=true")
    page.wait_for_function("video.paused && !tracker.isConnected")
    page.evaluate("card.hidden=false")
    page.wait_for_function("!video.paused && tracker.isConnected")
    page.evaluate('video.pause(); update({speed:"unavailable"})')
    assert page.evaluate("video.paused")
    expect(panel).not_to_contain_text("321 km/h")
    page.evaluate("""card.setConfig({show_cctv:false,show_tracker:false,show_telemetry:false,
      show_refreshments:false,show_delivery_stats:false})""")
    assert not page.locator("iframe,santa-tracker-card").count()
    for label in ["Cookies", "Altitude", "Chimneys"]:
        assert label not in panel.inner_text()
    page.evaluate("""ha.states['sensor.test_speed']={state:'456'};
        card.setConfig({entity_prefix:'sensor.test_'});""")
    expect(panel).to_contain_text("456 km/h")
    page.wait_for_function("""() => {
      window.lastVideo=root.querySelector('iframe')?.contentDocument?.querySelector('video');
      return lastVideo?.currentTime>0;
    }""")
    page.evaluate("""() => {
      card.setConfig({layout:'capcom',show_alcohol:true,units:'imperial'});
      ha.states['sensor.santa_mission_control_progress'].attributes = {
        targets:{cookies:900000,carrots:180000},speed_multiplier:1,phase:'flying'};
      ha.states['sensor.santa_presents_delivered']={state:'500'};
      update({elapsed:45000, cookies:450000, speed:1609.344, distance:1609.344,
        upcoming_stops:'Lyon, Paris', recent_stops:'Oslo'});
    }""")
    assert not page.locator("santa-tracker-card").count()
    expect(panel).to_contain_text("Lyon")
    expect(panel).to_contain_text("1,000 mi")
    expect(panel).to_contain_text("Beer")
    if page.evaluate("document.fullscreenEnabled"):
        page.locator("#expand").click()
        page.wait_for_function("card.matches(':fullscreen')")
        page.locator("#expand").click()
        page.wait_for_function("!document.fullscreenElement")
    expect(panel).to_contain_text("500")
    page.wait_for_function(
        "root.querySelector('[data-value=cookies]').textContent !== '450,000'"
    )
    page.evaluate(
        "card.setConfig({layout:'compact',animated_counters:false,language:'fr'})"
    )
    expect(panel).to_contain_text("Carottes")
    assert (
        page.evaluate(
            "root.querySelector('[data-value=cookies]').textContent.replace(/\\D/g,'')"
        )
        == "450000"
    )
    expect(page.locator("#gauges")).to_be_hidden()
    page.evaluate("""() => {
      const loc = ha.states['sensor.santa_location'].attributes;
      const now = Date.now();
      loc.from_stop={departure:now-5000,presents_delivered:500};
      loc.to_stop={arrival:now+5000,departure:now+9000,presents_delivered:1500};
      card.setConfig({layout:'capcom'});
    }""")
    assert 649 <= int(page.locator("[data-value=presents]").inner_text()) <= 675
    page.evaluate("""() => {
      const loc = ha.states['sensor.santa_location'].attributes;
      delete loc.from_stop; delete loc.to_stop;
    }""")
    page.emulate_media(reduced_motion="reduce")
    page.evaluate("card.setConfig({theme:'light'}); card.refresh()")
    expect(panel).to_have_class("light")
    expect(page.locator("[data-value=cookies]")).to_have_text("450,000")
    page.evaluate(
        "card.setConfig({show_map:false,show_gauges:false,show_flight_path:false,language:'el'})"
    )
    expect(panel).to_contain_text("Καρότα")
    assert not page.locator("santa-tracker-card").count()
    expect(page.locator("#flight_path")).to_be_hidden()
    assert page.evaluate("""() => {
      try { card.setConfig({cctv_folder:'//site.invalid/private'});return false; }
      catch {return true;}
    }""")
    page.evaluate("card.setConfig({cctv_folder:'/local/workshop/',cctv_count:2})")
    expect(page.locator("iframe")).to_have_attribute(
        "src", "/santa_mission_control/cctv.html?count=2&folder=%2Flocal%2Fworkshop%2F"
    )
    page.evaluate("card.setConfig({})")
    page.wait_for_function("""() => {
      window.lastVideo=root.querySelector('iframe')?.contentDocument?.querySelector('video');
      return lastVideo?.currentTime>0;
    }""")
    page.evaluate("""() => {
      ha.states['sensor.santa_next_stop'] = {state:'Stale stop'};
      update({upcoming_stops:'—'});
    }""")
    expect(page.locator("#upcoming_stops")).to_have_text("Stale stop")
    page.evaluate(
        "ha.states['sensor.santa_mission_control_progress'].attributes.phase='landed';card.refresh()"
    )
    expect(page.locator("#upcoming_stops")).to_have_text("—")
    assert page.evaluate("""['show_tracker','show_gauges'].every(key =>
      card.constructor.getConfigForm().schema.find(field=>field.name===key).default === true)""")
    page.evaluate("card.remove()")
    page.wait_for_function("lastVideo.paused")
    assert not errors, errors
    print(
        "PASS:",
        upstream or "test tracker",
        "• responsive layout, video, lifecycle, state updates",
    )
    page.close()


if __name__ == "__main__":
    assert CARD.is_file(), CARD
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print("Chromium", browser.version)
        check(browser, None)
        if checkout := os.environ.get("TINY_SANTA_DIR"):
            check(
                browser,
                Path(checkout).resolve() / "custom_components/santa_tracker/www",
            )
        browser.close()
