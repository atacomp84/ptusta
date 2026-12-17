-- ============================================================
--  PT Usta — göç 3 (2026-12-17): süper admin araçları
--  Supabase → SQL Editor'e yapıştırıp "Run" de. Veri silmez; tekrar çalıştırılabilir.
--  Yönetim sayfasında: ad/sınıf/onay düzenleme, şifre değiştirme, kullanıcı silme,
--  öğretmen adına sınıf açma.
-- ============================================================
begin;

-- ---------- Süper admin araçları (Yönetim sayfası) ----------
-- Ad, sınıf ve onay değiştirme (sınıf/onay yalnız öğrencide)
create or replace function public.admin_update_user(p_user uuid, p_full_name text default null,
  p_set_class boolean default false, p_class uuid default null, p_approved boolean default null) returns void
language plpgsql security definer set search_path = public as $$
declare v_role text;
begin
  if not public.is_admin() then raise exception 'Yalnızca süper admin'; end if;
  select role into v_role from public.profiles where id = p_user;
  if v_role is null then raise exception 'Kullanıcı bulunamadı'; end if;
  if (p_set_class or p_approved is not null) and v_role <> 'student' then raise exception 'Sınıf ve onay yalnızca öğrencide değişir'; end if;
  if p_set_class and p_class is not null and not exists (select 1 from public.classes where id = p_class) then raise exception 'Sınıf bulunamadı'; end if;
  update public.profiles set
    full_name = coalesce(nullif(trim(p_full_name),''), full_name),
    class_id  = case when p_set_class then p_class else class_id end,
    approved  = coalesce(p_approved, approved)
  where id = p_user;
end $$;

-- Şifre değiştirme (öğrenci şifresini unuttuğunda)
create or replace function public.admin_set_password(p_user uuid, p_password text) returns void
language plpgsql security definer set search_path = public, extensions as $$
begin
  if not public.is_admin() then raise exception 'Yalnızca süper admin'; end if;
  if length(coalesce(p_password,'')) < 6 then raise exception 'Şifre en az 6 karakter olmalı'; end if;
  update auth.users set encrypted_password = crypt(p_password, gen_salt('bf')), updated_at = now() where id = p_user;
  if not found then raise exception 'Kullanıcı bulunamadı'; end if;
end $$;

-- Kullanıcı silme: profil, ilerleme, notlar ve etkinlik zincirleme silinir; öğretmenin sınıfları öğretmensiz kalır
create or replace function public.admin_delete_user(p_user uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'Yalnızca süper admin'; end if;
  if p_user = auth.uid() or (select role from public.profiles where id = p_user) = 'admin' then raise exception 'Süper admin silinemez'; end if;
  delete from auth.users where id = p_user;
  if not found then raise exception 'Kullanıcı bulunamadı'; end if;
end $$;

-- Bir öğretmen adına sınıf açma
create or replace function public.admin_create_class(p_teacher uuid, p_name text) returns public.classes
language plpgsql security definer set search_path = public as $$
declare c public.classes; v_code text;
begin
  if not public.is_admin() then raise exception 'Yalnızca süper admin'; end if;
  if coalesce((select role from public.profiles where id = p_teacher),'') not in ('teacher','admin') then raise exception 'Sınıf bir öğretmene açılır'; end if;
  if length(trim(coalesce(p_name,''))) < 2 then raise exception 'Sınıf adı yaz'; end if;
  loop
    v_code := '';
    for i in 1..6 loop
      v_code := v_code || substr('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', 1 + floor(random()*32)::int, 1);
    end loop;
    exit when not exists (select 1 from public.classes where join_code = v_code);
  end loop;
  insert into public.classes (name, teacher_id, join_code) values (trim(p_name), p_teacher, v_code) returning * into c;
  return c;
end $$;

grant execute on function public.admin_update_user(uuid, text, boolean, uuid, boolean), public.admin_set_password(uuid, text),
  public.admin_delete_user(uuid), public.admin_create_class(uuid, text) to authenticated;

commit;
