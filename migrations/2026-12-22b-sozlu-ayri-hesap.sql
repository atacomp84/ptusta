-- Göç 14: Atapedia Sözlü Takip — kitaplardan TAMAMEN ayrı hesap ve onay
-- (göç 13'ün yerine geçer; göç 13 çalıştırılmış olsa da olmasa da tek başına yeterlidir)
-- Tekrar çalıştırılabilir. $$ ve DECLARE yok.

-- 1) Sözlü Takip hesapları (yalnız @sozlu.atapedia.app adresleri; profiles tablosuyla ilgisi yok)
create table if not exists public.sozlu_teachers (
  user_id uuid primary key references auth.users(id) on delete cascade,
  username text not null unique check (username ~ '^[a-z0-9._-]{3,20}$'),
  full_name text not null default '' check (char_length(full_name) <= 80),
  approved boolean not null default false,
  is_admin boolean not null default false,
  created_at timestamptz not null default now()
);

-- 2) Sözlü hesabı açılırken kitapların profil kaydı OLUŞMASIN
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users for each row
  when (coalesce(new.email, '') not like '%@sozlu.atapedia.app')
  execute function public.handle_new_user();

-- 3) Sınıflar, öğrenciler, artı/eksi kayıtları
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

alter table public.sozlu_teachers enable row level security;
alter table public.sozlu_classes enable row level security;
alter table public.sozlu_students enable row level security;
alter table public.sozlu_marks enable row level security;

-- 4) Yetki işlevleri: yalnız ONAYLI Sözlü Takip hesabı
create or replace function public.sozlu_teacher() returns boolean
language sql stable security definer set search_path = public as
'select exists (select 1 from public.sozlu_teachers where user_id = auth.uid() and approved)';

create or replace function public.sozlu_admin() returns boolean
language sql stable security definer set search_path = public as
'select exists (select 1 from public.sozlu_teachers where user_id = auth.uid() and approved and is_admin)';

create or replace function public.sozlu_owns(p_class uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_teacher() and exists (select 1 from public.sozlu_classes where id = p_class and teacher_id = auth.uid())';

create or replace function public.sozlu_owns_student(p_student uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_teacher() and exists (select 1 from public.sozlu_students s join public.sozlu_classes c on c.id = s.class_id where s.id = p_student and c.teacher_id = auth.uid())';

-- Kayıt: yalnız sözlü adresiyle açılmış hesap kendini ekleyebilir; onaysız başlar.
-- İlk kayıt olan kişi (sen) yönetici olur ve onaylı başlar.
create or replace function public.sozlu_join(p_name text) returns void
language sql security definer set search_path = public, auth as
'insert into public.sozlu_teachers (user_id, username, full_name, approved, is_admin)
 select u.id, split_part(u.email, ''@'', 1), left(trim(coalesce(p_name, '''')), 80),
        not exists (select 1 from public.sozlu_teachers), not exists (select 1 from public.sozlu_teachers)
 from auth.users u where u.id = auth.uid() and u.email like ''%@sozlu.atapedia.app''
 on conflict do nothing';

-- Onayla / onayı kaldır (yalnız yönetici; yöneticinin kendisi değiştirilemez)
create or replace function public.sozlu_set(p_user uuid, p_ok boolean) returns void
language sql security definer set search_path = public as
'update public.sozlu_teachers set approved = coalesce(p_ok, false) where user_id = p_user and not is_admin and public.sozlu_admin()';

-- Hesabı sınıfları ve kayıtlarıyla sil (yalnız yönetici; yalnız sözlü hesapları)
create or replace function public.sozlu_remove(p_user uuid) returns void
language sql security definer set search_path = public, auth as
'delete from auth.users u where u.id = p_user and public.sozlu_admin() and u.email like ''%@sozlu.atapedia.app''
   and exists (select 1 from public.sozlu_teachers t where t.user_id = u.id and not t.is_admin)';

-- 5) Kurallar
drop policy if exists "sozlu hesap: kendisi ya da yonetici" on public.sozlu_teachers;
create policy "sozlu hesap: kendisi ya da yonetici" on public.sozlu_teachers for select to authenticated
  using (user_id = auth.uid() or public.sozlu_admin());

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

-- 6) Haklar: girişsiz (anon) hiçbir şey; hesap tablosuna doğrudan yazma yok
revoke all on public.sozlu_teachers, public.sozlu_classes, public.sozlu_students, public.sozlu_marks from anon, public;
revoke all on public.sozlu_teachers from authenticated;
grant select on public.sozlu_teachers to authenticated;
grant select, insert, update, delete on public.sozlu_classes, public.sozlu_students, public.sozlu_marks to authenticated;
revoke all on function public.sozlu_teacher(), public.sozlu_admin(), public.sozlu_owns(uuid), public.sozlu_owns_student(uuid), public.sozlu_join(text), public.sozlu_set(uuid, boolean), public.sozlu_remove(uuid) from anon, public;
grant execute on function public.sozlu_teacher(), public.sozlu_admin(), public.sozlu_owns(uuid), public.sozlu_owns_student(uuid), public.sozlu_join(text), public.sozlu_set(uuid, boolean), public.sozlu_remove(uuid) to authenticated;
