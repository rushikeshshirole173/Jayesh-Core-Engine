# Jayesh Core Engine

A desktop AI assistant that runs on your own computer using local models through [Ollama](https://ollama.com). It routes each task to a research, writing, coding or QA/data mode, and can search your own documents to help answer.

## Features

- Dark-themed desktop interface built with PyQt6
- Automatic keyword-based routing, or manual agent and model selection
- Streaming responses
- Local knowledge base for PDF, TXT, DOCX, XLSX and CSV files
- Cached keyword search index
- Runs locally once the models are downloaded

## Requirements

- Python 3.10 or newer
- Ollama, installed and running

## Setup

```bash
git clone https://github.com/YOUR-USERNAME/jayesh-core-engine.git
cd jayesh-core-engine
pip install -r requirements.txt
ollama pull gemma3:4b
ollama pull qwen3:4b
python app.py
```

`gemma4:latest` is optional and only needed if you select it (`ollama pull gemma4`).

Run the app from the project folder so it can find the knowledge base.

## Using the knowledge base

1. Click **Knowledge Base**, then **Add Files**.
2. Click **Refresh / Index**.
3. Tick **Use Knowledge Base** before running a task.

No documents are included. Add your own.

## Project structure

```
app.py                  Desktop interface (start here)
core/orchestrator.py    Agent routing and model calls
core/knowledge_base.py  Document reading, indexing and search
core/agent_manager.py   Default model for each agent
agents/                 Standalone agent classes (not yet used by the app)
test_*.py               Manual test scripts
```

## Limitations

- Routing matches keywords, so it can pick the wrong agent.
- Search matches words, not meaning.
- Replies have a length limit and may be cut off.
- Each question is answered on its own, with no chat memory.
- Scanned PDFs without a text layer are not read.

## Planned

- Settings screen
- Connecting the agent classes to the app
