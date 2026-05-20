# DevFlow - Project Management System Reference Guide
This document serves as a comprehensive system map and developer playbook for **DevFlow**, a Django-based project management application designed for software developers and teams. Any LLM or developer can read this file to understand the system architecture, database models, route registrations, styling patterns, and background workflows to start building immediately without reading the entire codebase.

---

## 1. System Metadata & Technical Stack

- **Core Framework**: Django 5.0.14
- **Language**: Python (virtual environment in `.\venv`)
- **Database**: SQLite (`db.sqlite3`)
- **Background Worker System**: Celery 5.6.3 (using Redis as the message broker and results backend)
- **CSS / Styling**: Tailwind CSS (loaded via CDN in `base.html` with custom classes and components)
- **Icons**: Lucide Icons (loaded via CDN)
- **Environment Management**: `python-decouple` (reads configurations from `.env`)

---

## 2. Directory Structure & App Architecture

```text
devflow/
│
├── config/                  # Core Django configurations
│   ├── settings.py          # Settings, INSTALLED_APPS, Celery/Email setups
│   ├── urls.py              # Root URL registry (aggregates sub-app URLs)
│   ├── celery.py            # Celery app initialization & auto-discovery
│   └── wsgi.py / asgi.py    # WSGI/ASGI entrypoints
│
├── accounts/                # User authentication, roles, and profiles
│   ├── models.py            # Custom User model (UUID-based, roles, theme)
│   ├── views.py             # Login, register, profile update, AJAX theme toggle
│   ├── urls.py              # Accounts routes
│   └── forms.py             # Auth & profile forms
│
├── projects/                # Core PMS models and views
│   ├── models.py            # ProjectIdea, Project, ProjectMember, Module, Feature, Step
│   ├── views.py             # Dashboard, ideas, project flow, modules/features/steps management
│   ├── urls.py              # PM URLs (dashboard, idea, projects, modules, features, steps)
│   └── forms.py             # Project-related forms
│
├── ai_agents/               # Project-associated AI agent profiles
│   ├── models.py            # AIAgent model (fields for provider, focus, instructions)
│   ├── views.py             # List and register agents per project
│   ├── urls.py              # Agents routes
│   └── forms.py             # AIAgent registration form
│
├── calendar_booking/        # Booking slots & schedule tracking
│   ├── models.py            # WorkSession (tracks tasks and timings)
│   ├── views.py             # Session book, edit, cancel, schedule helpers
│   ├── tasks.py             # Celery async task for email reminders
│   ├── urls.py              # Calendar routes
│   └── forms.py             # Work session forms (filtered dropdowns)
│
├── notifications/           # User alert logging
│   ├── models.py            # Notification model
│   └── urls.py / views.py   # AJAX mark-as-read endpoint
│
├── templates/               # HTML Templates
│   ├── base.html            # Main boilerplate (Tailwind styles, nav sidebar, light/dark theme script)
│   ├── accounts/            # Login, register, profile html files
│   ├── calendar/            # Work session list, book/edit forms
│   ├── dashboard/           # Home dashboard view
│   └── projects/            # Idea vault, project detail/edit, flow, members, features, modules
│
├── media/                   # Uploaded media (avatars, covers, idea references, feature references)
├── venv/                    # Virtual environment directory
├── .env                     # Configuration variables (keys, DB, Redis, SMTP settings)
└── manage.py                # Django CLI admin entrypoint
```

---

## 3. Database Schema & Data Models

### `accounts.User` (Extends `AbstractUser`)
Represents system users. Custom field overrides include:
- `id` (`UUIDField`): Primary key, default auto-generated UUID.
- `email` (`EmailField`): Unique. Used as the `USERNAME_FIELD`.
- `avatar` (`ImageField`): User picture (`avatars/`).
- `bio` (`TextField`): Max 300 chars.
- `role` (`CharField`): Choices: `admin`, `member` (default).
- `theme` (`CharField`): Choices: `dark` (default), `light`.
- **Properties**:
  - `display_name`: Returns `get_full_name()` or fallback to `username`.

### `projects.ProjectIdea` (Idea Vault)
Captures raw developer thoughts before they become formal projects.
- `owner` (`ForeignKey` -> `User`): Creator of the idea.
- `title` (`CharField`): Name of the idea.
- `raw_desc` (`TextField`): Brain dump details.
- `ref_links` (`JSONField`): Array of reference URLs.
- `ref_image` (`ImageField`): Optional reference screenshots (`idea_refs/`).
- `module_sketch` (`TextField`): Rough module notes.
- `converted_to` (`OneToOneField` -> `Project`, optional): Points to the converted project.
- **Properties**:
  - `is_converted`: Boolean checking if `converted_to` is populated.

### `projects.Project`
Core container representing a software project.
- `id` (`UUIDField`): Primary key, auto-generated.
- `owner` (`ForeignKey` -> `User`): Project creator.
- `name` (`CharField`): Title of the project.
- `description` (`TextField`): Project overview.
- `ref_url` (`URLField`): Design, repository, or external URL.
- `cover_image` (`ImageField`): Banner image (`project_covers/`).
- `category` (`CharField`): Choices: `solo` (default), `group`.
- `status` (`CharField`): Choices: `idea`, `planning` (default), `active`, `paused`, `done`.
- `phase` (`CharField`): Choices: `ideation` (default), `design`, `development`, `testing`, `launch`.
- `start_date` / `target_date` (`DateField`): Milestones.
- `related_projects` (`ManyToManyField` -> `self`): Symmetrical relationships.
- **Properties**:
  - `progress_percent`: Computes integer percentage of completed features.
  - `members_list`: Selects related member profiles.

### `projects.ProjectMember`
Binds users to group projects. Unique constraint on `(project, user)`.
- `project` (`ForeignKey` -> `Project`): Associated project.
- `user` (`ForeignKey` -> `User`): Teammate profile.
- `role` (`CharField`): Choices: `lead`, `backend`, `frontend`, `fullstack` (default), `design`, `devops`, `docs`.

### `projects.Module`
High-level module / feature category under a project (e.g., Auth, Database, Payments).
- `project` (`ForeignKey` -> `Project`): Associated project.
- `name` (`CharField`): Module name.
- `description` (`TextField`): Scope summary.
- `assigned_to` (`ForeignKey` -> `User`, optional): Owner.
- `status` (`CharField`): Choices: `todo` (default), `in_progress`, `review`, `done`.
- `order` (`PositiveIntegerField`): Sort order (default `0`).
- **Properties**:
  - `progress_percent`: Computes integer percentage of completed features within this module.

### `projects.Feature`
Detailed features belonging to a Module.
- `module` (`ForeignKey` -> `Module`): Parent module.
- `name` (`CharField`): Feature title.
- `description` (`TextField`): Details or requirements.
- `ref_url` / `ref_image` (`URLField` / `ImageField`): Supplemental spec assets.
- `assigned_to` (`ForeignKey` -> `User`, optional): Assignee.
- `status` (`CharField`): Choices: `todo` (default), `in_progress`, `review`, `done`.
- `priority` (`CharField`): Choices: `low`, `medium` (default), `high`, `critical`.
- `timeline_start` / `timeline_end` (`DateField`): Milestone windows.
- `ai_agent` (`ForeignKey` -> `ai_agents.AIAgent`, optional): Assigned agent.
- `order` (`PositiveIntegerField`): Sorting order.
- **Properties**:
  - `steps_done` / `steps_total`: Steps counts.

### `projects.Step`
Granular checklists or subtasks under a Feature.
- `feature` (`ForeignKey` -> `Feature`): Parent feature.
- `title` (`CharField`): Description of step.
- `is_done` (`BooleanField`): Completion state.
- `order` (`PositiveIntegerField`): Sort index.

### `ai_agents.AIAgent`
Virtual developer personas assigned to implement features.
- `project` (`ForeignKey` -> `Project`): Scope boundaries.
- `created_by` (`ForeignKey` -> `User`): Creator.
- `name` (`CharField`): Custom name.
- `provider` (`CharField`): Choices: `claude`, `openai`, `gemini`, `copilot`, `grok`, `custom`.
- `role_focus` (`CharField`): Choices: `backend`, `frontend`, `fullstack`, `devops`, `design`, `docs`, `testing`.
- `model_version` (`CharField`): Text label (e.g. `claude-sonnet-4-5`).
- `system_prompt` (`TextField`): Operational constraints/system instructions.
- `avatar_color` (`CharField`): Hex color (default `#6c8ef5`).
- **Properties**:
  - `provider_icon`: Emits representative emoji (🤖, ⚡, 💎, 🐙, 🌟, 🔧).

### `calendar_booking.WorkSession`
Calendar entries for user work sprints. Can trigger reminders.
- `user` (`ForeignKey` -> `User`): Sprinter.
- `project` (`ForeignKey` -> `Project`): Associated project.
- `module` / `feature` (`ForeignKey` -> `Module`/`Feature`, optional): Specific contexts.
- `title` (`CharField`): Session title.
- `notes` (`TextField`): Workspace goals.
- `start_time` / `end_time` (`DateTimeField`): Bookings.
- `reminder_minutes` (`PositiveIntegerField`): Warning threshold (default `15`).
- `reminder_sent` (`BooleanField`): Avoids duplicate reminders.
- `email_confirmed` (`BooleanField`): Checks confirmation status.
- `calendar_event_id` (`CharField`): ID for sync external calendars.
- **Properties**:
  - `duration_minutes`: Computed sprint window.
  - `is_upcoming` / `is_past`: Helper booleans.

### `notifications.Notification`
Action notifications pushed to users.
- `user` (`ForeignKey` -> `User`): Recipient.
- `type` (`CharField`): Choices: `session_reminder`, `member_joined`, `feature_assigned`, `project_update`.
- `title` (`CharField`) / `body` (`TextField`): Details.
- `link` (`CharField`): Navigation destination.
- `is_read` (`BooleanField`): Toggle state.

---

## 4. URL Route Registry

All pages (except public authentication routes) require user login (`@login_required`).

| App | Route Pattern | View Name | Purpose |
| :--- | :--- | :--- | :--- |
| **accounts** | `/accounts/register/` | `register` | User sign-up |
| **accounts** | `/accounts/login/` | `login` | User sign-in |
| **accounts** | `/accounts/logout/` | `logout` | Session termination |
| **accounts** | `/accounts/profile/` | `profile` | Edit avatar, bio, profile details |
| **accounts** | `/accounts/theme/` | `theme_toggle` | Toggle light/dark preference (Supports AJAX POST) |
| **projects** | `/dashboard/` or `/` | `dashboard` / `home` | Landing dashboard (counters, summaries, ideas, sessions) |
| **projects** | `/ideas/` | `idea_list` | View personal Idea Vault |
| **projects** | `/ideas/new/` | `idea_create` | Add a new project idea |
| **projects** | `/ideas/<int:pk>/` | `idea_detail` | View full details of a project idea |
| **projects** | `/ideas/<int:pk>/convert/` | `idea_convert` | Instantiate Project from Idea Vault |
| **projects** | `/projects/` | `project_list` | Filterable project list |
| **projects** | `/projects/new/` | `project_create` | Start blank project |
| **projects** | `/projects/<uuid:pk>/` | `project_detail` | Main hub: Modules, features, associated agents & calendar details |
| **projects** | `/projects/<uuid:pk>/edit/` | `project_edit` | Edit core metadata |
| **projects** | `/projects/<uuid:pk>/delete/` | `project_delete` | Delete project (requires POST confirmation) |
| **projects** | `/projects/<uuid:pk>/flow/` | `project_flow` | Visual chart of tasks mapped by timeline start date |
| **projects** | `/projects/<uuid:pk>/members/` | `member_manage` | Invite project members (by email) and assign project roles |
| **projects** | `/projects/<uuid:pk>/members/<int:member_pk>/remove/` | `member_remove` | Remove project membership |
| **projects** | `/projects/<uuid:pk>/modules/` | `module_list` | Modules listing & creation page |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/edit/` | `module_edit` | Update module name, assignee, status |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/delete/` | `module_delete` | Delete module |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/features/` | `feature_list` | Features listing & creation page |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/` | `feature_detail` | Detailed view of feature + step manager |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/edit/` | `feature_edit` | Edit feature configuration (assignee, AI agents) |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/delete/` | `feature_delete` | Delete feature |
| **projects** | `/projects/<uuid:pk>/modules/<int:module_pk>/features/<int:feature_pk>/steps/<int:step_pk>/toggle/` | `step_toggle` | Flip completion boolean on step |
| **ai_agents** | `/projects/<uuid:project_pk>/agents/` | `agent_list` | Register & list AI Agents |
| **ai_agents** | `/projects/<uuid:project_pk>/agents/<int:pk>/delete/` | `agent_delete` | Remove agent registration |
| **calendar** | `/calendar/` | `session_list` | View past & upcoming work sessions |
| **calendar** | `/calendar/book/` | `session_book` | Book a work slot |
| **calendar** | `/calendar/book/feature/<int:feature_pk>/` | `session_book` | Book a work slot pre-linked to a feature |
| **calendar** | `/calendar/<uuid:pk>/edit/` | `session_edit` | Edit work session details |
| **calendar** | `/calendar/<uuid:pk>/cancel/` | `session_cancel` | Remove calendar slot |
| **notifications** | `/notifications/<int:pk>/read/` | `notification_read` | Mark alert notification as read (JSON view) |

---

## 5. Frontend Theme & Styling Guide

Styling combines a **Tailwind CSS CDN** configuration in [templates/base.html](file:///d:/bussiness/PC_managment/devflow/templates/base.html) with core customized theme styles:

- **Theme Transition (Dark/Light)**:
  - Theme state is stored in `localStorage` under key `theme`.
  - It resolves to class `dark` or `light` on the root `<html>` element.
  - The script in `<head>` runs immediately to avoid visual flicker during load.
  - Silent syncs happen via `toggleTheme()` hitting the URL `{% url 'theme_toggle' %}` via AJAX POST (including CSRF header).

- **Core Styling Classes (in `base.html` style blocks)**:
  - `.nav-link`: Responsive sidebar navigation button. Active state styles using `#6c8ef5`.
  - `.btn-primary`: Bright blue button background `#6c8ef5` transitioning to hover `#4f6ef0`.
  - `.btn-secondary`: Sleek dark-mode card style button with border `rgba(255, 255, 255, 0.08)`.
  - `.btn-danger`: Red background tint with custom hover transitions.
  - `.card`: Dark background `#1a1e26` with border `rgba(255, 255, 255, 0.07)`.
  - `.form-input`: Dark-input wrapper with focal glow transitions on select/input focus.
  - **Badge Utilities**:
    - `.badge-blue`: `rgba(108, 142, 245, 0.12)` background, text `#93aeff`
    - `.badge-green`: `rgba(79, 209, 165, 0.1)` background, text `#4fd1a5`
    - `.badge-amber`: `rgba(245, 166, 35, 0.1)` background, text `#f5a623`
    - `.badge-red`: `rgba(239, 68, 68, 0.1)` background, text `#f87171`
    - `.badge-purple`: `rgba(167, 139, 250, 0.1)` background, text `#a78bfa`
    - `.badge-gray`: `rgba(255, 255, 255, 0.06)` background, text `#9ca3af`

---

## 6. Celery Background Worker & Async Tasks

The calendar app uses **Celery** with **Redis** to dispatch email reminder alerts.

### Sequence Workflow:
1. **Creation**: When a user books/edits a `WorkSession`, the system calls `_schedule_reminder(session)`.
2. **Scheduling**: It checks if the calculated notification time (`session.start_time - session.reminder_minutes`) is in the future.
3. **Queueing**: If yes, it queues the celery task asynchronously:
   ```python
   send_session_reminder.apply_async(args=[str(session.id)], eta=remind_at)
   ```
4. **Execution**: The background worker captures `send_session_reminder(session_id)`.
   - Validates that the session exists and has not already had a reminder sent (`session.reminder_sent = False`).
   - Formats a reminder email containing session summary, description notes, and scheduling details.
   - Pushes email to the user using Django's email configuration.
   - Sets `session.reminder_sent = True` to avoid double notifications.

---

## 7. Operational & Development Playbook

### Core Configurations (`.env`)
A sample configuration structure is defined in `.env`:
```ini
SECRET_KEY=devflow-secret-key-change-this-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### Virtual Environment Setup & Run Commands
Ensure you run within the project root folder.

1. **Activate the Virtual Environment**:
   - Windows Powershell: `.\venv\Scripts\Activate.ps1`
   - Command Prompt: `.\venv\Scripts\activate.bat`

2. **Install Dependencies**:
   If adding packages, install them via pip. The current system relies on `Django`, `celery`, `redis`, `django-celery-beat`, `django-celery-results`, `python-decouple`, `pillow`, `whitenoise`, and `django-widget-tweaks`.

3. **Database Migrations**:
   When changing database fields:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Running the Web Server**:
   ```bash
   python manage.py runserver
   ```

5. **Starting Celery Workers**:
   Ensure Redis is running, then spawn the Celery workers:
   ```bash
   # Run Celery Worker
   celery -A config worker --loglevel=info
   
   # Run Celery Beat (Required for scheduled database tasks)
   celery -A config beat --loglevel=info
   ```

---

## 8. Common Extension Guidelines (For LLMs)

If you are asked to implement features, follow these code structures:

### How to Add a New Model
1. Declare your model in the appropriate `models.py`.
2. Ensure you use standard fields. Add descriptive `__str__` methods and useful properties.
3. Import other app models using standard text definitions if cross-linking (e.g. `'projects.Project'`) to prevent circular import loops.
4. Run `python manage.py makemigrations <app_name>` and `python manage.py migrate` using terminal command.

### How to Create a New View & Route
1. Define the handler in `views.py`. Always annotate with `@login_required` unless a public view.
2. If accessing specific project features, run the access validator helper:
   ```python
   from projects.views import _check_access
   _check_access(request.user, project)
   ```
3. Add form definitions inside `forms.py`. Use `django-widget-tweaks` widgets/tags in html files or append attributes to inputs manually.
4. Bind view in corresponding `urls.py` namespace registry.

### How to Style New HTML templates
1. Inherit from base template: `{% extends 'base.html' %}`
2. Populate the structural blocks: `{% block title %}`, `{% block breadcrumb %}`, and `{% block content %}`.
3. Styling must respect dark/light class values. For instance, card patterns should use the pre-built `.card` class or use Tailwind classes conforming to theme defaults.
4. Call `lucide.createIcons()` at the end of the template if using new Lucide icons.
