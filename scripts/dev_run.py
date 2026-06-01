#!/usr/bin/env python
"""
Local dev server launcher.
Usage: python scripts/dev_run.py
"""
import subprocess
import sys


def main():
    cmd = [
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--log-level", "info",
    ]
    print("Starting development server on http://localhost:8000")
    print("Swagger UI: http://localhost:8000/docs")
    print("Health check: http://localhost:8000/health/detailed")
    subprocess.run(cmd)


if __name__ == "__main__":
    main()
