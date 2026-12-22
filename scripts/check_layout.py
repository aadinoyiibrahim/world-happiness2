"""Capture stable dashboard regions and compare to reviewed Chrome baselines."""

import asyncio
import base64
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

from choreographer import Browser
from PIL import Image, ImageChops

URL = "http://127.0.0.1:18634"
BASE = Path("tests/screenshots")
OUT = Path("outputs/screenshots")


async def capture() -> None:
    for _ in range(60):
        try:
            with urlopen(URL + "/_stcore/health", timeout=1) as response:
                if response.status == 200:
                    break
        except OSError:
            await asyncio.sleep(0.25)
    else:
        raise RuntimeError("Local dashboard did not start")
    OUT.mkdir(parents=True, exist_ok=True)
    BASE.mkdir(parents=True, exist_ok=True)
    async with Browser() as browser:
        for name, width, height, route, ready in (
            ("desktop", 1440, 480, "", "Countries surveyed"),
            ("mobile", 390, 780, "", "Countries surveyed"),
            ("comparison", 1200, 820, "?view=Countries", "World mean in"),
        ):
            tab = await browser.create_tab()
            await tab.send_command(
                "Emulation.setDeviceMetricsOverride",
                dict(width=width, height=height, deviceScaleFactor=1, mobile=False),
            )
            await tab.send_command(
                "Emulation.setEmulatedMedia",
                {
                    "features": [
                        {"name": "prefers-color-scheme", "value": "dark"},
                        {"name": "prefers-reduced-motion", "value": "reduce"},
                    ]
                },
            )
            await tab.send_command("Page.navigate", {"url": URL + "/" + route})
            for _ in range(100):
                await asyncio.sleep(0.25)
                response = await tab.send_command(
                    "Runtime.evaluate",
                    {"expression": "document.body?.innerText", "returnByValue": True},
                )
                if ready in str(response):
                    break
            else:
                raise RuntimeError(f"Unable to render {name}: {response}")
            await asyncio.sleep(3)
            shot = await tab.send_command("Page.captureScreenshot", {"format": "png"})
            actual = OUT / f"{name}.png"
            actual.write_bytes(base64.b64decode(shot["result"]["data"]))
            if name == "mobile":
                # A missing slider changes less than 1% of the full viewport.
                with Image.open(actual) as phone:
                    track = phone.convert("RGB").crop((45, 530, 310, 610))
                    if not any(
                        sum(
                            b > r + 70
                            for r, g, b in (track.getpixel((x, y)) for x in range(track.width))
                        )
                        > 150
                        for y in range(track.height)
                    ):
                        raise AssertionError("Mobile year slider missing or displaced")
            expected = BASE / actual.name
            if "--update" in sys.argv:
                expected.write_bytes(actual.read_bytes())
                continue
            diff = ImageChops.difference(
                Image.open(expected).convert("RGB"), Image.open(actual).convert("RGB")
            )
            changed = sum(diff.convert("L").histogram()[32:]) / (width * height)
            print(f"{name} · {changed:.2%} changed")
            if changed > 0.01:
                diff.save(OUT / f"{name}-diff.png")
                raise AssertionError(f"Check {OUT} for {name} layout changes")


if __name__ == "__main__":
    with subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "streamlit_app.py",
            "--server.headless=true",
            "--server.address=127.0.0.1",
            "--server.port=18634",
        ]
    ) as app:
        try:
            asyncio.run(capture())
        finally:
            app.terminate()
