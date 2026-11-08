import type { Quest } from "../api/types";
import { kindLabel, useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Glyph, acStyle, fmtDate, fmtTime } from "./ui";

const STATUS_LABEL: Record<string, string> = { in_progress: "In progress", paused: "Paused", done: "Done", skipped: "Skipped", cancelled: "Cancelled", expired: "Expired" };

export function QuestRow({ q, start, sealed = false, reveal = false, showDate = false, note }: { q: Quest; start?: string; sealed?: boolean; reveal?: boolean; showDate?: boolean; note?: string }) {
  const flow = useQuestFlow();
  if (sealed) {
    return (
      <div className="q sealed" aria-label="Sealed exploration quest">
        <span className="glyph" aria-hidden="true"><span>?</span></span>
        <div><div className="t">SEALED</div><div className="s">Clear today's core quests to unseal an exploration quest.</div></div>
      </div>
    );
  }
  const done = q.status === "done";
  return (
    <button type="button" className={`q ${done ? "done" : ""} ${reveal ? "reveal" : ""}`} style={acStyle(q.attribute)} onClick={() => flow.open(q)}
      aria-label={`${q.title}, ${kindLabel(q)}, ${ATTR[q.attribute].name}${STATUS_LABEL[q.status] ? `, ${STATUS_LABEL[q.status]}` : ""}`}>
      <span className="glyph" aria-hidden="true">{done ? <span>✓</span> : <Glyph k={q.attribute} size={14} />}</span>
      <div>
        <div className="t">{q.title}</div>
        <div className="meta" style={{ marginTop: 2 }}>
          <span className={q.kind === "challenge" || q.is_trial ? "chal" : q.kind === "exploration" ? "expl" : q.kind === "main" ? "core" : ""}>{kindLabel(q)}</span>
          <span>{q.skill_name ?? ATTR[q.attribute].name}</span>
          {q.goal_title && <span>{q.goal_title}</span>}
          {q.host_category && <span className="slot">During {q.host_category} time</span>}
          {STATUS_LABEL[q.status] && <span className={done ? "good" : ""}>{STATUS_LABEL[q.status]}{done && q.outcome && q.outcome !== "cleared" ? ` (${q.outcome.replace("_", " ")})` : ""}</span>}
          {note && <span>{note}</span>}
        </div>
      </div>
      <div className="r">
        <b>{done ? `+${q.xp_awarded} XP` : start ?? (showDate && q.scheduled_date ? fmtDate(q.scheduled_date) : `${q.estimated_minutes}m`)}</b>
        {!done && (start || showDate) ? `${q.estimated_minutes} min` : ""}
      </div>
    </button>
  );
}

export const startLabel = (iso: string) => fmtTime(iso);
