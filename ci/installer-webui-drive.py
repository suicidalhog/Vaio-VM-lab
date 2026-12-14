#!/usr/bin/env python3
"""Drive Anaconda WebUI 90 using selectors from the upstream test suite.
Host must be a disposable CI runner. Browser connects only to the fixed local relay.
Never target a real computer, a disk other than the fresh VM disk, or a remote URL.
"""
import json,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
URL="http://127.0.0.1:18780/cockpit/@localhost/anaconda-webui/index.html"
ORIGIN="http://127.0.0.1:18780/"
PREFIX="anaconda-screen-"
NEXT="#installation-next-btn"
def main():
    evidence=Path(sys.argv[1]);evidence.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        ctx=browser.new_context(viewport={"width":1280,"height":800},locale="en-US",service_workers="block")
        ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(ORIGIN) else route.abort())
        page=ctx.new_page()
        page.set_default_timeout(60000)
        def snap(stage):
            page.screenshot(path=str(evidence/(stage+".png")))
            (evidence/(stage+".txt")).write_text(page.locator("body").inner_text()[:30000])
        def visible(selector):
            loc=page.locator(selector);loc.wait_for(state="visible");return loc
        def enabled_next(expected=None):
            b=visible(NEXT+":not([aria-disabled=true]):not([disabled])")
            if expected is not None:
                assert b.inner_text().strip()==expected
            b.click()
        def step(s):
            page.wait_for_function("(s)=>window.location.hash==='#/'+s",arg=PREFIX+s)
        try:
            page.goto(URL,wait_until="domcontentloaded")
            step("language");snap("01-language")
            enabled_next("Next")
            step("method")
            # Strict empty-disk scenario and exact sole target.
            visible("#anaconda-screen-method-target-disk-vda")
            assert page.locator('[id^="anaconda-screen-method-target-disk-"]').count()==1
            visible("#anaconda-screen-method-scenario-erase-all:checked")
            snap("02-method")
            enabled_next("Next")
            step("storage-configuration");snap("03-storage")
            enabled_next("Next")
            step("review")
            visible("#anaconda-screen-review-target-storage")
            assert page.locator("#anaconda-screen-review-target-storage #disk-vda").count()==1
            assert page.locator("#anaconda-screen-review-target-storage [id^='disk-']").count()==1
            assert page.locator("#anaconda-screen-review-next-confirmation-checkbox").count()==0,"unexpected existing-data confirmation"
            snap("04-review")
            (evidence/"review-verified.json").write_text(json.dumps({"target":"vda","scenario":"erase-all","existing_data_confirmation":False}))
            enabled_next("Erase data and install")
            step("progress")
            snap("05-install-start")
            page.locator(".anaconda-screen-progress-status-success button").filter(has_text="Reboot").wait_for(state="visible",timeout=1800000)
            snap("06-install-complete")
            (evidence/"installer-success.json").write_text(json.dumps({"anaconda_progress_success":True}))
            print("VAIO_WEBUI_INSTALL_COMPLETE",flush=True)
            # Reboot using the installer itself. QEMU -no-reboot exits on reset.
            # Persist completion before clicking; transport may close on reboot.
            try:
                page.locator(".anaconda-screen-progress-status-success button").filter(has_text="Reboot").click(timeout=15000)
                print("VAIO_WEBUI_REBOOT_REQUESTED",flush=True)
            except Exception as exc:
                print("VAIO_WEBUI_REBOOT_TRANSPORT "+repr(exc),flush=True)
        except Exception:
            try:snap("failure")
            except Exception:pass
            raise
        finally:browser.close()
if __name__=="__main__":main()
