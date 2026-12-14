# Deploying to Railway (free tier demo)

This deploys the backend API + worker + Postgres + Redis on Railway's free tier.
The frontend is a static React build — deploy it separately on Vercel (also free).

## What you need

- A Railway account (railway.app — free, no credit card)
- A Groq API key (console.groq.com — free, no credit card)
- A Vercel account (vercel.com — free)

## Backend + services on Railway

### 1. Create a new Railway project

Go to railway.app, click New Project, choose Deploy from GitHub repo,
select Pri04jain/Cargo-Co-pilot.

### 2. Add Postgres with pgvector

In your project, click Add Service → Database → PostgreSQL.
Railway provisions Postgres automatically. Copy the DATABASE_URL it gives you.

To enable pgvector, open the Postgres service → Query tab and run:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 3. Add Redis

Click Add Service → Database → Redis.
Copy the REDIS_URL it gives you.

### 4. Configure environment variables

In the backend service → Variables tab, add:

```
DATABASE_URL=<from Railway Postgres>
DATABASE_URL_SYNC=<same but replace +asyncpg with nothing, or use psycopg2 format>
REDIS_URL=<from Railway Redis>

SECRET_KEY=<generate a random 32+ char string>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

LLM_PROVIDER=openai
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=<your Groq API key starting with gsk_>
LLM_MODEL=openai/gpt-oss-120b
LLM_MAX_RETRIES=3
LLM_TIMEOUT_SECONDS=120

EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIM=1536
EMBEDDING_BASE_URL=https://api.groq.com/openai/v1

MAX_UPLOAD_SIZE_MB=20
UPLOAD_DIR=/data/uploads

POSTGRES_USER=<from Railway>
POSTGRES_PASSWORD=<from Railway>
POSTGRES_DB=<from Railway>
```

### 5. Deploy the worker

Add another service from the same repo. Set its start command to:
```
celery -A app.workers.celery_app worker --loglevel=info --concurrency=2
```
Give it the same environment variables as the API service.

### 6. Seed demo data

Once deployed, open the Railway shell for the API service and run:
```bash
python scripts/demo_data.py
```

## Frontend on Vercel

### 1. Import the repo in Vercel

Go to vercel.com → New Project → Import Pri04jain/Cargo-Co-pilot.
Set Root Directory to `frontend`.

### 2. Set environment variable

```
VITE_API_URL=https://<your-railway-api-url>
```

### 3. Deploy

Vercel builds and deploys automatically. Done.

## Demo credentials (after seeding)

```
admin@apexfreight.com    / demo_password_1
reviewer@apexfreight.com / demo_password_1
admin@blueocean.com      / demo_password_2
```

## Notes

- Railway free tier sleeps services after 30 minutes of inactivity.
  The first request after sleep takes 10-15 seconds to wake up.
- Groq free tier: 1000 requests/day on gpt-oss-120b.
  The demo processes about 5-8 LLM calls per document, so ~125 documents/day.
- File uploads are stored on the Railway volume. For persistent storage
  across deploys, add a Railway volume or switch to S3.
