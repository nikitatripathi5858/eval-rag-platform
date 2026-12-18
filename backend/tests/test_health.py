"""Test readiness/liveness and the dependency probes without Docker."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import httpx
import psycopg
import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app import main


def get(path: str):
    async def request():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path)

    return asyncio.run(request())


def test_root_and_liveness():
    assert get("/").json()["message"] == "EvalRAG API is running"
    assert get("/health/live").json() == {"status": "alive"}
    assert get("/docs").status_code == 200


@pytest.mark.parametrize(
    "postgres,redis,expected_status",
    [
        ({"postgres": "up", "pgvector": "up"}, "up", 200),
        ({"postgres": "up", "pgvector": "missing"}, "up", 503),
        ({"postgres": "down", "pgvector": "unknown"}, "up", 503),
        ({"postgres": "up", "pgvector": "up"}, "down", 503),
        ({"postgres": "down", "pgvector": "unknown"}, "down", 503),
    ],
)
def test_readiness(monkeypatch, postgres, redis, expected_status):
    monkeypatch.setattr(main, "check_postgres", AsyncMock(return_value=postgres))
    monkeypatch.setattr(main, "check_redis", AsyncMock(return_value=redis))

    response = get("/health")
    assert response.status_code == expected_status
    assert response.json() == {
        "status": "healthy" if expected_status == 200 else "unhealthy",
        "services": {**postgres, "redis": redis},
    }


@pytest.mark.parametrize("installed", [True, False])
def test_postgres_checks_vector_extension(monkeypatch, installed):
    cursor = MagicMock()
    cursor.execute = AsyncMock()
    cursor.fetchone = AsyncMock(return_value=(installed,))
    cursor_context = MagicMock()
    cursor_context.__aenter__.return_value = cursor

    conn = MagicMock()
    conn.__aenter__.return_value = conn
    conn.cursor.return_value = cursor_context

    connect = AsyncMock(return_value=conn)
    monkeypatch.setattr(main.psycopg.AsyncConnection, "connect", connect)
    monkeypatch.setenv("POSTGRES_DB", "test_evalrag")

    result = asyncio.run(main.check_postgres())
    assert result == {
        "postgres": "up",
        "pgvector": "up" if installed else "missing",
    }
    assert connect.call_args.kwargs["dbname"] == "test_evalrag"
    assert "pg_extension" in cursor.execute.call_args.args[0]
    assert "vector" in cursor.execute.call_args.args[0]
    conn.__aexit__.assert_awaited_once()


def test_postgres_connection_failure(monkeypatch):
    monkeypatch.setattr(
        main.psycopg.AsyncConnection,
        "connect",
        AsyncMock(side_effect=psycopg.OperationalError("connection refused")),
    )
    assert asyncio.run(main.check_postgres()) == {
        "postgres": "down",
        "pgvector": "unknown",
    }


@pytest.mark.parametrize("ping_result", [True, False])
def test_redis_ping(monkeypatch, ping_result):
    redis = MagicMock()
    redis.__aenter__.return_value = redis
    redis.ping = AsyncMock(return_value=ping_result)
    constructor = MagicMock(return_value=redis)
    monkeypatch.setattr(main, "Redis", constructor)
    monkeypatch.setenv("REDIS_HOST", "test-redis")
    monkeypatch.setenv("REDIS_PORT", "6380")

    assert asyncio.run(main.check_redis()) == ("up" if ping_result else "down")
    assert constructor.call_args.kwargs["host"] == "test-redis"
    assert constructor.call_args.kwargs["port"] == 6380
    redis.ping.assert_awaited_once()
    redis.__aexit__.assert_awaited_once()


def test_redis_connection_failure(monkeypatch):
    redis = MagicMock()
    redis.__aenter__.return_value = redis
    redis.ping = AsyncMock(side_effect=RedisConnectionError("unavailable"))
    monkeypatch.setattr(main, "Redis", MagicMock(return_value=redis))
    assert asyncio.run(main.check_redis()) == "down"


def test_dependency_timeouts(monkeypatch):
    monkeypatch.setattr(main, "check_postgres", AsyncMock(side_effect=TimeoutError))
    monkeypatch.setattr(main, "check_redis", AsyncMock(side_effect=TimeoutError))
    response = get("/health")
    assert response.status_code == 503
    assert response.json()["services"] == {
        "postgres": "down",
        "pgvector": "unknown",
        "redis": "down",
    }
