"""Exercise the static site with synthetic data in desktop and mobile Chromium."""

import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from editor_core import Save
from sample import make_save


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def audit(context, base, errors):
    """Block unexpected traffic before it leaves the browser."""
    origin = urlsplit(base)

    def route_request(route):
        request = route.request
        target = urlsplit(request.url)
        if (
            (target.scheme, target.netloc) != (origin.scheme, origin.netloc)
            or request.method != "GET"
            or request.post_data_buffer is not None
            or target.query
            or target.path.lower().endswith(".sav")
        ):
            errors.append(f"Unexpected request: {request.method} {request.url}")
            route.abort()
        else:
            route.continue_()

    def console(message):
        if message.type == "error":
            errors.append(message.text)

    context.route("**/*", route_request)
    context.on("console", console)


def idle(page):
    expect(page.locator("body.busy")).to_have_count(0)


def layout(page, screen):
    page.evaluate("async () => { await document.fonts.ready }")
    widths = page.evaluate(
        """() => [document.documentElement, ...document.querySelectorAll('dialog[open]')]
            .map(el => [el.tagName, el.scrollWidth, el.clientWidth])"""
    )
    for element, content, viewport in widths:
        check(
            content <= viewport + 1,
            f"{screen}: {element} overflows horizontally ({content} > {viewport})",
        )


def language(page, code):
    page.locator(f"button[data-action={code}]").click()
    idle(page)
    expect(page.locator("html")).to_have_attribute("lang", re.compile(f"^{code}(-|$)"))
    expect(page.locator(f"button[data-action={code}]")).to_be_focused()


def open_file(page, name, data):
    page.locator("input#file").set_input_files(
        {"name": name, "mimeType": "application/octet-stream", "buffer": data}
    )


def tab(page, name):
    control = page.locator(f'[data-tab="{name}"]')
    control.click()
    expect(control).to_have_attribute("aria-current", "page")
    expect(control).to_be_focused()
    idle(page)
    layout(page, name)


def submit(page, form, field, value):
    page.locator(f"form#{form} #{field}").fill(str(value))
    page.locator(f"form#{form} button[type=submit]").click()
    idle(page)
    expect(page.locator("[data-action=undo]")).to_be_enabled()


def download(page, name):
    page.locator("[data-action=download]").click()
    sheet = page.locator("dialog#sheet")
    expect(sheet).to_be_visible()
    sheet.locator("input[name=filename]").fill(name)
    layout(page, "download")
    with page.expect_download() as pending:
        sheet.locator("button[type=submit]").click()
    file = pending.value
    check(file.suggested_filename == name + ".sav", "Unexpected download name")
    data = file.path().read_bytes()
    idle(page)
    expect(sheet).not_to_be_visible()
    return data


def exercise(page, base):
    page.goto(base)
    language(page, "en")
    layout(page, "home")
    open_file(page, "Invalid.sav", b"invalid")
    sheet = page.locator("dialog#sheet")
    expect(sheet).to_be_visible()
    expect(sheet).to_contain_text("Check these files")
    sheet.locator("[data-action=cancel]").click()
    expect(sheet).not_to_be_visible()
    idle(page)
    expect(page.locator("#workspace .session")).to_have_count(0)

    raw = make_save(world=True, items=True)
    open_file(page, "Sample.sav", raw)
    expect(page.locator("h1")).to_contain_text("Sample")
    idle(page)
    sections = page.locator("[data-tab]").evaluate_all(
        "buttons => buttons.map(b => b.dataset.tab)"
    )
    check({"stats", "campaign", "magic"} <= set(sections), "Missing editor tabs")
    for name in sections:
        tab(page, name)

    tab(page, "stats")
    expect(page.locator("#Strength")).to_have_value("10")
    expect(page.locator("#xp-limit")).to_contain_text("Level 16")
    page.locator("#level").select_option("16")
    expect(page.locator("#xpValue")).to_have_value("195000")
    page.locator("form#xp button[type=submit]").click()
    idle(page)
    expect(page.locator("#level")).to_have_value("16")
    page.locator("[data-action=undo]").click()
    idle(page)
    expect(page.locator("#xpValue")).to_have_value("0")
    expect(page.locator("#level")).to_have_value("1")
    page.locator("#Strength").fill("17")
    page.locator("[data-action=download]").click()
    expect(sheet).to_contain_text("Unapplied changes")
    expect(sheet.locator("input[name=filename]")).to_have_count(0)
    sheet.locator("[data-action=cancel]").click()
    expect(page.locator("#Strength")).to_have_value("17")
    page.locator("#xpValue").fill("350")
    submit(page, "abilities", "Strength", 18)
    expect(page.locator("#xpValue")).to_have_value("350")
    expect(page.locator("#level")).to_have_value("")
    page.locator("[data-tab=campaign]").click()
    expect(sheet).to_contain_text("Unapplied changes")
    sheet.locator("button[type=submit]").click()
    expect(page.locator("#coin1")).to_have_value("2")
    language(page, "pt")
    tab(page, "stats")
    expect(page.locator("#Strength")).to_have_value("18")
    page.locator("[data-action=download]").click()
    sheet.locator("input[name=filename]").fill("Teste.sav")
    sheet.locator("button[type=submit]").click()
    expect(sheet).to_contain_text("sem a extensão .sav")
    sheet.locator("[data-action=cancel]").click()
    tab(page, "campaign")
    expect(page.locator("#coin1")).to_have_value("2")
    submit(page, "coins", "coin1", 99)
    language(page, "en")
    tab(page, "campaign")
    expect(page.locator("#coin1")).to_have_value("99")
    page.locator("[data-action=undo]").click()
    idle(page)
    expect(page.locator("#coin1")).to_have_value("2")
    submit(page, "coins", "coin1", 1357)
    tab(page, "stats")
    expect(page.locator("#Strength")).to_have_value("18")

    title = "Sample Edited"
    exported = download(page, title)
    expected = Save(raw).edit({0: {"Strength": 18}}, coins={1: 1357}, new_name=title)
    check(
        Save(exported).data == Save(expected).data,
        "Downloaded save differs from core edits",
    )
    page.locator("[data-action=close]").click()
    expect(sheet).to_contain_text("Closing discards this working copy")
    sheet.locator("[data-action=cancel]").click()
    page.evaluate("window.stopEditorWorker()")
    expect(sheet).to_contain_text("Undo history has been cleared")
    sheet.locator("[data-action=cancel]").click()
    expect(page.locator("[data-action=undo]")).to_be_disabled()
    check(download(page, title) == exported, "Worker recovery changed the save")
    page.locator("[data-action=reset]").click()
    sheet.locator("button[type=submit]").click()
    idle(page)
    expect(page.locator("#Strength")).to_have_value("10")
    open_file(page, title + ".sav", exported)
    expect(page.locator("h1")).to_contain_text(title)
    idle(page)
    tab(page, "stats")
    expect(page.locator("#Strength")).to_have_value("18")
    tab(page, "campaign")
    expect(page.locator("#coin1")).to_have_value("1357")
    tab(page, "magic")
    page.locator("select#profile").select_option("CastSpellWarlock")
    expect(page.locator("select#profile")).to_be_focused()
    page.locator("select#profile").select_option("CastSpellWizard")
    page.locator("[data-action=grant]").click()
    idle(page)
    remove = page.locator("[data-action=remove-rep]")
    expect(remove).to_be_enabled()
    layout(page, "wizard")
    remove.click()
    confirm = page.locator("dialog#sheet[open] button[type=submit]")
    if confirm.is_visible():
        confirm.click()
    idle(page)
    expect(page.locator("[data-action=remove-rep]:enabled")).to_have_count(0)
    return len(sections)


def run(browser, base, width, height, mobile):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        is_mobile=mobile,
        has_touch=mobile,
        accept_downloads=True,
        service_workers="block",
    )
    errors = []
    try:
        audit(context, base, errors)
        page = context.new_page()
        # Deliver a worker failure without crashing the browser or its test runner.
        page.add_init_script(
            """window.Worker = class extends Worker {
              constructor(...args) {
                super(...args);
                window.stopEditorWorker = () => {
                  this.terminate();
                  this.dispatchEvent(new ErrorEvent("error"));
                };
              }
            }"""
        )
        page.set_default_timeout(60000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("websocket", lambda ws: errors.append(f"Unexpected socket: {ws.url}"))
        sections = exercise(page, base)
    finally:
        context.close()
        if errors:
            print("\n".join(errors), file=sys.stderr)
    check(not errors, "Browser or network errors")
    print(f"Passed {width}x{height}, {sections} tabs and download verification")


if __name__ == "__main__":
    expect.set_options(timeout=60000)
    with sync_playwright() as playwright:
        chromium = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        try:
            run(chromium, sys.argv[1], 1366, 768, False)
            run(chromium, sys.argv[1], 375, 812, True)
        finally:
            chromium.close()
