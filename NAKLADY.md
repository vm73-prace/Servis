# Náklady a limity – Servis

Záznam po etapách (čas práce a dopad na Claude / GitHub / Supabase / OpenAI).

| Datum | Verze / etapa | Čas Claude Code | Claude (tokeny) | GitHub | Supabase | OpenAI |
|---|---|---|---|---|---|---|
| 17. 12. 2026 | v34 – etapa 1 Nový termín | ~1 sezení | hlavní náklad: čtení index.html (~150 kB) a náhledu, testy 2 sady | Pages beze změny, Actions nepoužity | +6 SELECTů při načtení (terminy, nepritomnosti, dvojice, materialy, zarizeni, zakaznici), 1–3 INSERTy na nový termín; free tier bez problému; DB beze změny | bez dopadu |
