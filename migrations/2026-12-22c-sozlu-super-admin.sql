-- Göç 15: Atapedia Sözlü Takip — süper admin bütün sınıfları, öğrencileri ve kayıtları yönetir
-- (PT Usta'daki süper admin gibi). Öğretmen yine yalnız kendi sınıflarını görür. Tekrar çalıştırılabilir.

create or replace function public.sozlu_owns(p_class uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_admin() or (public.sozlu_teacher() and exists (select 1 from public.sozlu_classes where id = p_class and teacher_id = auth.uid()))';

create or replace function public.sozlu_owns_student(p_student uuid) returns boolean
language sql stable security definer set search_path = public as
'select public.sozlu_admin() or (public.sozlu_teacher() and exists (select 1 from public.sozlu_students s join public.sozlu_classes c on c.id = s.class_id where s.id = p_student and c.teacher_id = auth.uid()))';

drop policy if exists "sozlu sinif: sahibi" on public.sozlu_classes;
create policy "sozlu sinif: sahibi" on public.sozlu_classes for all to authenticated
  using ((teacher_id = auth.uid() and public.sozlu_teacher()) or public.sozlu_admin())
  with check ((teacher_id = auth.uid() and public.sozlu_teacher()) or public.sozlu_admin());
