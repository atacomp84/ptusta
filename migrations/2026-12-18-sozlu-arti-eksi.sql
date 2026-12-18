-- ============================================================
--  PT Usta — göç 3 (2026-12-18): sözlü artı / eksi
--  Supabase → SQL Editor'e yapıştırıp "Run" de. Veri silmez; tekrar çalıştırılabilir.
--   · Öğretmen kendi sınıfındaki öğrenciye gerekçeli + ya da − verir (süper admin herkese).
--   · Öğrenci yalnız kendi artı/eksilerini görür; değiştiremez.
--   · Öğretmen yalnız kendi verdiğini siler (yanlışlıkla verilen için); admin hepsini.
-- ============================================================
begin;

create table if not exists public.marks (
  id          bigint generated always as identity primary key,
  student_id  uuid not null references public.profiles(id) on delete cascade,
  teacher_id  uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  sign        smallint not null check (sign in (1, -1)),
  reason      text not null check (char_length(btrim(reason)) between 2 and 200),
  created_at  timestamptz not null default now()
);
create index if not exists marks_student_idx on public.marks (student_id, created_at desc);

alter table public.marks enable row level security;

drop policy if exists "sözlü: okuma" on public.marks;
create policy "sözlü: okuma" on public.marks for select
  using (student_id = auth.uid() or public.teaches(student_id) or public.is_admin());

drop policy if exists "sözlü: öğretmen verir" on public.marks;
create policy "sözlü: öğretmen verir" on public.marks for insert
  with check (teacher_id = auth.uid() and (public.teaches(student_id) or public.is_admin()));

drop policy if exists "sözlü: veren siler" on public.marks;
create policy "sözlü: veren siler" on public.marks for delete
  using ((teacher_id = auth.uid() and public.teaches(student_id)) or public.is_admin());

grant select, insert, delete on public.marks to authenticated;

commit;
