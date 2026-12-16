-- ============================================================
--  PT Usta — güvenlik göçü (2026-12-16): öğretmen kaydı onaya bağlandı
--  Supabase → SQL Editor'e yapıştırıp "Run" de. Veri silmez; tekrar çalıştırılabilir.
--   1) Yeni öğretmen kaydı 'pending' olur; süper admin Yönetim sayfasından onaylar.
--   2) Öğrenci class_id / username / role alanlarını doğrudan değiştiremez (yalnız join_class).
--   3) Sınıf açma/düzenleme ve öğrenci verisi görme yalnız teacher/admin rolünde.
-- ============================================================
begin;

create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_username text := coalesce(new.raw_user_meta_data->>'username', split_part(new.email,'@',1));
  v_name     text := coalesce(new.raw_user_meta_data->>'full_name', '');
  v_code     text := upper(trim(coalesce(new.raw_user_meta_data->>'join_code','')));
  v_class    uuid;
  v_role     text := 'student';
begin
  if coalesce(new.raw_user_meta_data->>'want_teacher','') in ('true','1') then
    v_role := 'pending';                           -- öğretmen kaydı onay bekler
  elsif v_code <> '' then
    select id into v_class from public.classes where join_code = v_code;
  end if;
  insert into public.profiles (id, username, full_name, role, class_id)
  values (new.id, lower(v_username), v_name, v_role, v_class);
  return new;
end $$;

create or replace function public.teaches(student uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.my_role() in ('teacher','admin') and exists (
    select 1 from public.profiles p join public.classes c on c.id = p.class_id
    where p.id = student and c.teacher_id = auth.uid()
  );
$$;

drop policy if exists "profil: adımı güncellerim" on public.profiles;
create policy "profil: adımı güncellerim" on public.profiles for update using (id = auth.uid())
  with check (id = auth.uid()
    and role     = (select role     from public.profiles where id = auth.uid())
    and class_id is not distinct from (select class_id from public.profiles where id = auth.uid())
    and username = (select username from public.profiles where id = auth.uid()));

drop policy if exists "sınıf: öğretmen kendi sınıfları" on public.classes;
create policy "sınıf: öğretmen kendi sınıfları" on public.classes for all
  using (teacher_id = auth.uid() and public.my_role() in ('teacher','admin'))
  with check (teacher_id = auth.uid() and public.my_role() in ('teacher','admin'));

commit;

-- Kontrol: mevcut öğretmen hesapları (açık kapanmadan önce kendini öğretmen yapan olabilir).
-- Tanımadığın biri varsa Yönetim sayfasından "Öğrenci yap" de.
select p.username, p.full_name, p.created_at,
       (select count(*) from public.classes c where c.teacher_id = p.id) as sinif_sayisi
from public.profiles p where p.role = 'teacher' order by p.created_at desc;
