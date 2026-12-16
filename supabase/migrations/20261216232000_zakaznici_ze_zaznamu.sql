-- Migrace 11: 18 zákazníků do firma.zakaznici (16. 12. 2026 23:20, spuštěno přes execute_sql,
-- v supabase_migrations.schema_migrations není). Obsah přečten z tabulky (jen čtení).
-- Opakované spuštění nevloží duplicity (where not exists podle lower(nazev)).

insert into firma.zakaznici (nazev, adresa, poznamka)
select v.nazev, v.adresa, v.poznamka
from (values
  ('Biben servis vzduchotechniky', 'Anglická 20, Praha', 'Ze záznamů: „Biben servis vzduchotechniky“, „Anglická 20“'),
  ('CB profil', 'České Budějovice', NULL),
  ('ČB Stav', 'České Budějovice', NULL),
  ('Centrum Blatov', 'Újezd nad Lesy', NULL),
  ('Chata Víťa', 'Ševětín', 'Ze záznamů: „chata Víťa“'),
  ('Ing. Bostl', 'Halámky', 'Ze záznamů: „Ing.Bostl“'),
  ('Investix a.s.', NULL, 'Ze záznamů: „Investix“ (Soběslav), „Investix a.s.“ (Motor Jikov)'),
  ('Magistrát města České Budějovice', 'České Budějovice', 'Ze záznamů: „Magistrát ČB“'),
  ('Mašín', 'Praha Holešovice', 'Ze záznamů: „Mašín“, „Mašín Holešovice“'),
  ('MORACO s.r.o.', NULL, 'Místo: Spa Hotel Vita'),
  ('Nemocnice České Budějovice, a.s.', 'České Budějovice', 'Ze záznamů: „Nemocnice ČB“'),
  ('Obec Netolice', 'Netolice', NULL),
  ('Park Haus', 'České Budějovice', NULL),
  ('Pupík', NULL, 'Místa: Kolence, Nepomuk'),
  ('RD Marsa', 'Plavsko', NULL),
  ('Senesi', 'Vodňany', NULL),
  ('SMS Elektro', 'České Budějovice', NULL),
  ('ZŠ Hluboká nad Vltavou', 'Hluboká nad Vltavou', 'Ze záznamů: „ZŠ Hluboká n.Vlt“')
) as v(nazev, adresa, poznamka)
where not exists (
  select 1 from firma.zakaznici z where lower(z.nazev) = lower(v.nazev)
);
