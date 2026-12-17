# Servisní záznamy

Mobilní PWA pro HVAC techniky: záznamy ze servisních výjezdů a montáží, i hlasem (Siri / mikrofon), s fotkami, výkazem hodin a km.

## Zadání
- Kdo: technici firmy, každý vlastní účet; admin = Vladan. Vladan na iPhonu, ostatní technici na Androidu.
- Kde běží: GitHub Pages https://vm73-prace.github.io/Servis/ (repo `vm73-prace/Servis`, od 14. 12. 2026; dřív `VM73/Servis` – stará adresa nefunguje, PWA přeinstalovat) + Supabase (sdílený projekt, viz níže) + OpenAI přes Edge Function.
- Hotovo když: záznam jde vytvořit z iPhonu (Siri zkratka i formulář) a z Androidu, je vidět všem technikům a adminovi, export do Excelu/textu funguje.

## Stack a nasazení
- Jeden soubor `index.html` (HTML + CSS + JS), `sw.js` (cache `servis-vN`), `manifest.webmanifest`, ikony `icon-180.png`, `icon-512.png`.
- Supabase JS z cdn.jsdelivr.net, Publishable key v `index.html`. **Nikdy** secret / service_role klíč do appky ani do repa.
- Edge Function `servis` (OpenAI): `?akce=prepis&pole=…` přepis nahrávky a rozdělení textu do polí. Klíč OpenAI jen v Supabase Secrets.
- Nasazení: soubory do kořene repa → GitHub Pages. Při každé změně zvýšit číslo verze v `index.html` **i** `CACHE` v `sw.js`.

## Sdílený Supabase projekt
- Projekt `pqehuuamgecmdmrdhmza` sdílí 4 appky: Servis, Klima postupy (repo VM73/Klima), Kalibrace (schéma `kalibrace`, aplikace `kalibrace`), Oprávnění (schéma `opravneni`, aplikace `opravneni`, Edge Function `opravneni-vycteni`). Kuchařka se přesunula do projektu mtb-servis.
- Přístup podle appky: `profily.aplikace` (pole hodnot `servis` / `klima` / `kalibrace` / `opravneni`). RLS každé tabulky musí kontrolovat svou appku, ne jen `aktivni`.
- Tabulky této appky: `zaznamy`, `technici`, `profily`; Storage `fotky`, `nahravky`. RPC: `nastav_muj_token`, `prejmenuj_technika`.
- **Plán a kmenová data (migrace `firma_planovac`, spuštěná 16. 12. 2026 22:15, soubor `supabase/migrations/20261216221500_firma_planovac.sql`):**
  plán výjezdů je v **`planovac.terminy`** (+ `termin_technici`, `termin_materialy`, `termin_ukony`, `termin_fakturace`, `servisni_listy`,
  pohled `zarizeni_stav`, bucket `planovac-podpisy`); kmenová data (hlavička firmy, zákazníci, zařízení, materiál, dvojice, nepřítomnosti)
  ve schématu **`firma`** – v `firma.zakaznici` je **18 zákazníků** (vloženo 16. 12. 23:20 přes execute_sql, v historii migrací
  není; soubor `supabase/migrations/20261216232000_zakaznici_ze_zaznamu.sql`, opakovatelný – `where not exists` podle `lower(nazev)`);
  **technici zatím v `public.technici`** (nový sloupec `telefon`). **`zaznamy.termin_id` → `planovac.terminy`
  existuje, ale appka ho zatím nepoužívá.** Dokončený termín (`hotovo`) znovu otevře jen kancelář/admin – hlídá trigger
  `planovac.terminy_pred_ulozenim` (jinak chyba P0001, hint `znovu_otevrit`). Schémata `firma` a `planovac` jsou v API
  (Exposed schemas), takže REST/klient je volá s hlavičkou schématu (`Accept-Profile` / `Content-Profile`).

## Účty techniků (dočasné heslo)
1. Supabase Dashboard → Authentication → Users → Add user → Create new user: e-mail technika, **Auto Confirm**, dočasné heslo zadává Vladan (nikdy do chatu ani repa).
2. Trigger `novy_uzivatel` založí profil: role `technik`, `aktivni=false`, `aplikace={}`.
3. Aktivovat a propojit (SQL nejdřív ukázat ke kontrole):
   `update public.profily set aktivni=true, aplikace=array['servis'] where email='…';`
   `update public.technici set ucet=(select id from auth.users where email='…') where jmeno='…';`
   (alternativně v appce Nastavení → Uživatelé).
4. Technikovi poslat odkaz https://vm73-prace.github.io/Servis/, heslo předat zvlášť; po prvním přihlášení si ho změní v Nastavení → Změna hesla (min. 8 znaků), appku si přidá na plochu.
- Stav 16. 12. 2026: účty mají Miroslav Homer (`miroslav.homer@post.cz`, test na Androidu OK – záznam vidí admin) a Petr Choutka (`petr.choutka@seznam.cz`). Technik „Vladan Marek“ je od 16. 12. propojen s `marekv@davidservis.cz` (osobní token Siri zkratky, test OK); Gmail `vladanmarek@gmail.com` zůstává admin bez technika s 52 starými záznamy. Před rušením Gmail účtu upravit vazbu `technici.user_id` (smazání by smazalo techniky).

## Data
- Typ záznamu: servis / montáž. Montáž = jeden záznam na den; vícedenní akce se zadá rozsahem od–do, hodiny po dnech zvlášť.
- Pole: místo, zákazník, zařízení, úkony (rychlé volby: pájení, vakuování, revize PPK/TČ/VZT/chladicího zařízení…), materiál, náhradní díly, hodiny (sdílené technici), cesta tam / zpět (hodiny zvlášť), km (podle auta), fotky.
- Fakturace: „dle CN“ nebo „dle smlouvy“ = bez hodin, km, materiálu a dílů; oprava = hodiny + díly + materiál.
- Technici s celým jménem.

## Pravidla
- **Dopad na náklady a limity:** u každé úpravy předem zvážit a v souhrnu oznámit dopad na Claude (tokeny), GitHub (Actions minuty, Pages), Supabase (DB, Storage, Edge Functions – free tier), OpenAI/Anthropic API (cena za volání). Když se nic nemění, napsat „bez dopadu“.
- Nejjednodušší řešení, měnit jen to, co úkol vyžaduje (chirurgické změny, cílené záměny v `index.html`, ne přepis souboru).
- UI česky, iOS vzhled, použitelné od 320 px, Android i iPhone.
- Diagnostika: `?debug=1` zapne podrobný výpis (přihlášení, chyby), číslo verze viditelné v Nastavení.
- České názvy akcí ve Zkratkách iOS neodhadovat: neověřený název označit a vyžádat screenshot.
- PowerShell příkazy přesně, s `try/catch`, který vypíše status i tělo chyby.

## Testy
- Playwright: **iPhone 14 Pro Max (430×932, DPR 3, safe-area nahoře 59 px kvůli Dynamic Island, dole 34 px) = hlavní zařízení Vladana**, iPhone 13, Pixel 7, šířky 320 / 390 px; po každé změně celá sada.
- Sada `tests/test_planovane.py` (`python tests\test_planovane.py`): Supabase je nahrazená falešnými daty (page.route), ostrá DB se nečte ani nemění; safe-area se dosazuje do `env()` (Chromium ji neemuluje). Hlídá i, že nic nezajede pod horní lištu ani pod spodní okraj (seznam, Plánované, Dokončit, formulář).
- SQL a RLS ověřit i druhým (neadmin) uživatelem a uživatelem, který má jen `klima`.

## Stav
- **Verze 36 (17. 12. 2026, etapa 3 – Plánované z termínů + Dokončit) – nasazena 17. 12. 2026, commit `0c6a7e1`** (Pages ověřeno: `servis-v36`, „verze 36 · Plánované z termínů“). Zadání v34–v36 (`ZADANI.md`) je tím celé hotové; další práce (živý test v36, role technik Homer, přepnutí kancelar-agent 3C na `planovac.terminy`) běží přes chat.
  Oddíl Plánované = v32 řádky ze `zaznamy` (beze změny) + `planovac.terminy` stav planovano (`filtrujTerminy()`, `kartaTerminu()`), společně od nejbližšího. Filtry typ / hledání (název, zákazník, místo, předmět, zařízení podle segmentu Rozsah) / technik / období platí i pro termíny; „Ke kontrole“ a „S fotkami“ termíny skryjí. Karta: Dnes/Zítra, vícedenní „St 16. – Pá 18. 12.“ + „den X ze Y“, čas, technici, ev. číslo, požadavek; klepnutí na kartu termínu jen toast (úprava termínu v appce není).
  Dokončit z termínu (`otevriZTerminu()`) = nový záznam předvyplněný z termínu (datum dnes, když je v rozsahu, jinak `datum_od`; materiál z `termin_materialy`, technici z `termin_technici`, prázdné → přihlášený), uloží se s `termin_id` (+ `pozadavek`) v každém dni. Přepínač **Akce dokončena** (jen u záznamu z termínu, výchozí zapnuto u jednodenního) → po uložení `update planovac.terminy set stav='dokonceno'`; když selže (např. hint `znovu_otevrit`), záznam zůstane uložený a toast ukáže chybu česky. Průběžné uložení kvůli fotkám termín neuzavírá.
  Karta záznamu s `termin_id`: modrá značka „Z plánu“ / „Z plánu · den X/Y“ (když je termín načtený). `SLOUPCE` nově s `termin_id`; termíny se načítají i s `termin_materialy`. Toast po Novém termínu: „Termín uložen – je v Plánovaných a v kalendáři“.
  Testy: `test_terminy.py` + `test_plan()` na všech 7 zařízeních (955 kontrol), `test_planovane.py` (290), obě VŠE OK. **Další krok (přes chat):** živý test (Dokončit z termínu jako admin, role technik Homer – Nový termín jen pro sebe, účet jen s `klima` termíny nevidí); pak přepnout kancelar-agent (3C) na `planovac.terminy`.
- **Verze 35 (17. 12. 2026, etapa 2 – tečky techniků v kalendáři) – nasazena 17. 12. 2026, commit `cceebfd`** (Pages ověřeno: `servis-v35`, „verze 35 · tečky techniků v kalendáři“). **Živá kontrola 17. 12. OK** (ostrá DB, PC 1600 px): sloupce 320/440/840 px, 18. 12. obsazení 1/6 a tečka Marek = servis „TEST v34 (plán)“, skutečné záznamy obarvené správně; testovací termín maže Vladan přes chat.
  `teckyDne(datum, bezTecek)` ve `vykresliKalendar()`: pod číslem dne tečka 8×8 px za každého aktivního technika (zelená volný, oranžová servis, fialová montáž – má přednost, červená celý den pryč, půlená při půldenní nepřítomnosti), vpravo obsazení `obsazeno/dostupných` (půl dne = 0,5; plno červeně). Zdroj: `zaznamy` (hotové i plánované, bez ohledu na filtry) + `planovac.terminy` stav planovano + `firma.nepritomnosti`. Bez teček o víkendu, ve svátek a mimo měsíc. Legenda doplněna. Od 1400 px sloupce `320px minmax(360px, 440px) 1fr`.
  Omezení načítání (od předchozího měsíce) – viz Otevřené otázky.
  Testy: `test_terminy.py` + `test_tecky()` na PC 1440/1600 (584 kontrol), `test_planovane.py` (290), obě VŠE OK.
- **Verze 34 (17. 12. 2026, etapa 1 ze `ZADANI.md` – Nový termín) – nasazena 17. 12. 2026, commit `233ff9c`** (Pages ověřeno: `servis-v34`, „verze 34 · Nový termín“). **Živý test v ostré DB 17. 12. OK** (admin marekv@): termín zapsán do `planovac.terminy` i `termin_technici`, zákazník navázaný, místo doplněné z evidence, `zdroj=kancelar`, `stav=planovano`; testovací termín maže Vladan přes chat. Test role technik (Homer) až po etapě 3.
  PC: pod „+ Nový záznam“ tlačítko **Nový termín**; mobil: „+“ otevře action sheet Přidat (Nový záznam | Nový termín).
  Formulář `#sheet-termin` zapisuje do `planovac.terminy` (+ `termin_technici`, `termin_materialy`; při chybě technici/materiál úklid = smazání termínu), `zdroj` technik/kancelar, `vytvoril` a `stav` z DB.
  `nactiPlanovac()` v `nacti()` paralelně čte terminy + firma.* do `planDb`; při chybě body `.bez-terminu`, „+“ rovnou nový záznam, jeden toast.
  Prázdné číselníky skryjí Materiál / Jednotku / Dvojice. Toast po uložení zatím jen „Termín uložen“ (Plánované z termínů = etapa 3).
  Mimo zadání: v selectu Zařízení volba „Nevybráno“ (typ_zarizeni nepovinný). Testy: `tests/test_terminy.py` (530 kontrol, 7 zařízení) + `test_planovane.py` (upraveno na v34 a „+“ → nabídka), obě VŠE OK. Screenshoty `tests/screenshots/` necommitovat.
  **Další krok:** po nasazení živý test RLS (admin, Homer jen pro sebe, účet jen s `klima`), pak etapa 2 (v35 tečky v kalendáři + šířky sloupců).
- **16. 12. 2026 etapa A (DB, migrace `supabase/migrations/20261216212000_technici_zaznamy_fk_prevod_gmail.sql`):** `technici.user_id` = on delete set null, `zaznamy.user_id` = on delete restrict (účet se záznamy nejde smazat, záznamy je nutné nejdřív převést). 52 záznamů, 6 techniků a 16 souborů převedeno z Gmailu na marekv@. Gmail účet nevlastní žádná data, je připraven ke smazání (zatím nesmazán).
  - Upozornění: `kalibrace.*` (owner) a `opravneni.uzivatele` (user_id) mají stále on delete cascade na `auth.users`.
- **Verze 33 (16. 12. 2026):** Edge Function `servis` (nasazená verze 19) má výchozí `STRUCT_MODEL` = `gpt-5.4-mini` (`gpt-5-mini` OpenAI vypnulo 11. 12. 2026 → `model_not_found`). Secret `STRUCT_MODEL` = `gpt-5.4-mini` zůstává nastavený; přepis dál `gpt-4o-transcribe`. Frontend beze změny funkcí, jen číslo verze a cache `servis-v33`.
- **Verze 32 (12. 12. 2026, etapa 3B – plánované výjezdy):** sloupce `zaznamy.stav` ('planovano'/'hotovo', výchozí hotovo) a `pozadavek` (P-RRRR-NNN agenta); RLS „firma - uprava“ pustí ke `stav='planovano'` každého s rolí (migrace `supabase/migrations/20261212105120_…`, `…105437_…`, spuštěné 12. 12.). V seznamu nahoře oddíl **Plánované** (od nejbližšího, štítek Plánováno + Dnes/Zítra, požadavek na kartě, tlačítko **Dokončit**); filtry a hledání platí i pro ně. Dokončit = formulář předvyplněný z řádku (datum zůstává, jde změnit; prázdní technici → přihlášený), uložení = UPDATE téhož řádku `stav='hotovo'`; běžná úprava plánovaného zůstane planovano; nový záznam stav neposílá. Souhrny, kalendář/vytížení a exporty (CSV, text) jen hotovo (`hotoveVyberu()`). Pozor: `stav` = objekt filtrů, pole záznamu je `z.stav` (`jePlan(z)`). `?debug=1` loguje počet plánovaných a Dokončit (id).
- **16. 12. 2026: plán se přesunul do `planovac.terminy`** (viz Sdílený Supabase projekt); etapa 3C v kancelar-agent (zápis plánovaných do `zaznamy`) je pozastavená.
- ~~Další krok: etapa 3C v kancelar-agent~~ (agent zapisuje plánované výjezdy do `zaznamy`). Živou zkoušku s plánovaným řádkem v ostré DB udělá chat po nasazení nebo agent v 3C.
- Verze 31: v Nastavení → Uživatelé přepínače aplikací Servis a Klima – mění `profily.aplikace`, ostatní hodnoty zachová; sám sobě Servis odebrat nejde). v30: schválený účet bez `servis` vidí hlášku „Účet nemá přístup k Servisu“.
- Plánováno: propojení s plánovačem výjezdů (záznam ↔ naplánovaný termín), servisní list předvyplněný z plánu, podpis zákazníka, bez cen na místě.

## Supabase v repu
- `supabase/schema.sql` + `supabase/functions/{servis,klima,opravneni-vycteni}/` – snímek celého sdíleného projektu (2026-11-14, obnoven 2026-11-23), postup změn v `supabase/README.md`.
- Změny DB jen novou migrací v `supabase/migrations/`, funkce nejdřív v repu, pak nasadit.
- Přístupy v Edge Functions (od 2026-11-14): `servis` zápis záznamu a cesty zpět jen s `'servis'` v `profily.aplikace`, přepis pole se `servis` nebo `klima`; `klima` jen schválený účet s `klima` (`klima_smi()`). Verify JWT zůstává vypnuté – funkce ověřují samy.

## Otevřené otázky
- Detail / úprava / smazání termínu v appce chybí – klepnutí na kartu termínu v Plánovaných ukáže jen toast (17. 12. 2026).
- Načítání termínů a nepřítomností jen od předchozího měsíce (tečky v kalendáři v35, Plánované v36): `planovac.terminy` (kromě stav planovano – ty vždy) a `firma.nepritomnosti` se načítají od 1. dne předchozího měsíce (k `kalMesic` při načtení). Při listování víc než měsíc zpět chybí nepřítomnosti a tehdy nedokončené termíny. Vladan zatím akceptuje (17. 12. 2026); řešení = donačíst při posunu měsíce.
- README je prázdné – doplnit odkaz na appku a popis.

## Neměnit
- Strukturu tabulek a RLS bez SQL migrace a otestování druhým uživatelem.
- Publishable key a URL Supabase (sdílí je i Klima, Kalibrace a Oprávnění).
