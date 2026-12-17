# Playwright sada appky Servis – v34 Nový termín (zápis do planovac.terminy).
# Supabase je NAHRAZENÁ falešnými daty (page.route, schéma podle hlavičky Accept-Profile / Content-Profile)
# – ostrá DB se nečte ani nemění.
# Spuštění:  python tests\test_terminy.py      (výstup: řádky FAIL + souhrn VŠE OK / N CHYB)
# Screenshoty: tests\screenshots\v34\ (necommitovat)
import json, re, sys, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_planovane import zaznam, RELACE, server, html_se_safe_area, pretece, box, REF, UID, KOREN, d  # noqa: E402

SNIMKY = KOREN / "tests" / "screenshots" / "v35"

# (název, viewport, dpr, mobil, safe-area nahoře, dole)
ZARIZENI = [
    ("iPhone 14 Pro Max", (430, 932), 3, True, 59, 34),
    ("iPhone 13", (390, 844), 3, True, 47, 34),
    ("Pixel 7", (412, 915), 2.625, True, 0, 0),
    ("šířka 320", (320, 640), 2, True, 20, 0),
    ("šířka 390", (390, 760), 2, True, 0, 0),
    ("PC 1440", (1440, 900), 1, False, 0, 0),
    ("PC 1600", (1600, 900), 1, False, 0, 0),
]

T1, T2, T3, T4 = (f"c0000000-0000-4000-8000-00000000000{i}" for i in range(1, 5))
TECHNICI = [{"id": T1, "jmeno": "Jan Novák", "ucet": UID, "aktivni": True},
            {"id": T2, "jmeno": "Petr Svoboda", "ucet": None, "aktivni": True},
            {"id": T3, "jmeno": "Karel Dvořák", "ucet": None, "aktivni": True},
            {"id": T4, "jmeno": "Eva Malá", "ucet": None, "aktivni": True}]
Z1 = "d0000000-0000-4000-8000-000000000001"
M1, M2 = "e0000000-0000-4000-8000-000000000001", "e0000000-0000-4000-8000-000000000002"
J1, J2, J3 = (f"f0000000-0000-4000-8000-00000000000{i}" for i in range(1, 4))
NOVY_ID = "99999999-0000-4000-8000-000000000001"

def firma(prazdne=False):
    if prazdne:
        return {"nepritomnosti": [], "dvojice": [], "materialy": [], "zarizeni": [],
                "zakaznici": [{"id": Z1, "nazev": "Alfa s.r.o.", "adresa": "Tábor, Nádražní 1"}]}
    return {
        "nepritomnosti": [  # dnes: Dvořák celý den dovolená, Svoboda odpoledne lékař
            {"id": "n1", "technik_id": T3, "datum_od": d(0), "datum_do": d(0), "druh": "Dovolená", "cast_dne": "cely"},
            {"id": "n2", "technik_id": T2, "datum_od": d(0), "datum_do": d(0), "druh": "Lékař", "cast_dne": "odpoledne"}],
        "dvojice": [{"id": "p1", "technik_a": T1, "technik_b": T2}, {"id": "p2", "technik_a": T3, "technik_b": T4}],
        "materialy": [{"id": M1, "nazev": "Filtr G4 592×592", "jednotka": "ks"}, {"id": M2, "nazev": "Chladivo R32", "jednotka": "kg"}],
        "zarizeni": [{"id": J1, "zakaznik_id": Z1, "nazev": "Daikin FTXM35", "typ": None, "vyrobce": "Daikin", "umisteni": "kancelář"},
                     {"id": J2, "zakaznik_id": Z1, "nazev": "Atrea Duplex", "typ": None, "vyrobce": "Atrea", "umisteni": None},
                     {"id": J3, "zakaznik_id": "jiny", "nazev": "Cizí jednotka", "typ": None, "vyrobce": None, "umisteni": None}],
        "zakaznici": [{"id": Z1, "nazev": "Alfa s.r.o.", "adresa": "Tábor, Nádražní 1"},
                      {"id": "d0000000-0000-4000-8000-000000000002", "nazev": "Beta a.s.", "adresa": None}],
    }

class Mock:
    def __init__(self, role="admin", prazdne=False, planovac_chyba=False, technici_chyba=False):
        self.role = role; self.planovac_chyba = planovac_chyba; self.technici_chyba = technici_chyba
        self.f = firma(prazdne)
        # Eva Malá má zítra–pozítří jiný termín (fialová tečka); dnes má Novák hotový záznam
        self.terminy = [] if prazdne else [{"id": "t-existujici", "typ": "servis", "datum_od": d(0), "datum_do": d(1), "nazev": "Jiný výjezd",
                                            "stav": "planovano", "termin_technici": [{"technik_id": T4}]}]
        self.zaznamy = [zaznam("a0000000-0000-4000-8000-000000000001", d(-2), zakaznik="Hotový Alfa", technici=["Jan Novák"], prace_hod=2)]
        self.post = []; self.delete = []; self.get = []

    def obsluz(self, route):
        req = route.request
        u = urllib.parse.urlparse(req.url)
        tab = u.path.rsplit("/", 1)[-1]
        h = req.headers
        schema = h.get("accept-profile") or h.get("content-profile") or "public"
        js = lambda o, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(o))
        if "/auth/v1/" in u.path:
            return js({"id": UID, "email": "test@example.com", "aud": "authenticated", "role": "authenticated"})
        if "/storage/v1/" in u.path:
            return js([])
        m = req.method
        if m == "GET": self.get.append(f"{schema}.{tab}")
        if schema in ("planovac", "firma") and self.planovac_chyba:
            return js({"code": "42501", "message": "permission denied for schema " + schema, "hint": None}, 403)
        objekt = "object" in (h.get("accept") or "")
        if schema == "public":
            if tab == "profily":
                p = {"id": UID, "email": "test@example.com", "role": self.role, "aktivni": True, "aplikace": ["servis"]}
                return js(p if objekt else [p])
            if tab == "technici": return js(TECHNICI)
            if tab == "zaznamy":
                if m == "GET": return js(self.zaznamy)
                return route.fulfill(status=201, body="")
            return js([])
        if schema == "firma":
            return js(self.f.get(tab, []))
        if schema == "planovac":
            if m == "GET" and tab == "terminy": return js(self.terminy)
            if m == "POST":
                telo = json.loads(req.post_data or "null")
                self.post.append((tab, telo))
                if tab == "terminy":
                    self.terminy.append({**telo, "id": NOVY_ID, "stav": "planovano", "termin_technici": []})
                    return js({"id": NOVY_ID} if objekt else [{"id": NOVY_ID}], 201)
                if tab == "termin_technici" and self.technici_chyba:
                    return js({"code": "P0001", "message": "Nelze přidělit: Karel Dvořák (dovolená) je v termínu nepřítomen.",
                               "hint": "nepritomnost", "details": None}, 400)
                return route.fulfill(status=201, body="")
            if m == "DELETE":
                self.delete.append((tab, urllib.parse.parse_qs(u.query)))
                self.terminy = [t for t in self.terminy if t["id"] != NOVY_ID]
                return route.fulfill(status=204, body="")
        return js([])

OK = 0; CHYBY = []
def over(zar, nazev, podminka, detail=""):
    global OK
    if podminka: OK += 1
    else:
        CHYBY.append(f"{zar}: {nazev} {detail}"); print(f"FAIL {zar}: {nazev} {detail}")

def otevri_appku(browser, base, zar, **mock_kw):
    nazev, (w, h), dpr, mobil, top, bottom = zar
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, is_mobile=mobil,
                              has_touch=mobil, locale="cs-CZ", service_workers="block")
    mock = Mock(**mock_kw)
    ctx.route(re.compile(rf"https://{REF}\.supabase\.co/.*"), mock.obsluz)
    html = html_se_safe_area(top, bottom)
    ctx.route(re.compile(r".*/index\.html(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html))
    ctx.add_init_script(f"localStorage.setItem('servis-prihlaseni', {json.dumps(RELACE)});")
    page = ctx.new_page()
    chyby_js = []; page.logy = []
    page.on("pageerror", lambda e: chyby_js.append(str(e)))
    page.on("console", lambda m: page.logy.append(m.text))
    page.goto(f"{base}/index.html?debug=1")
    page.wait_for_selector("#seznam .bunka", timeout=15000)
    page.wait_for_function("() => window.planDb !== undefined || true")
    page.wait_for_timeout(300)
    return ctx, page, mock, chyby_js

def otevri_termin(page, mobil):
    if mobil:
        page.click("#btn-novy")
        page.click("#plus-termin")
    else:
        page.click("#btn-termin-velky")
    page.wait_for_selector("#sheet-termin.otevreno")
    page.wait_for_timeout(400)

def tl(page, id):
    return page.locator(f"#t-technici button[data-id='{id}']")

def zapnute(page):
    return page.eval_on_selector_all("#t-technici button.on", "e => e.map(x => x.dataset.id)")

def nastav(page, sel, hodnota):
    page.fill(sel, hodnota)
    page.dispatch_event(sel, "change")
    page.wait_for_timeout(100)

def snimek(page, jmeno):
    SNIMKY.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SNIMKY / f"{jmeno}.png"))

def rozlozeni(nazev, page, w, h, top, bottom, co):
    over(nazev, f"{co}: bez vodorovného přetečení", not page.evaluate(
        "(() => { const s = document.querySelector('#t-obsah'); return s.scrollWidth > s.clientWidth + 1; })()"))
    nb = box(page, "#t-ulozit"); zb = box(page, "#t-zrusit")
    over(nazev, f"{co}: lišta pod safe-area {top}px", nb and zb and nb["y"] >= top and zb["y"] >= top, f"{nb}")
    over(nazev, f"{co}: Uložit/Zrušit ve viewportu", nb and nb["x"] + nb["width"] <= w and zb["x"] >= 0)
    page.evaluate("(() => { const s = document.querySelector('#t-obsah'); s.scrollTop = s.scrollHeight; })()")
    page.wait_for_timeout(250)
    zb2 = box(page, "#t-zadal")
    over(nazev, f"{co}: konec formuláře nad spodním okrajem ({bottom}px)", zb2 and zb2["y"] + zb2["height"] <= h - bottom, str(zb2))
    page.evaluate("document.querySelector('#t-nazev').scrollIntoView({block:'start'})")
    page.wait_for_timeout(200)
    nz = box(page, "#t-nazev")
    lb = page.evaluate("document.querySelector('#sheet-termin .sheet-hlavicka').getBoundingClientRect().bottom")
    over(nazev, f"{co}: pole pod lištou se neschová", nz and nz["y"] >= lb - 0.5, f"{nz} lišta {lb}")
    page.evaluate("document.querySelector('#t-obsah').scrollTop = 0")

def test_zarizeni(browser, base, zar):
    nazev, (w, h), _, mobil, top, bottom = zar
    kratke = nazev.replace(" ", "_")
    ctx, page, mock, chyby_js = otevri_appku(browser, base, zar)
    logy = page.logy
    over(nazev, "verze 35", "verze 35" in page.locator("#prihlaseni .verze").inner_text())
    over(nazev, "debug: počty z plánovače", any("plánovač načten" in l for l in logy), str([l for l in logy if "plánov" in l])[:200])
    over(nazev, "GET planovac.terminy + firma.*", "planovac.terminy" in mock.get and "firma.nepritomnosti" in mock.get
         and "firma.dvojice" in mock.get and "firma.materialy" in mock.get and "firma.zarizeni" in mock.get and "firma.zakaznici" in mock.get, str(mock.get))

    # --- 1. tlačítka
    if mobil:
        over(nazev, "mobil: PC tlačítko Nový termín skryté", not page.locator("#btn-termin-velky").is_visible())
        page.click("#btn-novy")
        page.wait_for_timeout(400)   # animace vyjetí
        over(nazev, "„+“: action sheet Přidat", page.locator("#plus-pozadi").is_visible()
             and page.locator("#plus-pozadi .akce-titul").inner_text() == "Přidat")
        over(nazev, "„+“: Nový termín tučně", "tucne" in (page.get_attribute("#plus-termin", "class") or ""))
        bz = box(page, "#plus-zrusit")
        over(nazev, f"„+“: Zrušit nad spodním okrajem ({bottom}px)", bz and bz["y"] + bz["height"] <= h - bottom, str(bz))
        if nazev in ("iPhone 14 Pro Max", "Pixel 7"): snimek(page, f"{kratke}_1_plus")
        page.click("#plus-zrusit")
        over(nazev, "„+“: Zrušit zavře", not page.locator("#plus-pozadi").is_visible())
        page.click("#btn-novy"); page.click("#plus-zaznam")
        page.wait_for_selector("#sheet.otevreno"); page.wait_for_timeout(300)
        over(nazev, "„+“ → Nový záznam otevře formulář záznamu", page.locator("#sheet-titul").inner_text() == "Nový záznam"
             and not page.locator("#sheet-termin.otevreno").count())
        page.click("#btn-zrusit"); page.wait_for_timeout(400)
    else:
        bn, bt = box(page, "#btn-novy-velky"), box(page, "#btn-termin-velky")
        over(nazev, "PC: Nový termín pod Nový záznam", bn and bt and bt["y"] > bn["y"] + bn["height"] - 1 and abs(bt["width"] - bn["width"]) < 1, f"{bn} {bt}")
        bg = page.evaluate("getComputedStyle(document.querySelector('#btn-termin-velky')).backgroundColor")
        over(nazev, "PC: světle modré pozadí", "0.12" in bg, bg)
        over(nazev, "PC: „+“ v liště skryté", not page.locator("#btn-novy").is_visible())
        # datum z vybraného dne v kalendáři (jen budoucí den)
        budouci = page.eval_on_selector_all(".kal-den:not(.mimo)", f"e => e.map(x => x.dataset.datum).filter(x => x > '{d(0)}')")
        if budouci:
            page.click(f".kal-den[data-datum='{budouci[0]}']"); page.wait_for_timeout(200)
            otevri_termin(page, False)
            over(nazev, "PC: datum = vybraný den kalendáře", page.input_value("#t-datum") == budouci[0], page.input_value("#t-datum"))
            page.click("#t-zrusit"); page.wait_for_timeout(300)
        minuly = page.eval_on_selector_all(".kal-den:not(.mimo)", f"e => e.map(x => x.dataset.datum).filter(x => x < '{d(0)}')")
        if minuly:
            page.click(f".kal-den[data-datum='{minuly[0]}']"); page.wait_for_timeout(200)
            otevri_termin(page, False)
            over(nazev, "PC: minulý vybraný den → dnes", page.input_value("#t-datum") == d(0), page.input_value("#t-datum"))
            page.click("#t-zrusit"); page.wait_for_timeout(300)
        if nazev in ("PC 1440", "PC 1600"): snimek(page, f"{kratke}_1_seznam")

    otevri_termin(page, mobil)
    over(nazev, "formulář: titul Nový termín", page.locator("#sheet-termin .nav-titul").inner_text() == "Nový termín")
    over(nazev, "formulář: datum dnes", page.input_value("#t-datum") == d(0), page.input_value("#t-datum"))
    over(nazev, "formulář: typ servis", "on" in page.get_attribute("#t-typ button[data-v='servis']", "class"))
    over(nazev, "formulář: Zadal = přihlášený technik", page.locator("#t-zadal").inner_text() == "Jan Novák")
    rozlozeni(nazev, page, w, h, top, bottom, "formulář")
    if nazev in ("iPhone 14 Pro Max", "Pixel 7", "PC 1440", "PC 1600"): snimek(page, f"{kratke}_2_formular")

    # --- 3. číselníky s daty viditelné
    over(nazev, "s daty: Materiál vidět", page.locator("#t-sekce-material").is_visible())
    over(nazev, "s daty: Jednotka vidět", page.locator("#t-radek-jednotka").is_visible())
    over(nazev, "s daty: Dvojice vidět", page.locator("#t-blok-dvojice").is_visible() and page.locator("#t-dvojice button").count() == 2)
    over(nazev, "zákazníci v datalistu", page.locator("#t-zakaznici option").count() == 2)

    # --- pravidla techniků (dnes)
    over(nazev, "nepřítomný celý den: přeškrtnutý + disabled", tl(page, T3).is_disabled()
         and "zakaz" in tl(page, T3).get_attribute("class") and "(dovolená)" in tl(page, T3).inner_text())
    over(nazev, "půl dne: jen upozornění", not tl(page, T2).is_disabled() and "(lékař odpol.)" in tl(page, T2).inner_text())
    over(nazev, "jiný výjezd: fialová tečka (termín)", tl(page, T4).locator(".fial").count() == 1)
    over(nazev, "jiný výjezd: fialová tečka (záznam)", tl(page, T1).locator(".fial").count() == 0)
    over(nazev, "dvojice s nepřítomným disabled", page.locator("#t-dvojice button[data-dvojice='1']").is_disabled())
    over(nazev, "admin: nikdo předvybraný", zapnute(page) == [])
    # přepočet při změně data: Dvořák je pozítří volný, Novák měl záznam d(-2)
    nastav(page, "#t-datum", d(-2))
    over(nazev, "změna data: Novák má jiný výjezd (záznam)", tl(page, T1).locator(".fial").count() == 1)
    nastav(page, "#t-datum", d(3))
    over(nazev, "změna data: Dvořák povolen", not tl(page, T3).is_disabled())
    over(nazev, "změna data: dvojice povolena", not page.locator("#t-dvojice button[data-dvojice='1']").is_disabled())

    # --- 2. validace
    page.click("#t-ulozit"); page.wait_for_timeout(200)
    over(nazev, "validace: bez názvu", page.locator("#t-chyba").is_visible() and "název" in page.locator("#t-chyba").inner_text())
    over(nazev, "validace: chyba nahoře (scroll 0)", page.evaluate("document.querySelector('#t-obsah').scrollTop") == 0)
    page.fill("#t-nazev", "Výměna filtrů VZT")
    nastav(page, "#t-datum", "")
    page.click("#t-ulozit"); page.wait_for_timeout(200)
    over(nazev, "validace: bez data", "datum" in page.locator("#t-chyba").inner_text())
    nastav(page, "#t-datum", d(3)); nastav(page, "#t-do", d(2))
    page.click("#t-ulozit"); page.wait_for_timeout(200)
    over(nazev, "validace: Do < Od", "Do je dřív" in page.locator("#t-chyba").inner_text())
    nastav(page, "#t-do", "")
    page.click("#t-dvojice button[data-dvojice='1']"); page.wait_for_timeout(100)   # Dvořák + Malá (d(3) volní)
    over(nazev, "dvojice přidá oba", sorted(zapnute(page)) == sorted([T3, T4]), str(zapnute(page)))
    nastav(page, "#t-do", d(0)); nastav(page, "#t-datum", d(0))   # teď je Dvořák v rozsahu na dovolené
    page.click("#t-ulozit"); page.wait_for_timeout(200)
    over(nazev, "validace: nepřítomný technik", "Karel Dvořák (dovolená)" in page.locator("#t-chyba").inner_text(), page.locator("#t-chyba").inner_text())
    over(nazev, "validace: nic se nezapsalo", not mock.post)
    nastav(page, "#t-datum", d(3)); nastav(page, "#t-do", d(4))
    page.click("#t-dvojice button[data-dvojice='1']"); page.wait_for_timeout(100)   # odebrat dvojici
    over(nazev, "dvojice znovu odebere oba", zapnute(page) == [], str(zapnute(page)))

    # --- uložení: zákazník z evidence → místo, jednotky, materiál, technici
    page.click(f"#t-technici button[data-id='{T1}']"); page.click(f"#t-technici button[data-id='{T2}']")
    page.fill("#t-cas", "08:30")
    page.fill("#t-cislo", "EV-17")
    nastav(page, "#t-zakaznik", "Alfa s.r.o.")
    over(nazev, "zákazník → místo z evidence", page.input_value("#t-misto") == "Tábor, Nádražní 1", page.input_value("#t-misto"))
    over(nazev, "zákazník → toast", "Místo doplněno z evidence" in page.locator("#toast").inner_text())
    over(nazev, "jednotky filtrované zákazníkem", page.locator("#t-jednotka option").count() == 3)
    page.select_option("#t-jednotka", J2)
    page.click("#t-druh button[data-v='oprava']")
    page.select_option("#t-zarizeni", "VZT")
    page.fill("#t-predmet", "Vyměnit filtry")
    page.fill("#t-vyrobce", "Atrea")
    page.select_option("#t-mat", M1); page.select_option("#t-mat", M2)
    page.locator("#t-materialy .t-mnozstvi").nth(1).fill("2,5")
    page.fill("#t-mobil", "777 123 456")
    page.fill("#t-pozn", "Klíče u správce")
    if nazev in ("iPhone 14 Pro Max", "Pixel 7", "PC 1440", "PC 1600"):
        page.evaluate("document.querySelector('#t-technici').scrollIntoView({block:'center'})"); page.wait_for_timeout(150)
        snimek(page, f"{kratke}_3_technici")
    page.click("#t-ulozit")
    page.wait_for_selector("#sheet-termin:not(.otevreno)", timeout=5000)
    page.wait_for_timeout(500)
    tab = [p[0] for p in mock.post]
    over(nazev, "uložení: pořadí terminy → technici → materialy", tab == ["terminy", "termin_technici", "termin_materialy"], str(tab))
    t = dict(mock.post[0][1]) if mock.post else {}
    ocek = {"typ": "servis", "datum_od": d(3), "datum_do": d(4), "nazev": "Výměna filtrů VZT", "ev_cislo": "EV-17",
            "zakaznik_id": Z1, "zarizeni_id": J2, "misto": "Tábor, Nádražní 1", "druh_servisu": "oprava", "typ_zarizeni": "VZT",
            "predmet": "Vyměnit filtry", "vyrobce": "Atrea", "telefon": "777 123 456", "poznamka": "Klíče u správce",
            "zdroj": "kancelar", "adresa": None}
    rozdil = {k: (t.get(k), v) for k, v in ocek.items() if t.get(k) != v}
    over(nazev, "uložení: tělo terminy", not rozdil, str(rozdil))
    over(nazev, "uložení: čas", str(t.get("cas", "")).startswith("08:30"), str(t.get("cas")))
    over(nazev, "uložení: bez vytvoril/stav (výchozí DB)", "vytvoril" not in t and "stav" not in t)
    tt = mock.post[1][1] if len(mock.post) > 1 else []
    over(nazev, "uložení: termin_technici", sorted((r["termin_id"], r["technik_id"]) for r in tt) == sorted([(NOVY_ID, T1), (NOVY_ID, T2)]), str(tt))
    tm = mock.post[2][1] if len(mock.post) > 2 else []
    over(nazev, "uložení: termin_materialy", tm == [{"termin_id": NOVY_ID, "material_id": M1, "mnozstvi": 1, "poradi": 0},
                                                    {"termin_id": NOVY_ID, "material_id": M2, "mnozstvi": 2.5, "poradi": 1}], str(tm))
    over(nazev, "uložení: toast", "Termín uložen" in page.locator("#toast").inner_text())
    over(nazev, "uložení: znovu načteno", mock.get.count("planovac.terminy") >= 2)
    over(nazev, "debug: zápis termínu bez telefonu", any("termín zapsán" in l for l in logy) and not any("777 123 456" in l for l in logy))
    over(nazev, "v32 seznam beze změny", page.locator("#seznam .bunka").count() == 1)

    # --- montáž: servisní pole skrytá, neposílají se
    mock.post.clear()
    otevri_termin(page, mobil)
    page.click("#t-typ button[data-v='montaz']")
    over(nazev, "montáž: popisky", page.locator("#t-l-misto").inner_text() == "Místo montáže" and page.locator("#t-h-prace").inner_text().upper() == "MONTÁŽ")
    over(nazev, "montáž: servisní pole skrytá", not page.locator("#t-druh").is_visible() and not page.locator("#t-sekce-material").is_visible()
         and not page.locator("#t-zarizeni").is_visible() and not page.locator("#t-jednotka").is_visible())
    page.fill("#t-nazev", "Montáž TČ Beta")
    nastav(page, "#t-zakaznik", "Nový zákazník")
    page.fill("#t-misto", "Písek")
    page.click("#t-ulozit")
    page.wait_for_selector("#sheet-termin:not(.otevreno)", timeout=5000)
    t = mock.post[0][1] if mock.post else {}
    over(nazev, "montáž: tělo", t.get("typ") == "montaz" and t.get("datum_do") == d(0) and t.get("druh_servisu") is None
         and t.get("typ_zarizeni") is None and t.get("zarizeni_id") is None and t.get("zakaznik_id") is None, str(t)[:200])
    over(nazev, "zákazník mimo evidenci → místo", t.get("misto") == "Nový zákazník, Písek", str(t.get("misto")))
    over(nazev, "montáž bez techniků/materiálu: jen terminy", [p[0] for p in mock.post] == ["terminy"], str([p[0] for p in mock.post]))
    over(nazev, "bez chyb JS", not chyby_js, str(chyby_js)[:200])
    ctx.close()

    # --- úklid při chybě zápisu techniků (trigger nepritomnost)
    ctx, page, mock, chyby_js = otevri_appku(browser, base, zar, technici_chyba=True)
    otevri_termin(page, mobil)
    page.fill("#t-nazev", "Test úklidu")
    nastav(page, "#t-datum", d(3))
    page.click(f"#t-technici button[data-id='{T1}']")
    page.click("#t-ulozit"); page.wait_for_timeout(700)
    over(nazev, "úklid: termín smazán", any(t == "terminy" and q.get("id") == [f"eq.{NOVY_ID}"] for t, q in mock.delete), str(mock.delete))
    over(nazev, "úklid: chyba z triggeru česky v rámečku", "Nelze přidělit: Karel Dvořák" in page.locator("#t-chyba").inner_text())
    over(nazev, "úklid: formulář zůstal otevřený", page.locator("#sheet-termin.otevreno").count() == 1)
    over(nazev, "úklid: bez chyb JS", not chyby_js, str(chyby_js)[:200])
    ctx.close()

    # --- prázdné číselníky → sekce skryté
    ctx, page, mock, chyby_js = otevri_appku(browser, base, zar, prazdne=True)
    otevri_termin(page, mobil)
    over(nazev, "prázdné: Materiál skrytý", not page.locator("#t-sekce-material").is_visible())
    over(nazev, "prázdné: Jednotka skrytá", not page.locator("#t-radek-jednotka").is_visible())
    over(nazev, "prázdné: Dvojice skryté", not page.locator("#t-blok-dvojice").is_visible())
    over(nazev, "prázdné: technici vidět", page.locator("#t-technici button").count() == 4)
    ctx.close()

    # --- 4. role technik
    ctx, page, mock, chyby_js = otevri_appku(browser, base, zar, role="technik")
    otevri_termin(page, mobil)
    over(nazev, "technik: předvybraný jen on", zapnute(page) == [T1], str(zapnute(page)))
    over(nazev, "technik: ostatní disabled", all(tl(page, x).is_disabled() for x in (T2, T3, T4)) and not tl(page, T1).is_disabled())
    over(nazev, "technik: text místo dvojic", page.locator("#t-dvojice").inner_text() == "Technik plánuje termíny jen pro sebe."
         and page.locator("#t-dvojice button").count() == 0)
    if nazev in ("iPhone 14 Pro Max", "Pixel 7"):
        page.evaluate("document.querySelector('#t-technici').scrollIntoView({block:'center'})"); page.wait_for_timeout(150)
        snimek(page, f"{kratke}_4_technik_role")
    page.fill("#t-nazev", "Můj servis")
    page.click("#t-ulozit")
    page.wait_for_selector("#sheet-termin:not(.otevreno)", timeout=5000)
    t = mock.post[0][1] if mock.post else {}
    over(nazev, "technik: zdroj technik", t.get("zdroj") == "technik", str(t.get("zdroj")))
    over(nazev, "technik: termin_technici = on sám", len(mock.post) > 1 and mock.post[1][1] == [{"termin_id": NOVY_ID, "technik_id": T1}])
    ctx.close()

    # --- plánovač nejde načíst → appka nespadne, termíny skryté
    ctx, page, mock, chyby_js = otevri_appku(browser, base, zar, planovac_chyba=True)
    over(nazev, "bez plánovače: záznamy fungují", page.locator("#seznam .bunka").count() == 1)
    over(nazev, "bez plánovače: body.bez-terminu", page.evaluate("document.body.classList.contains('bez-terminu')"))
    over(nazev, "bez plánovače: toast", "Plánovač" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())
    if mobil:
        page.click("#btn-novy"); page.wait_for_selector("#sheet.otevreno"); page.wait_for_timeout(300)
        over(nazev, "bez plánovače: „+“ rovnou nový záznam", page.locator("#sheet-titul").inner_text() == "Nový záznam"
             and not page.locator("#plus-pozadi").is_visible())
    else:
        over(nazev, "bez plánovače: Nový termín skrytý", not page.locator("#btn-termin-velky").is_visible())
    over(nazev, "bez plánovače: bez chyb JS", not chyby_js, str(chyby_js)[:200])
    ctx.close()

# ---------- v35: tečky techniků v kalendáři (jen PC ≥ 1400 px) ----------
def test_tecky(browser, base, zar):
    nazev, (w, h), *_ = zar
    ctx, page, mock, chyby_js = otevri_appku(browser, base, zar)
    dny = page.evaluate("pracovniDny(kalMesic)")
    A, B, C = dny[0], dny[1], dny[2]
    # řízená data: záznamy + termíny + nepřítomnosti, pak znovu načíst
    mock.zaznamy = [
        zaznam("a1000000-0000-4000-8000-000000000001", A, zakaznik="Hotový Alfa", technici=["Jan Novák"]),
        zaznam("a1000000-0000-4000-8000-000000000002", B, zakaznik="Servis B", technici=["Jan Novák"]),
        zaznam("a1000000-0000-4000-8000-000000000003", B, "planovano", zakaznik="Plán B", technici=["Petr Svoboda"]),
    ]
    mock.terminy = [
        {"id": "tA", "typ": "montaz", "datum_od": A, "datum_do": A, "nazev": "Montáž A", "stav": "planovano", "termin_technici": [{"technik_id": T2}]},
        {"id": "tB", "typ": "montaz", "datum_od": B, "datum_do": B, "nazev": "Montáž B", "stav": "planovano", "termin_technici": [{"technik_id": T1}]},
        {"id": "tB2", "typ": "servis", "datum_od": B, "datum_do": B, "nazev": "Servis dvojice", "stav": "planovano",
         "termin_technici": [{"technik_id": T3}, {"technik_id": T4}]},
        {"id": "tHotovo", "typ": "servis", "datum_od": C, "datum_do": C, "nazev": "Dokončený", "stav": "dokonceno", "termin_technici": [{"technik_id": T1}]},
    ]
    mock.f["nepritomnosti"] = [
        {"id": "n1", "technik_id": T3, "datum_od": A, "datum_do": A, "druh": "Dovolená", "cast_dne": "cely"},
        {"id": "n2", "technik_id": T4, "datum_od": A, "datum_do": A, "druh": "Lékař", "cast_dne": "odpoledne"},
        {"id": "n3", "technik_id": T2, "datum_od": B, "datum_do": B, "druh": "Školení", "cast_dne": "dopoledne"},
    ]
    page.evaluate("nacti()"); page.wait_for_timeout(600)
    tecky = lambda d: page.eval_on_selector_all(f".kal-den[data-datum='{d}'] .kal-tecky i",
                                                "e => e.map(x => [x.getAttribute('style'), x.getAttribute('title')])")
    obs = lambda d: page.locator(f".kal-den[data-datum='{d}'] .kal-obs")
    a = tecky(A)
    over(nazev, "tečky: 4 technici v pořadí", len(a) == 4, str(a))
    if len(a) == 4:
        over(nazev, "tečky A: servis oranžová", a[0][0] == "background:var(--orange)" and a[0][1] == "Novák: servis – Hotový Alfa", str(a[0]))
        over(nazev, "tečky A: montáž z termínu fialová + (plán)", a[1][0] == "background:var(--indigo)" and a[1][1] == "Svoboda: montáž – Montáž A (plán)", str(a[1]))
        over(nazev, "tečky A: celý den nepřítomen červená", a[2][0] == "background:var(--red)" and a[2][1] == "Dvořák: Dovolená", str(a[2]))
        over(nazev, "tečky A: odpoledne pryč = vpravo červená", a[3][0] == "background:linear-gradient(90deg, var(--green) 50%, var(--red) 50%)"
             and "odpoledne lékař" in a[3][1], str(a[3]))
    over(nazev, "obsazení A 2/2,5 šedě", obs(A).inner_text() == "2/2,5" and "plno" not in obs(A).get_attribute("class"), obs(A).inner_text())
    b = tecky(B)
    if len(b) == 4:
        over(nazev, "tečky B: montáž má přednost před servisem", b[0][0] == "background:var(--indigo)", str(b[0]))
        over(nazev, "tečky B: dopoledne pryč = vlevo červená (plán. záznam)", b[1][0] == "background:linear-gradient(90deg, var(--red) 50%, var(--orange) 50%)"
             and "(plán)" in b[1][1] and "dopoledne školení" in b[1][1], str(b[1]))
        over(nazev, "tečky B: termín dvojice servis", b[2][0] == b[3][0] == "background:var(--orange)", str(b[2:]))
    over(nazev, "obsazení B 4/3,5 červeně (plno)", obs(B).inner_text() == "4/3,5" and "plno" in obs(B).get_attribute("class"), obs(B).inner_text())
    c = tecky(C)
    over(nazev, "tečky C: všichni volní (dokončený termín se nepočítá)", len(c) == 4 and all(x[0] == "background:var(--green)" and x[1].endswith(": volný") for x in c), str(c))
    over(nazev, "obsazení C 0/4", obs(C).inner_text() == "0/4")
    over(nazev, "tečky 8×8 px, mezera 3 px", page.evaluate(f"""(() => {{ const i = document.querySelector(".kal-den[data-datum='{A}'] .kal-tecky i");
        const r = i.getBoundingClientRect(); return r.width === 8 && r.height === 8 && getComputedStyle(i.parentElement).columnGap === '3px'; }})()"""))
    over(nazev, "obsazení 11 px", page.evaluate(f"getComputedStyle(document.querySelector(\".kal-den[data-datum='{A}'] .kal-obs\")).fontSize") == "11px")
    vikend = page.eval_on_selector_all(".kal-den.vikend:not(.mimo)", "e => e.filter(x => x.querySelector('.kal-tecky')).length")
    over(nazev, "žádné tečky o víkendu", vikend == 0 and page.locator(".kal-den.vikend:not(.mimo)").count() > 0)
    over(nazev, "žádné tečky mimo měsíc", page.locator(".kal-den.mimo .kal-tecky").count() == 0)
    svatky = page.evaluate("""(() => { const [y, m] = kalMesic.split('-').map(Number); return [...svatkyCR(y)]
        .filter(d => d.startsWith(kalMesic) && new Date(d).getDay() % 6); })()""")
    for s in svatky:
        over(nazev, f"žádné tečky ve svátek {s}", page.locator(f".kal-den[data-datum='{s}'] .kal-tecky").count() == 0)
    over(nazev, "pracovní dny mají tečky", page.locator(".kal-den:not(.mimo):not(.vikend) .kal-tecky").count() == len(dny))
    leg = page.locator(".kal-legenda").inner_text()
    over(nazev, "legenda teček", all(x in leg for x in ("Tečky = technici:", "volný", "servis", "montáž", "nepřítomen", "půl dne")), leg)
    # šířky sloupců
    sl = page.evaluate("getComputedStyle(document.querySelector('.plocha')).gridTemplateColumns").split()
    px = [float(x.replace("px", "")) for x in sl]
    over(nazev, "sloupce: levý 320 px", len(px) == 3 and px[0] == 320, str(sl))
    over(nazev, "sloupce: seznam 360–440 px", len(px) == 3 and 360 <= px[1] <= 440, str(sl))
    over(nazev, "sloupce: kalendář zbytek", len(px) == 3 and abs(sum(px) - w) < 2 and px[2] > px[1], str(sl))
    over(nazev, "levý panel: Tento rok neusekaný", page.evaluate("""(() => { const b = document.querySelector("#seg-obdobi button[data-v='rok']");
        const s = b.parentElement, r = b.getBoundingClientRect(), p = s.getBoundingClientRect();
        return b.scrollWidth <= b.clientWidth + 1 && s.scrollWidth <= s.clientWidth + 1 && r.right <= p.right + 0.5; })()"""))
    over(nazev, "kalendář bez vodorovného přetečení", page.evaluate("(() => { const k = document.querySelector('#kalendar'); return k.scrollWidth <= k.clientWidth + 1; })()"))
    over(nazev, "stránka bez přetečení", not pretece(page))
    page.hover(f".kal-den[data-datum='{A}'] .kal-tecky i >> nth=1")
    snimek(page, f"{nazev.replace(' ', '_')}_5_tecky")
    over(nazev, "tečky: bez chyb JS", not chyby_js, str(chyby_js)[:200])
    ctx.close()

def main():
    srv = server()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for zar in ZARIZENI:
            try:
                test_zarizeni(browser, base, zar)
                if zar[1][0] >= 1400: test_tecky(browser, base, zar)
            except Exception as e:
                CHYBY.append(f"{zar[0]}: výjimka {e!r}"[:300]); print(f"FAIL {zar[0]}: výjimka {e!r}"[:300])
        browser.close()
    srv.shutdown()
    print(f"{OK} OK, {len(CHYBY)} FAIL")
    print("VŠE OK" if not CHYBY else f"{len(CHYBY)} CHYB")
    sys.exit(1 if CHYBY else 0)

if __name__ == "__main__":
    main()
