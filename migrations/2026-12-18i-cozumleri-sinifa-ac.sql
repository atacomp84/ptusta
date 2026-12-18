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
'declare v_t uuid;
begin
  select teacher_id into v_t from public.classes where id = p_class;
  if not found then raise exception ''Sinif bulunamadi''; end if;
  if v_t is distinct from auth.uid() then raise exception ''Yalnizca sinifin ogretmeni acabilir''; end if;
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
'declare n int;
begin
  if not coalesce(public.is_admin(), false) then raise exception ''Yalnizca super admin''; end if;
  if p_app not in (''pt'',''py'') then raise exception ''Bilinmeyen uygulama''; end if;
  if jsonb_typeof(p_rows) <> ''array'' or jsonb_array_length(p_rows) = 0 then raise exception ''Cozum listesi bos''; end if;
  delete from public.solutions where app = p_app;
  insert into public.solutions (app, k, grp, html)
    select distinct on (r->>''k'') p_app, r->>''k'', coalesce(r->>''g'', ''''), r->>''h''
      from jsonb_array_elements(p_rows) r
     where coalesce(r->>''k'', '''') <> '''' and coalesce(r->>''h'', '''') <> '''';
  get diagnostics n = row_count;
  return n;
end';
revoke all on function public.put_solutions(text, jsonb) from public;
grant execute on function public.put_solutions(text, jsonb) to authenticated;
