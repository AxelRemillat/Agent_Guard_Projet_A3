-- AgentGuard : schéma isolé dans le projet Supabase partagé.
-- Aucune table dans public : la table vit dans le schéma agentguard (non exposé par l'API).
-- Le PC et le site passent uniquement par deux fonctions préfixées agentguard_.

create schema if not exists agentguard;
revoke all on schema agentguard from public, anon, authenticated;

create table if not exists agentguard.evenements (
  id bigint generated always as identity primary key,
  cree_le timestamptz not null default now(),
  code text not null check (char_length(code) between 8 and 40),
  donnees jsonb not null check (pg_column_size(donnees) < 20000)
);
create index if not exists evenements_code_id on agentguard.evenements (code, id desc);
alter table agentguard.evenements enable row level security;
revoke all on agentguard.evenements from public, anon, authenticated;

create or replace function public.agentguard_ajouter(p_code text, p_donnees jsonb)
returns void language sql security definer set search_path = '' as $$
  insert into agentguard.evenements (code, donnees) values (p_code, p_donnees);
$$;

create or replace function public.agentguard_lire(p_code text)
returns table (id bigint, cree_le timestamptz, donnees jsonb)
language sql stable security definer set search_path = '' as $$
  select t.id, t.cree_le, t.donnees from (
    select e.id, e.cree_le, e.donnees from agentguard.evenements e
    where e.code = p_code order by e.id desc limit 300
  ) t order by t.id;
$$;

revoke all on function public.agentguard_ajouter(text, jsonb) from public;
revoke all on function public.agentguard_lire(text) from public;
grant execute on function public.agentguard_ajouter(text, jsonb) to anon;
grant execute on function public.agentguard_lire(text) to anon;
