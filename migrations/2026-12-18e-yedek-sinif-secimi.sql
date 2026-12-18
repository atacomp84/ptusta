-- PT Usta — göç 7: yedeği tek sınıfa geri yükleme + öğretmenin kendisinin geri yüklemesi
-- Göç 6'dan sonra çalıştırılır. Tekrar çalıştırılabilir.
--  * restore_backup(istek, sınıf)   : süper admin ya da yedeği gönderen öğretmen; sınıf boşsa bütün sınıfları
--  * restore_my_backup(json, sınıf) : öğretmen bilgisayarındaki yedek dosyasını yükler
-- Hepsi yalnız o öğretmenin kendi sınıflarına, yalnız EKSİK satırları ekler; var olana dokunmaz.
-- Yedekteki numaralar ancak veritabanının daha önce verdiği numaralar olabilir (sahte/büyük numara alınmaz).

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
