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
