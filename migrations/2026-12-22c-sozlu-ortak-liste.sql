-- Göç 15: Atapedia Sözlü Takip — süper admin, reddet/askıya al, ortak sınıf listeleri
-- Tekrar çalıştırılabilir. $$ ve DECLARE yok.

alter table public.sozlu_teachers add column if not exists rejected boolean not null default false;
alter table public.sozlu_classes add column if not exists shared boolean not null default false;
alter table public.sozlu_marks add column if not exists teacher_id uuid default auth.uid() references auth.users(id) on delete cascade;
update public.sozlu_marks m set teacher_id = c.teacher_id
  from public.sozlu_students s join public.sozlu_classes c on c.id = s.class_id
  where s.id = m.student_id and m.teacher_id is null;
create index if not exists sozlu_marks_teacher on public.sozlu_marks(teacher_id);

-- Onayla (true) / reddet ya da askıya al (false)
create or replace function public.sozlu_set(p_user uuid, p_ok boolean) returns void
language sql security definer set search_path = public as
'update public.sozlu_teachers set approved = coalesce(p_ok, false), rejected = not coalesce(p_ok, false) where user_id = p_user and not is_admin and public.sozlu_admin()';

-- Yönetebilir: sınıfın sahibi ya da süper admin
create or replace function public.sozlu_owns(p_class uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_admin() or (public.sozlu_teacher() and exists (select 1 from public.sozlu_classes where id = p_class and teacher_id = auth.uid() and not shared))';

create or replace function public.sozlu_owns_student(p_student uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_admin() or (public.sozlu_teacher() and exists (select 1 from public.sozlu_students s join public.sozlu_classes c on c.id = s.class_id where s.id = p_student and c.teacher_id = auth.uid() and not c.shared))';

-- Görebilir: kendi sınıfı ya da ortak liste (onaylı öğretmen), süper admin hepsi
create or replace function public.sozlu_sees(p_class uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_admin() or (public.sozlu_teacher() and exists (select 1 from public.sozlu_classes where id = p_class and (teacher_id = auth.uid() or shared)))';

create or replace function public.sozlu_sees_student(p_student uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_admin() or (public.sozlu_teacher() and exists (select 1 from public.sozlu_students s join public.sozlu_classes c on c.id = s.class_id where s.id = p_student and (c.teacher_id = auth.uid() or c.shared)))';

drop policy if exists "sozlu sinif: sahibi" on public.sozlu_classes;
create policy "sozlu sinif: sahibi" on public.sozlu_classes for all to authenticated
  using ((teacher_id = auth.uid() and not shared and public.sozlu_teacher()) or public.sozlu_admin())
  with check ((teacher_id = auth.uid() and not shared and public.sozlu_teacher()) or public.sozlu_admin());
drop policy if exists "sozlu sinif: ortak liste okunur" on public.sozlu_classes;
create policy "sozlu sinif: ortak liste okunur" on public.sozlu_classes for select to authenticated
  using (shared and public.sozlu_teacher());

drop policy if exists "sozlu ogrenci: sinifin sahibi" on public.sozlu_students;
create policy "sozlu ogrenci: sinifin sahibi" on public.sozlu_students for all to authenticated
  using (public.sozlu_owns(class_id))
  with check (public.sozlu_owns(class_id));
drop policy if exists "sozlu ogrenci: gorebilen okur" on public.sozlu_students;
create policy "sozlu ogrenci: gorebilen okur" on public.sozlu_students for select to authenticated
  using (public.sozlu_sees(class_id));

-- Artı/eksi: herkes yalnız kendi verdiğini görür ve siler; süper admin hepsini
drop policy if exists "sozlu isaret: sinifin sahibi" on public.sozlu_marks;
drop policy if exists "sozlu isaret: veren" on public.sozlu_marks;
create policy "sozlu isaret: veren" on public.sozlu_marks for all to authenticated
  using ((teacher_id = auth.uid() and public.sozlu_sees_student(student_id)) or public.sozlu_admin())
  with check ((teacher_id = auth.uid() and public.sozlu_sees_student(student_id)) or public.sozlu_admin());

revoke all on function public.sozlu_sees(uuid), public.sozlu_sees_student(uuid) from anon, public;
grant execute on function public.sozlu_sees(uuid), public.sozlu_sees_student(uuid) to authenticated;
