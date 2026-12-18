"""FastAPI entry point for EvalRAG."""

import asyncio
import os

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from redis.exceptions import RedisError

app = FastAPI(title="EvalRAG API", version="0.1.0")


async def check_postgres() -> dict[str, str]:
    """Connect to PostgreSQL and verify the vector extension is installed."""
    try:
        async with await psycopg.AsyncConnection.connect(
            host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            dbname=os.getenv("POSTGRES_DB", "evalrag"),
            user=os.getenv("POSTGRES_USER", "evalrag"),
            password=os.getenv("POSTGRES_PASSWORD", "evalrag_dev_password"),
            connect_timeout=3,
            options="-c statement_timeout=3000",
        ) as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(
                    "SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')"
                )
                row = await cursor.fetchone()
        return {
            "postgres": "up",
            "pgvector": "up" if row and row[0] else "missing",
        }
    except (psycopg.Error, OSError, TimeoutError):
        return {"postgres": "down", "pgvector": "unknown"}


async def check_redis() -> str:
    """Ping Redis using the asynchronous client."""
    try:
        async with Redis(
            host=os.getenv("REDIS_HOST", "127.0.0.1"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            socket_connect_timeout=2,
            socket_timeout=2,
        ) as client:
            return "up" if await client.ping() else "down"
    except (RedisError, OSError, TimeoutError, ValueError):
        return "down"


async def bounded_postgres_check() -> dict[str, str]:
    try:
        return await asyncio.wait_for(check_postgres(), timeout=5)
    except TimeoutError:
        return {"postgres": "down", "pgvector": "unknown"}


async def bounded_redis_check() -> str:
    try:
        return await asyncio.wait_for(check_redis(), timeout=5)
    except TimeoutError:
        return "down"


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "EvalRAG API is running", "docs": "/docs"}


@app.get("/health/live")
async def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health", responses={503: {"description": "A dependency is unavailable"}})
async def health():
    """Readiness check: HTTP 200 only when all dependencies are ready."""
    postgres, redis = await asyncio.gather(
        bounded_postgres_check(), bounded_redis_check()
    )
    services = {**postgres, "redis": redis}
    healthy = all(value == "up" for value in services.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "healthy" if healthy else "unhealthy", "services": services},
    )
