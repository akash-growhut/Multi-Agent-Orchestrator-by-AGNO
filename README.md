# Multi-Agent Orchestrator with Agno

A multi-agent system built with Agno that orchestrates tasks across GitHub, Google Calendar, and Gmail.

## Features

- **GitHub Agent**: Monitor PRs, check issues, manage repositories
- **Calendar Agent**: Schedule meetings, check availability, manage events
- **Gmail Agent**: Send emails, read messages, manage communications
- **Orchestrator**: Coordinate complex workflows across all agents

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and configure your credentials:

   - GitHub Personal Access Token
   - Google OAuth credentials (Client ID, Client Secret)

3. Set up Google OAuth:

   - Go to Google Cloud Console
   - Create a new project or select existing
   - Enable Calendar API and Gmail API
   - Create OAuth 2.0 credentials
   - Add `http://localhost:8000/auth/google/callback` as redirect URI

4. Run the application:

```bash
python main.py
```

5. Open http://localhost:8000 in your browser

## Example Workflows

- "Check PR #123 in myrepo and schedule a meeting with the team if there are issues"
- "Read my latest emails and create calendar events for any meeting requests"
- "Monitor PRs and send Gmail notifications when reviews are complete"
