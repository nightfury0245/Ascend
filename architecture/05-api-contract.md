# API Contract: Engineering Cockpit

## Base Path
All endpoints use `/api` prefix

## Authentication
### POST /auth/login
**Request:**
```json
{
  "email": "string",
  "password": "string"
}
```
**Response (200):**
```json
{
  "token": "string (JWT)",
  "user": {
    "id": "UUID",
    "email": "string",
    "full_name": "string",
    "timezone": "string"
  }
}
```

### POST /auth/register
**Request:**
```json
{
  "email": "string",
  "password": "string",
  "full_name": "string"
}
```
**Response (201):**
```json
{
  "message": "User created successfully",
  "user": {
    "id": "UUID",
    "email": "string",
    "full_name": "string"
  }
}
```

## Goals
### POST /goals
**Request:**
```json
{
  "title": "string",
  "description": "text",
  "priority": "low|medium|high|critical",
  "target_date": "date (ISO format)",
  "category": "career|engineering_evidence|personal_execution",
  "success_criteria": "array of strings",
  "parent_goal_id": "UUID|null"
}
```
**Response (201):**
```json
{
  "id": "UUID",
  "user_id": "UUID",
  "title": "string",
  "description": "text",
  "priority": "string",
  "target_date": "date",
  "status": "string",
  "category": "string",
  "success_criteria": "array",
  "parent_goal_id": "UUID|null",
  "depth_level": "integer",
  "created_at": "timestamp"
}
```

### GET /goals
**Response (200):**
```json
{
  "goals": [
    {
      "id": "UUID",
      "user_id": "UUID",
      "title": "string",
      "description": "text",
      "priority": "string",
      "target_date": "date",
      "status": "string",
      "category": "string",
      "success_criteria": "array",
      "parent_goal_id": "UUID|null",
      "depth_level": "integer",
      "created_at": "timestamp",
      "updated_at": "timestamp"
    }
  ]
}
```

### PATCH /goals/{id}
**Request:**
```json
{
  "title": "string|null",
  "description": "text|null",
  "priority": "string|null",
  "target_date": "date|null",
  "category": "string|null",
  "status": "string|null",
  "success_criteria": "array|null",
  "parent_goal_id": "UUID|null"
}
```
**Response (200):**
```json
{
  "id": "UUID",
  "updated": true
}
```

### DELETE /goals/{id}
**Response (204):**
```json
// No content
```

## Tasks
### POST /tasks
**Request:**
```json
{
  "title": "string",
  "description": "text",
  "estimated_duration_minutes": "integer",
  "difficulty_level": "string",
  "goal_id": "UUID|null",
  "scheduled_for": "date"
}
```
**Response (201):**
```json
{
  "id": "UUID",
  "user_id": "UUID",
  "goal_id": "UUID|null",
  "title": "string",
  "description": "text",
  "estimated_duration_minutes": "integer",
  "actual_duration_minutes": "integer",
  "difficulty_level": "string",
  "status": "pending",
  "scheduled_for": "date",
  "started_at": "timestamp|null",
  "completed_at": "timestamp|null",
  "created_at": "timestamp",
  "updated_at": "timestamp"
}
```

### POST /tasks/{id}/complete
**Request:**
```json
{
  "actual_duration_minutes": "integer",
  "difficulty_rating": "integer (1-5)",
  "confidence_rating": "integer (1-5)",
  "time_spent_minutes": "integer",
  "help_needed": "string (none|hint|solution)",
  "energy_level": "string (low|medium|high)",
  "what_made_difficult": "text"
}
```
**Response (200):**
```json
{
  "id": "UUID",
  "status": "completed",
  "completed_at": "timestamp",
  "actual_duration_minutes": "integer",
  "difficulty_rating": "integer",
  "confidence_rating": "integer"
}
```

### GET /tasks
**Response (200):**
```json
{
  "tasks": [
    {
      "id": "UUID",
      "user_id": "UUID",
      "goal_id": "UUID|null",
      "title": "string",
      "description": "text",
      "estimated_duration_minutes": "integer",
      "actual_duration_minutes": "integer",
      "difficulty_level": "string",
      "status": "string",
      "scheduled_for": "date",
      "started_at": "timestamp",
      "completed_at": "timestamp",
      "created_at": "timestamp",
      "updated_at": "timestamp"
    }
  ]
}
```

## Daily Planning
### GET /daily-plan
**Response (200):**
```json
{
  "plan_date": "date",
  "total_available_minutes": "integer",
  "core_goals": [
    {
      "task_id": "UUID",
      "title": "string",
      "estimated_duration_minutes": "integer",
      "status": "string"
    }
  ],
  "bonus_goals": [
    {
      "task_id": "UUID",
      "title": "string",
      "status": "string"
    }
  ]
}
```

### POST /daily-plan/generate
**Request:**
```json
{
  "date": "date",
  "available_time_minutes": "integer",
  "energy_level": "string (low|medium|high)",
  "recent_performance": {
    "graph_success_rate": "percentage",
    "system_design_consistency": "percentage",
    "recent_failures": "integer"
  }
}
```
**Response (201):**
```json
{
  "plan_date": "date",
  "total_estimated_minutes": "integer",
  "core_goals": [
    {
      "task_id": "UUID",
      "title": "string",
      "estimated_duration_minutes": "integer",
      "reason": "string"
    }
  ],
  "bonus_goals": [
    {
      "task_id": "UUID",
      "title": "string",
      "description": "string"
    }
  ],
  "reasoning": "string"
}
```

## Feedback
### POST /tasks/{id}/feedback
**Request:**
```json
{
  "completed": "yes|partial|no",
  "difficulty_rating": "integer (1-5)",
  "confidence_rating": "integer (1-5)",
  "time_spent_minutes": "integer",
  "help_needed": "string (none|hint|solution)",
  "energy_level": "string (low|medium|high)",
  "what_made_difficult": "text"
}
```
**Response (200):**
```json
{
  "id": "UUID",
  "status": "updated"
}
```

## Weekly Planning
### GET /weekly-plan
**Response (200):**
```json
{
  "week_start_date": "date",
  "week_end_date": "date",
  "total_available_minutes_per_day": "integer",
  "allocations": {
    "dsa": "integer",
    "system_design": "integer",
    "backend": "integer",
    "ai_production": "integer",
    "applications": "integer"
  },
  "primary_objective": "string",
  "status": "string"
}
```

### POST /weekly-review
**Request:**
```json
{
  "week_start_date": "date"
}
```
**Response (200):**
```json
{
  "wins": "text",
  "problems": "text",
  "pattern": "text",
  "adjustment": "text",
  "next_week_focus": "text"
}
```

## Engineering Journal
### GET /engineering-entries
**Response (200):**
```json
{
  "entries": [
    {
      "id": "UUID",
      "title": "string",
      "problem_statement": "text",
      "context": "text",
      "decision_taken": "text",
      "created_at": "timestamp"
    }
  ]
}
```

### POST /engineering-entries
**Request:**
```json
{
  "title": "string",
  "problem_statement": "text",
  "context": "text",
  "constraints": "array of strings",
  "options_considered": "array of strings",
  "decision_taken": "text",
  "reasoning": "text",
  "implementation_details": "text",
  "failure_points": "array of strings",
  "measurements": "JSON object",
  "result": "text",
  "lessons_learned": "array of strings",
  "tags": "array of strings",
  "related_skills": "array of UUIDs"
}
```
**Response (201):**
```json
{
  "id": "UUID",
  "created_at": "timestamp"
}
```

## Interview Tracking
### GET /interviews
**Response (200):**
```json
{
  "interviews": [
    {
      "id": "UUID",
      "user_id": "UUID",
      "company_name": "string",
      "role_title": "string",
      "interview_date": "date",
      "stage": "string",
      "result": "string",
      "questions_asked": "array",
      "dsa_performance": "text",
      "system_design_performance": "text",
      "backend_performance": "text",
      "behavioral_performance": "text",
      "feedback_received": "text",
      "weaknesses_identified": "array",
      "follow_up_actions": "array",
      "created_at": "timestamp",
      "updated_at": "timestamp"
    }
  ]
}
```

### POST /interviews
**Request:**
```json
{
  "user_id": "UUID",
  "company_name": "string",
  "role_title": "string",
  "interview_date": "date",
  "stage": "string",
  "result": "string",
  "questions_asked": "array",
  "dsa_performance": "text",
  "system_design_performance": "text",
  "backend_performance": "text",
  "behavioral_performance": "text",
  "feedback_received": "text",
  "weaknesses_identified": "array",
  "follow_up_actions": "array"
}
```
**Response (201):**
```json
{
  "id": "UUID",
  "created_at": "timestamp"
}
```

## Application Tracking
### GET /applications
**Response (200):**
```json
{
  "applications": [
    {
      "id": "UUID",
      "user_id": "UUID",
      "company_name": "string",
      "role_title": "string",
      "location": "string",
      "compensation": "string",
      "application_date": "date",
      "stage": "string",
      "status": "string",
      "interview_dates": "array",
      "referral": "string",
      "resume_version": "string",
      "notes": "text",
      "created_at": "timestamp",
      "updated_at": "timestamp"
    }
  ]
}
```

### POST /applications
**Request:**
```json
{
  "user_id": "UUID",
  "company_name": "string",
  "role_title": "string",
  "location": "string",
  "compensation": "string",
  "application_date": "date",
  "stage": "string",
  "status": "string",
  "interview_dates": "array",
  "referral": "string",
  "resume_version": "string",
  "notes": "text"
}
```
**Response (201):**
```json
{
  "id": "UUID",
  "created_at": "timestamp"
}
```

## Dashboard
### GET /dashboard
**Response (200):**
```json
{
  "interview_readiness": "percentage",
  "current_focus": "string",
  "today's_core_goals": [
    {
      "task_id": "UUID",
      "title": "string",
      "status": "string"
    }
  ],
  "today's_bonus_goals": [
    {
      "task_id": "UUID",
      "title": "string",
      "status": "string"
    }
  ],
  "weekly_progress": {
    "core_goals_completed": "integer",
    "bonus_goals_completed": "integer",
    "total_planned": "integer"
  },
  "skill_weaknesses": [
    {
      "skill_id": "UUID",
      "name": "string",
      "confidence_score": "decimal"
    }
  ],
  "recent_wins": [
    {
      "title": "string",
      "date": "date"
    }
  ],
  "upcoming_interviews": [
    {
      "company": "string",
      "role": "string",
      "date": "date"
    }
  ],
  "application_pipeline": {
    "applications": "integer",
    "interviews": "integer",
    "offers": "integer"
  },
  "engineering_evidence": {
    "journal_entries": "integer",
    "projects": "integer"
  }
}
```

## Security
All endpoints require authentication except:
- POST /auth/register (public)
- GET /daily-plan (if implemented with session)
- GET /dashboard (protected)

All requests must validate:
- JWT token in Authorization header
- Input schema validation
- User ownership for mutable resources
- Rate limiting (100 requests/minute per user)

## Error Handling
Standard JSON error response:
```json
{
  "error": "string",
  "message": "string",
  "details": "object (optional)"
}
```

HTTP status codes:
- 400: Validation error
- 401: Unauthorized
- 403: Forbidden
- 404: Not found
- 409: Conflict (e.g., duplicate goal)
- 500: Internal server error