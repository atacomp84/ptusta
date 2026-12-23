-- ============================================================
--  PT Usta — veritabanı kurulumu (Supabase / PostgreSQL)
--  Adım 1: Bu dosyanın tamamını Supabase → SQL Editor'e yapıştırıp "Run" de.
--  (Tekrar çalıştırılabilir: veriyi silmez; fonksiyonlar ve politikalar yenilenir.)
--  Roller: student (öğrenci) · teacher (öğretmen) · admin (süper admin) · pending (onay bekleyen öğretmen)
--  Onay: öğrenci kaydını sınıfın öğretmeni (ya da süper admin), öğretmen kaydını süper admin onaylar.
-- ============================================================

create extension if not exists pgcrypto;

-- ---------- Sınıflar ----------
create table if not exists public.classes (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,                       -- "10/A Bilişim"
  school      text,                                -- isteğe bağlı
  teacher_id  uuid,                                -- profiles.id (aşağıda bağlanır)
  join_code   text not null unique,                -- öğrencinin yazacağı katılım kodu (örn. ABC123)
  created_at  timestamptz not null default now()
);

-- ---------- Profiller (her auth kullanıcısı için bir satır) ----------
create table if not exists public.profiles (
  id          uuid primary key references auth.users(id) on delete cascade,
  username    text not null unique,                -- öğrencide giriş adı; öğretmende e-postanın başı
  full_name   text not null default '',
  role        text not null default 'student' check (role in ('student','teacher','admin','pending')),
  class_id    uuid references public.classes(id) on delete set null,
  approved    boolean not null default false,          -- öğrenci: öğretmeni onayladı mı?
  created_at  timestamptz not null default now(),
  last_seen   timestamptz
);
-- Eski kurulumlar: sütun yoksa ekle; o ana kadarki üyeler onaylı sayılır, yeni üyeler onay bekler
alter table public.profiles add column if not exists approved boolean not null default true;
alter table public.profiles alter column approved set default false;
alter table public.classes
  drop constraint if exists classes_teacher_fk,
  add constraint classes_teacher_fk foreign key (teacher_id) references public.profiles(id) on delete set null;

-- ---------- İlerleme (öğrenci × anahtar) ----------
--  key örnekleri: "done:2.6" (ders tamamlandı), "foy:14" (föy cevapları), "pr:2-1:5" (alıştırma),
--  "exam:3" (sınav cevapları), "quiz:4.2" ... value: {"v":true} / {"ok":true} / {"a":[...]} gibi serbest JSON
create table if not exists public.progress (
  user_id     uuid not null references public.profiles(id) on delete cascade,
  key         text not null,
  kind        text not null,                       -- 'done' | 'foy' | 'practice' | 'exam' | 'quiz' | 'other'
  value       jsonb not null default '{}'::jsonb,
  updated_at  timestamptz not null default now(),
  primary key (user_id, key)
);
create index if not exists progress_kind_idx on public.progress (kind);

-- ---------- Notlar (daha önce kurulduysa aynı tablo; yoksa oluşturur) ----------
create table if not exists public.notes (
  user_id uuid not null references auth.users(id) on delete cascade,
  route   text not null,
  body    text not null default '',
  title   text,
  lv      text,
  at      bigint not null,
  deleted boolean not null default false,
  primary key (user_id, route)
);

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

-- ============================================================
--  Yardımcı fonksiyonlar
-- ============================================================
create or replace function public.my_role() returns text
language sql stable security definer set search_path = public as $$
  select coalesce((select role from public.profiles where id = auth.uid()), 'anon');
$$;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select public.my_role() = 'admin';
$$;

-- Bu öğretmen, verilen öğrencinin sınıfının öğretmeni mi? (rolü öğretmenlikten alınan artık göremez)
create or replace function public.teaches(student uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.my_role() in ('teacher','admin') and exists (
    select 1 from public.profiles p join public.classes c on c.id = p.class_id
    where p.id = student and c.teacher_id = auth.uid()
  );
$$;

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

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users for each row execute function public.handle_new_user();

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

-- Öğretmen sınıf açar; kod otomatik üretilir
create or replace function public.create_class(p_name text, p_school text default null) returns public.classes
language plpgsql security definer set search_path = public as $$
declare c public.classes; v_code text;
begin
  if public.my_role() not in ('teacher','admin') then raise exception 'Yalnızca öğretmen sınıf açabilir'; end if;
  loop
    v_code := '';
    for i in 1..6 loop   -- karışan karakterler (O/0, I/1) yok
      v_code := v_code || substr('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', 1 + floor(random()*32)::int, 1);
    end loop;
    exit when not exists (select 1 from public.classes where join_code = v_code);
  end loop;
  insert into public.classes (name, school, teacher_id, join_code) values (p_name, p_school, auth.uid(), v_code) returning * into c;
  return c;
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

-- Tek süper admin: ikinci bir admin satırı oluşamaz
create unique index if not exists profiles_one_admin on public.profiles ((true)) where role = 'admin';

-- Kullanıcı adı kayıtta boş mu? (anon çağırabilir; yalnızca evet/hayır döner)
create or replace function public.username_free(u text) returns boolean
language sql stable security definer set search_path = public as $$
  select lower(trim(u)) <> 'admin' and not exists (select 1 from public.profiles where username = lower(trim(u)));
$$;

-- Son görülme
create or replace function public.touch_seen() returns void
language sql security definer set search_path = public as $$
  update public.profiles set last_seen = now() where id = auth.uid();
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
               lessons_done int, foys_done int, practice_ok int, exams_done int, notes_n int, minutes_7d int, ornek_done int)
language sql stable security definer set search_path = public as $$
  select p.id, p.username, p.full_name, p.last_seen, p.approved,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'done')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'foy')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'practice' and (g.value->>'ok') = 'true')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'exam')::int,
    (select count(*) from public.notes n where n.user_id = p.id and not n.deleted)::int,
    (select coalesce(sum(a.secs),0) / 60 from public.activity a
      where a.user_id = p.id and a.day > (now() at time zone 'Europe/Istanbul')::date - 7)::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = 'ornek')::int
  from public.profiles p
  where p.class_id = p_class
    and (public.is_admin() or exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid()))
  order by p.full_name, p.username;
$$;

-- ============================================================
--  Satır düzeyi güvenlik (RLS)
-- ============================================================
alter table public.profiles enable row level security;
alter table public.classes  enable row level security;
alter table public.progress enable row level security;
alter table public.notes    enable row level security;
alter table public.activity enable row level security;
alter table public.views    enable row level security;

-- profiles
drop policy if exists "profil: kendim" on public.profiles;
create policy "profil: kendim" on public.profiles for select using (id = auth.uid());
drop policy if exists "profil: öğretmen öğrencilerini görür" on public.profiles;
create policy "profil: öğretmen öğrencilerini görür" on public.profiles for select using (public.teaches(id));
drop policy if exists "profil: admin hepsini görür" on public.profiles;
create policy "profil: admin hepsini görür" on public.profiles for select using (public.is_admin());
drop policy if exists "profil: adımı güncellerim" on public.profiles;
--  Kullanıcı yalnızca adını değiştirebilir: rol, onay, sınıf ve kullanıcı adı aynı kalmalı.
--  Sınıf değişimi yalnızca join_class() (geçerli katılım kodu) üzerinden olur.
create policy "profil: adımı güncellerim" on public.profiles for update using (id = auth.uid())
  with check (id = auth.uid()
    and role     = (select role     from public.profiles where id = auth.uid())
    and class_id is not distinct from (select class_id from public.profiles where id = auth.uid())
    and username = (select username from public.profiles where id = auth.uid())
    and approved = (select approved from public.profiles where id = auth.uid()));

-- classes
drop policy if exists "sınıf: öğretmen kendi sınıfları" on public.classes;
create policy "sınıf: öğretmen kendi sınıfları" on public.classes for all
  using (teacher_id = auth.uid() and public.my_role() in ('teacher','admin'))
  with check (teacher_id = auth.uid() and public.my_role() in ('teacher','admin'));
drop policy if exists "sınıf: öğrenci kendi sınıfını görür" on public.classes;
create policy "sınıf: öğrenci kendi sınıfını görür" on public.classes for select using (id = (select class_id from public.profiles where id = auth.uid()));
drop policy if exists "sınıf: admin" on public.classes;
create policy "sınıf: admin" on public.classes for all using (public.is_admin()) with check (public.is_admin());

-- progress
drop policy if exists "ilerleme: kendim" on public.progress;
create policy "ilerleme: kendim" on public.progress for all using (user_id = auth.uid()) with check (user_id = auth.uid());
drop policy if exists "ilerleme: öğretmen okur" on public.progress;
create policy "ilerleme: öğretmen okur" on public.progress for select using (public.teaches(user_id));
drop policy if exists "ilerleme: admin okur" on public.progress;
create policy "ilerleme: admin okur" on public.progress for select using (public.is_admin());

-- notes
drop policy if exists "kendi notlarim" on public.notes;
create policy "kendi notlarim" on public.notes for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop policy if exists "not: öğretmen okur" on public.notes;
create policy "not: öğretmen okur" on public.notes for select using (public.teaches(user_id));
drop policy if exists "not: admin okur" on public.notes;
create policy "not: admin okur" on public.notes for select using (public.is_admin());

-- activity / views: yalnız okunur (yazma track() ile)
drop policy if exists "etkinlik: okuma" on public.activity;
create policy "etkinlik: okuma" on public.activity for select
  using (user_id = auth.uid() or public.teaches(user_id) or public.is_admin());
drop policy if exists "ziyaret: okuma" on public.views;
create policy "ziyaret: okuma" on public.views for select
  using (user_id = auth.uid() or public.teaches(user_id) or public.is_admin());

-- ---------- Sözlü artı / eksi (öğretmen verir, öğrenci kendi kayıtlarını görür) ----------
create table if not exists public.marks (
  id          bigint generated always as identity primary key,
  student_id  uuid not null references public.profiles(id) on delete cascade,
  teacher_id  uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  sign        smallint not null check (sign in (1, -1)),
  reason      text not null check (char_length(btrim(reason)) between 2 and 200),
  created_at  timestamptz not null default now()
);
create index if not exists marks_student_idx on public.marks (student_id, created_at desc);

alter table public.marks enable row level security;

drop policy if exists "sözlü: okuma" on public.marks;
create policy "sözlü: okuma" on public.marks for select
  using (student_id = auth.uid() or public.teaches(student_id) or public.is_admin());

drop policy if exists "sözlü: öğretmen verir" on public.marks;
create policy "sözlü: öğretmen verir" on public.marks for insert
  with check (teacher_id = auth.uid() and (public.teaches(student_id) or public.is_admin()));

drop policy if exists "sözlü: veren siler" on public.marks;
create policy "sözlü: veren siler" on public.marks for delete
  using ((teacher_id = auth.uid() and public.teaches(student_id)) or public.is_admin());

grant select, insert, delete on public.marks to authenticated;


-- ---------- Ödevler ve teslim durumu ----------

create table if not exists public.homework (
  id          bigint generated always as identity primary key,
  class_id    uuid not null references public.classes(id) on delete cascade,
  teacher_id  uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  lesson      text,                                   -- ör. '3.2' (serbest ödevde boş)
  title       text not null check (char_length(btrim(title)) between 2 and 120),
  body        text not null default '' check (char_length(body) <= 4000),
  due_on      date not null,                          -- teslim tarihi (Türkiye saatiyle o günün sonu)
  created_at  timestamptz not null default now()
);
create index if not exists homework_class_idx on public.homework (class_id, due_on desc);

create table if not exists public.homework_status (
  homework_id bigint not null references public.homework(id) on delete cascade,
  student_id  uuid   not null references public.profiles(id) on delete cascade,
  status      text   not null check (status in ('done','missed','excused')),
  set_at      timestamptz not null default now(),
  primary key (homework_id, student_id)
);

-- Bu kullanıcı bu sınıfın öğretmeni mi?
create or replace function public.owns_class(p_class uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select public.my_role() in ('teacher','admin')
     and exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid());
$$;

-- Bu kullanıcı bu sınıfın onaylı öğrencisi mi?
create or replace function public.in_class(p_class uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.profiles p where p.id = auth.uid() and p.class_id = p_class and p.approved);
$$;

alter table public.homework        enable row level security;
alter table public.homework_status enable row level security;

drop policy if exists "ödev: okuma" on public.homework;
create policy "ödev: okuma" on public.homework for select
  using (public.owns_class(class_id) or public.in_class(class_id) or public.is_admin());
drop policy if exists "ödev: öğretmen yazar" on public.homework;
create policy "ödev: öğretmen yazar" on public.homework for all
  using (public.owns_class(class_id) or public.is_admin())
  with check ((public.owns_class(class_id) and teacher_id = auth.uid()) or public.is_admin());

drop policy if exists "teslim: okuma" on public.homework_status;
create policy "teslim: okuma" on public.homework_status for select
  using (student_id = auth.uid() or public.teaches(student_id) or public.is_admin());
drop policy if exists "teslim: öğretmen yazar" on public.homework_status;
create policy "teslim: öğretmen yazar" on public.homework_status for all
  using (public.teaches(student_id) or public.is_admin())
  with check ((public.teaches(student_id) and exists (
      select 1 from public.homework h join public.profiles p on p.class_id = h.class_id
      where h.id = homework_id and p.id = student_id)) or public.is_admin());

grant select, insert, update, delete on public.homework, public.homework_status to authenticated;
grant execute on function public.owns_class(uuid), public.in_class(uuid) to authenticated;


-- ---------- Yardım istekleri ve ayın öğrencisi ----------

create table if not exists public.support_requests (
  id          bigint generated always as identity primary key,
  teacher_id  uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  subject     text not null check (char_length(btrim(subject)) between 2 and 120),
  body        text not null check (char_length(btrim(body)) between 2 and 4000),
  status      text not null default 'open' check (status in ('open','answered','closed')),
  reply       text check (reply is null or char_length(reply) <= 4000),
  created_at  timestamptz not null default now(),
  replied_at  timestamptz
);
create index if not exists support_teacher_idx on public.support_requests (teacher_id, created_at desc);
alter table public.support_requests enable row level security;

drop policy if exists "destek: okuma" on public.support_requests;
create policy "destek: okuma" on public.support_requests for select
  using (teacher_id = auth.uid() or public.is_admin());
drop policy if exists "destek: öğretmen yollar" on public.support_requests;
create policy "destek: öğretmen yollar" on public.support_requests for insert
  with check (teacher_id = auth.uid() and public.my_role() in ('teacher','admin','pending')
              and status = 'open' and reply is null and replied_at is null);
drop policy if exists "destek: admin cevaplar" on public.support_requests;
create policy "destek: admin cevaplar" on public.support_requests for update
  using (public.is_admin()) with check (public.is_admin());
drop policy if exists "destek: admin siler" on public.support_requests;
create policy "destek: admin siler" on public.support_requests for delete using (public.is_admin());

grant select, insert, update, delete on public.support_requests to authenticated;

-- ---------- Ayın öğrencisi ----------
--  p_month: ayın herhangi bir günü (ör. '2026-11-01'). Türkiye saatine göre ay sınırları.
--  İlerleme puanı (o ay içinde): biten ders ×3 + föy ×3 + doğru alıştırma ×1 + kitapta geçen her 30 dk ×1
--  Başarı puanı: ay sonuna kadarki toplam ders ×3 + föy ×3 + alıştırma ×1
--               + o aydaki sözlü: artı +2, eksi −2, "Disiplinsiz hareket" −4, teslim edilmeyen ödev −2
drop function if exists public.month_stars(uuid, date);
create function public.month_stars(p_class uuid, p_month date)
returns table (kind text, user_id uuid, full_name text, username text, score int)
language sql stable security definer set search_path = public as $$
  with b as (
    select date_trunc('month', p_month)::date as d0,
           (date_trunc('month', p_month) + interval '1 month')::date as d1
  ), t as (
    select (b.d0::timestamp at time zone 'Europe/Istanbul') as t0,
           (b.d1::timestamp at time zone 'Europe/Istanbul') as t1, b.d0, b.d1 from b
  ), st as (
    select p.id, p.full_name, p.username from public.profiles p
    where p.class_id = p_class and p.role = 'student' and p.approved
  ), sc as (
    select st.id, st.full_name, st.username,
      ( (select count(*) from public.progress g, t where g.user_id = st.id and g.updated_at >= t.t0 and g.updated_at < t.t1 and g.kind in ('done','foy')) * 3
      + (select count(*) from public.progress g, t where g.user_id = st.id and g.updated_at >= t.t0 and g.updated_at < t.t1 and g.kind = 'practice')
      + (select coalesce(sum(a.secs),0) / 1800 from public.activity a, t where a.user_id = st.id and a.day >= t.d0 and a.day < t.d1)
      )::int as prog,
      ( (select count(*) from public.progress g, t where g.user_id = st.id and g.updated_at < t.t1 and g.kind in ('done','foy')) * 3
      + (select count(*) from public.progress g, t where g.user_id = st.id and g.updated_at < t.t1 and g.kind = 'practice')
      + (select coalesce(sum(case when m.sign > 0 then 2 when m.reason ilike 'disiplinsiz%' then -4 else -2 end),0)
           from public.marks m, t where m.student_id = st.id and m.created_at >= t.t0 and m.created_at < t.t1)
      - 2 * (select count(*) from public.homework h, t where h.class_id = p_class and h.due_on >= t.d0 and h.due_on < t.d1
               and h.due_on < (now() at time zone 'Europe/Istanbul')::date
               and not exists (select 1 from public.homework_status s where s.homework_id = h.id and s.student_id = st.id and s.status in ('done','excused')))
      )::int as succ,
      (select coalesce(sum(a.secs),0) from public.activity a, t where a.user_id = st.id and a.day >= t.d0 and a.day < t.d1)::int as secs
    from st
  ), w as (
    (select 'basari'::text as kind, id, full_name, username, succ as score from sc where succ > 0 order by succ desc, secs desc, full_name limit 1)
    union all
    (select 'ilerleme'::text, id, full_name, username, prog from sc where prog > 0 order by prog desc, secs desc, full_name limit 1)
  )
  select w.kind, w.id, w.full_name, w.username, w.score from w
  where public.is_admin()
     or exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid())
     or w.id = auth.uid();
$$;
grant execute on function public.month_stars(uuid, date) to authenticated;


-- ===== göç 6: rapor yedeği =====

alter table public.support_requests add column if not exists backup jsonb;
alter table public.support_requests drop constraint if exists support_backup_size;
alter table public.support_requests add constraint support_backup_size
  check (backup is null or octet_length(backup::text) <= 3000000);

create or replace function public.restore_backup(p_req bigint)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  t uuid; b jsonb;
  n_hw int := 0; n_mk int := 0; n_st int := 0;
begin
  if not public.is_admin() then raise exception 'yalnız süper admin'; end if;
  select teacher_id, backup into t, b from public.support_requests where id = p_req;
  if b is null then raise exception 'bu istekte yedek yok'; end if;

  -- ödevler: yalnız öğretmenin kendi sınıfları
  with x as (
    select * from jsonb_to_recordset(coalesce(b->'homework','[]'::jsonb))
      as r(id bigint, class_id uuid, lesson text, title text, body text, due_on date, created_at timestamptz)
  ), ins as (
    insert into public.homework (id, class_id, teacher_id, lesson, title, body, due_on, created_at)
    overriding system value
    select x.id, x.class_id, t, x.lesson, x.title, coalesce(x.body,''), x.due_on, coalesce(x.created_at, now())
      from x join public.classes c on c.id = x.class_id and c.teacher_id = t
     where x.id is not null and x.title is not null and x.due_on is not null
    on conflict (id) do nothing returning 1
  ) select count(*) into n_hw from ins;

  -- sözlü artı/eksi: yalnız bu öğretmenin verdikleri, öğrenci hâlâ onun sınıfındaysa
  with x as (
    select * from jsonb_to_recordset(coalesce(b->'marks','[]'::jsonb))
      as r(id bigint, student_id uuid, teacher_id uuid, sign smallint, reason text, created_at timestamptz)
  ), ins as (
    insert into public.marks (id, student_id, teacher_id, sign, reason, created_at)
    overriding system value
    select x.id, x.student_id, t, x.sign, x.reason, coalesce(x.created_at, now())
      from x join public.profiles p on p.id = x.student_id
             join public.classes c on c.id = p.class_id and c.teacher_id = t
     where x.id is not null and x.teacher_id = t and x.sign in (1,-1)
       and char_length(btrim(coalesce(x.reason,''))) between 2 and 200
    on conflict (id) do nothing returning 1
  ) select count(*) into n_mk from ins;

  -- teslim durumları: yalnız bu öğretmenin ödevleri
  with x as (
    select * from jsonb_to_recordset(coalesce(b->'homework_status','[]'::jsonb))
      as r(homework_id bigint, student_id uuid, status text, set_at timestamptz)
  ), ins as (
    insert into public.homework_status (homework_id, student_id, status, set_at)
    select x.homework_id, x.student_id, x.status, coalesce(x.set_at, now())
      from x join public.homework h on h.id = x.homework_id and h.teacher_id = t
             join public.profiles p on p.id = x.student_id
     where x.status in ('done','missed','excused')
    on conflict (homework_id, student_id) do nothing returning 1
  ) select count(*) into n_st from ins;

  -- kimlik sayaçlarını en büyük numaranın ötesine taşı
  perform setval(pg_get_serial_sequence('public.homework','id'), greatest((select max(id) from public.homework), 1));
  perform setval(pg_get_serial_sequence('public.marks','id'), greatest((select max(id) from public.marks), 1));

  return jsonb_build_object('homework', n_hw, 'marks', n_mk, 'homework_status', n_st);
end $$;

revoke all on function public.restore_backup(bigint) from public;
grant execute on function public.restore_backup(bigint) to authenticated;

-- ===== göç 7: yedeği sınıf seçerek / öğretmenin kendisinin geri yüklemesi =====

drop function if exists public.restore_backup(bigint);

create or replace function public.restore_core(t uuid, b jsonb, p_class uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  n_hw int := 0; n_mk int := 0; n_st int := 0; hw_max bigint; mk_max bigint;
begin
  if b is null or jsonb_typeof(b) <> 'object' then raise exception 'yedek dosyası okunamadı'; end if;
  select coalesce(last_value, 0) into hw_max from pg_sequences
   where schemaname = 'public' and sequencename = split_part(pg_get_serial_sequence('public.homework','id'), '.', 2);
  select coalesce(last_value, 0) into mk_max from pg_sequences
   where schemaname = 'public' and sequencename = split_part(pg_get_serial_sequence('public.marks','id'), '.', 2);

  with x as (
    select * from jsonb_to_recordset(case when jsonb_typeof(b->'homework') = 'array' then b->'homework' else '[]'::jsonb end)
      as r(id bigint, class_id uuid, lesson text, title text, body text, due_on date, created_at timestamptz)
  ), ins as (
    insert into public.homework (id, class_id, teacher_id, lesson, title, body, due_on, created_at)
    overriding system value
    select x.id, x.class_id, t, x.lesson, x.title, coalesce(x.body,''), x.due_on, least(coalesce(x.created_at, now()), now())
      from x join public.classes c on c.id = x.class_id and c.teacher_id = t
     where x.id between 1 and hw_max and x.title is not null and x.due_on is not null
       and (p_class is null or x.class_id = p_class)
    on conflict (id) do nothing returning 1
  ) select count(*) into n_hw from ins;

  with x as (
    select * from jsonb_to_recordset(case when jsonb_typeof(b->'marks') = 'array' then b->'marks' else '[]'::jsonb end)
      as r(id bigint, student_id uuid, teacher_id uuid, sign smallint, reason text, created_at timestamptz)
  ), ins as (
    insert into public.marks (id, student_id, teacher_id, sign, reason, created_at)
    overriding system value
    select x.id, x.student_id, t, x.sign, x.reason, least(coalesce(x.created_at, now()), now())
      from x join public.profiles p on p.id = x.student_id
             join public.classes c on c.id = p.class_id and c.teacher_id = t
     where x.id between 1 and mk_max and x.teacher_id = t and x.sign in (1,-1)
       and char_length(btrim(coalesce(x.reason,''))) between 2 and 200
       and (p_class is null or p.class_id = p_class)
    on conflict (id) do nothing returning 1
  ) select count(*) into n_mk from ins;

  with x as (
    select * from jsonb_to_recordset(case when jsonb_typeof(b->'homework_status') = 'array' then b->'homework_status' else '[]'::jsonb end)
      as r(homework_id bigint, student_id uuid, status text, set_at timestamptz)
  ), ins as (
    insert into public.homework_status (homework_id, student_id, status, set_at)
    select x.homework_id, x.student_id, x.status, least(coalesce(x.set_at, now()), now())
      from x join public.homework h on h.id = x.homework_id and h.teacher_id = t
             join public.profiles p on p.id = x.student_id
     where x.status in ('done','missed','excused')
       and (p_class is null or h.class_id = p_class)
    on conflict (homework_id, student_id) do nothing returning 1
  ) select count(*) into n_st from ins;

  return jsonb_build_object('homework', n_hw, 'marks', n_mk, 'homework_status', n_st);
end $$;
revoke all on function public.restore_core(uuid, jsonb, uuid) from public, anon, authenticated;

create or replace function public.restore_backup(p_req bigint, p_class uuid default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare t uuid; b jsonb;
begin
  select teacher_id, backup into t, b from public.support_requests where id = p_req;
  if b is null then raise exception 'bu istekte yedek yok'; end if;
  if not coalesce(public.is_admin() or (t = auth.uid() and public.my_role() = 'teacher'), false) then
    raise exception 'bu yedeği yalnız süper admin ya da gönderen öğretmen yükleyebilir';
  end if;
  return public.restore_core(t, b, p_class);
end $$;
revoke all on function public.restore_backup(bigint, uuid) from public;
grant execute on function public.restore_backup(bigint, uuid) to authenticated;

create or replace function public.restore_my_backup(p jsonb, p_class uuid default null)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if coalesce(public.my_role(), '') <> 'teacher' then raise exception 'yalnız öğretmen'; end if;
  if octet_length(p::text) > 3000000 then raise exception 'yedek dosyası çok büyük'; end if;
  return public.restore_core(auth.uid(), p, p_class);
end $$;
revoke all on function public.restore_my_backup(jsonb, uuid) from public;
grant execute on function public.restore_my_backup(jsonb, uuid) to authenticated;

-- ===== göç 8: Python Usta hesapları ayrı + sınıf silme =====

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

-- Süper admin öğretmen hesabını (sınıfları ve öğrencileriyle) siler (göç 9)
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

grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on public.profiles, public.classes, public.progress, public.notes to authenticated;
grant select on public.activity, public.views to authenticated;
grant execute on function public.username_free(text) to anon, authenticated;
grant execute on function public.join_class(text), public.create_class(text, text), public.set_role(uuid, text),
  public.approve_student(uuid, boolean), public.track(text, int, boolean),
  public.touch_seen(), public.class_summary(uuid), public.my_role(), public.is_admin(), public.teaches(uuid) to authenticated;

-- ============================================================
--  Göç 10 + 11: öğretmene özel çözümler ve sınıfa açma (migrations/2026-12-18i-cozumleri-sinifa-ac.sql)
-- ============================================================
-- Göç 10 + 11: öğretmene özel çözümler sunucuda; öğretmen bir çözümü kendi sınıfına açabilir.
-- Göç 10 daha önce çalıştıysa da çalışmadıysa da bu dosyayı çalıştırmak yeterlidir. Tekrar çalıştırılabilir.
create table if not exists public.solutions (
  app text not null check (app in ('pt','py')),
  k text not null,
  html text not null,
  updated_at timestamptz not null default now(),
  primary key (app, k)
);
alter table public.solutions add column if not exists grp text not null default '';
alter table public.solutions enable row level security;

create table if not exists public.solution_release (
  class_id uuid not null references public.classes(id) on delete cascade,
  grp text not null,
  released_by uuid,
  released_at timestamptz not null default now(),
  primary key (class_id, grp)
);
alter table public.solution_release enable row level security;

create or replace function public.can_read_solution(p_app text, p_grp text) returns boolean
language sql stable security definer set search_path = public as
'select exists (select 1 from public.profiles p where p.id = auth.uid() and (
   p.role = ''admin''
   or (p.role = ''teacher'' and p.app = p_app)
   or (p.role = ''student'' and p.approved and p.app = p_app
       and exists (select 1 from public.solution_release r where r.class_id = p.class_id and r.grp = p_grp))))';
revoke all on function public.can_read_solution(text, text) from public;
grant execute on function public.can_read_solution(text, text) to authenticated;

drop policy if exists solutions_read on public.solutions;
create policy solutions_read on public.solutions for select to authenticated using (public.can_read_solution(app, grp));
drop function if exists public.can_read_solutions(text);
revoke all on public.solutions from anon, authenticated;
grant select on public.solutions to authenticated;

create or replace function public.can_see_release(p_class uuid) returns boolean
language sql stable security definer set search_path = public as
'select coalesce(public.is_admin(), false)
   or exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid())
   or exists (select 1 from public.profiles p where p.id = auth.uid() and p.class_id = p_class)';
revoke all on function public.can_see_release(uuid) from public;
grant execute on function public.can_see_release(uuid) to authenticated;

drop policy if exists solution_release_read on public.solution_release;
create policy solution_release_read on public.solution_release for select to authenticated using (public.can_see_release(class_id));
revoke all on public.solution_release from anon, authenticated;
grant select on public.solution_release to authenticated;

create or replace function public.release_solution(p_class uuid, p_grp text, p_on boolean) returns boolean
language plpgsql security definer set search_path = public as
'begin
  if not exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid()) then
    raise exception ''Yalnizca sinifin ogretmeni acabilir'';
  end if;
  if coalesce(p_grp, '''') = '''' then raise exception ''Cozum grubu bos''; end if;
  if p_on then
    insert into public.solution_release (class_id, grp, released_by) values (p_class, p_grp, auth.uid()) on conflict do nothing;
  else
    delete from public.solution_release where class_id = p_class and grp = p_grp;
  end if;
  return p_on;
end';
revoke all on function public.release_solution(uuid, text, boolean) from public;
grant execute on function public.release_solution(uuid, text, boolean) to authenticated;

create or replace function public.put_solutions(p_app text, p_rows jsonb) returns int
language plpgsql security definer set search_path = public as
'begin
  if not coalesce(public.is_admin(), false) then raise exception ''Yalnizca super admin''; end if;
  if p_app not in (''pt'',''py'') then raise exception ''Bilinmeyen uygulama''; end if;
  if jsonb_typeof(p_rows) <> ''array'' or jsonb_array_length(p_rows) = 0 then raise exception ''Cozum listesi bos''; end if;
  delete from public.solutions where app = p_app;
  insert into public.solutions (app, k, grp, html)
    select distinct on (r->>''k'') p_app, r->>''k'', coalesce(r->>''g'', ''''), r->>''h''
      from jsonb_array_elements(p_rows) r
     where coalesce(r->>''k'', '''') <> '''' and coalesce(r->>''h'', '''') <> '''';
  return (select count(*) from public.solutions where app = p_app)::int;
end';
revoke all on function public.put_solutions(text, jsonb) from public;
grant execute on function public.put_solutions(text, jsonb) to authenticated;

-- ============================================================
--  Kurulumdan SONRA (yalnızca bir kez; veritabanı ikinci bir admine izin vermez):
--   1) Uygulamada Öğretmen sekmesinden admin@ptusta.app e-postasıyla kaydol (onay bekler duruma düşer).
--   2) Şunu çalıştır:  update public.profiles set role = 'admin', approved = true where username = 'admin';
--   Sonra Giriş sekmesinde kullanıcı adı "admin" ve şifrenle girilir.
-- ============================================================

-- Göç 12: öğrenci kaydından önce katılım kodunu kontrol et (PT Usta 43, Python Usta 23)
-- Yanlış kodla hesap açılıp sınıfsız kalmasın diye kayıt formu önce bu fonksiyonu sorar.
-- Yalnız evet/hayır döner; sınıf adı ya da başka bilgi vermez. Tekrar çalıştırılabilir.
-- Fonksiyon gövdesi $$ yerine tek tırnakla yazıldı (sohbetten kopyalanınca $$ bozuluyordu).
create or replace function public.class_code_ok(p_code text, p_app text default 'pt')
returns boolean
language sql stable security definer set search_path = public
as 'select exists (select 1 from public.classes where join_code = upper(trim(coalesce(p_code, ''''))) and app = coalesce(p_app, ''pt''))';

revoke all on function public.class_code_ok(text, text) from public;
grant execute on function public.class_code_ok(text, text) to anon, authenticated;

-- Göç 18: öğretmen, kendi sınıfındaki öğrencinin şifresini sıfırlar.
-- Şifreler veritabanında okunamaz biçimde (özet) durur; gösterilemez, yalnız yenisi verilebilir.
-- Yalnız öğrenci hesaplarında ve yalnız o öğrencinin öğretmeni (ya da yönetici) için çalışır.
create or replace function public.reset_student_password(p_user uuid, p_pass text)
returns boolean
language sql security definer set search_path = public, extensions as $$
  update auth.users u
     set encrypted_password = crypt(p_pass, gen_salt('bf')), updated_at = now()
   where u.id = p_user
     and length(p_pass) between 6 and 72
     and exists (select 1 from public.profiles p where p.id = p_user and p.role = 'student')
     and (public.is_admin() or public.teaches(p_user))
  returning true;
$$;

revoke all on function public.reset_student_password(uuid, text) from public, anon;
grant execute on function public.reset_student_password(uuid, text) to authenticated;

-- Göç 19: artı / eksi verirken ve silerken erişim kodu (PT Usta 71, Python Usta 40)
-- Her öğretmen kodunu "Sınıflarım" sayfasından kendisi belirler. Kod düz metin saklanmaz, özeti durur.
-- Kod belirlenmişse tabloya doğrudan yazma ve silme kapanır; işlem yalnız kod isteyen fonksiyonlarla yapılır.
-- 5 yanlış denemede 5 dakika kilitlenir. Tekrar çalıştırılabilir.
create table if not exists public.mark_pins (
  teacher_id   uuid primary key references public.profiles(id) on delete cascade,
  pin_hash     text not null,
  fails        int not null default 0,
  locked_until timestamptz
);
alter table public.mark_pins enable row level security;
revoke all on public.mark_pins from public, anon, authenticated;

create or replace function public.has_mark_pin() returns boolean
language sql stable security definer set search_path = public as '
  select exists (select 1 from public.mark_pins where teacher_id = auth.uid());
';

-- Sonuç: ok | yok (kod belirlenmemiş) | yanlis | kilit
create or replace function public.mark_pin_check(p_pin text) returns text
language plpgsql security definer set search_path = public, extensions as '
begin
  perform 1 from public.mark_pins where teacher_id = auth.uid() for update;
  if not found then return ''yok''; end if;
  if exists (select 1 from public.mark_pins where teacher_id = auth.uid() and locked_until > now()) then return ''kilit''; end if;
  update public.mark_pins set fails = 0, locked_until = null
   where teacher_id = auth.uid() and pin_hash = crypt(coalesce(p_pin, ''''), pin_hash);
  if found then return ''ok''; end if;
  update public.mark_pins
     set locked_until = case when fails >= 4 then now() + interval ''5 minutes'' end,
         fails = case when fails >= 4 then 0 else fails + 1 end
   where teacher_id = auth.uid();
  return ''yanlis'';
end';

create or replace function public.set_mark_pin(p_old text, p_new text, out r text)
language plpgsql security definer set search_path = public, extensions as '
begin
  if public.my_role() is distinct from ''teacher'' then r := ''yetki''; return; end if;
  if coalesce(p_new, '''') !~ ''^[0-9]{4,8}$'' then r := ''bicim''; return; end if;
  r := public.mark_pin_check(p_old);
  if r not in (''ok'', ''yok'') then return; end if;
  insert into public.mark_pins (teacher_id, pin_hash) values (auth.uid(), crypt(p_new, gen_salt(''bf'')))
  on conflict (teacher_id) do update set pin_hash = excluded.pin_hash, fails = 0, locked_until = null;
  r := ''ok'';
end';

create or replace function public.give_mark(p_student uuid, p_sign int, p_reason text, p_pin text, out r text)
language plpgsql security definer set search_path = public as '
begin
  if not coalesce(public.teaches(p_student), false) then r := ''yetki''; return; end if;
  r := public.mark_pin_check(p_pin);
  if r not in (''ok'', ''yok'') then return; end if;
  insert into public.marks (student_id, teacher_id, sign, reason) values (p_student, auth.uid(), p_sign, p_reason);
  r := ''ok'';
end';

create or replace function public.delete_mark(p_id bigint, p_pin text, out r text)
language plpgsql security definer set search_path = public as '
begin
  if not exists (select 1 from public.marks m where m.id = p_id and m.teacher_id = auth.uid() and public.teaches(m.student_id)) then r := ''yetki''; return; end if;
  r := public.mark_pin_check(p_pin);
  if r not in (''ok'', ''yok'') then return; end if;
  delete from public.marks where id = p_id;
  r := ''ok'';
end';

revoke all on function public.has_mark_pin() from public, anon;
revoke all on function public.mark_pin_check(text) from public, anon, authenticated;
revoke all on function public.set_mark_pin(text, text) from public, anon;
revoke all on function public.give_mark(uuid, int, text, text) from public, anon;
revoke all on function public.delete_mark(bigint, text) from public, anon;
grant execute on function public.has_mark_pin() to authenticated;
grant execute on function public.set_mark_pin(text, text) to authenticated;
grant execute on function public.give_mark(uuid, int, text, text) to authenticated;
grant execute on function public.delete_mark(bigint, text) to authenticated;

drop policy if exists "sözlü: öğretmen verir" on public.marks;
create policy "sözlü: öğretmen verir" on public.marks for insert
  with check (teacher_id = auth.uid() and (public.teaches(student_id) or public.is_admin()) and not public.has_mark_pin());

drop policy if exists "sözlü: veren siler" on public.marks;
create policy "sözlü: veren siler" on public.marks for delete
  using ((teacher_id = auth.uid() and public.teaches(student_id) and not public.has_mark_pin()) or public.is_admin());

-- Göç 20: "Kodumu unuttum" (PT Usta 76, Python Usta 45). Göç 19'dan sonra çalıştırılır.
-- Öğretmen giriş şifresini yazarak artı / eksi kodunu yeniler. Yanlış denemeler kodla aynı sayaca yazılır (5 yanlışta 5 dakika kilit).
-- Tekrar çalıştırılabilir. Sonuç: ok | yanlis | kilit | yetki | bicim | yok
create or replace function public.reset_mark_pin(p_pass text, p_new text) returns text
language plpgsql security definer set search_path = public, extensions as '
begin
  if public.my_role() is distinct from ''teacher'' then return ''yetki''; end if;
  if coalesce(p_new, '''') !~ ''^[0-9]{4,8}$'' then return ''bicim''; end if;
  perform 1 from public.mark_pins where teacher_id = auth.uid() for update;
  if not found then return ''yok''; end if;
  if exists (select 1 from public.mark_pins where teacher_id = auth.uid() and locked_until > now()) then return ''kilit''; end if;
  if exists (select 1 from auth.users u where u.id = auth.uid() and u.encrypted_password = crypt(coalesce(p_pass, ''''), u.encrypted_password)) then
    update public.mark_pins set pin_hash = crypt(p_new, gen_salt(''bf'')), fails = 0, locked_until = null where teacher_id = auth.uid();
    return ''ok'';
  end if;
  update public.mark_pins
     set locked_until = case when fails >= 4 then now() + interval ''5 minutes'' end,
         fails = case when fails >= 4 then 0 else fails + 1 end
   where teacher_id = auth.uid();
  return ''yanlis'';
end';

revoke all on function public.reset_mark_pin(text, text) from public, anon;
grant execute on function public.reset_mark_pin(text, text) to authenticated;
