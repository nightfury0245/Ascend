# Domain Model:start_line:1
# Domain Model: Engineering Cockpit

## Core Entities

### 1. User
- id (UUID)
- email (unique)
- password_hash
- full_name
- created_at (UTC)
- updated_at (UTC)
- is_active
- last_login_at
- timezone
- available_daily_time_minutes (default: 120)
- energy_level_preference (low/medium/high)
- protected_commitments (JSON: sleep_hours, gym_days, work_hours, leisure_time)
- onboarded_at

### 2. LongTermGoal
- id (UUID)
- user_id (FK)
- title
- description
- priority (low/medium/high/critical)
- target_date (date)
- status (not_started/active/on_hold/completed/cancelled)
- category (career/engineering_evidence/personal_execution)
- success_criteria (text array or JSONB)
- parent_goal_id (self-referential FK for hierarchy, nullable)
- depth_level (integer, 0 for top-level)
- created_at
- updated_at

### 3. Skill
- id (UUID)
- user_id (FK)
- name (e.g., "Graph Algorithms", "System Design")
- category (dsa/system_design/backend/cloud/ai/production_engineering/etc.)
- description
- current_state (unknown/familiar/learning/practicing/can_solve_independently/production_capable/interview_ready)
- confidence_score (decimal 0-1, calculated from evidence)
- learning_velocity (decimal, rate of improvement)
- created_at
- updated_at

### 4. SkillEvidence
- id (UUID)
- skill_id (FK)
- evidence_type (problem_solved/design_completed/project_built/experiment_run/etc.)
- description
- context (JSONB: problem_difficulty, time_spent, help_needed, independent_success, etc.)
- metrics (JSONB: solve_time, accuracy, score, etc.)
- timestamp (UTC when evidence was recorded)
- source (daily_task/weekly_review/journal_entry/manual_entry)
- reference_id (FK to originating entity, polymorphic)
- created_at

### 5. Task (Atomic unit of work)
- id (UUID)
- user_id (FK)
- goal_id (FK to LongTermGoal, nullable)
- title
- description
- estimated_duration_minutes
- actual_duration_minutes (nullable)
- difficulty_level (easy/medium/hard or introductory/intermediate/advanced)
- status (pending/accepted/started/completed/partial/failed/skipped)
- scheduled_for (date)
- started_at (timestamp)
- completed_at (timestamp)
- created_at
- updated_at

### 6. TaskFeedback
- id (UUID)
- task_id (FK)
- completed (yes/partial/no)
- difficulty_rating (1-5)
- confidence_rating (1-5)
- time_spent_minutes
- help_needed (none/hint/solution)
- energy_level (low/medium/high)
- what_made_difficult (text, optional)
- created_at

### 7. DailyPlan
- id (UUID)
- user_id (FK)
- plan_date (date)
- total_available_minutes
- total_estimated_minutes
- total_actual_minutes (nullable)
- core_goals_completed (integer)
- core_goals_total (integer)
- bonus_goals_completed (integer)
- bonus_goals_total (integer)
- status (draft/generated/accepted/in_progress/completed/failed)
- generation_reasoning (text)
- created_at
- updated_at

### 8. DailyPlanTask (Join table for tasks in daily plan)
- id (UUID)
- daily_plan_id (FK)
- task_id (FK)
- is_core_goal (boolean)
- sort_order (integer)
- created_at

### 9. WeeklyPlan
- id (UUID)
- user_id (FK)
- week_start_date (date)
- week_end_date (date)
- total_available_minutes_per_day
- allocations (JSONB: {dsa: 35, system_design: 25, backend: 20, etc.})
- primary_objective (text)
- status (draft/generated/accepted/in_progress/completed)
- generated_at
- updated_at

### 10. WeeklyReview
- id (UUID)
- user_id (FK)
- week_start_date (date)
- week_end_date (date)
- accomplishments (text)
- what_became_easier (text)
- what_remained_difficult (text)
- what_you_avoided (text)
- what_surprised_you (text)
- what_should_change_next_week (text)
- energy_this_week (1-5)
- confidence_this_week (1-5)
- analysis_wins (text)
- analysis_problems (text)
- analysis_patterns (text)
- analysis_adjustments (text)
- next_week_focus (text)
- created_at

### 11. EngineeringJournalEntry
- id (UUID)
- user_id (FK)
- title
- problem_statement
- context
- constraints (text array)
- options_considered (text array)
- decision_taken
- reasoning
- implementation_details
- failure_points (text array)
- measurements (JSONB)
- result
- lessons_learned (text array)
- tags (text array)
- related_skills (JSONB array of skill IDs)
- created_at
- updated_at

### 12. Interview
- id (UUID)
- user_id (FK)
- company_name
- role_title
- interview_date
- stage (application/recruiter_screen/technical/onsite/offer)
- result (pending/passed/failed/offer/rejected)
- questions_asked (text array)
- dsa_performance (rating 1-5 or text)
- system_design_performance (rating 1-5 or text)
- backend_performance (rating 1-5 or text)
- behavioral_performance (rating 1-5 or text)
- feedback_received (text)
- weaknesses_identified (text array)
- follow_up_actions (text array)
- created_at
- updated_at

### 13. Application
- id (UUID)
- user_id (FK)
- company_name
- role_title
- location
- compensation (if known)
- application_date
- stage (applied/recruiter_screen/technical_interview/final_round/offer/ rejected)
- status (active/withdrawn/offer_received/offer_accepted/offer_rejected)
- interview_dates (date array)
- referral (boolean/text)
- resume_version (string/text)
- notes (text)
- created_at
- updated_at

### 14. PlanningDecision (Audit trail for automatic adjustments)
- id (UUID)
- user_id (FK)
- decision_date (date)
- changed_entity_type (daily_plan/weekly_plan/skill_allocation/etc.)
- changed_entity_id (UUID, nullable)
- changed_field (text)
- old_value (text)
- new_value (text)
- reason (text array)
- expected_outcome (text)
- created_at

### 15. Resource (Optional: Catalog of learning materials)
- id (UUID)
- user_id (FK, nullable for global resources)
- title
- type (book/course/paper/video/tutorial)
- url
- related_skills (JSONB array)
- difficulty_level
- created_at

## Value Objects & Enums

### PriorityEnum: low, medium, high, critical
### GoalStatusEnum: not_started, active, on_hold, completed, cancelled
### TaskStatusEnum: pending, accepted, started, completed, partial, failed, skipped
### DifficultyLevelEnum: 
  - For DSA: easy, medium, hard
  - For System Design: introductory, intermediate, advanced  
  - For Backend: concept, small_implementation, production_style
### SkillStateEnum: unknown, familiar, learning, practicing, can_solve_independently, production_capable, interview_ready
### FeedbackCompletionEnum: yes, partial, no
### HelpNeededEnum: none, hint, solution
### EnergyLevelEnum: low, medium, high
### PlanStatusEnum: draft, generated, accepted, in_progress, completed, failed
### WeeklyPlanStatusEnum: draft, generated, accepted, in_progress, completed
### InterviewStageEnum: application, recruiter_screen, technical, onsite, offer
### InterviewResultEnum: pending, passed, failed, offer, rejected
### ApplicationStageEnum: applied, recruiter_screen, technical_interview, final_round, offer, rejected
### ApplicationStatusEnum: active, withdrawn, offer_received, offer_accepted, offer_rejected

## Relationships

1. User 1:* LongTermGoal (user_id FK)
2. LongTermGoal 1:* LongTermGoal (parent_goal_id FK, hierarchical)
3. User 1:* Skill (user_id FK)
4. Skill 1:* SkillEvidence (skill_id FK)
5. User 1:* Task (user_id FK)
6. LongTermGoal 1:* Task (goal_id FK, nullable)
7. Task 1:* TaskFeedback (task_id FK)
8. User 1:* DailyPlan (user_id FK)
9. DailyPlan 1:* DailyPlanTask (daily_plan_id FK)
10. Task 1:* DailyPlanTask (task_id FK)
11. User 1:* WeeklyPlan (user_id FK)
12. User 1:* WeeklyReview (user_id FK)
13. User 1:* EngineeringJournalEntry (user_id FK)
14. User 1:* Interview (user_id FK)
15. User 1:* Application (user_id FK)
16. User 1:* PlanningDecision (user_id FK)
17. User 1:* Resource (user_id FK, nullable)

## Indexes (for performance)

- ix_user_email (unique)
- ix_longtermgoal_user_id
- ix_longtermgoal_status
- ix_longtermgoal_target_date
- ix_skill_user_id
- ix_skill_name
- ix_skill_category
- ix_skill_evidence_skill_id
- ix_skill_evidence_timestamp
- ix_task_user_id
- ix_task_goal_id
- ix_task_status
- ix_task_scheduled_for
- ix_taskfeedback_task_id
- ix_dailyplan_user_id
- ix_dailyplan_plan_date
- ix_dailyplantask_daily_plan_id
- ix_dailyplantask_task_id
- ix_weeklyplan_user_id
- ix_weeklyplan_week_start_date
- ix_weeklyreview_user_id
- ix_weeklyreview_week_start_date
- ix_engineeringjournal_user_id
- ix_engineeringjournal_created_at
- ix_interview_user_id
- ix_interview_company_name
- ix_interview_interview_date
- ix_application_user_id
- ix_application_company_name
- ix_application_application_date
- ix_planningdecision_user_id
- ix_planningdecision_decision_date

## Constraints

1. LongTermGoal.target_date >= created_at::date
2. Task.estimated_duration_minutes > 0
3. Task.actual_duration_minutes >= 0 (when set)
4. TaskFeedback.difficulty_rating BETWEEN 1 AND 5
- TaskFeedback.confidence_rating BETWEEN 1 AND 5
- TaskFeedback.time_spent_minutes >= 0
5. DailyPlan.total_available_minutes >= 0
6. DailyPlan.total_estimated_minutes >= 0
7. DailyPlan.total_actual_minutes >= 0 (when set)
8. WeeklyReview.energy_this_week BETWEEN 1 AND 5
9. WeeklyReview.confidence_this_week BETWEEN 1 AND 5
10. PlanningDecision.changed_entity_type IN ('daily_plan', 'weekly_plan', 'skill_allocation', 'goal_priority', etc.)

## Notes on Specific Requirements

### Goal Hierarchy
- Supports arbitrary depth via self-referential parent_goal_id
- depth_level calculated as distance from root (0 = top-level)
- Can have circular reference prevention via application logic or check constraint

### Evidence Tracking
- SkillEvidence stores granular evidence (individual problems, designs, etc.)
- Confidence score calculated from evidence using deterministic algorithm
- Learning velocity calculated from rate of evidence accumulation over time

### Time Tracking
- Tasks have estimated vs actual duration
- Daily plans track total estimated vs actual time
- Enables planning accuracy measurement

### Flexibility
- JSONB fields allow for evolving schemas without migrations
- Polymorphic references via reference_id + source/type fields
- Tags and related skills as arrays for flexible querying

### Auditability
- All entities have created_at/updated_at
- PlanningDecision table captures automatic adjustments with reasons
- Goal lifecycle preserves original dates and rescheduling history