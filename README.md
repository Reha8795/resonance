# Resonance

**A local, multimodal affective music companion.** You talk to it — with your voice, your face, and your words — and it reads the emotion underneath using appraisal theory, then plays music to *match* your mood or *lift* it. You stay in control.

Built for **CS 6130 — Affective Computing** (Prof. Stacy Marsella, Northeastern University).

Everything runs on your machine. Your face, voice, and the mood read never leave the browser — the only thing that goes out is a song title, sent to Apple's public search API for cover art and previews.

---

## What it does

- **Reads you three ways at once** — your *words* (transcribed on-device), your *voice* (loudness, pitch, pitch-wobble, pace), and your *face* (expression). Words lead; voice and face are secondary cues.
- **Appraisal-based read** — a local LLM estimates appraisal-theory dimensions (pleasantness, control, responsibility) and names the mood, shown as a transparent read, not a black box.
- **Match or lift — your call** — a one-tap toggle decides whether the music sits with the feeling or gently raises it (the iso-principle from music therapy, with agency on top).
- **Memory** — working memory within a sitting plus a mood journal across days, with a decay reset (30 min idle / new day).
- **Beyond music** — can also recommend movies, shows, books, and podcasts.

## Architecture

```
Browser (index.html)                 Local server (server.py, :8010)
  mic + camera                          /transcribe  -> faster-whisper (base.en)
  Web Audio  -> voice features          /suggest     -> Llama 3.1 8B (Ollama)
  face-api.js -> expression             /itunes      -> Apple iTunes Search API
  MediaRecorder -> audio clip
```

One turn: record → `/transcribe` (speech → text) → fuse words + voice + face into one prompt → `/suggest` (Llama returns structured JSON: mood, appraisals, strategy, 5 songs) → resolve each song via `/itunes` for art + a 30-second preview.

## How the appraisal works

There is no hand-coded cognitive model. The appraisal is **LLM-estimated** via a single structured prompt that fuses all cues as text (prompt-level / late fusion). The model returns JSON with the appraisal dimensions (pleasantness, control, self/other responsibility, 1–5), the mood, a match/lift strategy, and five songs. A keyword override forces the medium (movie/book/podcast), and the user's match/lift toggle is injected as a hard constraint.

## Tech stack

- **Frontend:** vanilla JS, Web Audio API, face-api.js, MediaRecorder
- **Backend:** Python standard-library HTTP server (no framework)
- **Models (local):** faster-whisper (`base.en`), Llama 3.1 8B via Ollama
- **Data:** Apple iTunes Search API (keyless) for art + previews

## Running it

Prerequisites: Python 3, [Ollama](https://ollama.com) with `llama3.1:8b` pulled, and `faster-whisper`.

```bash
ollama pull llama3.1:8b
pip install faster-whisper
python3 server.py          # serves on http://localhost:8010
```

Then open **http://localhost:8010** in your browser and press **Begin**.

## Honest limitations

Cue-based, not a validated affect classifier. The appraisals are LLM-estimated, not a cognitive model. Facial-emotion recognition is contested (Barrett et al., 2019), so the face is one soft signal, never a verdict. Transcription is English-only (`base.en`). A built-in SAM-style self-report logs the model's agreement with how you actually feel as a small, real evaluation loop.

---

*Reha Jambavadekar · CS 6130 Affective Computing · Northeastern University*
