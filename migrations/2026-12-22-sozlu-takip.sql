-- Göç 13: Atapedia Sözlü Takip (kitaplardan bağımsız sınıflar; yalnız öğretmen)
-- Tekrar çalıştırılabilir. $$ ve DECLARE yok.

create table if not exists public.sozlu_classes (
  id uuid primary key default gen_random_uuid(),
  teacher_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 60),
  created_at timestamptz not null default now()
);
create table if not exists public.sozlu_students (
  id uuid primary key default gen_random_uuid(),
  class_id uuid not null references public.sozlu_classes(id) on delete cascade,
  no text check (no is null or char_length(no) <= 12),
  full_name text not null check (char_length(full_name) between 1 and 80),
  created_at timestamptz not null default now()
);
create table if not exists public.sozlu_marks (
  id bigint generated always as identity primary key,
  student_id uuid not null references public.sozlu_students(id) on delete cascade,
  sign smallint not null check (sign in (1, -1)),
  reason text not null check (char_length(reason) between 1 and 200),
  day date not null default current_date,
  created_at timestamptz not null default now()
);
create index if not exists sozlu_classes_teacher on public.sozlu_classes(teacher_id);
create index if not exists sozlu_students_class on public.sozlu_students(class_id);
create index if not exists sozlu_marks_student on public.sozlu_marks(student_id);

alter table public.sozlu_classes enable row level security;
alter table public.sozlu_students enable row level security;
alter table public.sozlu_marks enable row level security;

create or replace function public.sozlu_teacher() returns boolean
language sql stable security definer set search_path = public as
'select exists (select 1 from public.profiles where id = auth.uid() and role in (''teacher'', ''admin''))';

create or replace function public.sozlu_owns(p_class uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_teacher() and exists (select 1 from public.sozlu_classes where id = p_class and teacher_id = auth.uid())';

create or replace function public.sozlu_owns_student(p_student uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_teacher() and exists (select 1 from public.sozlu_students s join public.sozlu_classes c on c.id = s.class_id where s.id = p_student and c.teacher_id = auth.uid())';

drop policy if exists "sozlu sinif: sahibi" on public.sozlu_classes;
create policy "sozlu sinif: sahibi" on public.sozlu_classes for all to authenticated
  using (teacher_id = auth.uid() and public.sozlu_teacher())
  with check (teacher_id = auth.uid() and public.sozlu_teacher());

drop policy if exists "sozlu ogrenci: sinifin sahibi" on public.sozlu_students;
create policy "sozlu ogrenci: sinifin sahibi" on public.sozlu_students for all to authenticated
  using (public.sozlu_owns(class_id))
  with check (public.sozlu_owns(class_id));

drop policy if exists "sozlu isaret: sinifin sahibi" on public.sozlu_marks;
create policy "sozlu isaret: sinifin sahibi" on public.sozlu_marks for all to authenticated
  using (public.sozlu_owns_student(student_id))
  with check (public.sozlu_owns_student(student_id));

revoke all on public.sozlu_classes, public.sozlu_students, public.sozlu_marks from anon;
grant select, insert, update, delete on public.sozlu_classes, public.sozlu_students, public.sozlu_marks to authenticated;
revoke all on function public.sozlu_teacher(), public.sozlu_owns(uuid), public.sozlu_owns_student(uuid) from anon;
grant execute on function public.sozlu_teacher(), public.sozlu_owns(uuid), public.sozlu_owns_student(uuid) to authenticated;
