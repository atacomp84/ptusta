-- ============================================================
--  PT Usta — göç 5 (2026-12-18): yardım istekleri ve ayın öğrencisi
--  Supabase → SQL Editor'e yapıştırıp "Run" de. Veri silmez; tekrar çalıştırılabilir.
--  (Önce göç 3 ve 4'ü çalıştırmış olmalısın: marks, homework.)
--   · Öğretmen süper admine yardım isteği yollar; süper admin cevaplar ya da kapatır.
--   · month_stars(): bir sınıfın verilen aydaki "ayın öğrencisi"ni (başarı ve ilerleme) hesaplar.
--     Öğrenci yalnız kendisi kazandıysa satır görür; öğretmen ve admin ikisini de görür.
-- ============================================================
begin;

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

commit;
