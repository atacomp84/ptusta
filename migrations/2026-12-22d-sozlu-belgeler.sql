-- Göç 16: Atapedia Sözlü Takip — eski "Sözlü takip" uygulamasının aynısı için belge deposu
-- (öğretmen başına: ayarlar, sınıf listeleri, dersler, günlük puanlar). Tekrar çalıştırılabilir.

alter table public.sozlu_teachers add column if not exists rejected boolean not null default false;

create or replace function public.sozlu_set(p_user uuid, p_ok boolean) returns void
language sql security definer set search_path = public as
'update public.sozlu_teachers set approved = coalesce(p_ok, false), rejected = not coalesce(p_ok, false) where user_id = p_user and not is_admin and public.sozlu_admin()';

create table if not exists public.sozlu_docs (
  teacher_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id text not null check (char_length(id) between 1 and 80),
  data jsonb not null check (octet_length(data::text) <= 600000),
  shared boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (teacher_id, id),
  check (not shared or data->>'k' = 'c')
);
alter table public.sozlu_docs enable row level security;

-- Herkes yalnız kendi belgelerini yazar; "ortak liste"yi yalnız süper admin yazar
drop policy if exists "sozlu belge: sahibi" on public.sozlu_docs;
create policy "sozlu belge: sahibi" on public.sozlu_docs for all to authenticated
  using (teacher_id = auth.uid() and public.sozlu_teacher() and (not shared or public.sozlu_admin()))
  with check (teacher_id = auth.uid() and public.sozlu_teacher() and (not shared or public.sozlu_admin()));

-- Ortak listeleri bütün onaylı öğretmenler okur; süper admin yedek için hepsini okur
drop policy if exists "sozlu belge: ortak liste okunur" on public.sozlu_docs;
create policy "sozlu belge: ortak liste okunur" on public.sozlu_docs for select to authenticated
  using ((shared and public.sozlu_teacher()) or public.sozlu_admin());

revoke all on public.sozlu_docs from anon, public;
grant select, insert, update, delete on public.sozlu_docs to authenticated;
