create schema if not exists firma;
create schema if not exists planovac;

grant usage on schema firma, planovac to authenticated, service_role;
revoke all on schema firma, planovac from anon;

create or replace function firma.je_aktivni()
returns boolean
language sql stable
security definer
set search_path = ''
as $$
  select exists (select 1 from public.profily
    where id = (select auth.uid()) and aktivni
      and aplikace && array['servis', 'klima', 'kalibrace', 'opravneni']);
$$;

create or replace function firma.je_kancelar()
returns boolean
language sql stable
security definer
set search_path = ''
as $$
  select coalesce(public.moje_role() in ('admin', 'kancelar'), false);
$$;

create or replace function firma.muj_technik()
returns uuid
language sql stable
security definer
set search_path = ''
as $$
  select id from public.technici where ucet = (select auth.uid()) limit 1;
$$;

create or replace function firma.nastav_upraveno()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.upraveno := now();
  return new;
end;
$$;

alter table public.technici add column if not exists telefon text;

create table if not exists firma.hlavicka (
  id        smallint primary key default 1 check (id = 1),
  nazev     text,
  adresa    text,
  ico       text,
  dic       text,
  telefon   text,
  email     text,
  upraveno  timestamptz not null default now()
);
insert into firma.hlavicka (id) values (1) on conflict (id) do nothing;

create table if not exists firma.zakaznici (
  id         uuid primary key default gen_random_uuid(),
  nazev      text not null,
  adresa     text,
  ico        text,
  kontakt    text,
  telefon    text,
  email      text,
  poznamka   text,
  aktivni    boolean not null default true,
  vytvoreno  timestamptz not null default now(),
  upraveno   timestamptz not null default now()
);
create index if not exists zakaznici_nazev on firma.zakaznici (lower(nazev));

create table if not exists firma.materialy (
  id         uuid primary key default gen_random_uuid(),
  nazev      text not null,
  kod        text,
  jednotka   text not null default 'ks',
  aktivni    boolean not null default true,
  vytvoreno  timestamptz not null default now(),
  upraveno   timestamptz not null default now()
);
create index if not exists materialy_nazev on firma.materialy (lower(nazev));

create table if not exists firma.zarizeni (
  id               uuid primary key default gen_random_uuid(),
  zakaznik_id      uuid not null references firma.zakaznici(id) on delete restrict,
  nazev            text not null,
  typ              text,
  vyrobce          text,
  model            text,
  vyrobni_cislo    text,
  umisteni         text,
  interval_mesicu  integer not null default 12 check (interval_mesicu between 1 and 120),
  posledni_servis  date,
  poznamka         text,
  aktivni          boolean not null default true,
  vytvoreno        timestamptz not null default now(),
  upraveno         timestamptz not null default now()
);
create index if not exists zarizeni_zakaznik on firma.zarizeni (zakaznik_id);

create table if not exists firma.dvojice (
  id         uuid primary key default gen_random_uuid(),
  technik_a  uuid not null references public.technici(id) on delete cascade,
  technik_b  uuid not null references public.technici(id) on delete cascade,
  check (technik_a <> technik_b)
);
create unique index if not exists dvojice_unik
  on firma.dvojice (least(technik_a, technik_b), greatest(technik_a, technik_b));

create table if not exists firma.nepritomnosti (
  id         uuid primary key default gen_random_uuid(),
  technik_id uuid not null references public.technici(id) on delete cascade,
  datum_od   date not null,
  datum_do   date not null,
  druh       text not null default 'Dovolená'
             check (druh in ('Dovolená', 'Školení', 'Lékař', 'Náhradní volno', 'Jiné')),
  cast_dne   text not null default 'cely'
             check (cast_dne in ('cely', 'dopoledne', 'odpoledne')),
  poznamka   text,
  vytvoril   uuid default auth.uid() references public.profily(id) on delete set null,
  vytvoreno  timestamptz not null default now(),
  check (datum_do >= datum_od)
);
create index if not exists nepritomnosti_technik
  on firma.nepritomnosti (technik_id, datum_od, datum_do);

create table if not exists planovac.terminy (
  id             uuid primary key default gen_random_uuid(),
  typ            text not null default 'servis' check (typ in ('servis', 'montaz')),
  datum_od       date not null,
  datum_do       date not null,
  cas            time,
  nazev          text not null,
  ev_cislo       text,
  zakaznik_id    uuid references firma.zakaznici(id) on delete set null,
  zarizeni_id    uuid references firma.zarizeni(id) on delete set null,
  misto          text,
  adresa         text,
  predmet        text,
  vyrobce        text,
  druh_servisu   text check (druh_servisu in ('periodicky', 'jednorazovy', 'oprava')),
  typ_zarizeni   text,
  telefon        text,
  poznamka       text,
  stav           text not null default 'planovano' check (stav in ('planovano', 'dokonceno')),
  dokoncil       uuid references public.profily(id) on delete set null,
  dokonceno_kdy  timestamptz,
  uctovani       text check (uctovani in ('cn', 'smlouva')),
  pozadavek      text check (pozadavek ~ '^P-[0-9]{4}-[0-9]{3,}$'),
  zdroj          text not null default 'kancelar' check (zdroj in ('kancelar', 'agent', 'technik')),
  vytvoril       uuid default auth.uid() references public.profily(id) on delete set null,
  vytvoreno      timestamptz not null default now(),
  upraveno       timestamptz not null default now(),
  check (datum_do >= datum_od)
);
create index if not exists terminy_datum    on planovac.terminy (datum_od, datum_do);
create index if not exists terminy_zarizeni on planovac.terminy (zarizeni_id) where zarizeni_id is not null;
create index if not exists terminy_zakaznik on planovac.terminy (zakaznik_id) where zakaznik_id is not null;
create unique index if not exists terminy_pozadavek on planovac.terminy (pozadavek) where pozadavek is not null;

create table if not exists planovac.termin_technici (
  termin_id   uuid not null references planovac.terminy(id) on delete cascade,
  technik_id  uuid not null references public.technici(id) on delete restrict,
  primary key (termin_id, technik_id)
);
create index if not exists termin_technici_technik on planovac.termin_technici (technik_id);

create table if not exists planovac.termin_materialy (
  id           uuid primary key default gen_random_uuid(),
  termin_id    uuid not null references planovac.terminy(id) on delete cascade,
  material_id  uuid not null references firma.materialy(id) on delete restrict,
  mnozstvi     numeric(10,2) not null default 1 check (mnozstvi > 0),
  poradi       integer not null default 0
);
create index if not exists termin_materialy_termin on planovac.termin_materialy (termin_id);

create table if not exists planovac.termin_ukony (
  id         uuid primary key default gen_random_uuid(),
  termin_id  uuid not null references planovac.terminy(id) on delete cascade,
  text       text not null,
  hotovo     boolean not null default false,
  poradi     integer not null default 0
);
create index if not exists termin_ukony_termin on planovac.termin_ukony (termin_id);

create table if not exists planovac.termin_fakturace (
  termin_id      uuid primary key references planovac.terminy(id) on delete cascade,
  cislo_faktury  text,
  castka         numeric(12,2) check (castka >= 0),
  upraveno       timestamptz not null default now()
);

create table if not exists planovac.servisni_listy (
  termin_id     uuid primary key references planovac.terminy(id) on delete cascade,
  udaje         jsonb not null default '{}',
  podpis_cesta  text,
  podepsano     timestamptz,
  upraveno      timestamptz not null default now()
);

do $$
declare t text;
begin
  foreach t in array array['firma.hlavicka', 'firma.zakaznici', 'firma.materialy', 'firma.zarizeni',
                           'planovac.termin_fakturace', 'planovac.servisni_listy']
  loop
    execute format('drop trigger if exists upraveno on %s', t);
    execute format('create trigger upraveno before update on %s
                    for each row execute function firma.nastav_upraveno()', t);
  end loop;
end;
$$;

alter table public.zaznamy
  add column if not exists termin_id uuid references planovac.terminy(id) on delete set null;
create index if not exists zaznamy_termin on public.zaznamy (termin_id) where termin_id is not null;

create or replace function planovac.smi()
returns boolean
language sql stable
security definer
set search_path = ''
as $$
  select public.moje_role() is not null;
$$;

create or replace function planovac.smi_upravit_termin(t uuid)
returns boolean
language sql stable
security definer
set search_path = ''
as $$
  select public.moje_role() is not null and (
       public.moje_role() in ('admin', 'kancelar')
    or exists (select 1 from planovac.terminy
                where id = t and vytvoril = (select auth.uid()))
    or exists (select 1 from planovac.termin_technici
                where termin_id = t and technik_id = firma.muj_technik())
  );
$$;

create or replace function planovac.terminy_pred_ulozenim()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.datum_do := coalesce(new.datum_do, new.datum_od);
  new.upraveno := now();

  if new.stav = 'dokonceno'
     and (tg_op = 'INSERT' or old.stav is distinct from 'dokonceno') then
    new.dokoncil      := coalesce(new.dokoncil, auth.uid());
    new.dokonceno_kdy := coalesce(new.dokonceno_kdy, now());
  elsif new.stav = 'planovano' then
    if tg_op = 'UPDATE' and old.stav = 'dokonceno'
       and auth.uid() is not null and not firma.je_kancelar() then
      raise exception 'Dokončený termín může znovu otevřít jen kancelář nebo admin.'
        using errcode = 'P0001', hint = 'znovu_otevrit';
    end if;
    new.dokoncil      := null;
    new.dokonceno_kdy := null;
  end if;
  return new;
end;
$$;
drop trigger if exists terminy_pred_ulozenim on planovac.terminy;
create trigger terminy_pred_ulozenim
  before insert or update on planovac.terminy
  for each row execute function planovac.terminy_pred_ulozenim();

create or replace function planovac.kontrola_nepritomnosti()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_od    date;
  v_do    date;
  v_jmeno text;
  v_druh  text;
begin
  if tg_table_name = 'termin_technici' then
    select datum_od, coalesce(datum_do, datum_od) into v_od, v_do
      from planovac.terminy where id = new.termin_id;
    select t.jmeno, n.druh into v_jmeno, v_druh
      from firma.nepritomnosti n
      join public.technici t on t.id = n.technik_id
     where n.technik_id = new.technik_id
       and n.cast_dne = 'cely'
       and n.datum_od <= v_do and n.datum_do >= v_od
     limit 1;
  else
    if new.datum_od is not distinct from old.datum_od
       and new.datum_do is not distinct from old.datum_do then
      return new;
    end if;
    v_od := new.datum_od;
    v_do := coalesce(new.datum_do, new.datum_od);
    select t.jmeno, n.druh into v_jmeno, v_druh
      from planovac.termin_technici tt
      join firma.nepritomnosti n on n.technik_id = tt.technik_id
      join public.technici t on t.id = tt.technik_id
     where tt.termin_id = new.id
       and n.cast_dne = 'cely'
       and n.datum_od <= v_do and n.datum_do >= v_od
     limit 1;
  end if;

  if v_jmeno is not null then
    raise exception 'Nelze přidělit: % (%) je v termínu nepřítomen.', v_jmeno, lower(v_druh)
      using errcode = 'P0001', hint = 'nepritomnost';
  end if;
  return new;
end;
$$;

drop trigger if exists termin_technici_nepritomnost on planovac.termin_technici;
create trigger termin_technici_nepritomnost
  before insert or update on planovac.termin_technici
  for each row execute function planovac.kontrola_nepritomnosti();

drop trigger if exists terminy_nepritomnost on planovac.terminy;
create trigger terminy_nepritomnost
  before update of datum_od, datum_do on planovac.terminy
  for each row execute function planovac.kontrola_nepritomnosti();

do $$
declare t text;
begin
  foreach t in array array['hlavicka', 'zakaznici', 'materialy', 'zarizeni', 'dvojice', 'nepritomnosti']
  loop
    execute format('alter table firma.%I enable row level security', t);
    execute format('drop policy if exists "%s - cteni" on firma.%I', t, t);
    execute format('drop policy if exists "%s - sprava" on firma.%I', t, t);
    execute format('create policy "%s - cteni" on firma.%I for select to authenticated
                    using (firma.je_aktivni())', t, t);
    if t in ('hlavicka', 'dvojice') then
      execute format('create policy "%s - sprava" on firma.%I for all to authenticated
                      using (public.moje_role() = ''admin'') with check (public.moje_role() = ''admin'')', t, t);
    else
      execute format('create policy "%s - sprava" on firma.%I for all to authenticated
                      using (firma.je_kancelar()) with check (firma.je_kancelar())', t, t);
    end if;
  end loop;
end;
$$;

alter table planovac.terminy          enable row level security;
alter table planovac.termin_technici  enable row level security;
alter table planovac.termin_materialy enable row level security;
alter table planovac.termin_ukony     enable row level security;
alter table planovac.termin_fakturace enable row level security;
alter table planovac.servisni_listy   enable row level security;

drop policy if exists "terminy - cteni"   on planovac.terminy;
drop policy if exists "terminy - vlozeni" on planovac.terminy;
drop policy if exists "terminy - uprava"  on planovac.terminy;
drop policy if exists "terminy - mazani"  on planovac.terminy;
create policy "terminy - cteni" on planovac.terminy for select to authenticated
  using (planovac.smi());
create policy "terminy - vlozeni" on planovac.terminy for insert to authenticated
  with check (planovac.smi() and vytvoril = (select auth.uid()));
create policy "terminy - uprava" on planovac.terminy for update to authenticated
  using (planovac.smi_upravit_termin(id))
  with check (planovac.smi());
create policy "terminy - mazani" on planovac.terminy for delete to authenticated
  using (firma.je_kancelar()
         or (planovac.smi() and vytvoril = (select auth.uid())));

drop policy if exists "termin_technici - cteni"   on planovac.termin_technici;
drop policy if exists "termin_technici - vlozeni" on planovac.termin_technici;
drop policy if exists "termin_technici - mazani"  on planovac.termin_technici;
create policy "termin_technici - cteni" on planovac.termin_technici for select to authenticated
  using (planovac.smi());
create policy "termin_technici - vlozeni" on planovac.termin_technici for insert to authenticated
  with check (firma.je_kancelar()
              or (technik_id = firma.muj_technik() and planovac.smi_upravit_termin(termin_id)));
create policy "termin_technici - mazani" on planovac.termin_technici for delete to authenticated
  using (firma.je_kancelar()
         or (technik_id = firma.muj_technik()
             and exists (select 1 from planovac.terminy
                          where id = termin_id and vytvoril = (select auth.uid()))));

do $$
declare t text;
begin
  foreach t in array array['termin_materialy', 'termin_ukony', 'servisni_listy']
  loop
    execute format('drop policy if exists "%s - cteni" on planovac.%I', t, t);
    execute format('drop policy if exists "%s - sprava" on planovac.%I', t, t);
    execute format('create policy "%s - cteni" on planovac.%I for select to authenticated
                    using (planovac.smi())', t, t);
    execute format('create policy "%s - sprava" on planovac.%I for all to authenticated
                    using (planovac.smi_upravit_termin(termin_id))
                    with check (planovac.smi_upravit_termin(termin_id))', t, t);
  end loop;
end;
$$;

drop policy if exists "termin_fakturace - sprava" on planovac.termin_fakturace;
create policy "termin_fakturace - sprava" on planovac.termin_fakturace for all to authenticated
  using (firma.je_kancelar()) with check (firma.je_kancelar());

create or replace view planovac.zarizeni_stav
with (security_invoker = true) as
select z.*,
       l.posledni,
       x.pristi,
       p.naplanovano,
       case when p.naplanovano is not null          then 'naplanovano'
            when x.pristi < current_date             then 'po_terminu'
            when x.pristi <= current_date + 30       then 'do_30_dnu'
            else 'v_poradku' end as stav
from firma.zarizeni z
cross join lateral (
  select greatest(z.posledni_servis,
                  (select max(t.datum_do) from planovac.terminy t
                    where t.zarizeni_id = z.id and t.typ = 'servis' and t.stav = 'dokonceno')) as posledni
) l
cross join lateral (
  select coalesce((l.posledni + make_interval(months => z.interval_mesicu))::date, current_date) as pristi
) x
cross join lateral (
  select min(t.datum_od) as naplanovano from planovac.terminy t
   where t.zarizeni_id = z.id and t.stav = 'planovano' and t.datum_do >= current_date
) p
where z.aktivni;

grant select, insert, update, delete on all tables in schema firma, planovac to authenticated, service_role;
revoke all on all tables in schema firma, planovac from anon;

revoke execute on all functions in schema firma, planovac from public, anon;
grant  execute on all functions in schema firma, planovac to authenticated, service_role;

insert into storage.buckets (id, name, public)
values ('planovac-podpisy', 'planovac-podpisy', false)
on conflict (id) do nothing;

drop policy if exists "planovac-podpisy - cteni"  on storage.objects;
drop policy if exists "planovac-podpisy - zapis"  on storage.objects;
drop policy if exists "planovac-podpisy - uprava" on storage.objects;
drop policy if exists "planovac-podpisy - mazani" on storage.objects;
create policy "planovac-podpisy - cteni" on storage.objects for select to authenticated
  using (bucket_id = 'planovac-podpisy' and planovac.smi());
create policy "planovac-podpisy - zapis" on storage.objects for insert to authenticated
  with check (bucket_id = 'planovac-podpisy'
              and planovac.smi_upravit_termin(((storage.foldername(name))[1])::uuid));
create policy "planovac-podpisy - uprava" on storage.objects for update to authenticated
  using (bucket_id = 'planovac-podpisy'
         and planovac.smi_upravit_termin(((storage.foldername(name))[1])::uuid));
create policy "planovac-podpisy - mazani" on storage.objects for delete to authenticated
  using (bucket_id = 'planovac-podpisy'
         and planovac.smi_upravit_termin(((storage.foldername(name))[1])::uuid));

notify pgrst, 'reload schema';