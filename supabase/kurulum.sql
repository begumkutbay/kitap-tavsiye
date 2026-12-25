-- Kitap Tavsiye: Supabase > SQL Editor'e yapıştırıp bir kez çalıştırın.
-- Yeniden çalıştırmak zararsızdır, var olan listeleri silmez.

create table if not exists public.kitaplik (
  kullanici_id uuid primary key references auth.users (id) on delete cascade,
  veri jsonb not null check (jsonb_typeof(veri) = 'object' and octet_length(veri::text) < 1000000),
  guncelleme timestamptz not null default now()
);

-- Herkes yalnızca kendi satırını görür ve değiştirir. Üye olmayan hiçbir şey göremez.
alter table public.kitaplik enable row level security;
revoke all on public.kitaplik from anon, authenticated;
grant select, insert, update, delete on public.kitaplik to authenticated;

drop policy if exists "herkes kendi kitapligi" on public.kitaplik;
create policy "herkes kendi kitapligi" on public.kitaplik
  for all to authenticated
  using ((select auth.uid()) = kullanici_id)
  with check ((select auth.uid()) = kullanici_id);

-- Uygulamadaki "Hesabımı sil": yalnızca çağıran kişinin kendi hesabını siler.
create or replace function public.hesabimi_sil() returns void
  language sql security definer set search_path = ''
  as $$ delete from auth.users where id = (select auth.uid()) $$;
revoke all on function public.hesabimi_sil() from public, anon;
grant execute on function public.hesabimi_sil() to authenticated;
