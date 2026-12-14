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

-- Sessions Claude Code (une ligne par session) + pause à distance
create table if not exists agentguard.sessions (
  code text not null check (char_length(code) between 8 and 40),
  session text not null check (char_length(session) between 1 and 80),
  donnees jsonb not null default '{}'::jsonb check (pg_column_size(donnees) < 8000),
  pause boolean not null default false,
  maj_le timestamptz not null default now(),
  primary key (code, session)
);
alter table agentguard.sessions enable row level security;
revoke all on agentguard.sessions from public, anon, authenticated;

-- Le hook met à jour sa session et apprend en retour si elle est en pause
create or replace function public.agentguard_session_maj(p_code text, p_session text, p_donnees jsonb)
returns boolean language plpgsql security definer set search_path = '' as $$
declare v_pause boolean;
begin
  insert into agentguard.sessions as s (code, session, donnees) values (p_code, p_session, p_donnees)
  on conflict (code, session) do update set donnees = s.donnees || excluded.donnees, maj_le = now()
  returning s.pause into v_pause;
  delete from agentguard.sessions where code = p_code and maj_le < now() - interval '30 days';
  return v_pause;
end $$;

create or replace function public.agentguard_sessions(p_code text)
returns table (session text, donnees jsonb, pause boolean, maj_le timestamptz)
language sql stable security definer set search_path = '' as $$
  select s.session, s.donnees, s.pause, s.maj_le from agentguard.sessions s
  where s.code = p_code order by s.maj_le desc limit 100;
$$;

create or replace function public.agentguard_pause(p_code text, p_session text, p_pause boolean)
returns void language sql security definer set search_path = '' as $$
  update agentguard.sessions set pause = p_pause where code = p_code and session = p_session;
$$;

-- lecture des événements : 500 dernières lignes
create or replace function public.agentguard_lire(p_code text)
returns table (id bigint, cree_le timestamptz, donnees jsonb)
language sql stable security definer set search_path = '' as $$
  select t.id, t.cree_le, t.donnees from (
    select e.id, e.cree_le, e.donnees from agentguard.evenements e
    where e.code = p_code order by e.id desc limit 500
  ) t order by t.id;
$$;

revoke all on function public.agentguard_session_maj(text, text, jsonb) from public, authenticated;
revoke all on function public.agentguard_sessions(text) from public, authenticated;
revoke all on function public.agentguard_pause(text, text, boolean) from public, authenticated;
grant execute on function public.agentguard_session_maj(text, text, jsonb) to anon;
grant execute on function public.agentguard_sessions(text) to anon;
grant execute on function public.agentguard_pause(text, text, boolean) to anon;
