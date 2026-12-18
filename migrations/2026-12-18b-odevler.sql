-- ============================================================
--  PT Usta — göç 4 (2026-12-18): sınıfa ödev ve teslim durumu
--  Supabase → SQL Editor'e yapıştırıp "Run" de. Veri silmez; tekrar çalıştırılabilir.
--  (Önce göç 3'ü, 2026-12-18-sozlu-arti-eksi.sql, çalıştırmış olmalısın.)
--   · Öğretmen kendi sınıfına teslim tarihli ödev verir; sınıfın onaylı öğrencileri görür.
--   · Teslim durumu (teslim etti / etmedi / muaf) yalnız öğretmen ya da admin tarafından yazılır.
--   · Teslim tarihi geçmiş ve "teslim etti" ya da "muaf" işaretlenmemiş her ödev, uygulamada
--     sözlüye otomatik bir eksi (gerekçe: "Ödev yapılmadı") olarak yansır.
-- ============================================================
begin;

create table if not exists public.homework (
  id          bigint generated always as identity primary key,
  class_id    uuid not null references public.classes(id) on delete cascade,
  teacher_id  uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  lesson      text,                                   -- ör. '3.2' (serbest ödevde boş)
  title       text not null check (char_length(btrim(title)) between 2 and 120),
  body        text not null default '' check (char_length(body) <= 4000),
  due_on      date not null,                          -- teslim tarihi (Türkiye saatiyle o günün sonu)
  created_at  timestamptz not null default now()
);
create index if not exists homework_class_idx on public.homework (class_id, due_on desc);

create table if not exists public.homework_status (
  homework_id bigint not null references public.homework(id) on delete cascade,
  student_id  uuid   not null references public.profiles(id) on delete cascade,
  status      text   not null check (status in ('done','missed','excused')),
  set_at      timestamptz not null default now(),
  primary key (homework_id, student_id)
);

-- Bu kullanıcı bu sınıfın öğretmeni mi?
create or replace function public.owns_class(p_class uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.my_role() in ('teacher','admin')
     and exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid());
$$;

-- Bu kullanıcı bu sınıfın onaylı öğrencisi mi?
create or replace function public.in_class(p_class uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.profiles p where p.id = auth.uid() and p.class_id = p_class and p.approved);
$$;

alter table public.homework        enable row level security;
alter table public.homework_status enable row level security;

drop policy if exists "ödev: okuma" on public.homework;
create policy "ödev: okuma" on public.homework for select
  using (public.owns_class(class_id) or public.in_class(class_id) or public.is_admin());
drop policy if exists "ödev: öğretmen yazar" on public.homework;
create policy "ödev: öğretmen yazar" on public.homework for all
  using (public.owns_class(class_id) or public.is_admin())
  with check ((public.owns_class(class_id) and teacher_id = auth.uid()) or public.is_admin());

drop policy if exists "teslim: okuma" on public.homework_status;
create policy "teslim: okuma" on public.homework_status for select
  using (student_id = auth.uid() or public.teaches(student_id) or public.is_admin());
drop policy if exists "teslim: öğretmen yazar" on public.homework_status;
create policy "teslim: öğretmen yazar" on public.homework_status for all
  using (public.teaches(student_id) or public.is_admin())
  with check ((public.teaches(student_id) and exists (
      select 1 from public.homework h join public.profiles p on p.class_id = h.class_id
      where h.id = homework_id and p.id = student_id)) or public.is_admin());

grant select, insert, update, delete on public.homework, public.homework_status to authenticated;
grant execute on function public.owns_class(uuid), public.in_class(uuid) to authenticated;

commit;
