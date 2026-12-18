-- PT Usta — göç 9: süper admin öğretmen hesabını siler
-- Öğretmen (ya da onay bekleyen öğretmen) hesabı silinir. Öğretmenin sınıfları ve o sınıflardaki
-- öğrenci hesapları da silinir ("Sınıfı sil" ile aynı); öğretmenin ödevleri, verdiği sözlüler ve
-- destek istekleri hesabıyla birlikte gider. Yalnız süper admin çağırır; süper admin silinemez.
-- Her iki uygulamada (PT Usta, Python Usta) aynı fonksiyon kullanılır. Tekrar çalıştırılabilir.

create or replace function public.delete_teacher(p_user uuid) returns int
language plpgsql security definer set search_path = public, auth as $$
declare v_role text; n int := 0;
begin
  if not coalesce(public.is_admin(), false) then raise exception 'Yalnızca süper admin'; end if;
  select role into v_role from public.profiles where id = p_user;
  if not found then raise exception 'Hesap bulunamadı'; end if;
  if v_role not in ('teacher','pending') then raise exception 'Yalnız öğretmen hesabı silinebilir'; end if;
  with s as (
    select p.id from public.profiles p join public.classes c on c.id = p.class_id
     where c.teacher_id = p_user and p.role = 'student'
  ), d as (
    delete from auth.users u using s where u.id = s.id returning 1
  ) select count(*) into n from d;
  delete from public.classes where teacher_id = p_user;
  delete from auth.users where id = p_user;
  return n;
end $$;
revoke all on function public.delete_teacher(uuid) from public;
grant execute on function public.delete_teacher(uuid) to authenticated;
