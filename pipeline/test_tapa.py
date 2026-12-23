"""Con el sitio servido: uv run --with playwright python pipeline/test_tapa.py [puerto]"""
import sys
from playwright.sync_api import sync_playwright


def probar(puerto):
    url = f"http://127.0.0.1:{puerto}/"
    errores = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(reduced_motion="reduce")
        page.set_default_timeout(7000)
        page.on("pageerror", lambda e: errores.append(str(e)))
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
        page.add_init_script("""
          Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw Error()}}});
          Object.defineProperty(navigator,'canShare',{value:()=>true});
          Object.defineProperty(navigator,'share',{value:async d=>{
            window.enviado=d; throw new DOMException('Cancelado','AbortError');
          }});
        """)
        page.goto(url)
        assert page.locator("#musica").get_attribute("aria-pressed") == "false"
        enlaces = page.eval_on_selector("#bolillero", """t => [...t.content.querySelectorAll('a')]
          .map(a => new URL(a.getAttribute('href'), location.href).href)""")
        for ancho in (1280, 375, 320, 768, 899, 900, 1024):
            page.set_viewport_size({"width": ancho, "height": 812})
            page.wait_for_function("n => [...document.querySelectorAll('.oreja')].filter(e=>e.offsetWidth).length === n",
                                   arg=2 if ancho >= 900 else 0)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), ancho
        page.locator(".elegir-musica").select_option("zamba")
        page.locator("#musica").click()
        page.wait_for_function("document.querySelector('.oreja-der figcaption').textContent === 'Bombo legüero'")
        page.wait_for_function("performance.getEntriesByType('resource').some(r=>r.name.includes('zamba.mp3'))")
        assert page.locator("#musica").get_attribute("aria-pressed") == "true"
        page.locator("#musica").click()
        assert page.locator("#musica").get_attribute("aria-pressed") == "false"
        ronda = [page.locator("#sorpresa a").evaluate("a => a.href")]
        for _ in enlaces:
            page.locator("#sortear").click()
            ronda.append(page.locator("#sorpresa a").evaluate("a => a.href"))
        assert sorted(ronda[:-1]) == sorted(enlaces) and ronda[-1] != ronda[-2]
        page.set_viewport_size({"width": 320, "height": 812})
        page.locator("#cerca-q").fill("Bella Vista")
        page.locator("#cerca-q").press("Enter")
        page.locator(".cerca-opciones a").first.wait_for()
        assert page.locator(".cerca-opciones a").count() == 32
        page.locator(".cerca-opciones a").first.click()
        page.locator(".cerca-ficha").wait_for()
        page.reload()
        page.locator(".cerca-ficha").wait_for()
        assert "15 provincias" in page.locator(".cerca-ficha").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for link in enlaces:
            if "/recortes/" not in link:
                continue
            page.goto(link)
            page.locator(".tema").click()
            page.locator("#copiar").click()
            canon = page.locator('link[rel="canonical"]').get_attribute("href")
            assert page.locator(".compartir input").input_value() == canon
            page.locator("#compartir").click()
            assert page.evaluate("window.enviado.url") == canon
            assert page.locator(".compartir input").is_hidden()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), link
        assert not errores, errores
        browser.close()
        print(f"ok {puerto}: edición adaptable, {len(enlaces)} bolillas, música, localidad y recortes")


if __name__ == "__main__":
    probar(int(sys.argv[1]) if sys.argv[1:] else 8765)
