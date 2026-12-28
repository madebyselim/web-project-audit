create table public.profiles (id uuid primary key, full_name text, phone text);
create table public.orders (id bigint generated always as identity primary key, user_id uuid not null, total numeric(10,2) not null, status text not null default 'pending');

alter table public.profiles enable row level security;
create policy "own profile" on public.profiles for select using (auth.uid() = id);
grant select, insert, update, delete on public.orders to anon, authenticated;
