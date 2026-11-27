# Message Notification Router with Local Qwen

This Python batch classifier decides which WhatsApp messages should interrupt a user, wait for a digest, or be muted. It runs **Qwen2.5-Coder locally through Ollama**, with **zero per-token LLM API charges**. It combines the current message with user preferences, conversation history, and text extracted from images and voice notes. The project builds on the Message Notification Router challenge from HackerRank Orchestrate, August 2026.

The saved submission covers all **110 target messages**. The repository contains the submission and labeled starter examples. An official score or independently measured accuracy is unavailable.

## Problem

A group may be muted while still carrying an urgent direct mention. A payment request can be routine from a trusted sender and suspicious from an unfamiliar business. The router uses recipient and sender context to choose `notify` for immediate attention, `digest` for useful updates that can wait, or `mute` for noise and suspicious content. It also assigns a message category and provides a short reason, model-reported confidence, and historical evidence IDs.

## Architecture

```mermaid
flowchart LR
    CSV[Challenge CSVs] --> DB[(Indexed SQLite)]
    CSV --> Batch[Batch router]
    Media[Images and voice notes] --> Extract[Tesseract OCR and Whisper tiny]
    DB --> Context[Recipient, conversation, and recent history]
    Batch --> Context
    Context --> Prompt[System rules and JSON context]
    Extract --> Prompt
    Prompt --> Ollama[Local Ollama /v1]
    Ollama --> Qwen[Qwen2.5-Coder 7B Instruct]
    Qwen --> Parse[JSON parsing and fallback]
    Parse --> Output[output.csv]
```

- **Indexed retrieval.** The setup script imports the CSVs into SQLite. For each incoming message, the retriever loads the recipient profile and applicable group or business details. It selects up to five recent historical messages by group, business, or recipient–sender pair, and attaches the recipient’s recorded reactions. The history cap bounds the amount of past conversation text sent per request.
- **Local media extraction.** Tesseract reads text from JPEG/PNG images. Whisper `tiny`, loaded once per run, transcribes OGG/MP3 voice notes using FFmpeg to decode audio. The pipeline adds the extracted text to the message context so the same text model can route all three modalities. Missing media and extraction errors leave the original message context available for routing.
- **Prompt-based routing.** The system prompt specifies the category taxonomy, prioritizes safety and repeated dismissals, and asks for a one-sentence explanation and evidence IDs from the supplied history. The client submits structured context and requests a JSON object at temperature `0.1`.
- **Parsing and recovery.** The client strips simple Markdown fences before parsing. Request and parse exceptions produce a `digest` / `unknown` fallback with confidence `0.0`. The batch writes each prediction immediately, so completed rows remain available if a run stops partway. A restart begins a fresh output file.

## Local model and setup

| Setting | Value |
| --- | --- |
| Configured model tag | `qwen2.5-coder:latest` |
| Default model verified in the local cache | Qwen2.5-Coder 7B Instruct, 7.62B parameters, `Q4_K_M` |
| Matching manifest ID | `dae161e27b0e`, also listed as `qwen2.5-coder:7b-instruct-q4_K_M` |
| Inference runtime | Ollama in Docker Compose, using `http://localhost:11434/v1` |
| Client | OpenAI Python SDK configured for Ollama’s compatibility endpoint |

The manifest identifies the cached default. The saved output has no model ID or run log that associates it with a particular manifest. Use `ollama list` to check the manifest ID after pulling the model, since alias tags can change. To select the explicit variant, pull `qwen2.5-coder:7b-instruct-q4_K_M` and set `QWEN_MODEL_NAME` to that tag in `.env`. [Ollama model metadata](https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M) · [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility)

### Install and run

Use Docker with Compose v2, Python 3.14 (the environment verified here), and Tesseract and FFmpeg on `PATH`. On Debian or Ubuntu, the system packages are `tesseract-ocr` and `ffmpeg`. On macOS with Homebrew, they are `tesseract` and `ffmpeg`. The commands below assume a POSIX shell and are run from the repository root. [Ollama Docker setup](https://docs.ollama.com/docker) · [Whisper prerequisites](https://github.com/openai/whisper#setup)

Place an authorized copy of the challenge CSVs and media in `dataset/` before running the setup script. For inference, supply `messages.csv`, `users.csv`, `groups.csv`, `group_members.csv`, `business_accounts.csv`, `user_business_history.csv`, `message_history.csv`, and `message_events.csv`. Keep image and audio files under `dataset/media/images/` and `dataset/media/audio/`. The original sample evaluator also uses `sample_messages.csv`.

```bash
docker compose up -d
docker compose exec ollama ollama pull qwen2.5-coder:latest
docker compose exec ollama ollama list

python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r code/requirements.txt
cp .env.example .env
python code/setup_db.py
```

The Compose service publishes Ollama on host loopback and stores downloaded weights in a Docker-managed volume. `.env.example` matches the Python defaults. `QWEN_API_KEY=ollama` supplies the placeholder the SDK expects. Local Ollama ignores that value. The first setup needs network access for dependencies, the container image, the Qwen model, and Whisper weights if they are absent from the local cache. [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility) · [Whisper Python usage](https://github.com/openai/whisper#python-usage)

The batch opens the root `output.csv` for writing. If you have a saved submission, back it up before rerunning.

```bash
if [ -f output.csv ] && [ ! -f output.before-run.csv ]; then
    cp output.csv output.before-run.csv
fi
python code/main.py
```

The generated CSV has this header. When no historical evidence is cited, the expected value is `none`.

```csv
message_id,action,message_type,reason,confidence,evidence_message_ids
```

## Evaluation and results

The challenge specification lists action and category correctness, explanation quality, evidence relevance, and confidence calibration as output criteria. HackerRank’s overall leaderboard also scored the code package, AI interview, and chat transcript. [Official challenge leaderboard](https://www.hackerrank.com/contests/hackerrank-orchestrate-august26/challenges/message-notification-router/leaderboard?utm_campaign=orchestrate&utm_content=hero_leaderboard&utm_medium=landing_page&utm_source=orchestrate_august26)

The saved submission from the original checkout supports the following artifact checks.

| Check | Saved submission |
| --- | --- |
| Target messages covered | 110 of 110, one row per ID |
| Action distribution | 33 `notify`, 39 `digest`, 38 `mute` |
| Allowed message types | 108 of 110 rows. `investment_tips` and `security` fall outside the taxonomy. |
| Confidence and evidence format | All confidence values are in range. The 84 rows that cite evidence use IDs present in their retrieved history. |

The starter provides 30 labeled examples with IDs distinct from the target batch. `python code/evaluate.py` runs the original sample evaluator and prints action and category match rates for the rows it processes. Its retrieval path passes the labeled sample row, including the expected answers, into the prompt. Treat its reported rates as a pipeline diagnostic. Accuracy, evidence relevance, and calibration require independent labels and scoring.

## Cost, deployment, and limitations

With the local endpoint and cached models, Ollama, Tesseract, and Whisper handle classification and media extraction on the host machine. Message context stays on that machine with the documented setup. Local inference removes usage-based LLM billing while leaving hardware, storage, and electricity costs. The Qwen weights are about 4.7 GB on disk. Active inference needs additional memory, and the amount and latency depend on the hardware and prompt. The project has no recorded hardware minimums or measured latency comparison. [Ollama model metadata](https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M)

- Routing runs sequentially, with one model request per message. Quantization limits the weight footprint, the history cap bounds prompt growth from past messages, and the extractor reuses one instance of Whisper `tiny` throughout the run.
- Media extraction depends on legible text and intelligible audio. In a local Tesseract 5.5.4 smoke check, nine of the eleven distinct target images returned text. The check measured whether text was returned. The router receives the extracted text and may miss visual or audio cues that are absent from it.
- The prompt asks for an allowed category and relevant evidence. The parser handles JSON syntax, while enforcement of category membership, confidence bounds, and evidence relevance is left to the model. Safety rules are also prompt-based.
- The batch skips messages missing from the SQLite input. Group and business history are selected at the conversation or account level, with reaction lookup scoped to the recipient.

## Project structure and technology

| Path | Role |
| --- | --- |
| `code/main.py` and `code/config.py` | Batch CSV entry point and runtime settings |
| `code/setup_db.py` and `code/retriever.py` | pandas ingestion and indexed SQLite context retrieval |
| `code/extractors.py` | Tesseract via pytesseract and Pillow, plus Whisper and FFmpeg |
| `code/llm_client.py` and `code/prompts/system_prompt.txt` | Ollama-compatible client, routing policy, and response parsing |
| `code/evaluate.py` | Original sample evaluation harness |
| `docker-compose.yml` and `.env.example` | Local deployment and endpoint configuration |
| `dataset/` | Starter inputs and context tables, image and voice media, labeled examples, and the submission template, supplied locally |
| `output.csv` | Generated predictions for the challenge target batch, kept locally |

## Hackathon context and attribution

HackerRank provided the August 2026 challenge statement, starter scaffolding, datasets, labeled examples, media, and template. The original competition checkout records the last starter snapshot as `b2c4b90` and the submission implementation as `d95f93b`. This portfolio history organizes the existing implementation by component. [Official August challenge leaderboard](https://www.hackerrank.com/contests/hackerrank-orchestrate-august26/challenges/message-notification-router/leaderboard?utm_campaign=orchestrate&utm_content=hero_leaderboard&utm_medium=landing_page&utm_source=orchestrate_august26)

The starter snapshot has no repository license or dataset redistribution terms. The inherited challenge materials and saved predictions are kept local because they include organizer-provided or message-derived content. The Qwen model and Whisper retain their upstream licenses. Model weights are downloaded separately. [Qwen model license](https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M) · [Whisper license](https://github.com/openai/whisper/blob/main/LICENSE)
