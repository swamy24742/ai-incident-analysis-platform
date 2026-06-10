# Purpose: This file establishes a centralized, asynchronous connection to the Redis server.
# Using 'redis.asyncio' ensures that our FastAPI server and LangGraph workflows are not blocked 
# while waiting for cache reads/writes.
# We set 'decode_responses=True' so Redis automatically decodes byte responses into Python strings,
# making it easier to serialize and deserialize JSON payloads without manual `.decode("utf-8")` calls.
import redis.asyncio as redis

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)