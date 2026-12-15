import asyncio, json, sys, re
from playwright.async_api import async_playwright
ROUTES = json.loads(open(sys.argv[1]).read())
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1.6)
        await pg.goto("http://127.0.0.1:8765/index.html"); await asyncio.sleep(12)
        res = {}
        for name, r in ROUTES:
            await pg.evaluate(f"location.hash={json.dumps(r)}")
            for _ in range(25):
                await asyncio.sleep(2)
                t = await pg.inner_text("main")
                if "載入中" not in t and "計算中" not in t: break
            await asyncio.sleep(2)
            await pg.evaluate("""() => { for (const e of document.querySelectorAll('body *')) { const p=getComputedStyle(e).position; if((p==='sticky'||p==='fixed') && e.querySelector('input')) e.style.display='none'; } }""")
            # top-of-page viewport
            await pg.evaluate("window.scrollTo(0,0)")
            await pg.screenshot(path=f"sec/{name}__top.png")
            # sections: elements whose first heading-like child; use main's direct descendants with class containing card/section
            info = await pg.evaluate("""() => {
              const m=document.querySelector('main'); const out=[];
              const cands=[...m.querySelectorAll('section, [class*="card"], [class*="Card"], [class*="panel"], [class*="Panel"]')];
              for (const e of cands){ const r=e.getBoundingClientRect(); if(r.height<120||r.width<700) continue;
                 // skip if ancestor already in list
                 if(out.some(o=>o.el.contains(e))) continue;
                 out.push({el:e, h:(e.innerText||'').trim().split('\\n')[0].slice(0,40), y:r.top+scrollY, hgt:r.height}); }
              window.__secs=out.map(o=>o.el); return out.map(o=>({h:o.h,y:o.y,hgt:o.hgt}));}""")
            res[name] = info
            for i, s in enumerate(info):
                el = await pg.evaluate_handle(f"window.__secs[{i}]")
                try: await el.as_element().screenshot(path=f"sec/{name}__{i:02d}.png")
                except Exception as e: print("fail", name, i, e)
            print(name, [(s['h'], int(s['hgt'])) for s in info])
        json.dump(res, open("sec.json", "w"), ensure_ascii=False, indent=1)
        await b.close()
asyncio.run(main())
