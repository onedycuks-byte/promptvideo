#!/usr/bin/env python3
"""Combined browser test for skinned bones and facial morph animation."""
import json
import pathlib
import subprocess
import sys
import time
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent

def main():
    server = subprocess.Popen([sys.executable, "-m", "http.server", "8768", "--bind", "127.0.0.1"],
                              cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.5)
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto("http://127.0.0.1:8768/combined_character_runtime_integration.html", wait_until="load")
            page.wait_for_function("window.__NASSAURUS_COMBINED_TEST__ !== undefined", timeout=30000)
            result = page.evaluate("window.__NASSAURUS_COMBINED_TEST__")
            browser.close()
        if errors:
            raise SystemExit("Browser page errors: " + "; ".join(errors))
        if result.get("status") != "PASS":
            raise SystemExit(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()

if __name__ == "__main__":
    main()
