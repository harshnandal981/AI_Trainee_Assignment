# AI Trainee Assessment Project

This project demonstrates a simple multi-agent workflow for Cocolevio LLC using a React frontend and a FastAPI backend.

## Project Structure

```text
AI_Trainee_Assignment/
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── main.py
│   └── requirements.txt
└── README.md
```

## How It Works

1. The user enters a request in the frontend.
2. The Frontend Agent sends the request to the backend.
3. The Backend Agent asks 2 to 4 clarification questions (format, tone, length, audience).
4. The Frontend Agent passes the answers back.
5. The Backend Agent returns the final generated result.
6. The frontend shows the full chat conversation and the final output panel.

Supported formats include blogs, articles, posts, press releases, newsletters, essays, summaries, reports, and briefings.

## Backend Setup

Open a terminal in the `backend` folder and install dependencies:

```bash
pip install -r requirements.txt
```

Run the FastAPI server:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## Frontend Setup

Open a separate terminal in the `frontend` folder and install dependencies:

```bash
npm install
```

Run the React app:

```bash
npm run dev
```

The frontend expects the backend at `http://127.0.0.1:8000` by default. If needed, set `VITE_API_URL` before starting the frontend.

## API Endpoints

### `POST /start-task`

Starts a new conversation session.

Request body:

```json
{
  "message": "Create a press release about a new AI product"
}
```

### `POST /reply`

Sends a clarification answer back to the backend.

Request body:

```json
{
  "session_id": "your-session-id",
  "answer": "formal"
}
```

## Demo Script for Video Submission

Use this short script while recording the demo:

1. Introduce the app as a multi-agent AI trainee assessment.
2. Enter: `Draft a newsletter about cybersecurity for small businesses`.
3. Show the Frontend Agent passing the task to the Backend Agent.
4. Answer the clarification questions, for example:
  - Format: `newsletter`
  - Tone: `friendly`
  - Length: `medium`
  - Audience: `general readers`
5. Point out the live conversation log and the final output section.
6. Refresh the page or use Reset to show the clean UI state.

## Notes

- Conversation state is stored in memory for simplicity.
- The backend generates dummy AI content, which keeps the project beginner-friendly and easy to run.
- The UI is responsive and includes loading indicators plus simple avatar styling.
