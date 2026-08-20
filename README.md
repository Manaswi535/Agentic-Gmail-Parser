# Agentic Gmail Parser & Summarizer

An agentic email-processing system that connects to Gmail through an MCP-based gateway, retrieves email threads, filters them by user-defined topics, and generates concise AI-powered summaries.

The project combines a Python-based agent workflow with a Node.js/JavaScript Gmail-MCP integration layer and a lightweight local LLM workflow using Ollama.

## Overview

Managing large volumes of email manually can be time-consuming, especially when only a small subset of messages is relevant to a particular topic.

This project automates that workflow:

**Gmail → MCP Gateway → Email Retrieval → Topic Filtering → AI Summarization → Persistent Storage**

The system is designed around lightweight, modular agents so that email retrieval, classification, summarization, and persistence can be maintained independently.

## Key Features

* Gmail email/thread retrieval through an MCP-based integration
* Topic-based email filtering
* AI-powered email summarization
* Agent-based workflow orchestration
* Local LLM support through Ollama
* Qwen-based lightweight language processing
* Gmail OAuth authentication
* Persistent storage for processed email data
* Database migration and maintenance utilities
* Authentication and OAuth helper scripts
* Diagnostic and testing utilities
* Node.js/JavaScript MCP integration layer
* Docker support for the Gmail-MCP component
* Environment-based configuration for sensitive credentials

## Architecture

```text
                         ┌──────────────────────┐
                         │        Gmail         │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │   Gmail MCP Layer    │
                         │  Node.js / JavaScript│
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │     MailFetcher      │
                         │   Email Retrieval    │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │      TopicFilter     │
                         │  Relevance Detection │
                         └──────────┬───────────┘
                                    │
                              Relevant Threads
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │   ThreadSummariser   │
                         │    AI Summarization  │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │   GmailSupervisor    │
                         │ Agent Orchestration  │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │      Persistence     │
                         │  Database / Storage  │
                         └──────────────────────┘
```

## Technology Stack

### Backend & Agent Layer

* Python
* Fast, modular agent-based architecture
* SQLite/database persistence
* OAuth-based Gmail authentication

### AI / LLM

* Ollama
* Qwen 3 1.7B
* Local inference for lightweight classification and summarization

### Gmail / Integration

* Gmail API
* Gmail MCP integration
* Model Context Protocol (MCP)
* OAuth 2.0

### JavaScript / Integration Layer

* Node.js
* JavaScript
* npm
* Gmail-MCP gateway and OAuth helper scripts

### DevOps / Tooling

* Docker
* Docker Compose
* Git / GitHub

## Project Structure

```text
Agentic-Gmail-Parser/
│
├── Agents/
│   ├── GmailSupervisor.py
│   ├── MailFetcher.py
│   ├── ThreadSummariser.py
│   ├── TopicFilter.py
│   ├── authenticate.py
│   ├── parse_threads.py
│   ├── setup_database.py
│   ├── database_migration.py
│   ├── backfill_subjects.py
│   ├── alter_table.py
│   ├── check_db.py
│   ├── ollama_diagnostic.py
│   ├── ollama_robust_client.py
│   └── test_*.py
│
├── Persistence/
│   └── setup_database.py
│
├── gmail-mcp/
│   ├── api.py
│   ├── index.js
│   ├── oauth_handler.py
│   ├── setup-auth.js
│   ├── simple-setup.js
│   ├── test-auth.js
│   ├── package.json
│   ├── package-lock.json
│   ├── Dockerfile
│   └── docker-compose.yml
│
├── requirements.txt
├── test_gmail_oauth.py
├── .env.example
└── .gitignore
```

## Agent Workflow

### 1. MailFetcher

Connects to the Gmail integration layer and retrieves relevant Gmail threads for processing.

### 2. TopicFilter

Determines whether a thread matches the user-specified topic or subject.

The filtering stage reduces unnecessary downstream processing by passing only potentially relevant threads to the summarization stage.

### 3. ThreadSummariser

Processes relevant email content and generates concise summaries using the configured local language model.

### 4. GmailSupervisor

Coordinates the workflow between retrieval, filtering, summarization, and persistence components.

This creates an agent-oriented pipeline rather than a single monolithic script.

## Authentication

The application uses Gmail OAuth authentication.

Sensitive credentials and runtime authentication artifacts are intentionally excluded from version control.

Typical local-only resources include:

```text
.env
Secrets/
client_secret.json
token.json
token.pickle
encrypted_token.json
```

These files should never be committed to a public repository.

A `.env.example` file is included to document the required configuration variables without exposing real credentials.

## Environment Variables

Create a local `.env` file based on `.env.example`.

Example:

```env
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
ENCRYPTION_KEY=your_encryption_key
OLLAMA_MODEL=your_ollama_model
```

Use your own credentials and configuration values locally.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Manaswi535/Agentic-Gmail-Parser.git
cd Agentic-Gmail-Parser
```

### 2. Create a Python virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Gmail-MCP dependencies

```bash
cd gmail-mcp
npm install
cd ..
```

### 5. Configure environment variables

Create:

```text
.env
```

using:

```text
.env.example
```

and provide your own credentials.

### 6. Configure Gmail OAuth

Use the authentication/setup utilities in the `gmail-mcp` and `Agents` directories to configure Gmail API authentication for the local environment.

## Running the AI Layer

The summarization and classification workflow is designed to work with a locally hosted Ollama model.

Make sure Ollama is installed and that the required model is available locally before running the agent workflow.

The project also includes diagnostic utilities for checking the Ollama integration.

## Database & Persistence

The project includes persistence utilities for storing processed information and maintaining the application database.

Database-related utilities include:

* Database initialization
* Schema updates
* Migration scripts
* Subject backfilling
* Database inspection
* Table alteration utilities

Runtime databases and generated email data are intentionally excluded from GitHub.

## Testing

The repository includes dedicated scripts for testing different components, including:

* Gmail fetching
* Gmail OAuth
* Ollama integration
* Topic filtering
* Authentication
* Database functionality

This makes it possible to validate individual parts of the system independently rather than relying only on end-to-end execution.

## Security Considerations

Because the application handles private email data and OAuth credentials, security is treated as a core requirement.

The repository intentionally excludes:

* OAuth client secrets
* Gmail access tokens
* Encryption keys
* Environment variables
* Local databases
* Generated email datasets
* Virtual environments
* Node.js dependency folders

The `.gitignore` file is configured to prevent these resources from being accidentally committed.

## Design Highlights

### Modular Agent Architecture

Each major task is separated into its own component, making the system easier to test, debug, and extend.

### Lightweight Local AI

Using a compact local model reduces dependence on external inference APIs and allows the classification and summarization workflow to run locally.

### Hybrid Python + JavaScript Architecture

The system combines:

* Python for orchestration, email processing, AI agents, persistence, and testing
* Node.js/JavaScript for the Gmail-MCP integration and OAuth-related tooling

This allows the project to use the strengths of both ecosystems while keeping the agent layer modular.

### Containerization Support

The Gmail-MCP component includes Docker-related configuration, making the integration layer easier to reproduce across environments.

## Future Improvements

Potential extensions include:

* Web-based monitoring dashboard
* Real-time email processing
* More advanced semantic retrieval
* Multi-topic classification
* Thread prioritization
* Richer analytics for processed email
* Additional LLM providers
* Cloud deployment
* Role-based access control
* Improved observability and logging

## Author

**Manaswi Mishra**

GitHub:
https://github.com/Manaswi535

## License

This project is currently intended as a personal/academic project. Add an appropriate open-source license before distributing it as a formally licensed project.
