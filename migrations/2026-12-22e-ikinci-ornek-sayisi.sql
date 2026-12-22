-- Göç 17: sınıf özetine "ikinci örnek" sayısı (ornek_done) eklenir.
-- Dönüş sütunları değiştiği için fonksiyon önce kaldırılır, sonra yeniden kurulur.
drop function if exists public.class_summary(uuid);

create function public.class_summary(p_class uuid)
returns table (user_id uuid, username text, full_name text, last_seen timestamptz, approved boolean,
               lessons_done int, foys_done int, practice_ok int, exams_done int, notes_n int, minutes_7d int,
               ornek_done int)
language sql stable security definer set search_path = public as '
  select p.id, p.username, p.full_name, p.last_seen, p.approved,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = ''done'')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = ''foy'')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = ''practice'' and (g.value->>''ok'') = ''true'')::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = ''exam'')::int,
    (select count(*) from public.notes n where n.user_id = p.id and not n.deleted)::int,
    (select coalesce(sum(a.secs),0) / 60 from public.activity a
      where a.user_id = p.id and a.day > (now() at time zone ''Europe/Istanbul'')::date - 7)::int,
    (select count(*) from public.progress g where g.user_id = p.id and g.kind = ''ornek'')::int
  from public.profiles p
  where p.class_id = p_class
    and (public.is_admin() or exists (select 1 from public.classes c where c.id = p_class and c.teacher_id = auth.uid()))
  order by p.full_name, p.username;
';

revoke all on function public.class_summary(uuid) from public, anon;
grant execute on function public.class_summary(uuid) to authenticated;
