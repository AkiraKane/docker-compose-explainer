# Docker Compose AI Explainer 🐳🤖

A CLI tool that reads `docker-compose.yml` files and explains them in plain English using AI (Ollama). Perfect for onboarding new team members or quickly understanding unfamiliar compose configurations.

## What It Does

1. **Parses** docker-compose.yml into structured data
2. **Explains** the configuration in plain English using AI
3. **Highlights** important details: ports, volumes, environment variables, security concerns

## Quick Start

```bash
# With Ollama running locally
python src/main.py docker-compose.yml

# Show parsed structure only (no AI)
python src/main.py docker-compose.yml --structure

# Output as JSON
python src/main.py docker-compose.yml --json

# Read from stdin
cat docker-compose.yml | python src/main.py -
```

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  docker-compose │────▶│    Parser       │────▶│   LLM Client    │
│     .yml        │     │  (structured)   │     │   (Ollama)      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              │                         │
                              ▼                         ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │   to_prompt()   │────▶│   Explanation   │
                        │   (formatted)   │     │   (markdown)    │
                        └─────────────────┘     └─────────────────┘
```

## Features

- **Structured Parsing**: Extracts services, ports, volumes, environment variables, dependencies
- **AI-Powered Explanation**: Generates human-readable explanations with context
- **Multiple Output Formats**: Markdown, JSON, or parsed structure
- **Stdin Support**: Pipe compose files directly
- **No Dependencies**: Uses Python stdlib only (PyYAML optional for advanced YAML)

## Example

Given a `docker-compose.yml`:
```yaml
services:
  web:
    image: nginx:latest
    ports:
      - "8080:80"
    depends_on:
      - api
  api:
    build: .
    environment:
      - DATABASE_URL=postgres://db:5432/myapp
  db:
    image: postgres:15
    volumes:
      - db-data:/var/lib/postgresql/data

volumes:
  db-data:
```

Output:
```
Services: 3
  - web: nginx:latest
  - api: .
  - db: postgres:15

## Architecture

This docker-compose configuration sets up a **3-tier web application**:

### Services

- **web** (nginx:latest): Frontend reverse proxy
  - Exposes port 8080 externally, maps to port 80 in container
  - Depends on the api service
- **api** (built from Dockerfile): Backend API server
  - Connects to PostgreSQL database at `db:5432/myapp`
- **db** (postgres:15): PostgreSQL database
  - Persists data to named volume `db-data`

### Volumes

- `db-data`: Named volume for database persistence

### Potential Issues

- No healthchecks defined for any service
- Database password is in environment variable (consider using secrets)
```

## Requirements

- Python 3.11+
- Ollama running locally (or OPENAI_API_KEY for OpenAI fallback)

## Installation

```bash
# Clone the repo
git clone https://github.com/AkiraKane/docker-compose-explainer.git
cd docker-compose-explainer

# Run directly
python src/main.py docker-compose.yml
```

## Docker

```bash
docker build -t docker-compose-explainer .
docker run -v $(pwd):/app/input docker-compose-explainer
```

## Interview Talking Points

- **Developer Experience**: Improves onboarding by documenting infrastructure as code
- **AI Integration**: Uses LLMs to generate contextual explanations
- **Parser Design**: Handles multiple YAML formats (dict, list) for environment variables
- **Extensibility**: Easy to add new service types or explanation styles

## License

MIT
