export interface BlockDraft { id?: string; label: string; category: string; start_time: string; end_time: string; days_of_week: number[] }

const CATS = [["sleep", "Sleep"], ["work", "Work"], ["exercise", "Exercise"], ["relationship", "Relationships"], ["leisure", "Leisure"], ["other", "Other"]];
const DAYS = ["M", "T", "W", "T", "F", "S", "S"];

export function BlockRow({ b, onChange, onRemove }: { b: BlockDraft; onChange: (b: BlockDraft) => void; onRemove: () => void }) {
  const toggle = (d: number) => onChange({ ...b, days_of_week: b.days_of_week.includes(d) ? b.days_of_week.filter((x) => x !== d) : [...b.days_of_week, d].sort() });
  return (
    <div className="stack" style={{ gap: 6, padding: "10px 0", borderTop: "1px solid var(--line)" }}>
      <div className="blockrow">
        <input type="text" aria-label="Label" value={b.label} maxLength={40} onChange={(e) => onChange({ ...b, label: e.target.value })} />
        <select aria-label="Category" value={b.category} onChange={(e) => onChange({ ...b, category: e.target.value })}>
          {CATS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        <input type="time" aria-label="Starts" value={b.start_time} onChange={(e) => onChange({ ...b, start_time: e.target.value })} />
        <input type="time" aria-label="Ends" value={b.end_time} onChange={(e) => onChange({ ...b, end_time: e.target.value })} />
        <button type="button" className="btn ghost sm" onClick={onRemove} aria-label={`Remove ${b.label}`}>Remove</button>
      </div>
      <div className="row" style={{ gap: 4 }}>
        {DAYS.map((d, i) => <button key={i} type="button" className="chip" style={{ padding: "3px 9px" }} aria-pressed={b.days_of_week.includes(i)}
          aria-label={["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][i]} onClick={() => toggle(i)}>{d}</button>)}
        <span className="tiny faint">{b.category === "exercise" ? "Can hold Body quests" : b.category === "leisure" ? "Can hold Mind and Learning quests" : b.category === "relationship" ? "Can hold Relationships quests" : "Never scheduled over"}</span>
      </div>
    </div>
  );
}

export const DEFAULT_BLOCKS: BlockDraft[] = [
  { label: "Sleep", category: "sleep", start_time: "23:30", end_time: "07:00", days_of_week: [0, 1, 2, 3, 4, 5, 6] },
  { label: "Work", category: "work", start_time: "10:00", end_time: "19:00", days_of_week: [0, 1, 2, 3, 4] },
  { label: "Gym", category: "exercise", start_time: "19:30", end_time: "20:30", days_of_week: [0, 1, 2, 3, 4, 5] },
  { label: "Dinner", category: "relationship", start_time: "20:45", end_time: "21:30", days_of_week: [0, 1, 2, 3, 4, 5, 6] },
];
