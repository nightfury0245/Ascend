# Database Schema: Engineering Cockpit

## PostgreSQL 15+ Schema Definition

### Core Tables

#### users
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    timezone VARCHAR(100) NOT NULL DEFAULT 'Asia/Kolkata',
    available_daily_time_minutes INTEGER DEFAULT 120,
    energy_level_preference VARCHAR(20) NOT NULL DEFAULT 'medium',
    protected_commitments JSONB,
    onboarded_at TIMESTAMPTZ
);
```

#### long_term_goals
```sql
CREATE TABLE long_term_goals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    priority VARCHAR(20) NOT NULL DEFAULT 'medium',
    target_date DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'not_started',
    category VARCHAR(50) NOT NULL,
    success_criteria JSONB,
    parent_goal_id UUID REFERENCES long_term_goals(id) ON DELETE SET NULL,
    depth_level INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### skills
```sql
CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    current_state VARCHAR(50) NOT NULL DEFAULT 'unknown',
    confidence_score DECIMAL(3,2),
    learning_velocity DECIMAL(5,4),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, name)
);
```

#### skill_evidence
```sql
CREATE TABLE skill_evidence (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    evidence_type VARCHAR(100) NOT NULL,
    description TEXT,
    context JSONB,
    metrics JSONB,
    timestamp TIMESTAMPTZ NOT NULL,
    source VARCHAR(50) NOT NULL,
    reference_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### tasks
```sql
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    goal_id UUID REFERENCES long_term_goals(id) ON DELETE SET NULL,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    estimated_duration_minutes INTEGER NOT NULL CHECK (estimated_duration_minutes > 0),
    actual_duration_minutes INTEGER CHECK (actual_duration_minutes >= 0),
    difficulty_level VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    scheduled_for DATE NOT NULL,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### task_feedback
```sql
CREATE TABLE task_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    completed VARCHAR(10) NOT NULL CHECK (completed IN ('yes', 'partial', 'no')),
    difficulty_rating INTEGER NOT NULL CHECK (difficulty_rating BETWEEN 1 AND 5),
    confidence_rating INTEGER NOT NULL CHECK (confidence_rating BETWEEN 1 AND 5),
    time_spent_minutes INTEGER NOT NULL CHECK (time_spent_minutes >= 0),
    help_needed VARCHAR(20) NOT NULL CHECK (help_needed IN ('none', 'hint', 'solution')),
    energy_level VARCHAR(20) NOT NULL CHECK (energy_level IN ('low', 'medium', 'high')),
    what_made_difficult TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(task_id)
);
```

#### daily_plans
```sql
CREATE TABLE daily_plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_date DATE NOT NULL,
    total_available_minutes INTEGER NOT NULL CHECK (total_available_minutes >= 0),
    total_estimated_minutes INTEGER NOT NULL CHECK (total_estimated_minutes >= 0),
    total_actual_minutes INTEGER CHECK (total_actual_minutes >= 0),
    core_goals_completed INTEGER NOT NULL DEFAULT 0,
    core_goals_total INTEGER NOT NULL DEFAULT 0,
    bonus_goals_completed INTEGER NOT NULL DEFAULT 0,
    bonus_goals_total INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    generation_reasoning TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, plan_date)
);
```

#### daily_plan_tasks
```sql
CREATE TABLE daily_plan_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    daily_plan_id UUID NOT NULL REFERENCES daily_plans(id) ON DELETE CASCADE,
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    is_core_goal BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(daily_plan_id, task_id)
);
```

#### weekly_plans
```sql
CREATE TABLE weekly_plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week_start_date DATE NOT NULL,
    week_end_date DATE NOT NULL,
    total_available_minutes_per_day INTEGER NOT NULL,
    allocations JSONB,
    primary_objective TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    generated_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, week_start_date)
);
```

#### weekly_reviews
```sql
CREATE TABLE weekly_reviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week_start_date DATE NOT NULL,
    week_end_date DATE NOT NULL,
    accomplishments TEXT,
    what_became_easier TEXT,
    what_remained_difficult TEXT,
    what_you_avoided TEXT,
    what_surprised_you TEXT,
    what_should_change_next_week TEXT,
    energy_this_week INTEGER CHECK (energy_this_week BETWEEN 1 AND 5),
    confidence_this_week INTEGER CHECK (confidence_this_week BETWEEN 1 AND 5),
    analysis_wins TEXT,
    analysis_problems TEXT,
    analysis_patterns TEXT,
    analysis_adjustments TEXT,
    next_week_focus TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, week_start_date)
);
```

#### planning_decisions
```sql
CREATE TABLE planning_decisions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    decision_date DATE NOT NULL,
    changed_entity_type VARCHAR(50) NOT NULL,
    changed_entity_id UUID,
    changed_field VARCHAR(100) NOT NULL,
    old_value TEXT,
    new_value TEXT,
    reason JSONB,
    expected_outcome TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### engineering_journal_entries
```sql
CREATE TABLE engineering_journal_entries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    problem_statement TEXT,
    context TEXT,
    constraints JSONB,
    options_considered JSONB,
    decision_taken TEXT,
    reasoning TEXT,
    implementation_details TEXT,
    failure_points JSONB,
    measurements JSONB,
    result TEXT,
    lessons_learned JSONB,
    tags JSONB,
    related_skills JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### interviews
```sql
CREATE TABLE interviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_name VARCHAR(255) NOT NULL,
    role_title VARCHAR(255) NOT NULL,
    interview_date DATE NOT NULL,
    stage VARCHAR(50) NOT NULL,
    result VARCHAR(20) NOT NULL,
    questions_asked JSONB,
    dsa_performance TEXT,
    system_design_performance TEXT,
    backend_performance TEXT,
    behavioral_performance TEXT,
    feedback_received TEXT,
    weaknesses_identified JSONB,
    follow_up_actions JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### applications
```sql
CREATE TABLE applications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_name VARCHAR(255) NOT NULL,
    role_title VARCHAR(255) NOT NULL,
    location VARCHAR(255),
    compensation VARCHAR(255),
    application_date DATE NOT NULL,
    stage VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    interview_dates JSONB,
    referral VARCHAR(255),
    resume_version VARCHAR(100),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

## Indexes

### Primary Indexes
- ix_users_email (unique)
- ix_goals_user_id, ix_goals_status, ix_goals_target_date, ix_goals_parent_id
- ix_skills_user_id, ix_skills_category, ix_skills_name
- ix_evidence_skill_id, ix_evidence_timestamp
- ix_tasks_user_id, ix_tasks_goal_id, ix_tasks_status, ix_tasks_scheduled_for
- ix_feedback_task_id
- ix_dailyplans_user_id, ix_dailyplans_plan_date
- ix_dailyplantasks_dailyplan_id, ix_dailyplantasks_task_id
- ix_weeklyplans_user_id, ix_weeklyplans_week_start_date
- ix_weeklyreviews_user_id, ix_weeklyreviews_week_start_date
- ix_planningdecisions_user_id, ix_planningdecisions_decision_date
- ix_journal_user_id, ix_journal_created_at, ix_journal_tags (GIN)
- ix_interviews_user_id, ix_interviews_company, ix_interviews_date
- ix_applications_user_id, ix_applications_company, ix_applications_date

## Views

### user_dashboard
Combines user stats: active goals, total skills, tasks completed week, upcoming interviews

### skill_confidence_overview
Aggregates skill evidence count, last evidence date, confidence scores

## Constraints & Triggers

- updated_at automatic trigger for all tables with timestamp tracking
- Check constraints for enum-like values (status, priority, ratings)
- Foreign key cascades for data integrity
- Unique constraints (user_email, user_skill_name, user_date_plan)
- JSONB validation via application layer

## Notes

- All timestamps in UTC (Timestamptz)
- UUID primary keys for scalability
- JSONB for flexible schema evolution
- GIN indexes for tag arrays
- Soft deletes via is_active flags where appropriate
- Planning decisions table enables full audit trail