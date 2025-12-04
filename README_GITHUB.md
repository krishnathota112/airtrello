# Two-Way Sync Automation: Airtable ↔ Trello

A robust Python automation layer that performs bidirectional synchronization between Airtable (Lead Tracker) and Trello (Work Tracker).

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 🎯 Features

- **Bidirectional Sync**: Automatically sync leads and tasks in both directions
- **Idempotent**: Safe to run multiple times without creating duplicates
- **Fault Tolerant**: Retry logic with exponential backoff for API failures
- **Comprehensive Logging**: JSON-structured logs for debugging and monitoring
- **CLI & API**: Run via command line or FastAPI endpoints
- **Status Mapping**: Automatic status translation between systems

## 📋 Quick Start

### Prerequisites

- Python 3.8+
- Airtable account with API access
- Trello account with API access

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/airtable-trello-sync.git
cd airtable-trello-sync

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API credentials
```

### Usage

**Initial sync** (first time):
```bash
python main.py --initial-sync
```

**Regular sync**:
```bash
python main.py
```

**API server**:
```bash
uvicorn src.api.main:app --reload
```

## 📖 Documentation

- [Complete Setup Guide](README.md)
- [Product Requirements Document](PRD.md)
- [AI Development Notes](ai-notes/development_notes.md)

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📊 Status Mapping

| Lead Status (Airtable) | Trello List    |
|------------------------|----------------|
| NEW                    | TODO           |
| CONTACTED              | IN_PROGRESS    |
| QUALIFIED              | DONE           |
| LOST                   | Archived/Lost  |

## 🏗️ Architecture

```
Airtable (Leads) ←→ Python Sync Engine ←→ Trello (Tasks)
```

## 📝 License

MIT License - see LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please read the contributing guidelines first.

## 📧 Contact

For questions or support, please open an issue.
