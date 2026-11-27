# Humanoid Receptionist – Stage 2 API

## What this prototype does
- Laptop posts a recognized student question.
- Instructor dashboard fetches questions and posts a reply.
- Laptop fetches the next reply for text-to-speech.
- Instructor can set ESP32 display state; ESP32 polls that state.

## Important prototype limitation
This first version stores questions, replies, and device state in RAM. A service restart or redeploy clears them. That is acceptable for initial end-to-end testing, but before a real demonstration we should add a persistent database (for example, managed PostgreSQL). Render free web services can also spin down after 15 minutes without inbound traffic, so the first request after inactivity may be delayed.

## Run locally on Windows
1. Create/activate your virtual environment.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Copy `.env.example` to `.env`.
4. Replace both values in `.env` with separate long random strings. Do not commit `.env`.
5. Start the API:
   `uvicorn main:app --reload`
6. Open `http://127.0.0.1:8000/docs`.

## Render settings
- Runtime: Python 3
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`
- Environment variables: `DEVICE_TOKEN` and `INSTRUCTOR_TOKEN` (set their values in Render, not in GitHub).

## API authentication
Send the relevant token in the `X-API-Key` request header:
- `DEVICE_TOKEN`: reception laptop and ESP32
- `INSTRUCTOR_TOKEN`: instructor dashboard

Never put tokens in URLs, screenshots, source code, or a public GitHub repository.
