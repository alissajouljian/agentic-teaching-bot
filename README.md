# Agentic Teaching Bot

This bot helps with lesson planning by reading slides and finding resources.

## Setup

1. Install requirements:
```bash
pip install -r requirements.txt
```

2. Setup `.env`:
- Copy `.env.example` to `.env`
- Fill in your `TELEGRAM_BOT_TOKEN`
- Add SMTP user/pass for emails
- Set your LLM server URL (default is localhost:8000)

3. Run LLM Server:
Make sure your vLLM or llama.cpp server is running.

4. Run Bot:
```bash
python bot.py
```

## Usage
- Send a PDF or PPTX file to the bot.
- Type `/plan` and follow the buttons.
- Confirm to send the email.
