# Pitrol AI

An AI assistant web app built with Flask, SQLite, and OpenRouter API. Users can sign up, save their own API keys, chat with AI (with conversation history), generate code, and create images.

## Features

- User authentication (signup, login, logout)
- Store multiple API keys per user (OpenRouter, OpenAI, Gemini, Claude)
- AI chat with persistent conversation history
- Code generator (supports multiple providers)
- Image generator (via OpenRouter / DALL-E)
- Responsive dark mode UI (Tailwind CSS)

## Tech Stack

- **Backend:** Flask, SQLite, Python
- **Frontend:** HTML, Tailwind CSS, JavaScript (vanilla)
- **APIs:** OpenRouter, OpenAI, Google Gemini, Anthropic Claude

## Run Locally

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set your Flask secret key as environment variable `SECRET_KEY`
4. Run: `python app.py`
5. Open `http://localhost:8000`

## Live Demo

https://pitrol-ai.onrender.com

## Author

Mayowa – [[Your GitHub link]](https://github.com/titaniumxray-netizen/pitrol-ai/)
