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
