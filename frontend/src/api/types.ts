export type AttrKey = "health" | "wealth" | "wisdom" | "connection" | "character" | "contribution";
export type Priority = "focus" | "grow" | "maintain" | "dormant";
export const ATTR_ORDER: AttrKey[] = ["health", "wealth", "wisdom", "connection", "character", "contribution"];

export interface Quest {
  id: string; kind: "main" | "daily" | "side" | "challenge" | "exploration"; is_trial: boolean;
  title: string; description: string | null; expected_outcome: string | null; completion_criteria: string[];
  attribute: AttrKey; skill_id: string | null; skill_name: string | null; goal_id: string | null; goal_title: string | null;
  milestone_id: string | null; difficulty: number; estimated_minutes: number; minimum_minutes: number;
  priority: string; status: string; outcome: string | null; scheduled_date: string | null; original_date: string | null;
  reschedule_count: number; deadline: string | null; host_category: string | null; source: string; xp_awarded: number;
  started_at: string | null; resumed_at: string | null; active_seconds: number; completed_at: string | null;
  skip_reason: string | null; created_at: string | null; version: number;
}

export interface PlanItem {
  id: string; role: "core" | "optional" | "exploration" | "minimum_option"; start_at: string; end_at: string;
  minutes: number; trimmed: boolean; protected_block: string | null; reason: string; quest: Quest;
}

export interface Plan {
  id: string; date: string; mode: string; budget_minutes: number; focus_minutes_planned: number; notes: string[];
  deferred: { quest_id: string | null; title: string; reason: string }[]; items: PlanItem[]; daily_clear: boolean;
  version: number; generated_at: string; recovery_until: string | null;
}

export interface AttributeSummary {
  key: AttrKey; name: string; epithet: string; color: string; glyph: string; priority: Priority; development: number;
  level: number; xp: { total: number; into_level: number; for_next: number }; last_evidence: string | null;
  days_quiet: number | null; neglected: boolean; evidence_this_week: number;
}

export interface NextRule { target: string; have: number; need: number; rule: string; fraction: number }

export interface Skill {
  id: string; attribute: AttrKey; parent_id: string | null; key: string; name: string; state: number; state_name: string;
  claimed_state: number | null; undiscovered: boolean; archived: boolean; private: boolean; sensitive: boolean;
  pattern_only: boolean; custom: boolean; difficulty: number; estimate_ratio: number | null; verified: boolean;
  next_rule: NextRule | null; children?: Skill[]; near?: boolean;
  evidence?: { id: string; kind: string; date: string; outcome: string | null; difficulty: number | null; help: string | null; note: string | null; verified: boolean }[];
  history?: { from: string; to: string; at: string; reason: string }[];
  ladder?: { state: number; name: string; hint: string }[];
}

export interface LogEntry { id: number; at: string; attribute: AttrKey | null; code: string; title: string; change: string | null; reasons: string[]; expected: string | null; source: string }

export interface Goal {
  id: string; title: string; description: string | null; why: string | null; serves_value: string | null; attribute: AttrKey;
  also_builds: AttrKey[]; skill_id: string | null; status: string; priority: string; target_date: string | null; position: number;
  version: number; milestones: { id: string; title: string; position: number; done_at: string | null }[];
  progress: { done: number; total: number }; open_quests: number; last_progress: string | null; completed_at: string | null;
}

export interface AttributeDetail extends AttributeSummary {
  skills: Skill[]; goals: Goal[]; quests: Quest[]; history: { date: string; development: number; xp: number; level: number }[];
  log: LogEntry[]; pattern_based: boolean;
}

export interface Insight { key: string; code: string; tone: "positive" | "info" | "warning"; title: string; explanation: string; recommendation: string; attribute: AttrKey | null; ref: string | null }

export interface Status {
  player: { name: string; title: string; level: number; xp: { level: number; total: number; into_level: number; for_next: number }; rank: string;
            next_rank: { rank: string | null; requirements: { label: string; have: number; need: number }[] } };
  north_star: { statement: string; values: string[]; aspiration: string | null } | null;
  radar: { attribute: AttrKey; name: string; color: string; development: number; level: number; priority: Priority; neglected: boolean }[];
  attributes: AttributeSummary[]; today: Plan; active_quests: Quest[];
  recent_achievements: { code: string; title: string; description: string; unlocked_at: string }[];
  system_messages: { tone: string; title: string; text: string; code: string; attribute: AttrKey | null; key: string; recommendation: string }[];
  next_unlock: (NextRule & { skill: string; skill_id: string; attribute: AttrKey }) | null;
  recent_changes: LogEntry[];
}

export interface ProgressResult {
  quest: Quest; xp: { amount: number; lines: [string, string][] }; bonuses: { kind: string; amount: number }[];
  evidence: { skill: string; skill_id: string; kind: string } | null;
  skill_changes: { skill_id: string; skill: string; attribute: AttrKey; from: string; to: string; proof: string }[];
  progress: { attributes: Record<string, { level: { before: number; after: number }; development: { before: number; after: number } }>;
              player: { level: { before: number; after: number }; rank: { before: string; after: string } } };
  achievements: { code: string; title: string; description: string }[];
  adaptations: { code: string; message: string }[]; daily_clear: boolean;
}

export interface Me { id: string; email: string; display_name: string; timezone: string; title: string; onboarded: boolean }

export interface Catalogue {
  attributes: { key: AttrKey; name: string; epithet: string; color: string; glyph: string; hostable_in: string[];
                skills: { key: string; name: string; private: boolean; sensitive: boolean; pattern_only: boolean }[] }[];
}

export interface Block { id: string; label: string; category: string; start_time: string; end_time: string; days_of_week: number[]; active: boolean }
