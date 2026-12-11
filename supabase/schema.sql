-- AgentGuard : base en ligne des actions des agents (liaison PC -> site)
-- Sécurité : le PC peut seulement AJOUTER des lignes ; personne ne peut lire la table
-- directement. Le site lit les actions d'UN appareil via la fonction lire_evenements(code).

create table if not exists public.evenements (
  id bigint generated always as identity primary key,
  cree_le timestamptz not null default now(),
  code text not null check (char_length(code) between 8 and 40),
  donnees jsonb not null
);
create index if not exists evenements_code_id on public.evenements (code, id desc);

alter table public.evenements enable row level security;

drop policy if exists "insertion par les PC" on public.evenements;
create policy "insertion par les PC" on public.evenements
  for insert to anon with check (pg_column_size(donnees) < 20000);

create or replace function public.lire_evenements(p_code text)
returns setof public.evenements
language sql stable security definer set search_path = public as $$
  select * from (
    select * from public.evenements where code = p_code order by id desc limit 300
  ) t order by id;
$$;
revoke all on function public.lire_evenements(text) from public;
grant execute on function public.lire_evenements(text) to anon;
