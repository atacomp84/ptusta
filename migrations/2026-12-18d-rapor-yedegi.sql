-- PT Usta — göç 6: öğretmenin rapor yedeği
-- Öğretmen Raporlar sayfasından kendi sınıflarının sözlü, ödev ve teslim kayıtlarını
-- yedek olarak süper admine yollar (support_requests.backup). Süper admin İstekler
-- sayfasından restore_backup() ile geri yükler.
-- Geri yükleme yalnız o öğretmenin kendi sınıflarına ait satırları alır, var olan
-- satırlara dokunmaz (on conflict do nothing). Tekrar çalıştırılabilir.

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
