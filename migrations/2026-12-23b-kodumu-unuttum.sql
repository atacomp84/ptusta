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
