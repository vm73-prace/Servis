-- 2026-12-16 21:20: etapa A – FK na auth.users u technici a zaznamy, převod dat z Gmail účtu
-- STAV: spuštěno 2026-12-16 21:20 přes konektor Supabase z chatu (migrace technici_zaznamy_fk_prevod_gmail).
-- NESPOUŠTĚT ZNOVU.
alter table public.technici drop constraint technici_user_id_fkey;
alter table public.technici add constraint technici_user_id_fkey
  foreign key (user_id) references auth.users(id) on delete set null;
alter table public.zaznamy drop constraint zaznamy_user_id_fkey;
alter table public.zaznamy add constraint zaznamy_user_id_fkey
  foreign key (user_id) references auth.users(id) on delete restrict;
-- datový převod (jednorázový, už proveden): zaznamy.user_id, technici.user_id
-- a storage.objects.owner/owner_id z vladanmarek@gmail.com na marekv@davidservis.cz
-- (52 záznamů, 6 techniků, 16 souborů). Datové UPDATE úmyslně neuvedeny – nesmí se spustit znovu.
