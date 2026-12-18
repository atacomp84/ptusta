-- PT Usta — göç 10: öğretmene özel çözümler sunucuda
-- Python Usta'nın ödev, proje, föy ve sınav çözümleri artık sayfanın içinde değil, bu tabloda durur.
-- Okuma: yalnız aynı uygulamanın öğretmeni (role = 'teacher') ve süper admin (RLS).
-- Yazma: yalnız süper admin, put_solutions() ile (o uygulamanın bütün çözümlerini tek seferde değiştirir).
-- Öğrenci, onay bekleyen öğretmen ve giriş yapmamış okur hiçbir satırı göremez. Tekrar çalıştırılabilir.

create table if not exists public.solutions (
  app        text not null check (app in ('pt','py')),
  k          text not null,
  html       text not null,
  updated_at timestamptz not null default now(),
  primary key (app, k)
);
alter table public.solutions enable row level security;

-- Bu kullanıcı bu uygulamanın çözümlerini okuyabilir mi? (süper admin ya da o uygulamanın öğretmeni)
create or replace function public.can_read_solutions(p_app text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.profiles p
                  where p.id = auth.uid() and (p.role = 'admin' or (p.role = 'teacher' and p.app = p_app)));
$$;
revoke all on function public.can_read_solutions(text) from public;
grant execute on function public.can_read_solutions(text) to authenticated;

drop policy if exists solutions_read on public.solutions;
create policy solutions_read on public.solutions for select to authenticated
  using (public.can_read_solutions(app));

revoke all on public.solutions from anon, authenticated;
grant select on public.solutions to authenticated;

create or replace function public.put_solutions(p_app text, p_rows jsonb) returns int
language plpgsql security definer set search_path = public as $$
declare n int;
begin
  if not coalesce(public.is_admin(), false) then raise exception 'Yalnızca süper admin'; end if;
  if p_app not in ('pt','py') then raise exception 'Bilinmeyen uygulama'; end if;
  if jsonb_typeof(p_rows) <> 'array' or jsonb_array_length(p_rows) = 0 then raise exception 'Çözüm listesi boş'; end if;
  delete from public.solutions where app = p_app;
  insert into public.solutions (app, k, html)
    select distinct on (r->>'k') p_app, r->>'k', r->>'h'
      from jsonb_array_elements(p_rows) r
     where coalesce(r->>'k', '') <> '' and coalesce(r->>'h', '') <> '';
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function public.put_solutions(text, jsonb) from public;
grant execute on function public.put_solutions(text, jsonb) to authenticated;
