# Resonance

**A local, multimodal affective music companion.** You talk to it — with your voice, your face, and your words — and it reads the emotion underneath using appraisal theory, then plays music to *match* your mood or *lift* it. You stay in control.

Built for **CS 6130 — Affective Computing** (Prof. Stacy Marsella, Northeastern University).

Everything runs on your machine. Your face, voice, and the mood read never leave the browser — the only thing that goes out is a song title, sent to Apple's public search API for cover art and previews.

---

## What it does

- **Reads you three ways, with a ranked hierarchy** — your *words* are primary (they carry what happened), your *voice* is a secondary cue read relative to your own baseline, and your *face* is the weakest, gated by detection confidence. The body can shade the read but can't flip a clearly-stated event — a loss stays a loss, even behind a smile.
- **Appraisal-based read** — a local LLM estimates appraisal-theory dimensions (pleasantness, arousal, control, self/other responsibility, 1–5) and names the mood, shown as transparent bars, not a black box.
- **Learns your baseline** — a built-in self-report (SAM) check closes the loop: Resonance tracks how its read compares with how you say you feel, and calibrates future reads toward you.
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

There is no hand-coded cognitive model. The appraisal is **LLM-estimated** via a single structured prompt that fuses all cues as text (prompt-level / late fusion), with an explicit **channel hierarchy**: words set the emotional territory, voice refines the shade, and the face only nudges — and only when its stated detection confidence is high. A **masking guard** keeps a positive tone or smile over bad news reading as coping / bittersweet rather than flipping to "happy." The model returns JSON with the appraisal dimensions (pleasantness, arousal, control, self/other responsibility, 1–5), the mood, a match/lift strategy, and five songs. A keyword override forces the medium (movie/book/podcast), the match/lift toggle is a hard constraint, and a **deterministic per-user calibration** — learned from your SAM feedback — adjusts the pleasantness read toward your own ratings.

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

Cue-based, not a validated affect classifier, and not yet evaluated at scale. The appraisals are LLM-estimated, not computed by a cognitive model like EMA. Facial-emotion recognition is contested (Barrett et al., 2019) — and known to carry racial and lighting bias (Rhue, 2018) — so the face is confidence-gated and down-weighted, never a verdict. Voice features are heuristic: now read relative to the speaker's own baseline, but still uncalibrated against ground truth. Transcription is English-only (`base.en`). The feedback loop calibrates pleasantness per user but does not yet retrain the model. Next steps: a labeled evaluation set (SAM valence + arousal), confidence-weighted fusion learned from data, and a real appraisal model under the hood.

---

*Reha Jambavadekar · CS 6130 Affective Computing · Northeastern University*
