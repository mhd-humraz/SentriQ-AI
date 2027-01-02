import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
    )
    t = b.new_page()
    t.set_default_timeout(12000)
    errors = []
    t.on("pageerror", lambda error: errors.append(error))
    t.goto("http://127.0.0.1:8000")
    t.fill("[name=name]", "tester")
    t.fill("[type=password]", "temporary-ci-only")
    t.click("#login button")
    t.click("#new")
    for i in ["event", "zone", "camera"]:
        t.fill("#station [name=" + i + "]", i)
    t.click("#station .primary")
    t.wait_for_selector("#list span")
    t.fill("#area [name=event]", "event")
    t.fill("#area [name=zone]", "zone")
    for k, v in [("lat", "10"), ("lon", "76"), ("radius", "50")]:
        t.fill("#area [name=" + k + "]", v)
    t.click("#area button")
    t.get_by_text("10, 76 · 50 m").wait_for()
    t.click("#start")
    t.wait_for_selector('#state:text-is("CAMERA")')
    t.click(".analysis summary")
    t.check("[name=restricted]")
    if os.getenv("TEST_MODELS"):
        t.check("[name=hazards]")
        t.check("[name=dense]")
    t.fill("[name=area]", "50")
    t.check("[name=history]")
    t.select_option("[name=station]", index=1)
    t.fill("[name=sessionLabel]", "Browser demo")
    t.click("#sample")
    t.wait_for_selector(".restriction")
    t.wait_for_selector("#result section.restriction")
    t.wait_for_selector("#result img")
    t.wait_for_selector("#result .measures strong")
    t.wait_for_selector(".score-panel")
    t.click("#sample")
    print(t.inner_text("#state"), t.inner_text("#message"))
    t.once("dialog", lambda dialog: dialog.accept())
    t.click("#record")
    t.wait_for_timeout(1500)
    with t.expect_download() as clip:
        t.click("#record")
    assert clip.value.path().stat().st_size > 0
    t.click("#stop")
    t.set_input_files("#file", clip.value.path())
    t.wait_for_selector('#state:text-is("LOCAL FILE")')
    t.click("#stop")
    print("Clip download and playback passed")
    t.once("dialog", lambda d: d.accept())
    t.set_input_files("#upload-file", clip.value.path())
    t.click("#library .item button:first-child")
    t.wait_for_selector('#state:text-is("SHARED")')
    t.click(".analyze")
    t.wait_for_selector(".report strong")
    t.click("#stop")
    t.once("dialog", lambda d: d.accept())
    t.click("[aria-label='Remove clip']")
    t.wait_for_selector("#library .item", state="detached")
    print("Shared library passed")
    if t.locator(".feed").count():
        t.click(".feed")
        t.wait_for_selector('#state:text-is("NETWORK")', timeout=25000)
        print("Network camera passed")
        t.click("#stop")
    t.click("#history .bar button")
    t.wait_for_selector(
        '#history select option:has-text("Browser demo")', state="attached"
    )
    t.select_option("#history select", index=1)
    t.wait_for_selector("#history .trend")
    t.click("#operations .ops-title button")
    t.select_option("#operations .ops-grid select", index=1)
    for lang in ("en", "ml", "hi"):
        t.fill("#alerts textarea[name=" + lang + "]", "Browser test")
    t.click("#alerts .primary")
    t.wait_for_selector("#alerts .incident")
    for lang in ("en", "ml", "hi"):
        assert "Browser test" in t.locator("#alerts .incident p[lang=" + lang + "]").inner_text()
    if t.get_by_role("button", name="Approve test alert").count():
        t.once("dialog", lambda d: d.accept())
        t.get_by_role("button", name="Approve test alert").click()
        t.get_by_text("PUBLISHED", exact=True).wait_for()
        t.get_by_role("button", name="Cancel alert").click()
        t.get_by_text("CANCELLED", exact=True).wait_for()
    t.set_viewport_size(dict(width=375, height=812))
    assert t.evaluate("document.body.scrollWidth") <= 375
    t.click("#exit")
    t.wait_for_selector("#login")
    assert not errors, errors
    print("logout ok")
