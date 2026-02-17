# LinkedIn Post Agent

AI-powered LinkedIn post creation with **human-in-the-loop approval**. Nothing gets posted without your explicit approval.

## Features

- **LinkedIn OAuth 2.0** - Secure connection to your LinkedIn account
- **AI Content Generation** - Generate post drafts using Claude AI (via LangChain)
- **Manual Post Creation** - Write posts manually
- **Web Dashboard** - Review, edit, approve/reject posts through a clean web UI
- **Peak Time Scheduling** - Automatically schedule posts at optimal engagement times (Tue-Thu 8-10 AM, 12 PM, 5-6 PM)
- **Human-in-the-Loop** - Core guarantee: nothing is ever posted without your explicit approval

## Architecture

```
[Web Dashboard] <--HTTP--> [FastAPI Backend] <---> [SQLite DB]
                                |
                     +----------+----------+
                     |                     |
              [LangChain Agent]     [APScheduler]
              (Content Gen ONLY)    (Post Dispatch)
                     |                     |
                     +---> LinkedIn API <---+
```

The AI agent is **sandboxed** — it can only generate and refine text. It has NO tools for publishing, scheduling, or interacting with LinkedIn directly. The publish pathway is entirely separate and guarded by a strict state machine:

```
draft -> approved -> scheduled -> posted
  |                                 |
  v                                 v
rejected                          failed
```

## Setup

### 1. Prerequisites

- Python 3.11+
- LinkedIn Developer App (for OAuth credentials)
- Anthropic API key (for Claude AI)

### 2. LinkedIn Developer Setup

1. Go to [LinkedIn Developer Portal](https://www.linkedin.com/developers/)
2. Create a new app
3. Under **Auth**, add `http://localhost:8000/auth/callback` as an Authorized redirect URL
4. Request the following products/scopes:
   - **Sign In with LinkedIn using OpenID Connect** (`openid`, `email`, `profile`)
   - **Share on LinkedIn** (`w_member_social`)
5. Note your Client ID and Client Secret

### 3. Installation

```bash
# Clone the repository
git clone <repo-url>
cd linkedin-post-agent

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -e ".[dev]"

# Generate encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 4. Configuration

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Required environment variables:
- `SECRET_KEY` - Random secret for session management
- `LINKEDIN_CLIENT_ID` - From LinkedIn Developer Portal
- `LINKEDIN_CLIENT_SECRET` - From LinkedIn Developer Portal
- `ANTHROPIC_API_KEY` - Your Anthropic API key
- `ENCRYPTION_KEY` - Generated Fernet key (for token encryption)

### 5. Run

```bash
# Initialize database
python scripts/init_db.py

# Start the server
uvicorn app.main:app --reload

# Open http://localhost:8000 in your browser
```

## Usage

1. **Connect LinkedIn** - Click "Connect Your LinkedIn Account" and authorize via OAuth
2. **Create a Post** - Click "New Post" → write manually or click "Generate Draft" for AI-generated content
3. **Review & Approve** - Read the draft, edit if needed, then click "Approve"
4. **Schedule or Post** - Choose "Schedule at Peak Time" for optimal engagement, or "Post Now"

## Running Tests

```bash
pytest tests/ -v
```

## Tech Stack

- **Backend**: FastAPI (Python)
- **AI Agent**: LangChain + Claude (Anthropic)
- **Database**: SQLAlchemy + SQLite
- **Scheduler**: APScheduler
- **Frontend**: Jinja2 + Tailwind CSS
- **LinkedIn API**: REST API with OAuth 2.0
