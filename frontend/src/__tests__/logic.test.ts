import { describe, expect, it } from "vitest";
import { ApiError, issues } from "../api/client";
import type { Quest } from "../api/types";
import { elapsedSeconds } from "../flows/QuestFlow";

const quest = (over: Partial<Quest>): Quest => ({
  id: "q", kind: "daily", is_trial: false, title: "t", description: null, expected_outcome: null, completion_criteria: [],
  attribute: "work", skill_id: null, skill_name: null, goal_id: null, goal_title: null, milestone_id: null, difficulty: 2,
  estimated_minutes: 30, minimum_minutes: 10, priority: "medium", status: "planned", outcome: null, scheduled_date: null,
  original_date: null, reschedule_count: 0, deadline: null, host_category: null, source: "user", xp_awarded: 0, started_at: null,
  resumed_at: null, active_seconds: 0, completed_at: null, skip_reason: null, created_at: null, version: 1, touches: null, in_library: false, week_of: null, template_key: null, ...over,
}) as Quest;

describe("focus timer uses server truth", () => {
  it("adds live time only while in progress", () => {
    const now = Date.parse("2026-11-08T10:10:00Z");
    expect(elapsedSeconds(quest({ status: "in_progress", active_seconds: 120, resumed_at: "2026-11-08T10:05:00Z" }), now)).toBe(420);
    expect(elapsedSeconds(quest({ status: "paused", active_seconds: 120, resumed_at: "2026-11-08T10:05:00Z" }), now)).toBe(120);
  });
  it("never goes negative when the device clock is behind", () => {
    const now = Date.parse("2026-11-08T10:00:00Z");
    expect(elapsedSeconds(quest({ status: "in_progress", active_seconds: 60, resumed_at: "2026-11-08T10:05:00Z" }), now)).toBe(60);
  });
});

describe("error messages", () => {
  it("lists field issues from validation errors", () => {
    const e = new ApiError(422, "validation_failed", "Check the highlighted fields.", { issues: [{ field: "title", message: "is required" }] });
    expect(issues(e)).toBe("Check the highlighted fields. title: is required");
  });
  it("hides unknown errors behind a friendly message", () => {
    expect(issues(new Error("boom"))).toBe("Something went wrong. Try again.");
  });
});
