-- PT Usta — göç 8: Python Usta hesapları ayrı + sınıfı öğrencileriyle birlikte silme
-- Aynı veritabanını iki uygulama kullanır; her profil ve sınıf bir uygulamaya aittir:
--   'pt' = PT Usta, 'py' = Python Usta. Öğretmen ve öğrenci hesapları karışmaz; yalnız süper admin ikisinde de girer.
-- Python Usta hesaplarının giriş adresleri ayrı alan adındadır (…@ogrenci.pyusta.app, …@ogretmen.pyusta.app);
-- uygulama bu adresi kendisi üretir, kullanıcı görmez. Tekrar çalıştırılabilir.

alter table public.profiles add column if not exists app text not null default 'pt';
alter table public.classes  add column if not exists app text not null default 'pt';
alter table public.profiles drop constraint if exists profiles_app_check;
alter table public.profiles add constraint profiles_app_check check (app in ('pt','py'));
alter table public.classes drop constraint if exists classes_app_check;
alter table public.classes add constraint classes_app_check check (app in ('pt','py'));

-- Kullanıcı adı her uygulamada ayrı: PT Usta'daki "ahmet" ile Python Usta'daki "ahmet" farklı kişiler olabilir
alter table public.profiles drop constraint if exists profiles_username_key;
create unique index if not exists profiles_app_username on public.profiles (app, username);

-- Uygulama, giriş adresinin alan adından belirlenir (metadata'ya güvenilmez)
create or replace function public.app_of_email(e text) returns text
language sql immutable as $$
  select case when lower(coalesce(e,'')) ~ '@(ogrenci|ogretmen)\.pyusta\.app$' then 'py' else 'pt' end;
$$;

create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_username text := coalesce(new.raw_user_meta_data->>'username', split_part(new.email,'@',1));
  v_name     text := coalesce(new.raw_user_meta_data->>'full_name', '');
  v_code     text := upper(trim(coalesce(new.raw_user_meta_data->>'join_code','')));
  v_app      text := public.app_of_email(new.email);
  v_class    uuid;
  v_role     text := 'student';
begin
  if lower(v_username) = 'admin' and lower(coalesce(new.email,'')) <> 'admin@ptusta.app' then
    raise exception 'Bu kullanıcı adı ayrılmış';
  end if;
  if coalesce(new.raw_user_meta_data->>'want_teacher','') in ('true','1') then
    v_role := 'pending';                           -- öğretmen kaydı onay bekler; süper admin set_role ile onaylar
  elsif v_code <> '' then
    select id into v_class from public.classes where join_code = v_code and app = v_app;
  end if;
  insert into public.profiles (id, username, full_name, role, class_id, approved, app)
  values (new.id, lower(v_username), v_name, v_role, v_class, false, v_app);
  return new;
end $$;

-- Öğrenci yalnız kendi uygulamasındaki bir sınıfa katılabilir
create or replace function public.join_class(code text) returns text
language plpgsql security definer set search_path = public as $$
declare v_class uuid; v_name text; v_cur uuid; v_app text;
begin
  if public.my_role() <> 'student' then raise exception 'Yalnızca öğrenci hesabı sınıfa katılabilir'; end if;
  select class_id, app into v_cur, v_app from public.profiles where id = auth.uid();
  select id, name into v_class, v_name from public.classes where join_code = upper(trim(code)) and app = v_app;
  if v_class is null then raise exception 'Katılım kodu bulunamadı'; end if;
  if v_cur is distinct from v_class then
    update public.profiles set class_id = v_class, approved = false where id = auth.uid();
  end if;
  return v_name;
end $$;

-- Sınıf, açan öğretmenin uygulamasına ait olur
create or replace function public.create_class(p_name text, p_school text default null) returns public.classes
language plpgsql security definer set search_path = public as $$
declare c public.classes; v_code text; v_app text;
begin
  if public.my_role() not in ('teacher','admin') then raise exception 'Yalnızca öğretmen sınıf açabilir'; end if;
  select app into v_app from public.profiles where id = auth.uid();
  loop
    v_code := '';
    for i in 1..6 loop
      v_code := v_code || substr('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', 1 + floor(random()*32)::int, 1);
    end loop;
    exit when not exists (select 1 from public.classes where join_code = v_code);
  end loop;
  insert into public.classes (name, school, teacher_id, join_code, app)
  values (p_name, p_school, auth.uid(), v_code, coalesce(v_app,'pt')) returning * into c;
  return c;
end $$;

-- Kullanıcı adı boş mu? (uygulamaya göre)
drop function if exists public.username_free(text);
create or replace function public.username_free(u text, p_app text default 'pt') returns boolean
language sql stable security definer set search_path = public as $$
  select lower(trim(u)) <> 'admin'
     and not exists (select 1 from public.profiles where username = lower(trim(u)) and app = coalesce(p_app,'pt'));
$$;
grant execute on function public.username_free(text, text) to anon, authenticated;

-- Sınıfı içindeki öğrencilerle birlikte sil (sınıfın öğretmeni ya da süper admin).
-- Öğrenci hesapları tamamen silinir: ilerleme, notlar, sözlü, teslim kayıtları da gider.
-- Öğretmen ve admin hesaplarına dokunulmaz. Silinen öğrenci sayısını döndürür.
create or replace function public.delete_class(p_class uuid) returns int
language plpgsql security definer set search_path = public, auth as $$
declare v_t uuid; n int := 0;
begin
  select teacher_id into v_t from public.classes where id = p_class;
  if not found then raise exception 'Sınıf bulunamadı'; end if;
  if not coalesce(public.is_admin() or (v_t = auth.uid() and public.my_role() = 'teacher'), false) then
    raise exception 'Bu sınıfı yalnız sınıfın öğretmeni ya da süper admin silebilir';
  end if;
  with s as (
    select id from public.profiles where class_id = p_class and role = 'student'
  ), d as (
    delete from auth.users u using s where u.id = s.id returning 1
  ) select count(*) into n from d;
  delete from public.classes where id = p_class;
  return n;
end $$;
revoke all on function public.delete_class(uuid) from public;
grant execute on function public.delete_class(uuid) to authenticated;
