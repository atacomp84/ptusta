-- Göç 18: öğretmen, kendi sınıfındaki öğrencinin şifresini sıfırlar.
-- Şifreler veritabanında okunamaz biçimde (özet) durur; gösterilemez, yalnız yenisi verilebilir.
-- Yalnız öğrenci hesaplarında ve yalnız o öğrencinin öğretmeni (ya da yönetici) için çalışır.
create or replace function public.reset_student_password(p_user uuid, p_pass text)
returns boolean
language sql security definer set search_path = public, extensions as '
  update auth.users u
     set encrypted_password = crypt(p_pass, gen_salt(''bf'')), updated_at = now()
   where u.id = p_user
     and length(p_pass) between 6 and 72
     and exists (select 1 from public.profiles p where p.id = p_user and p.role = ''student'')
     and (public.is_admin() or public.teaches(p_user))
  returning true;
';

revoke all on function public.reset_student_password(uuid, text) from public, anon;
grant execute on function public.reset_student_password(uuid, text) to authenticated;
