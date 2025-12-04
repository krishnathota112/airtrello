# PRD — Two-Way Sync Automation Between Lead Tracker & Work Tracker

**Product**: Automation & Integrations Layer  
**Author**: Ravi  
**Version**: 1.0  
**Date**: December 2025

## 1. Overview

This product is an **Automation & Integration layer** written in Python that performs a two-way data sync between:

- **Lead Tracker (Airtable)** — stores lead details (name, email, status).
- **Work Tracker (Trello)** — stores tasks associated with each lead.

The automation ensures:

- A task exists for every relevant lead.
- Changes in Lead Tracker update the corresponding task.
- Changes in Work Tracker update the corresponding lead.
- Sync is idempotent, robust, logged, and fault-tolerant.

The system uses real REST APIs, follows modular architecture, and includes documentation, demo video, and explanations.

## 2. Problem Statement

Sales teams manage leads in a CRM-like tool (Airtable).  
Operations and internal teams manage tasks in a project management tool (Trello).

When these tools are manually updated or asynchronously maintained:

- Leads get outdated.
- Tasks are missing or duplicated.
- Statuses don't match.
- Teams lose track of progress.

**Goal**: Create a robust automation layer that keeps both systems in consistent sync.

## 3. Goals & Non-Goals

### 3.1 Goals

- Synchronize created/updated Leads ↔ Tasks.
- Maintain strict idempotency (no duplicates).
- Provide traceability via logs.
- Implement basic retry logic for API failures.
- Work with free-tier SaaS tools.
- Allow manual triggering via CLI or optional FastAPI endpoint.
- Be simple, reliable, and production-reasonable.

### 3.2 Non-Goals

- Building a UI for the automation layer.
- Handling complex conflict resolution.
- Real-time syncing (webhooks optional; polling acceptable).
- Supporting more than one Lead Tracker or Work Tracker.

## 4. Users & Use Cases

### Primary User

Internal engineering teams maintaining CRM–task workflows.

### Use Cases

**New Lead Added in Airtable**  
→ Automatically create a new Trello task card.

**Lead Updated (status/name/email)**  
→ Update the corresponding Trello card accordingly.

**Task Moved in Trello (e.g., DONE)**  
→ Update the corresponding Lead's status in Airtable.

**Automation Re-run Manually**  
→ No duplicates, updates only where needed.

**Error Observability**  
→ Logs help identify bad data, failed API calls, and retry outcomes.

## 5. Product Requirements

### 5.1 Functional Requirements

**FR-1: Initial Sync**

- Read all leads in Airtable (except LOST).
- Ensure each lead has exactly one associated Trello card.
- If card exists: Link it to the Lead via `trello_card_id`.
- If card doesn't exist: Create a new card with description containing `LeadID: <lead-id>`.

**FR-2: Lead → Task Sync**

- Detect leads updated since last sync.
- Update Trello card:
  - Title (format: `<name> — <status>`)
  - Status (move card between lists)
  - Notes (optional)
- Idempotent updates.

**FR-3: Task → Lead Sync**

- Fetch all Trello cards referencing a Lead.
- Compare card status with lead status.
- If card status is newer: Update the lead's status in Airtable.

**FR-4: Status Mapping**

Documented mapping (example):

| Lead Status | Trello List / Task Status |
|-------------|---------------------------|
| NEW         | TODO                      |
| CONTACTED   | IN_PROGRESS               |
| QUALIFIED   | DONE                      |
| LOST        | Archived / Lost list      |

Reverse mapping applies for Trello → Airtable.

**FR-5: Idempotency**

Each lead must map to exactly one task: enforced via

- Airtable field: `trello_card_id`
- Trello field: description containing `LeadID: <lead-id>`

Re-running sync must not:

- Create duplicate Trello cards
- Overwrite unchanged fields

**FR-6: Logging**

- Log at levels: INFO, WARNING, ERROR.
- Log JSON-friendly messages:
  - Timestamp
  - Operation
  - Lead/Task ID
  - API status codes

**FR-7: Error Handling**

- Retry 3 times for transient errors (429, 5xx) with exponential backoff.
- Skip corrupted entries but continue the sync.
- Report unhandled exceptions in logs.

**FR-8: Config Management**

- All keys must be loaded from environment variables.
- `.env.example` must be provided.

**FR-9 Optional: FastAPI Endpoint**

- `GET /health`
- `POST /sync`

## 6. Non-Functional Requirements

**NFR-1: Reliability**

- System should gracefully skip broken records.
- Logs should allow debugging any sync.

**NFR-2: Maintainability**

Modular code structure:

- `lead_client.py`
- `task_client.py`
- `sync_logic.py`
- `models.py`
- `utils/`

**NFR-3: Performance**

- Must handle up to ~1000 leads efficiently.
- Polling acceptable since assignment scale is small.

**NFR-4: Security**

- No API keys in code.
- No credentials in Git history.

**NFR-5: Testability**

Must include at least 2–3 unit tests for:

- Status mapping
- Idempotency logic

## 7. Architecture

### 7.1 High-Level Diagram

```
Airtable [Leads Table] ←→ Python Sync Engine ←→ Trello [Tasks Board]
```

### 7.2 Components

1. **Lead Client (Airtable API)**
   - CRUD for Leads
   - Maps API responses to Lead model

2. **Task Client (Trello API)**
   - CRUD for Tasks
   - Handles list movement and metadata

3. **Sync Logic**
   - Idempotency
   - Initial sync
   - Lead → Task updates
   - Task → Lead updates

4. **Optional FastAPI Layer**
   - Manual triggering
   - Health checks

5. **Utilities**
   - Retry handler
   - Logging format
   - State storage for last-sync timestamps

## 8. Data Model

### 8.1 Lead Model

```
id: string
name: string
email: string
status: NEW|CONTACTED|QUALIFIED|LOST
source: optional
trello_card_id: string
updated_at: ISO timestamp
last_synced_at: ISO timestamp
```

### 8.2 Task Model

```
id: string
title: string
status: TODO|IN_PROGRESS|DONE
lead_id: string
notes: optional
updated_at: ISO timestamp
```

## 9. Risks & Mitigation

**R-1: Rate Limits**  
Mitigation: retries + exponential backoff.

**R-2: API Downtime**  
Mitigation: skip syncing that system for that cycle.

**R-3: Duplicate Tasks**  
Mitigation: lead_id stored in both Airtable & Trello.

**R-4: Incorrect mapping**  
Mitigation: mapping table documented clearly in README.

## 10. Delivery Requirements

- Private GitHub Repository
- Code + README
- PRD (this document)
- Demo video (≤10 min)
- `ai-notes/` folder
- Final working sync logic with logs

## 11. Acceptance Criteria

- ✔ Airtable → Trello creation works
- ✔ Lead updates update Trello tasks
- ✔ Trello updates update Airtable leads
- ✔ No duplicates even if sync runs multiple times
- ✔ Clear logs visible in console or log file
- ✔ README includes setup, mapping, video, AI usage
- ✔ Code is modular and easy to read
- ✔ Free-tier tools only
- ✔ All API calls via Python + requests/httpx
