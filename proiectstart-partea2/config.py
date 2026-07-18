"""
Application configuration.

This module contains all configurable settings used by the AI agent.

Future exercises may extend this file with:
- Model configuration
- API credentials
- Prompt templates
- Embedding settings
- Logging configuration
"""
from dotenv import load_dotenv
import os
load_dotenv() 

AZURE_ENDPOINT =os.getenv("AZURE_ENDPOINT")
API_KEY = os.getenv("API_KEY")
MODEL_NAME = "llama-3.3-70b-versatile"
#MODEL_NAME = "gpt-5-mini"
SUMMARY_MODEL_NAME = "llama-3.1-8b-instant"
SYSTEM_PROMPT = ""
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

EMBEDDINGS_MODEL = "qwen3-embedding:8b"
EMBEDDINGS_ENDPOINT = os.getenv("EMBEDDINGS_ENDPOINT", "http://localhost:11434/api/embeddings")

INPUT_TOKEN_PRICE_PER_MILLION = 2.0
OUTPUT_TOKEN_PRICE_PER_MILLION = 10.0


RAG_TOP_K = 3
RAG_MIN_SIMILARITY = 0.4

MAX_CONTEXT_TOKENS = 4000
KEEP_LAST_TURNS = 3

MAX_TOOL_ROUNDS = 5
