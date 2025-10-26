#!/usr/bin/env python3
"""
Project Clover Setup Script
Creates the full directory structure and placeholder files for the Project Clover monorepo.
"""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path("./")

# Directory structure
STRUCTURE = {
    # "assets": [
    #     "clover-icon-nobg.png"
    # ],
    "backend": {
        "agent-orchestrator": {
            "app": {
                "__init__.py": "",
                "main.py": "# FastAPI entrypoint\n",
                "config.py": "# Configuration settings (env vars, constants)\n",
                "database.py": "# PostgreSQL connection setup\n",
                "models": {},
                "api": {
                    "webhooks.py": "# Lark webhook receiver\n",
                    "agent.py": "# Agent endpoints\n"
                },
                "services": {
                    "auth.py": "# Authentication logic (Lark OAuth)\n",
                    "lark.py": "# Lark API client\n",
                    "chromadb.py": "# ChromaDB client\n",
                    "agent.py": "# LangGraph orchestration logic\n"
                },
                "utils": {}
            },
            "tests": {},
            "requirements.txt": "# Dependencies for Agent Orchestrator\nfastapi\nuvicorn\npsycopg2\nsqlalchemy\nrequests\nlangchain\nchromadb\n",
            "Dockerfile": "FROM python:3.11-slim\nWORKDIR /app\nCOPY requirements.txt .\nRUN pip install -r requirements.txt\nCOPY . .\nCMD [\"uvicorn\", \"app.main:app\", \"--host\", \"0.0.0.0\", \"--port\", \"8000\"]\n",
            ".env.example": "DATABASE_URL=postgresql://user:pass@localhost:5432/clover\nCHROMADB_URL=http://localhost:8001\nLARK_APP_ID=\nLARK_APP_SECRET=\n"
        },
        "ingestion-service": {
            "app": {
                "__init__.py": "",
                "main.py": "# FastAPI service for ingestion tasks\n",
                "tasks.py": "# Celery tasks for document ingestion\n",
                "parsers": {},
                "services": {}
            },
            "tests": {},
            "requirements.txt": "# Dependencies for Ingestion Service\nfastapi\ncelery\nchromadb\npsycopg2\npymupdf\npython-docx\npython-pptx\n",
            "Dockerfile": "FROM python:3.11-slim\nWORKDIR /app\nCOPY requirements.txt .\nRUN pip install -r requirements.txt\nCOPY . .\nCMD [\"python\", \"app/main.py\"]\n"
        },
        "admin-api": {
            "app": {},
            "requirements.txt": "# Admin backend dependencies\nfastapi\npsycopg2\nsqlalchemy\n",
            "Dockerfile": "FROM python:3.11-slim\nWORKDIR /app\nCOPY requirements.txt .\nRUN pip install -r requirements.txt\nCOPY . .\nCMD [\"python\", \"app/main.py\"]\n"
        }
    },
    "logs": {
        "backend": {},
        "frontend": {}
    },
    "frontend": {
        "admin-console": {
            "src": {
                "components": {},
                "pages": {},
                "services": {},
                "styles": {}
            },
            "package.json": "{\n  \"name\": \"admin-console\",\n  \"version\": \"0.1.0\",\n  \"scripts\": {\n    \"dev\": \"vite\",\n    \"build\": \"vite build\",\n    \"preview\": \"vite preview\"\n  }\n}\n",
            "vite.config.ts": "// Vite configuration for Admin Console\nimport { defineConfig } from 'vite';\nimport react from '@vitejs/plugin-react';\nexport default defineConfig({\n  plugins: [react()],\n  server: { port: 5173 }\n});\n"
        }
    },
    "infrastructure": {
        "docker-compose.yml": "# Docker Compose file for local development\nversion: '3.9'\nservices:\n  postgres:\n    image: postgres:15\n    environment:\n      POSTGRES_USER: clover\n      POSTGRES_PASSWORD: clover\n      POSTGRES_DB: clover\n    ports:\n      - '5432:5432'\n  chromadb:\n    image: chromadb/chroma:latest\n    ports:\n      - '8001:8001'\n",
        "kubernetes": {}
    },
    # "docs": {
    #     "API.md": "# Project Clover API Documentation\n",
    #     "SETUP.md": "# Setup Instructions for Project Clover\n"
    # },
    "README.md": "# Project Clover\nAn AI-powered assistant integrating Lark, ChromaDB, and LangGraph.\n",
    "CHANGELOG": ""
}


def create_structure(base, structure):
    """Recursively create folders and files based on STRUCTURE dict."""
    for name, content in structure.items() if isinstance(structure, dict) else []:
        path = base / name
        if isinstance(content, dict):
            path.mkdir(parents=True, exist_ok=True)
            create_structure(path, content)
        elif isinstance(content, str):
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
        elif isinstance(content, list):
            path.mkdir(parents=True, exist_ok=True)
            for file in content:
                (path / file).touch(exist_ok=True)


def main():
    print(f"📁 Creating Project Clover structure at: {BASE_DIR.resolve()}")
    create_structure(BASE_DIR, STRUCTURE)
    print("✅ Project structure created successfully!")


if __name__ == "__main__":
    main()
