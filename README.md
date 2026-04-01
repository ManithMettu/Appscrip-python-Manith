# Python Assignment - Appscrip

This service exposes a single endpoint:

- `GET /analyze/{sector}` - Returns a structured markdown report analyzing trade opportunities for the given sector (India-focused).

## Tech

- FastAPI (async)
- JWT authentication
- In-memory session tracking + in-memory rate limiting
- DuckDuckGo search (scraping-based) for sector-related headlines/summaries
- Groq for structured markdown analysis

## Requirements

- Python 3.10+
- Environment variables:
  - `Groq_KEY` (required)
  - `Groq_MODEL` (optional, default: `llama-3.3-70b-versatile`)
  - `JWT_SECRET` (required)
  - `JWT_ALGORITHM` (optional, default: `HS256`)
  - `RATE_LIMIT_MAX_REQUESTS` (optional, default: `20`)
  - `RATE_LIMIT_WINDOW_SECONDS` (optional, default: `60`)
  - `SESSION_TTL_SECONDS` (optional, default: `3600`)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export GEMINI_API_KEY="your_gemini_key"
export JWT_SECRET="your_jwt_secret"

uvicorn app.main:app --reload --port 8000
```

## Create a JWT (example)

This API validates the token signature using `JWT_SECRET`.

```bash
python -c "import jwt, time; payload={'sub':'demo-user','sid':'demo-user','iat':int(time.time())}; print(jwt.encode(payload,'$JWT_SECRET',algorithm='HS256'))"
```

The payload must include either:

- `sid` (preferred), or
- `sub` (fallback)

## Example Request

```bash
curl -sS -X GET "http://localhost:8000/analyze/pharmaceuticals" \
  -H "Authorization: Bearer $TOKEN"
```

## Example Response (truncated)

```md
# Sector Analysis: pharmaceuticals

## Market Trends
...

## Opportunities
...

## Risks
...

## Conclusion
...
```

## Notes

- The endpoint makes live outbound calls to:
  - DuckDuckGo for recent sector-related results
  - Gemini for analysis
- If outbound calls fail, the API returns a `502 Bad Gateway` with a descriptive error message.

