import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
        pg.on("console", lambda m: print("console:", m.text[:200]))
        await pg.goto("http://127.0.0.1:8765/index.html")
        for i in range(24):
            await asyncio.sleep(5)
            t = await pg.inner_text("body")
            print(i, len(t), t[:200].replace("\n"," | "))
            if len(t) > 300 and "載入" not in t[:100]: break
        await pg.screenshot(path="shots/home.png", full_page=False)
        print(await pg.evaluate("location.href"))
        links = await pg.evaluate("Array.from(document.querySelectorAll('a,button')).map(a=>[a.tagName,a.innerText.trim().slice(0,40),a.getAttribute('href')]).slice(0,80)")
        for l in links: print(l)
        await b.close()
asyncio.run(main())
