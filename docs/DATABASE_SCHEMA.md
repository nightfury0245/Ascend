# Database schema (PostgreSQL 16)

Status: **Design confirmed; migration written in Milestone 1 (next session).** Implemented with SQLAlchemy 2.0 models and Alembic migrations.

Conventions:
- **Keys:** UUID primary keys (`gen_random_uuid()`), except the append-only tables, which use `bigserial`.
- **Time:** every timestamp is `timestamptz` (UTC). Local dates are `date` columns computed from the Player's timezone.
- **Ownership:** every Player-owned row carries `player_id … REFERENCES players ON DELETE CASCADE`, so account deletion is one statement.
- **Enums:** stored as `text` with `CHECK` constraints mirroring `domain/enums.py`. Native PG enums are avoided because they're painful to migrate.

## Identity and devices

```sql
players (id uuid pk, email citext unique not null, password_hash text not null, display_name text not null,
         timezone text not null default 'Asia/Kolkata', onboarding_completed_at timestamptz,
         recovery_until date, last_rollover_date date,
         capacity_delta_date date, capacity_delta_minutes int default 0,   -- weekly capacity adaptation
         created_at, updated_at)
devices (id uuid pk, player_id fk, kind text check (kind in ('web','ios','wall')), name text,
         scope text check (scope in ('full','display')) default 'full', created_at, last_seen_at, revoked_at)
sessions (id uuid pk, player_id fk, device_id fk, refresh_token_hash text unique, previous_token_hash text,
          created_at, expires_at, rotated_at, revoked_at, user_agent text)
  -- previous_token_hash: replay of the last token within 30 s is forgiven (lost response); later = theft → session revoked
idempotency_keys (player_id fk, key text, request_hash text, status_code int, response jsonb, created_at,
                  primary key (player_id, key))            -- pruned after 48 h
```

## Purpose, priorities, capacity

```sql
north_star (player_id pk fk, statement text not null, values text[] not null check (cardinality(values) between 1 and 3),
            aspiration text, updated_at)
attribute_settings (player_id fk, attribute text check (attribute in ('health','wealth','wisdom','connection','character','contribution')),
                    priority text check (priority in ('focus','grow','maintain','dormant')), updated_at,
                    primary key (player_id, attribute))
  -- invariant (service + deferred trigger): at most 2 rows per player with priority = 'focus'
capacity (player_id pk fk, weekday_minutes int check (weekday_minutes between 0 and 600),
          weekend_minutes int check (weekend_minutes between 0 and 900),
          wake_time time, sleep_time time, preferred_window text check (preferred_window in ('morning','evening','any')))
protected_blocks (id uuid pk, player_id fk, label text, category text check (category in
                  ('sleep','work','exercise','relationship','leisure','other')), start_time time, end_time time,
                  days_of_week smallint[] not null default '{0,1,2,3,4,5,6}', active bool default true, created_at)
daily_checkins (player_id fk, local_date date, energy text check (energy in ('low','medium','high')),
                focus_minutes int, requested_mode text null, note text, created_at, primary key (player_id, local_date))
```

## Skills and evidence

```sql
skills (id uuid pk, player_id fk, attribute text, parent_id uuid null references skills,   -- parent = specialisation
        key text, name text not null, is_custom bool, is_private bool, is_sensitive bool, pattern_only bool,
        awakened_at timestamptz null,          -- null = Undiscovered
        archived_at timestamptz null,
        verified_state smallint not null default 0 check (verified_state between 0 and 6),
        claimed_state smallint null check (claimed_state between 0 and 6),   -- self-rating, never used in scores
        current_difficulty smallint not null default 2 check (current_difficulty between 1 and 5),
        estimate_ratio numeric(5,3), estimate_samples int default 0,
        rules jsonb null,                        -- per-skill override of the default ladder rules
        created_at, updated_at, unique (player_id, attribute, key))
evidence (id uuid pk, player_id fk, skill_id uuid not null references skills,   -- exactly one skill: single credit
          kind text check (kind in ('quest','measurement','reflection','pattern','proof','trial')),
          quest_id uuid null references quests unique,                      -- one evidence row per quest
          occurred_at timestamptz, local_date date, outcome text, difficulty smallint, help text,
          verified bool not null default true, note text, idempotency_key text,
          created_at, unique (player_id, idempotency_key))
skill_state_history (id bigserial pk, player_id fk, skill_id fk, from_state smallint, to_state smallint, occurred_at, reason text)
```

## Goals and quests

```sql
goals (id uuid pk, player_id fk, title text not null, description text, why text, serves_value text,  -- a North Star value
       attribute text not null, also_builds text[] default '{}', skill_id uuid null references skills,
       status text check (status in ('draft','active','dormant','completed','archived','abandoned')),
       priority text check (priority in ('low','medium','high','critical')), target_date date null,
       position int, completed_at, archived_at, created_at, updated_at, version int not null default 0)
milestones (id uuid pk, goal_id fk on delete cascade, player_id fk, title text, position int,
            done_at timestamptz null, created_at)
quests (id uuid pk, player_id fk,
        kind text check (kind in ('main','daily','side','challenge','exploration')), is_trial bool default false,
        title text not null, description text, expected_outcome text, completion_criteria jsonb not null default '[]',
        attribute text not null, skill_id uuid null references skills, goal_id uuid null references goals,
        milestone_id uuid null references milestones,
        difficulty smallint check (difficulty between 1 and 5), estimated_minutes int check (estimated_minutes > 0),
        minimum_minutes int check (minimum_minutes > 0 and minimum_minutes <= estimated_minutes),
        priority text check (priority in ('low','medium','high','critical')),
        status text check (status in ('planned','in_progress','paused','done','skipped','cancelled','expired')),
        outcome text null, scheduled_date date null, original_date date null, reschedule_count int default 0,
        deadline date null, host_category text null, source text check (source in ('user','template','system','ai')),
        template_key text null, recurrence jsonb null,      -- e.g. {"per_week": 3}
        started_at, resumed_at, active_seconds int default 0, completed_at, skip_reason text, cancel_reason text,
        xp_awarded int not null default 0, created_at, updated_at, version int not null default 0)
  index (player_id, status, scheduled_date), index (player_id, attribute), index (goal_id)
quest_feedback (quest_id uuid pk references quests on delete cascade, player_id fk,
                outcome text, actual_minutes int check (actual_minutes between 0 and 720), feel text,
                engagement smallint check (engagement between 1 and 5), help text null, blockers text[] default '{}',
                learning text, reflection text, local_date date, created_at)                 -- local_date feeds the daily reflection
```

## Plans

```sql
daily_plans (id uuid pk, player_id fk, local_date date, mode text, budget_minutes int, focus_minutes_planned int,
             notes jsonb, deferred jsonb, generated_at, version int, unique (player_id, local_date))
plan_items (id uuid pk, plan_id fk on delete cascade, quest_id fk, role text, start_at timestamptz, end_at timestamptz,
            minutes int, trimmed bool, protected_block_label text, reason text, position int)
day_summaries (player_id fk, local_date date, core_planned int, core_cleared int, quests_recorded int,
               honest_not_cleared int, xp int, planned_minutes int,          -- planned_minutes feeds the over-capacity insight
               primary key (player_id, local_date))   -- feeds recovery + patterns
daily_reflections (player_id fk, local_date date, summary jsonb, wins text, challenges text, insight text,
                   updated_at, primary key (player_id, local_date))
```

## Progression

```sql
xp_ledger (id bigserial pk, player_id fk, idempotency_key text not null, amount int not null check (amount >= 0),
           attribute text null, quest_id uuid null, reason text, breakdown jsonb, occurred_at timestamptz, local_date date,
           unique (player_id, idempotency_key))          -- duplicate awards are impossible
player_progress (player_id pk fk, total_xp int, level int, rank text, updated_at)            -- cache, recomputed in-transaction
attribute_progress (player_id fk, attribute text, xp int, level int, development_score smallint,
                    last_evidence_date date, updated_at, primary key (player_id, attribute))
progress_snapshots (player_id fk, local_date date, attribute text, development_score smallint, xp int, level int,
                    primary key (player_id, local_date, attribute))                       -- history charts
achievements (player_id fk, code text, unlocked_at timestamptz, primary key (player_id, code))
```

## Intelligence, audit and sync

```sql
planning_decisions (id bigserial pk, player_id fk, occurred_at, attribute text null, code text, title text,
                    change text, reasons text[], expected text,
                    source text check (source in ('planner','feedback','user','rollover','ai')),
                    ref_type text, ref_id uuid)                                   -- the System Log
insight_dismissals (player_id fk, key text, dismissed_until date, primary key (player_id, key))
  -- insights themselves are computed on read from current data (D59); only dismissals are stored
events (seq bigserial pk, player_id fk, type text, entity text, entity_id uuid, payload jsonb, created_at)
  index (player_id, seq)                                                          -- sync outbox for future clients
ai_requests (id bigserial pk, player_id fk, feature text, provider text, model text, status text,
             latency_ms int, tokens_in int, tokens_out int, created_at)          -- no prompt/response content
```

## Integrity rules enforced in the database

| Rule | Mechanism |
|---|---|
| XP awarded once | `UNIQUE(player_id, idempotency_key)` on `xp_ledger` |
| Evidence credited once | `evidence.skill_id NOT NULL`, `UNIQUE(quest_id)`, `UNIQUE(player_id, idempotency_key)` |
| Valid ranges | `CHECK` on difficulty, minutes, engagement, states |
| No lost updates | `version` columns + `If-Match` |
| One plan per day | `UNIQUE(player_id, local_date)` on `daily_plans` |
| Delete everything | `ON DELETE CASCADE` from `players` |
