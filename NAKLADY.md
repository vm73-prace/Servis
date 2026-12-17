# Náklady a limity – Servis

Záznam po etapách (čas práce a dopad na Claude / GitHub / Supabase / OpenAI).

| Datum | Verze / etapa | Čas Claude Code | Claude (tokeny) | GitHub | Supabase | OpenAI |
|---|---|---|---|---|---|---|
| 17. 12. 2026 | v34 – etapa 1 Nový termín | ~1 sezení | hlavní náklad: čtení index.html (~150 kB) a náhledu, testy 2 sady | Pages beze změny, Actions nepoužity | +6 SELECTů při načtení (terminy, nepritomnosti, dvojice, materialy, zarizeni, zakaznici), 1–3 INSERTy na nový termín; free tier bez problému; DB beze změny | bez dopadu |
| 17. 12. 2026 | v35 – etapa 2 tečky techniků + šířky | ~0,5 sezení | menší než v34 (cílené změny v kalendáři, rozšíření testů) | Pages beze změny, Actions nepoužity | bez dopadu (data už načítá v34, žádný dotaz navíc) | bez dopadu |
| 17. 12. 2026 | v36 – etapa 3 Plánované z termínů + Dokončit | ~0,5 sezení | střední (cílené změny seznamu a formuláře, nové testy na 7 zařízeních) | Pages beze změny, Actions nepoužity | 1 UPDATE `planovac.terminy` při „Akce dokončena“, načtení termínů rozšířeno o `termin_materialy` (stejný dotaz); free tier bez problému | bez dopadu |

**Souhrn sezení 17. 12. 2026 (v34–v36):** 3 etapy v jednom sezení Claude Code, nasazeno 3× na Pages (bez Actions). Supabase: DB beze změny, +6 SELECTů při načtení appky, zápisy jen při novém termínu / uzavření termínu – free tier bez problému. OpenAI beze změny. Hlavní náklad = tokeny Claude Code.
