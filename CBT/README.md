# CBT Multi-Agent Counseling Backend

Python implementation of a layered CBT counseling system using:

- `aui` as the user-facing safety and rendering agent
- `abrain` as the planning and synthesis coordinator
- base-service agents for alliance, mood, agenda, and information gathering
- professional CBT agents for issue exploration, cognitive restructuring, goal setting, and behavioral activation

The project calls the DeepSeek API directly and no longer depends on Coze.

## Requirements

- Python `3.12+`
- Windows PowerShell, CMD, or any shell that can run Python

## Install

Install runtime dependencies:

```bash
python -m pip install -e .
```

Install development dependencies, including tests:

```bash
python -m pip install -e ".[dev]"
```

## Run Locally

Set your DeepSeek API key before starting the service:

```powershell
$env:CBT_DEEPSEEK_API_KEY="your-deepseek-api-key"
```

Optional overrides:

```powershell
$env:CBT_DEEPSEEK_MODEL_NAME="deepseek-chat"
$env:CBT_DEEPSEEK_API_BASE_URL="https://api.deepseek.com"
```

Start the FastAPI service:

```bash
uvicorn app.main:app --reload
```

Default service address:

- `http://127.0.0.1:8000`
- OpenAPI docs: `http://127.0.0.1:8000/docs`

## API Usage

Main chat endpoint:

- `POST /api/chat/turn`

Example request:

```bash
curl -X POST "http://127.0.0.1:8000/api/chat/turn" ^
  -H "Content-Type: application/json" ^
  -d "{\"session_id\":\"demo-session\",\"user_id\":\"demo-user\",\"message\":\"我最近工作压力很大，而且有点失眠。\",\"metadata\":{}}"
```

Query session state:

- `GET /api/sessions/{session_id}`

Example:

```bash
curl "http://127.0.0.1:8000/api/sessions/demo-session"
```

## Test

Run the test suite:

```bash
python -m pytest
```

## DeepSeek Configuration

The only required external configuration is the DeepSeek API key:

```powershell
$env:CBT_DEEPSEEK_API_KEY="your-deepseek-api-key"
```

Optional settings:

```powershell
$env:CBT_DEEPSEEK_MODEL_NAME="deepseek-chat"
$env:CBT_DEEPSEEK_API_BASE_URL="https://api.deepseek.com"
```

If the API key is not configured, the service still runs and falls back to built-in heuristic behavior.
