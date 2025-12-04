# Two-Way Sync Automation: Airtable ↔ Trello

A robust Python automation layer that performs bidirectional synchronization between Airtable (Lead Tracker) and Trello (Work Tracker).

## 🎯 Features

- **Bidirectional Sync**: Automatically sync leads and tasks in both directions
- **Idempotent**: Safe to run multiple times without creating duplicates
- **Fault Tolerant**: Retry logic with exponential backoff for API failures
- **Comprehensive Logging**: JSON-structured logs for debugging and monitoring
- **CLI & API**: Run via command line or FastAPI endpoints
- **Status Mapping**: Automatic status translation between systems

## 📋 Status Mapping

| Lead Status (Airtable) | Trello List    | Task Status |
|------------------------|----------------|-------------|
| NEW                    | TODO           | TODO        |
| CONTACTED              | IN_PROGRESS    | IN_PROGRESS |
| QUALIFIED              | DONE           | DONE        |
| LOST                   | Archived/Lost  | -           |

## 🏗️ Architecture

```
Airtable (Leads) ←→ Python Sync Engine ←→ Trello (Tasks)
```

### Components

- **Lead Client**: Airtable API wrapper with pagination and filtering
- **Task Client**: Trello API wrapper with card management
- **Sync Engine**: Core bidirectional sync logic with idempotency
- **Status Mapper**: Bidirectional status translation
- **State Manager**: Tracks last sync timestamps
- **Retry Handler**: Exponential backoff for transient failures

## 🚀 Setup

### Prerequisites

- Python 3.8+
- Airtable account with API access
- Trello account with API access

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd assignement
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   
   Copy `.env.example` to `.env` and fill in your credentials:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` with your actual values:
   ```env
   # Airtable
   AIRTABLE_API_KEY=your_airtable_api_key
   AIRTABLE_BASE_ID=your_base_id
   AIRTABLE_TABLE_NAME=Leads
   
   # Trello
   TRELLO_API_KEY=your_trello_api_key
   TRELLO_TOKEN=your_trello_token
   TRELLO_BOARD_ID=your_board_id
   
   # Trello List IDs
   TRELLO_LIST_TODO=your_todo_list_id
   TRELLO_LIST_IN_PROGRESS=your_in_progress_list_id
   TRELLO_LIST_DONE=your_done_list_id
   TRELLO_LIST_LOST=your_lost_list_id
   ```

### Getting API Credentials

#### Airtable

1. Go to https://airtable.com/account
2. Generate a Personal Access Token
3. Find your Base ID from the API documentation: https://airtable.com/api
4. Table name is typically "Leads"

#### Trello

1. Get API Key: https://trello.com/app-key
2. Generate Token: Click the "Token" link on the same page
3. Find Board ID: Open your board, add `.json` to the URL
4. Find List IDs: Same JSON response contains list IDs

### Airtable Schema

Your Airtable "Leads" table should have these fields:

| Field Name      | Type          | Description                    |
|-----------------|---------------|--------------------------------|
| name            | Single line   | Lead name                      |
| email           | Email         | Lead email                     |
| status          | Single select | NEW, CONTACTED, QUALIFIED, LOST|
| source          | Single line   | Lead source (optional)         |
| trello_card_id  | Single line   | Linked Trello card ID          |
| updated_at      | Date          | Last update timestamp          |
| last_synced_at  | Date          | Last sync timestamp            |

## 📖 Usage

### CLI

**Initial Sync** (first time setup):
```bash
python main.py --initial-sync
```

**Regular Sync** (bidirectional):
```bash
python main.py
```

**With custom log level**:
```bash
python main.py --log-level DEBUG
```

### FastAPI

**Start the API server**:
```bash
uvicorn src.api.main:app --reload
```

**Endpoints**:

- `GET /health` - Health check
- `POST /sync` - Trigger sync
  ```json
  {
    "initial_sync": false,
    "full_sync": true
  }
  ```
- `GET /docs` - Interactive API documentation

**Example API call**:
```bash
curl -X POST http://localhost:8000/sync \
  -H "Content-Type: application/json" \
  -d '{"full_sync": true}'
```

## 🧪 Testing

**Run all tests**:
```bash
pytest tests/ -v
```

**Run specific test suite**:
```bash
pytest tests/test_status_mapper.py -v
pytest tests/test_idempotency.py -v
```

**With coverage**:
```bash
pytest tests/ --cov=src --cov-report=html
```

## 📊 Logging

Logs are written to:
- **Console**: Human-readable format
- **File**: `logs/sync.log` (JSON format)

Log levels: `DEBUG`, `INFO`, `WARNING`, `ERROR`

Example log entry:
```json
{
  "timestamp": "2025-12-03T22:30:00Z",
  "level": "INFO",
  "message": "Updated card card123 for lead lead456",
  "operation": "sync_leads_to_tasks",
  "lead_id": "lead456",
  "task_id": "card123"
}
```

## 🔄 How It Works

### Initial Sync

1. Fetch all leads from Airtable (except LOST)
2. For each lead:
   - Check if `trello_card_id` exists and is valid
   - Search for existing card with matching `LeadID` in description
   - Create new card if none found
   - Link card to lead via `trello_card_id`

### Lead → Task Sync

1. Fetch leads updated since last sync
2. For each lead:
   - Get associated Trello card
   - Update card title: `{name} — {status}`
   - Move card to appropriate list
   - Skip if no changes (idempotency)

### Task → Lead Sync

1. Fetch all Trello cards with `LeadID` references
2. For each card:
   - Extract lead_id from description
   - Compare timestamps and statuses
   - Update lead status if card is newer
   - Skip if no changes (idempotency)

## 🛡️ Error Handling

- **Retry Logic**: 3 attempts with exponential backoff (1s, 2s, 4s)
- **Retryable Errors**: 429 (rate limit), 5xx (server errors)
- **Non-Retryable**: 4xx client errors (except 429)
- **Graceful Degradation**: Skip broken records, continue sync
- **Detailed Logging**: All errors logged with context

## 🎬 Demo Video

[Link to demo video will be added here]

## 🤖 AI Usage Notes

This project was developed with AI assistance. See `ai-notes/development_notes.md` for details on:
- AI tools used
- Key decisions made
- Challenges encountered
- Solutions implemented

## 📁 Project Structure

```
assignement/
├── src/
│   ├── models/          # Data models (Lead, Task)
│   ├── clients/         # API clients (Airtable, Trello)
│   ├── sync/            # Sync engine and status mapper
│   ├── utils/           # Utilities (retry, logger, state)
│   ├── api/             # FastAPI application
│   └── config.py        # Configuration management
├── tests/               # Unit tests
├── ai-notes/            # AI development notes
├── logs/                # Log files (generated)
├── main.py              # CLI entry point
├── requirements.txt     # Python dependencies
├── .env.example         # Environment template
├── .gitignore          # Git ignore rules
├── README.md           # This file
└── PRD.md              # Product Requirements Document
```

## 🔧 Troubleshooting

### "Configuration error"
- Ensure `.env` file exists and contains all required variables
- Check API keys are valid

### "No cards found for lead"
- Run `--initial-sync` first to create cards
- Verify Trello board ID is correct

### "Rate limit exceeded"
- Retry logic will handle this automatically
- Consider reducing sync frequency

### "Lead not found"
- Verify Airtable base ID and table name
- Check lead hasn't been deleted

## 📝 License

[Your License Here]

## 👥 Contributing

[Contributing guidelines if applicable]

## 📧 Contact

[Your contact information]
