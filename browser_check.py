from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
    )
    t = b.new_page()
    t.set_default_timeout(4000)
    errors = []
    t.on("pageerror", lambda error: errors.append(error))
    t.goto("http://127.0.0.1:8000")
    t.fill("[name=name]", "tester")
    t.fill("[type=password]", "temporary-ci-only")
    t.click("#login button")
    t.click("#new")
    for i in ["event", "zone", "camera"]:
        t.fill("[name=" + i + "]", i)
    t.click("#station .primary")
    t.wait_for_selector("#list span")
    t.click("#start")
    t.wait_for_selector('#state:text-is("CAMERA")')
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
    t.set_viewport_size(dict(width=375, height=812))
    assert t.evaluate("document.body.scrollWidth") <= 375
    t.click("#exit")
    t.wait_for_selector("#login")
    assert not errors, errors
    print("logout ok")
