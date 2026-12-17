-- ============================================================
--  PT Usta — göç 2 (2026-12-17): üye onayı ve etkinlik takibi
--  Supabase → SQL Editor'e yapıştırıp "Run" de. Veri silmez; tekrar çalıştırılabilir.
--   · Öğrenci kaydı sınıfın öğretmeni (ya da süper admin) onaylayınca etkinleşir.
--     Şu ana kadarki üyeler onaylı sayılır.
--   · activity / views tabloları: öğretmen öğrencinin hangi dersleri açtığını, ne kadar
--     kaldığını ve hangi gün/saatlerde aktif olduğunu görür. Yalnız track() yazar.
--   · "admin" kullanıcı adı süper admine (admin@ptusta.app) ayrıldı.
-- ============================================================
begin;

alter table public.profiles add column if not exists approved boolean not null default true;
alter table public.profiles alter column approved set default false;

-- ---------- Etkinlik: kullanıcının gün gün kitapta geçirdiği süre (yalnız track() yazar) ----------
create table if not exists public.activity (
  user_id   uuid not null references public.profiles(id) on delete cascade,
  day       date not null,                         -- Türkiye saatine göre gün
  secs      int  not null default 0,               -- o gün sayfa açık ve kullanılırken geçen süre
  first_at  timestamptz not null default now(),
  last_at   timestamptz not null default now(),
  primary key (user_id, day)
);

-- ---------- Ziyaretler: hangi dersi/föyü/sınavı ne kadar açtı (yalnız track() yazar) ----------
create table if not exists public.views (
  user_id   uuid not null references public.profiles(id) on delete cascade,
  route     text not null,                         -- "ders-2-3", "foy-14", "sinav-3" ...
  secs      int  not null default 0,
  opens     int  not null default 0,
  first_at  timestamptz not null default now(),
  last_at   timestamptz not null default now(),
  primary key (user_id, route)
);

-- Yeni kullanıcı kaydolunca profil satırını oluştur (metadata: username, full_name, join_code, want_teacher)
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_username text := coalesce(new.raw_user_meta_data->>'username', split_part(new.email,'@',1));
  v_name     text := coalesce(new.raw_user_meta_data->>'full_name', '');
  v_code     text := upper(trim(coalesce(new.raw_user_meta_data->>'join_code','')));
  v_class    uuid;
  v_role     text := 'student';
begin
  if lower(v_username) = 'admin' and lower(coalesce(new.email,'')) <> 'admin@ptusta.app' then
    raise exception 'Bu kullanıcı adı ayrılmış';
  end if;
  if coalesce(new.raw_user_meta_data->>'want_teacher','') in ('true','1') then
    v_role := 'pending';                           -- öğretmen kaydı onay bekler; süper admin set_role ile onaylar
                                                   -- (metadata herkesçe yazılabilir: doğrudan 'teacher' verilirse
                                                   --  her öğrenci konsoldan öğretmen hesabı açabilir)
  elsif v_code <> '' then
    select id into v_class from public.classes where join_code = v_code;
  end if;
  insert into public.profiles (id, username, full_name, role, class_id, approved)
  values (new.id, lower(v_username), v_name, v_role, v_class, false);   -- herkes onayla başlar
  return new;
end $$;

-- Öğrenci sonradan sınıfa katılır / sınıf değiştirir; yeni sınıfın öğretmeni onaylayana kadar bekler
create or replace function public.join_class(code text) returns text
language plpgsql security definer set search_path = public as $$
declare v_class uuid; v_name text; v_cur uuid;
begin
  if public.my_role() <> 'student' then raise exception 'Yalnızca öğrenci hesabı sınıfa katılabilir'; end if;
  select id, name into v_class, v_name from public.classes where join_code = upper(trim(code));
  if v_class is null then raise exception 'Katılım kodu bulunamadı'; end if;
  select class_id into v_cur from public.profiles where id = auth.uid();
  if v_cur is distinct from v_class then
    update public.profiles set class_id = v_class, approved = false where id = auth.uid();
  end if;
  return v_name;
end $$;

-- Öğretmen (kendi sınıfındaki öğrenciyi) ya da süper admin öğrenci kaydını onaylar / reddeder.
-- Ret: öğrenci sınıftan çıkar, onaysız kalır (başka bir kodla yeniden katılabilir).
create or replace function public.approve_student(p_user uuid, p_ok boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (public.is_admin() or public.teaches(p_user)) then raise exception 'Bu öğrenciyi onaylama yetkin yok'; end if;
  if (select role from public.profiles where id = p_user) is distinct from 'student' then raise exception 'Yalnızca öğrenci kaydı onaylanır'; end if;
  if p_ok then
    update public.profiles set approved = true where id = p_user;
  else
    update public.profiles set approved = false, class_id = null where id = p_user;
  end if;
end $$;

-- Süper admin: öğretmen/öğrenci rolü değiştir (admin yapılamaz, admin değiştirilemez)
--  Onay bekleyen öğretmen (pending): onay → 'teacher', ret → 'student'
create or replace function public.set_role(p_user uuid, p_role text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'Yalnızca süper admin'; end if;
  if p_role not in ('student','teacher') then raise exception 'Bu rol verilemez'; end if;
  if (select role from public.profiles where id = p_user) = 'admin' then raise exception 'Süper adminin rolü değiştirilemez'; end if;
  update public.profiles set role = p_role, approved = (p_role = 'teacher') where id = p_user;
end $$;

-- Kullanıcı adı kayıtta boş mu? (anon çağırabilir; yalnızca evet/hayır döner)
create or replace function public.username_free(u text) returns boolean
language sql stable security definer set search_path = public as $$
  select lower(trim(u)) <> 'admin' and not exists (select 1 from public.profiles where username = lower(trim(u)));
$$;

-- Etkinlik kaydı: uygulama sayfa açıkken dakikada bir ve sayfa değişince çağırır.
--  p_secs en çok 120 sn ve son kayıttan bu yana geçen süre kadar sayılır (şişirilemez, iki sekme çift saymaz).
create or replace function public.track(p_route text default '', p_secs int default 0, p_open boolean default false) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_uid   uuid := auth.uid();
  v_day   date := (now() at time zone 'Europe/Istanbul')::date;
  v_secs  int  := least(greatest(coalesce(p_secs,0),0),120);
  v_route text := lower(coalesce(p_route,''));
  v_last  timestamptz;
  v_add   int;
begin
  if v_uid is null then return; end if;
  select last_at into v_last from public.activity where user_id = v_uid and day = v_day;
  v_add := case when v_last is null then v_secs else least(v_secs, greatest(0, extract(epoch from now() - v_last)::int + 2)) end;
  insert into public.activity (user_id, day, secs) values (v_uid, v_day, v_add)
  on conflict (user_id, day) do update set secs = public.activity.secs + excluded.secs, last_at = now();
  if v_route ~ '^[a-z0-9-]{1,60}$' then
    select last_at into v_last from public.views where user_id = v_uid and route = v_route;
    v_add := case when v_last is null then v_secs else least(v_secs, greatest(0, extract(epoch from now() - v_last)::int + 2)) end;
    insert into public.views (user_id, route, secs, opens) values (v_uid, v_route, v_add, case when p_open then 1 else 0 end)
    on conflict (user_id, route) do update set secs = public.views.secs + excluded.secs,
      opens = public.views.opens + excluded.opens, last_at = now();
  end if;
  update public.profiles set last_seen = now() where id = v_uid;
end $$;

-- Öğretmen paneli: bir sınıfın özet tablosu (dönüş sütunları değiştiği için önce eskisi kaldırılır)
drop function if exists public.class_summary(uuid);
create function public.class_summary(p_class uuid)
returns table (user_id uuid, username text, full_name text, last_seen timestamptz, approved boolean,
               lessons_done int, foys_done int, practice_ok int, exams_done int, notes_n int, minutes_7d int)
language sql stable security definer set search_path = public as $$
  select p.id, p.username, p.full_name, p.last_seen, p.approved,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'done')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'foy')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'practice' and (g.value->>'ok') = 'true')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'exam')::int,
    (select count(*) from public.notes n where n.user_id = p.id and not n.deleted)::int,
    (select coalesce(sum(a.secs),0) / 60 from public.activity a
      where a.user_id = p.id and a.day > (now() at time zone 'Europe/Istanbul')::date - 7)::int
  from public.profiles p
  where p.class_id = p_class
    and (public.is_admin() or exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid()))
  order by p.full_name, p.username;
$$;

alter table public.activity enable row level security;
alter table public.views    enable row level security;

drop policy if exists "profil: adımı güncellerim" on public.profiles;
--  Kullanıcı yalnızca adını değiştirebilir: rol, onay, sınıf ve kullanıcı adı aynı kalmalı.
--  Sınıf değişimi yalnızca join_class() (geçerli katılım kodu) üzerinden olur.
create policy "profil: adımı güncellerim" on public.profiles for update using (id = auth.uid())
  with check (id = auth.uid()
    and role     = (select role     from public.profiles where id = auth.uid())
    and class_id is not distinct from (select class_id from public.profiles where id = auth.uid())
    and username = (select username from public.profiles where id = auth.uid())
    and approved = (select approved from public.profiles where id = auth.uid()));

drop policy if exists "not: admin okur" on public.notes;
create policy "not: admin okur" on public.notes for select using (public.is_admin());

-- activity / views: yalnız okunur (yazma track() ile)
drop policy if exists "etkinlik: okuma" on public.activity;
create policy "etkinlik: okuma" on public.activity for select
  using (user_id = auth.uid() or public.teaches(user_id) or public.is_admin());
drop policy if exists "ziyaret: okuma" on public.views;
create policy "ziyaret: okuma" on public.views for select
  using (user_id = auth.uid() or public.teaches(user_id) or public.is_admin());

grant select on public.activity, public.views to authenticated;
grant execute on function public.approve_student(uuid, boolean), public.track(text, int, boolean),
  public.class_summary(uuid), public.username_free(text) to authenticated;
grant execute on function public.username_free(text) to anon;

commit;
