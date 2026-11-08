# Planning Algorithm: Engineering Cockpit

## Overview
The planning algorithm determines daily goals by scoring candidate tasks against multiple factors. It combines deterministic scoring with optional AI enhancement.

## Core Scoring Model

```
Task Score = Priority × Weakness × Deadline Urgency × Recent Performance × Learning Value × Completion Probability × Time Fit
```

### Factor Definitions

#### 1. Priority (0.0 - 1.0)
- Derived from long-term goal priority: critical=1.0, high=0.8, medium=0.5, low=0.3
- Modified by goal status: active=1.0, on_hold=0.2, not_started=0.7

#### 2. Weakness (0.0 - 1.0)
- Inverse of skill confidence: `1.0 - skill.confidence_score`
- Boosted if skill is in active goal's success criteria
- Normalized across all skills

#### 3. Deadline Urgency (0.0 - 1.0)
- Time until goal target_date
- Formula: `1.0 / (1 + days_until_deadline / 30)`
- Capped at 1.0 for overdue goals

#### 4. Recent Performance (0.0 - 1.0)
- Rolling 7-day completion rate for similar tasks
- Formula: `completed / total` (0.5 default if no data)
- Penalizes areas with recent failures

#### 5. Learning Value (0.0 - 1.0)
- Based on skill state transitions:
  - unknown/familiar → learning: 0.9
  - learning → practicing: 0.8
  - practicing → can_solve_independently: 0.7
  - can_solve_independently → production_capable: 0.6
  - production_capable → interview_ready: 0.5
- Higher for skills near transition thresholds

#### 6. Completion Probability (0.0 - 1.0)
- Historical completion rate for similar task types
- Formula: `successful_attempts / total_attempts` (0.7 default)
- Adjusted by energy level: low=0.8, medium=1.0, high=1.1

#### 7. Time Fit (0.0 - 1.0)
- How well task duration fits available time
- Formula: `1.0 - |task_duration - available_time| / available_time`
- Penalizes tasks that exceed available time

## Deterministic Planning Engine

### Algorithm Steps

1. **Collect Candidate Tasks**
   - From active goals' next logical steps
   - Overdue tasks (rescheduled but not completed)
   - Weak skills needing practice
   - Upcoming interview preparation

2. **Score Each Candidate**
   - Apply scoring model to each task
   - Filter out tasks with score < threshold (0.15)

3. **Select Core Goals**
   - Sort by score descending
   - Greedy pack into available time budget
   - Ensure diversity across skill categories
   - Minimum 2, maximum 4 core goals

4. **Select Bonus Goals**
   - From remaining high-score tasks
   - Maximum 1-3 bonus goals
   - Must not push total over time budget + 20% buffer

5. **Generate Reasoning**
   - For each selected task, document primary scoring factors
   - Explain tradeoffs made

### Time Budget Enforcement

```
Total Estimated Time ≤ Available Time
Core Goals Time ≤ Available Time × 0.8
Bonus Goals Time ≤ Available Time × 0.2
```

### Anti-Burnout Logic

- Track sustainable capacity (rolling 14-day completion rate)
- If completion rate > 95% for 2 weeks: increase difficulty, not volume
- If completion rate < 60% for 1 week: reduce volume, preserve priority
- Recovery mode: if 3+ consecutive days < 50% completion → halve workload

### Minimum Viable Day

If available_time < 30 minutes:
- Generate single task: "Review 1 concept" (20 min) OR "1 DSA problem" (25 min)
- Mark as "minimum viable" - completion prevents streak break

### Difficulty Adjustment

For each skill, track:
- Independent success rate (last 10 attempts)
- Average solve time

Adjustment rules:
```
IF success_rate > 85% AND avg_time < 30min → increase difficulty
IF success_rate < 50% → decrease difficulty, add prerequisite review
IF 50% < success_rate < 70% → maintain difficulty, increase volume slightly
```

## Weekly Allocation Algorithm

### Inputs
- Active goals with priorities
- Skill weaknesses (low confidence)
- Deadline proximity
- Recent performance (last 4 weeks)
- User feedback (explicit preferences)

### Weight Calculation
```
Area Weight = Goal_Priority × Weakness_Score × Deadline_Factor × Performance_Gap
```

### Allocation
- Normalize weights to sum = 100%
- Apply minimum allocation (5% per active area)
- Allow user override with confirmation

## AI Enhancement Layer

### When to Use AI
1. Goal decomposition (breaking high-level goals into tasks)
2. Interpreting ambiguous feedback
3. Generating novel task variations
4. Explaining plan changes in natural language
5. Suggesting experiments

### AI Input Context
```json
{
  "goals": [...],
  "skills": [...],
  "recent_performance": {...},
  "available_time": 120,
  "energy": "medium",
  "upcoming_interviews": [...],
  "recent_feedback": [...]
}
```

### AI Output Schema
```json
{
  "candidate_tasks": [
    {
      "title": "string",
      "description": "string",
      "estimated_duration": "integer",
      "difficulty": "string",
      "skill_area": "string",
      "reasoning": "string"
    }
  ],
  "adjustments": [
    {
      "type": "increase|decrease|rebalance",
      "area": "string",
      "reason": "string"
    }
  ],
  "explanations": [
    {
      "decision": "string",
      "human_readable_reason": "string"
    }
  ]
}
```

### Validation Pipeline
1. Parse AI response as JSON
2. Validate against schema
3. Score candidates with deterministic engine
4. Accept if score > threshold and valid
5. Fallback to deterministic-only if AI fails

## Goal Lifecycle Management

### State Transitions
```
Generated → Accepted → Started → [Completed | Partial | Failed]
                                  ↓
                            Feedback Collected
                                  ↓
                            Evaluated
                                  ↓
                            Learning Signal → Plan Adjustment
```

### Rescheduling Rules
- Track original scheduled date
- Max 2 reschedules before requiring manual intervention
- Log all reschedules in planning_decisions

## Explainability

Every decision must have:
```json
{
  "decision": "Increased graph practice to 45 min",
  "factors": [
    "Graph independent solve rate: 65% (target: 80%)",
    "Recent interview feedback: graph questions 3/5",
    "Time since last graph session: 4 days"
  ],
  "confidence": 0.85
}
```

## Testing Scenarios

1. **Insufficient Time**: Available 30 min, goals need 120 min
2. **Excessive Goals**: More tasks than time allows
3. **Missed Goals**: 3 consecutive failures in same area
4. **Repeated Success**: 90%+ completion for 2 weeks
5. **Low Energy**: User reports low energy 3+ days
6. **Recovery Mode**: Triggered after sustained low completion
7. **Approaching Deadline**: Goal deadline in 7 days
8. **Weak Skill**: Skill confidence < 0.3
9. **Strong Skill**: Skill confidence > 0.8