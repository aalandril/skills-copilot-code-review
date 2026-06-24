# Mergington High School Activities API

FastAPI application for managing extracurricular activities and school announcements.

## Features

- View activities with day/time filters
- Teacher-authenticated student registration and unregistration
- Teacher login/session validation
- Database-driven announcement banner
- Authenticated announcement management (create, update, delete)

## Getting Started

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Run the app from the `src` directory:

   ```bash
   uvicorn app:app --reload
   ```

3. Open:
- Swagger docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### Activities

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| GET | `/activities` | Get all activities (supports `day`, `start_time`, `end_time` query filters) |
| GET | `/activities/days` | Get all unique schedule days |
| POST | `/activities/{activity_name}/signup?email=...&teacher_username=...` | Register a student in an activity (teacher auth required) |
| POST | `/activities/{activity_name}/unregister?email=...&teacher_username=...` | Remove a student from an activity (teacher auth required) |

### Authentication

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| POST | `/auth/login?username=...&password=...` | Authenticate teacher/admin |
| GET | `/auth/check-session?username=...` | Validate existing user session |

### Announcements

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| GET | `/announcements` | Get active announcements for public banner |
| GET | `/announcements?include_inactive=true&teacher_username=...` | Get all announcements (teacher auth required) |
| POST | `/announcements?title=...&message=...&expires_at=YYYY-MM-DD&starts_at=YYYY-MM-DD&teacher_username=...` | Create announcement (`expires_at` required, `starts_at` optional) |
| PUT | `/announcements/{announcement_id}?title=...&message=...&expires_at=YYYY-MM-DD&starts_at=YYYY-MM-DD&teacher_username=...` | Update announcement |
| DELETE | `/announcements/{announcement_id}?teacher_username=...` | Delete announcement |

## Data Model

Data is stored in MongoDB (`mergington_high`) with seeded examples in `backend/database.py`.

- `activities`: activity details and participant lists
- `teachers`: teacher/admin accounts and role metadata
- `announcements`: announcement title/message plus `starts_at` and `expires_at`
