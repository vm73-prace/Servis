# ZADÁNÍ – Servis v34: Nový termín, tečky techniků, Plánované z termínů

Připraveno v chatu 17. 12. 2026. Schválený náhled (klikací, ukázková data):
https://claude.ai/artifact/EqGLxT7Aho1HbkBx7wrLzt
– je to tento `index.html` v33 beze změny + doplněné věci níže. **Servisní záznamy zůstávají kompletně, jak jsou.**

## Zadání (kontrolka)
- **Co:** do Servisu přidat z plánovače tlačítko **Nový termín** s formulářem (zápis do `planovac.terminy`), **tečky techniků v kalendáři**, oddíl **Plánované** i z termínů s tlačítkem **Dokončit** a širší kalendář na velkém monitoru.
- **Kdo / kde:** všichni technici (Android, iPhone), kancelář a admin na PC; GitHub Pages + sdílený Supabase `pqehuuamgecmdmrdhmza`.
- **Hotovo když:** termín založený v appce je vidět v Plánovaných a v kalendáři (tečky), Dokončit z něj udělá záznam s `termin_id` a „Akce dokončena“ ho uzavře; vše otestované Playwrightem, nic stávajícího nerozbité.

## Začátek sezení
1. `git pull` v `C:\Projekty\Servis`, přečíst `CLAUDE.md` a tento soubor.
2. **Nic nepřepisovat celé** – jen cílené změny v `index.html` (pravidlo z CLAUDE.md).
3. Pracovat po etapách 1 → 2 → 3. Po každé etapě: testy, screenshoty (iPhone 14 Pro Max, Pixel 7, PC 1440 a 1600 px), krátký souhrn a **počkat na Vladanovo OK**, teprve pak commit + push (push = nasazení na Pages). Verze: etapa 1 = **v34**, etapa 2 = **v35**, etapa 3 = **v36** (číslo v `index.html` i `CACHE` v `sw.js`).

## Stav databáze (ověřeno 17. 12. 2026 přes konektor, jen čtení)
| tabulka | řádků |
|---|---|
| `firma.zakaznici` | 18 |
| `firma.materialy`, `firma.zarizeni`, `firma.dvojice`, `firma.nepritomnosti` | 0 |
| `planovac.terminy`, `planovac.termin_technici` | 0 |
| `public.zaznamy` | 54 (plánovaných `stav='planovano'` 0, s `termin_id` 0) |
| `public.technici` aktivní | 6 |

- **Žádná migrace DB není potřeba** – schémata `firma` a `planovac` existují (migrace `firma_planovac`), jsou v Exposed schemas, RLS a triggery hotové. Pokud by se přesto ukázala potřeba změny DB: jen novou migrací v `supabase/migrations/`, SQL nejdřív ukázat Vladanovi ke kontrole v chatu, nespouštět samo.
- Číselníky (materiál, zařízení, dvojice, nepřítomnosti) plní zatím Vladan přes SQL v chatu. Appka je **jen čte**; když jsou prázdné, příslušná část formuláře se skryje (viz níže). Obrazovky evidence budou až v další verzi.
- Klient: `sb.schema("planovac").from("terminy")`, `sb.schema("firma").from("nepritomnosti")` atd. (supabase-js v2).

## ⚠️ Co zůstává beze změny
- Celé v32 „Plánované“ ze `zaznamy.stav='planovano'` **musí dál fungovat** – kancelářský agent (`kancelar-agent`, `SERVIS_ZAPIS=1`) do `zaznamy` **živě zapisuje** plánované řádky (poslední zápis 12. 12., P-2026-005). Rušit se bude až po přechodu agenta na `planovac.terminy` (samostatný krok, ne teď).
- Souhrny, vytížení, exporty (CSV/text) dál jen hotové záznamy (`hotoveVyberu()`).
- Formulář záznamu, Siri, mikrofon, fotky, filtry, Nastavení – beze změny (kromě přepínače „Akce dokončena“ v etapě 3).

---

## Etapa 1 – Nový termín (v34)

### Tlačítka
- **PC (≥ 900 px):** v levém panelu pod „+ Nový záznam“ druhé tlačítko **„Nový termín“** (stejný tvar `.btn-novy-velky`, světle modré pozadí `rgba(0,122,255,.12)`, modrý text, ikona kalendáře s +). Otevře formulář; datum předvyplní vybraným dnem v kalendáři (`kalVybrany`), jinak dnes (minulé datum → dnes).
- **Mobil:** „+“ v horní liště **neotevírá rovnou nový záznam**, ale action sheet (stejný styl jako Export: `.akce-pozadi` / `.akce-skupina`): titulek „Přidat“, tlačítka **Nový záznam** | **Nový termín** (tučně) | Zrušit.

### Formulář „Nový termín“ (nový `<section class="sheet" id="sheet-termin">`, styl jako formulář záznamu)
Lišta: Zrušit | **Nový termín** | Uložit. Pole a sloupce `planovac.terminy`:

| Sekce | Pole | Sloupec | Pozn. |
|---|---|---|---|
| nahoře | segment Servis / Montáž | `typ` | výchozí podle filtru typu, jinak servis |
| Termín | Datum (povinné) | `datum_od` | |
| | Do (vícedenní) | `datum_do` | prázdné = `datum_od` (doplní trigger) |
| | Čas (volitelně) | `cas` | `type=time` |
| Akce | Název akce (povinné) | `nazev` | |
| | Evid. číslo | `ev_cislo` | volný text |
| | Zákazník | `zakaznik_id` | input s `datalist` z `firma.zakaznici` (aktivní); shoda názvu → id, jinak id null a text jde do `misto`; po výběru doplnit prázdné Místo z `adresa` zákazníka + toast „Místo doplněno z evidence“ |
| | Místo servisu / montáže | `misto` | popisek podle typu |
| | Adresa | `adresa` | volitelně |
| Servis (jen typ servis) | segment Periodický / Jednorázový / Oprava | `druh_servisu` | `periodicky` / `jednorazovy` / `oprava` |
| | Jednotka z evidence | `zarizeni_id` | select z `firma.zarizeni` (filtrovat zákazníkem); **skrýt, když je tabulka prázdná** |
| | Zařízení | `typ_zarizeni` | select: Klimatizace split/VRV, Tepelné čerpadlo, VZT |
| obě | Předmět servisu / montáže | `predmet` | textarea |
| | Výrobce | `vyrobce` | |
| Materiál (jen servis) | seznam + „Přidat“ select z `firma.materialy` | `planovac.termin_materialy` (`material_id`, `mnozstvi`, `poradi`) | řádek: název, množství (input), jednotka, × odebrat; **celou sekci skrýt, když je číselník prázdný** |
| Technici | **Dvojice** (z `firma.dvojice`, skrýt když prázdné) + **jednotlivě** (aktivní `public.technici`) | `planovac.termin_technici` | viz pravidla níže |
| Kontakt a poznámka | Mobil | `telefon` | |
| | Poznámka | `poznamka` | |
| | Zadal | – | jen zobrazení (`jmenoAutora`) |

Pravidla techniků (stejně jako v náhledu):
- Celodenně nepřítomný v rozsahu termínu (`firma.nepritomnosti`, `cast_dne='cely'`) = přeškrtnutý, `disabled`, text „(dovolená)“ apod. Dvojice s nepřítomným také `disabled`.
- Půldenní nepřítomnost = jen upozornění „(lékař odpol.)“ červeně.
- Fialová tečka `#af52de` = technik má v rozsahu jiný výjezd (záznam nebo termín).
- Role **technik**: předvybraný jen on sám, ostatní `disabled`, dvojice místo tlačítek text „Technik plánuje termíny jen pro sebe.“ (RLS to stejně vynutí).
- Kontrola se přepočítá při změně Datum / Do.

Uložení:
1. Validace v appce: datum, název, Do ≥ Od, nikdo celodenně nepřítomný → chyba v červeném rámečku nahoře formuláře (a scroll nahoru).
2. `insert` do `planovac.terminy` (`zdroj='technik'` pro roli technik, jinak `'kancelar'`; `vytvoril` nechat na výchozí hodnotě DB), `select('id')`.
3. `insert` do `termin_technici` a `termin_materialy`.
4. Při chybě v kroku 3 smazat právě vložený termín (úklid) a zobrazit chybu. Chyba z triggeru (`hint='nepritomnost'`) zobrazit česky jak přijde.
5. Zavřít, znovu načíst data, toast „Termín uložen – je v Plánovaných a v kalendáři“.

### Načítání (k `nacti()`)
- Paralelně: `planovac.terminy` (vše se `stav='planovano'` + všechny s `datum_do >= ` první den zobrazeného/předchozího měsíce) s `termin_technici(technik_id)`, `firma.nepritomnosti`, `firma.dvojice`, `firma.materialy` (aktivní), `firma.zarizeni` (aktivní), `firma.zakaznici` (aktivní).
- Když se nějaká z těchto tabulek nenačte (např. účet bez práv), appka **nesmí spadnout** – jen log do konzole, toast jednou a funkce termínů se skryjí; záznamy fungují jako dosud.
- `?debug=1`: logovat počty načtených termínů, nepřítomností, dvojic, materiálu a každý zápis termínu (payload bez osobních údajů navíc).

---

## Etapa 2 – Tečky techniků v kalendáři + širší kalendář (v35)

- V každém dni kalendáře (jen dny aktuálního měsíce, ne So/Ne, ne státní svátky – `svatkyCR`) pod číslem dne řada teček **8×8 px, mezera 3 px**, jedna za každého aktivního technika, pořadí jako v Nastavení:
  - zelená `--green` = volný,
  - oranžová `--orange` = servis, fialová `--indigo` = montáž (montáž má přednost, když má oba),
  - červená `--red` = celodenně nepřítomen,
  - půl dne = půlená tečka `linear-gradient(90deg, …)` (dopoledne pryč: vlevo červená; odpoledne pryč: vpravo červená).
  - Zdroj obsazenosti: záznamy (hotové i plánované v `zaznamy`) **+ termíny** (`planovac.terminy` stav planovano, den v rozsahu od–do, technik v `termin_technici`).
  - `title` tečky: „Příjmení: servis – název (plán)“ / „volný“ / druh nepřítomnosti.
- Vpravo v řádku s číslem dne **obsazení** `obsazeno/dostupných` (např. `3/5,5`; půldenní nepřítomnost = 0,5 dostupného), 11 px šedě; když obsazeno ≥ dostupných, červeně tučně.
- Legenda kalendáře doplnit: „**Tečky = technici:** ● volný ● servis ● montáž ● nepřítomen ◐ půl dne“.
- Pruhy akcí v kalendáři, vytížení měsíce a kliknutí na den – **beze změny**.
- **Šířka sloupců na širokém monitoru:** v `@media (min-width: 1400px)` změnit `.plocha` na
  `grid-template-columns: 320px minmax(360px, 440px) minmax(0, 1fr);` (prostřední seznam užší, kalendář širší; levý panel zůstává 320 px – při 300 px se usekává „Tento rok“).
- Výpočet teček v jedné funkci (v náhledu `teckyDne(datum, bezTecek)`), ať jde později snadno upravit.

---

## Etapa 3 – Plánované z termínů + Dokončit (v36)

### Oddíl Plánované
- Do stávajícího oddílu **Plánované** přidat i termíny (`planovac.terminy`, `stav='planovano'`) – **vedle** plánovaných řádků ze `zaznamy` (v32 zůstává!). Řadit společně od nejbližšího.
- Karta termínu stejná jako dnešní karta plánovaného (štítek Plánováno, Dnes / Zítra červeně / oranžově, typ, název, zákazník · místo, technici, `ev_cislo` / `pozadavek`). Vícedenní: „St 16. – Pá 18. 12.“ a „den X ze Y“, když je dnes uvnitř rozsahu.
- Filtry typu, hledání a technik platí i pro termíny (hledat v názvu, zákazníkovi, místě, předmětu).
- Termín nemá vlastní výkaz hodin – do souhrnů se nepočítá.

### Dokončit z termínu
- Tlačítko **Dokončit** na kartě termínu otevře **nový záznam** předvyplněný z termínu: typ, datum (dnes, když je dnes v rozsahu; jinak `datum_od`), akce (u montáže `nazev`), zákazník (název z `firma.zakaznici`), místo (+ adresa), zařízení (`typ_zarizeni`, `vyrobce`), předmět, technici (jména z `termin_technici`; prázdné → přihlášený), účtování, materiál (text z `termin_materialy`), `pozadavek`.
- Záznam se uloží s **`termin_id`**. Vícedenní akce: každý den záznamu nese stejné `termin_id`.
- Ve formuláři záznamu otevřeném z termínu nová řádka v sekci Stav: přepínač **„Akce dokončena“** (výchozí vypnuto; u jednodenního termínu zapnuto). Po uložení se zapnutým přepínačem `update planovac.terminy set stav='dokonceno'` (kdo/kdy doplní trigger). Vypnutý = termín zůstává v Plánovaných a další den jde přidat.
- Karta záznamu s `termin_id` dostane značku **„Z plánu“** (modře, jako ve schváleném náhledu), u vícedenního termínu „Z plánu · den X/Y“.
- Chyba z triggeru `hint='znovu_otevrit'` (technik znovu otevírá dokončený termín) zobrazit česky.

---

## Testy (Playwright, rozšířit podle `tests/test_planovane.py`)
- Nový soubor `tests/test_terminy.py`: Supabase nahrazená falešnými daty přes `page.route` (rozlišit schéma podle hlavičky `Accept-Profile` / `Content-Profile`), ostrá DB se nečte ani nemění.
- Zařízení: iPhone 14 Pro Max (430×932, safe-area 59/34 px), iPhone 13, Pixel 7, šířky 320 / 390 px, PC 1440 a 1600 px.
- Testovat:
  1. Tlačítko Nový termín na PC, action sheet „+“ na mobilu (Nový záznam i Nový termín otevřou správný formulář).
  2. Validace (bez data, bez názvu, Do < Od, nepřítomný technik), uložení = správné tělo požadavků na `terminy`, `termin_technici`, `termin_materialy`; úklid při chybě.
  3. Prázdné číselníky → sekce Materiál, Jednotka z evidence a Dvojice skryté; s daty viditelné.
  4. Role technik: jen on sám, ostatní disabled.
  5. Tečky: správné barvy pro volný / servis / montáž / nepřítomen / půl dne, obsazení a červené „plno“; žádné tečky o víkendu, svátku a mimo měsíc.
  6. Šířky sloupců ≥ 1400 px; levý panel nic neusekává (filtr „Tento rok“).
  7. Plánované: termíny i v32 řádky ze `zaznamy` společně, řazení, filtry; Dokončit z termínu → záznam s `termin_id`, „Akce dokončena“ → update termínu.
  8. Nic nezajede pod horní lištu ani spodní okraj (stávající kontrola), stávající `tests/test_planovane.py` dál projde celý.
- RLS živě (po nasazení, s Vladanem): termín jako admin, jako technik (Homer) jen pro sebe; účet jen s `klima` termíny nevidí.

## Dopad na náklady a limity (uvést v souhrnu každé etapy)
- **Supabase:** pár set řádků navíc ročně (termíny, technici u termínu), několik SELECTů navíc při načtení – free tier bez problému. Edge Functions a Storage beze změny.
- **GitHub:** Pages beze změny, Actions se nepoužívají.
- **OpenAI:** beze změny (formulář termínu nediktuje přes funkci – mikrofon u polí termínu zatím nepřidávat).
- **Claude:** hlavní náklad = tokeny Claude Code; každou etapu dělat v novém sezení, pokud kontext přesáhne ~60 %.

## Konec sezení / předávka
- Do `CLAUDE.md` (sekce Stav) zapsat, co je hotovo, verzi a další krok; do `NAKLADY.md` (založit, pokud chybí) čas a náklady etapy.
- Commit + push **až po Vladanově OK** ke screenshotům. Nikdy nepracovat na dvou PC bez pushnutí.
- Další krok po v36 (mimo toto zadání): přepnout kancelářského agenta (3C) ze `zaznamy` na `planovac.terminy`, pak samostatnou migrací zrušit `zaznamy.stav`/`pozadavek` a v32 Plánované; obrazovky evidence (nepřítomnosti, dvojice, materiál, zařízení); servisní list s podpisem.
