/** The six lanes, in the order of the life chart. The API calls them attributes; players see "lanes". */
export type AttrKey = "body" | "mind" | "money" | "relationships" | "work" | "learning";
/** How strongly the Player wants to focus: shown as Resting, Light, Steady and Strong (ui.tsx STRENGTH). */
export type Priority = "focus" | "grow" | "maintain" | "dormant";
export const ATTR_ORDER: AttrKey[] = ["body", "mind", "money", "relationships", "work", "learning"];

export interface Quest {
  actual_minutes?: number | null;   // logged in the debrief, once done
  xp_correction?: { amount: number; reason: string } | null;   // an auditable reversal of an award given in error
  id: string; kind: "main" | "daily" | "side" | "challenge" | "exploration"; is_trial: boolean;
  title: string; description: string | null; expected_outcome: string | null; completion_criteria: string[];
  attribute: AttrKey; skill_id: string | null; skill_name: string | null; goal_id: string | null; goal_title: string | null;
  milestone_id: string | null; difficulty: number; estimated_minutes: number; minimum_minutes: number;
  priority: string; status: string; outcome: string | null; scheduled_date: string | null; original_date: string | null;
  reschedule_count: number; deadline: string | null; host_category: string | null; source: string; xp_awarded: number;
  started_at: string | null; resumed_at: string | null; active_seconds: number; completed_at: string | null;
  skip_reason: string | null; created_at: string | null; version: number;
  touches: AttrKey | null; in_library: boolean; week_of: string | null; template_key: string | null;
  shaped: { after: string | null; why: string } | null;   // a small step back to a Strong lane
}

export interface PlanItem {
  id: string; role: "core" | "optional" | "exploration" | "minimum_option"; start_at: string; end_at: string;
  minutes: number; trimmed: boolean; protected_block: string | null; reason: string; quest: Quest;
  timed: boolean;   // false when the Player put it on today without a time
}

export interface Plan {
  id: string; date: string; mode: string; budget_minutes: number; focus_minutes_planned: number; notes: string[];
  deferred: { quest_id: string | null; title: string; reason: string }[]; items: PlanItem[]; week: Quest[]; daily_clear: boolean;
  version: number; generated_at: string; recovery_until: string | null;
}

export interface AttributeSummary {
  key: AttrKey; name: string; epithet: string; color: string; glyph: string; priority: Priority; development: number;
  level: number; xp: { total: number; into_level: number; for_next: number }; last_evidence: string | null;
  evidence_this_week: number; strength: string; weekly_target_minutes: number; reach: number; subtitle: string;
}

export interface NextRule { target: string; have: number; need: number; rule: string; fraction: number }

export interface Skill {
  id: string; attribute: AttrKey; parent_id: string | null; key: string; name: string; group: string; state: number; state_name: string;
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
  version: number; milestones: { id: string; title: string; position: number; done_at: string | null; estimated_minutes: number | null }[];
  on_path: boolean; pace: Pace; has_finish: boolean; new_title?: Title | null;
  progress: { done: number; total: number }; open_quests: number; last_progress: string | null; completed_at: string | null;
}

export type Pace = "lighter" | "yours" | "more";
export interface DateRange { from: string; to: string }
export interface GoalPath {
  goal_id: string; title: string; attribute: AttrKey; on_path: boolean; status: string; has_finish: boolean; pace: Pace; first_guess: boolean;
  range: DateRange | null; paces: { key: Pace; label: string; range: DateRange | null; minutes_a_week: number }[];
  milestones: { id: string; title: string; done: boolean; estimated_minutes: number | null; range: DateRange | null }[];
  next_step: { quest_id: string | null; title: string; minutes: number; milestone_id: string } | null;
}
export interface Title { code: string; title: string; description: string }
export interface LaneMove { move_id: string; skill_id: string; skill_name: string; from: AttrKey; to: AttrKey; moved_at: string }

export interface AttributeDetail extends AttributeSummary {
  skills: Skill[]; goals: Goal[]; quests: Quest[]; history: { date: string; development: number; xp: number; level: number }[];
  log: LogEntry[]; moves: LaneMove[]; touches: number;
}

export interface Insight { key: string; code: string; tone: "positive" | "info" | "warning"; title: string; explanation: string; recommendation: string; attribute: AttrKey | null; ref: string | null }

export interface Status {
  player: { name: string; title: string; level: number; xp: { level: number; total: number; into_level: number; for_next: number }; rank: string;
            next_rank: { rank: string | null; requirements: { label: string; have: number; need: number }[] } };
  north_star: { statement: string; values: string[]; aspiration: string | null } | null;
  radar: { attribute: AttrKey; name: string; color: string; development: number; level: number; priority: Priority; strength: string; reach: number }[];
  emblem: { stage: number }; days_shown_up: number;
  attributes: AttributeSummary[]; today: Plan; active_quests: Quest[];
  recent_achievements: { code: string; title: string; description: string; unlocked_at: string }[];
  system_messages: { tone: string; title: string; text: string; code: string; attribute: AttrKey | null; key: string; recommendation: string }[];
  next_unlock: (NextRule & { skill: string; skill_id: string; attribute: AttrKey }) | null;
  recent_changes: LogEntry[];
  activation: Activation | null;
  scans: ScanCta[];
  lanes_upgrade: LanesUpgrade | null;
  lane_suggestions: { id: string; attribute: AttrKey; name: string; from_strength: string; to_strength: string; reason: string }[];
  spotlight_question: { lane: AttrKey; enjoying: AttrKey } | null;
  path: { goal_id: string; title: string; attribute: AttrKey; range: DateRange | null; first_guess: boolean; done: number; total: number } | null;
  north_star_drafts: string[];
  break: { ends_on: string | null } | null;
  welcome_back: { quest: Quest | null } | null;
  tomorrow_ready: boolean;
  planning_notice: boolean;   // the one-time planning-data notice is still to be shown
}

/** Moving from five lanes: what changed, and the moves the Player can say yes or no to. */
export interface LanesUpgrade {
  show_explainer: boolean; body_note: { old_levels: { workout: number; health: number }; new_level: number } | null;
  offers: { id: string; skill_id: string; skill_name: string; state: number; from: AttrKey; to: AttrKey; reason: string; quests: number }[];
}

/** A card that opens a scan. */
export interface ScanCta { lane: "work" | "body"; status: "new" | "draft" | "completed" | "skipped"; focus?: boolean; title: string; promise: string }

export interface Mission {
  lane: AttrKey; lane_name: string; title: string; description: string; why: string; minutes: number; minimum_minutes: number;
  completion: string; criteria: string[]; fallback: string;
}

/** Act I first-session rail (null once Act I is finished or exited). */
export interface Activation {
  stage: string; journey_version: string; lane_note: string; focus_lanes: AttrKey[];
  scan: ScanCta | null;   // the lead Focus lane is unscanned: its scan is the first step, not a setup quest
  mission: Mission | null; alternatives: Mission[]; quest: Quest | null; next_mission: Mission | null; next_note: string;
}

export interface ProgressResult {
  activation_mission?: boolean;
  next_quest?: Quest | null;
  quest: Quest; xp: { amount: number; lines: [string, string][] }; bonuses: { kind: string; amount: number }[];
  evidence: { skill: string; skill_id: string; kind: string } | null;
  skill_changes: { skill_id: string; skill: string; attribute: AttrKey; from: string; to: string; proof: string }[];
  progress: { attributes: Record<string, { level: { before: number; after: number }; development: { before: number; after: number } }>;
              player: { level: { before: number; after: number }; rank: { before: string; after: string } } };
  achievements: { code: string; title: string; description: string }[];
  adaptations: { code: string; message: string }[]; daily_clear: boolean;
  touched: AttrKey | null; whisper: string | null; safety: { help_card: boolean };
}

export interface QuestSupport {
  occurrence_id: string; observed_at: string; version: string; context_hash: string;
  action: string; reason: string; minutes: number; steps: string[]; completion_check: string;
  explicit_history_used: number; awards_xp: false;
}

export interface Me {
  id: string; email: string; display_name: string; timezone: string; title: string; onboarded: boolean;
  planner_uses_profile: boolean; planning_notice_pending: boolean;
  shape_quests: boolean; quiet_lines: boolean; mind_ai: boolean;
}

export interface Catalogue {
  catalogue_version: string;
  attributes: { key: AttrKey; name: string; epithet: string; color: string; glyph: string; hostable_in: string[];
                skills: { key: string; name: string; private: boolean; sensitive: boolean; pattern_only: boolean }[] }[];
}

export interface Block { id: string; label: string; category: string; start_time: string; end_time: string; days_of_week: number[]; active: boolean }
