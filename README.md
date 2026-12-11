# 🎵 Resonance

![runs 100% local](https://img.shields.io/badge/runs-100%25%20local-5BD1C0)
![backend](https://img.shields.io/badge/backend-Python%20stdlib-F2C14E)
![LLM](https://img.shields.io/badge/LLM-Llama%203.1%208B%20·%20Ollama-E8795A)
![speech](https://img.shields.io/badge/speech-faster--whisper-B79CED)
![license](https://img.shields.io/badge/license-MIT-9a8fb0)

> **Music for how you actually feel.** A local, multimodal affective companion that listens to your *words*, your *tone*, and your *face*, reads the emotion underneath using **appraisal theory**, and plays music to **match** your mood — or **lift** it. You stay in control, and nothing about you ever leaves your machine.

Built for **CS 6130 — Affective Computing** (Prof. Stacy Marsella, Northeastern University).

![Resonance](docs/hero.png)

---

## Why Resonance

Music is one of the oldest tools we have for moving our emotions — yet the apps that deliver it are blind to how we feel. They sort by genre, artist, or activity ("focus," "workout"), never by the state you're actually in. The handful of "emotion-aware" apps that exist read a *single* signal (usually typed text), can't see your tone or your face, and act **on** you instead of **with** you.

Resonance is a small answer to a direct question:

> *Can a system read the emotion underneath an utterance — from words, voice, and face together — and respond with music, while staying transparent and leaving the user in control?*

---

## What makes it different

| | |
|---|---|
| 🎙️ **Multimodal, ranked fusion** | Words anchor *what happened*; voice refines the shade; the face only nudges — and only when its detection confidence is high. A **masking guard** keeps a smile or upbeat tone from flipping a stated loss into "happy." |
| 🧠 **A transparent appraisal read** | A local LLM estimates appraisal-theory dimensions — *pleasantness, arousal, control, self/other-responsibility* — and shows them as bars. No black-box mood label. |
| 🎚️ **You choose the strategy** | One tap to **sit with it** (match the feeling) or **lift me** (gently raise it) — the music-therapy *iso-principle*, with agency on top. |
| 🔁 **It learns your baseline** | A built-in self-report (SAM) closes the loop: Resonance tracks how its read compares with how you say you feel, and calibrates future reads toward *you*. |
| 🔒 **Fully local & private** | Transcription and the mood read run on your machine. Your audio, video, and derived features never leave the browser — the only thing sent out is a song title, to fetch cover art + a preview. |
| 🎬 **Beyond music** | Ask for a movie, show, book, or podcast, or name a genre/era/artist — it's honored as a hard constraint. |

---

## See it

![Resonance landing](docs/hero.png)

> 📹 *A short demo GIF of a full read (mood → appraisal bars → playlist) lives best here — drop one in at `docs/demo.gif`.*

**Try it locally in three commands** (see [Quickstart](#quickstart)):

```bash
ollama pull llama3.1:8b
pip install faster-whisper
python3 server.py      # → http://localhost:8010
```

> **Why there's no click-to-try link:** the LLM and speech recognition run *on your machine* — that privacy-first, local design is the whole point. A hosted demo would need a cloud GPU and would undercut that premise. (A separate, clearly-labeled web demo using a serverless model is a possible future addition.)

---

## How it reads you

Three signals, read at once, in a strict hierarchy:

1. **Words — primary.** Transcribed on-device (Whisper). They carry *what happened* — the event, the agent, the situation — and set the emotional territory.
2. **Voice — secondary, speaker-relative.** Loudness (RMS), pitch variability (autocorrelation), and pace, read as a deviation from *your own* running baseline rather than fixed thresholds.
3. **Face — weakest, confidence-gated.** `face-api.js` expression probabilities, with *neutral* as the baseline; a low-confidence or neutral face is treated as no signal.

The move that makes it interesting: when your words and your body disagree, it leans on the body to catch what you're not saying — **but** a clearly-stated event is never overturned (a loss stays a loss, even behind a smile).

---

## How the appraisal works

Every cue becomes a short line of text and is fused into **one prompt** (prompt-level / late fusion) sent to a local LLM, which returns structured JSON:

```json
{ "mood": "...", "medium": "music",
  "appraisal": { "pleasantness": 1-5, "arousal": 1-5, "control": 1-5,
                 "self_responsibility": 1-5, "other_responsibility": 1-5 },
  "strategy": "match | lift",
  "songs": [ { "title": "...", "artist": "...", "reason": "..." } ] }
```

**The calibration loop** turns self-report into a real correction. The client derives a per-user bias from recent SAM check-ins and the server applies it deterministically:

```python
p' = clip(round(p + 0.5 * bias), 1, 5)   # bias = mean(user_rating − model_pleasantness)
```

So a person who consistently feels better than the literal read gets their pleasantness nudged up over time — a loop that *measurably* closes, not just a logged number.

---

## Architecture

```
   BROWSER (index.html)                      LOCAL SERVER (server.py, :8010)        OFF-DEVICE
   --------------------------------          ------------------------------         ------------
   mic  → Web Audio  → prosody cues  \
   cam  → face-api   → expr + conf    > →→→  /suggest   → Llama 3.1 8B (Ollama) ─┐
   MediaRecorder → audio clip        /      /transcribe → faster-whisper         │
   SAM self-report → calibration ───/       (deterministic calibration applied)  ├─→ (song title only)
                                            /itunes (proxy) ─────────────────────┴─→ Apple iTunes API
```

One turn: **record → transcribe → summarize voice + face → fuse into one prompt → structured read → resolve each song to art + a 30-second preview.** Face and voice never leave the browser.

---

## Tech stack

| Layer | Choice |
|---|---|
| **Frontend** | Vanilla JS · Web Audio API · face-api.js · MediaRecorder |
| **Backend** | Python standard library (no framework) — ~150 lines |
| **Models (local)** | faster-whisper (`base.en`) · Llama 3.1 8B via [Ollama](https://ollama.com) |
| **Data** | Apple iTunes Search API (keyless) — cover art + previews |

100% on-device except the song lookup. No API keys, no accounts, offline-first.

---

## Quickstart

**Prerequisites:** Python 3, [Ollama](https://ollama.com), and a webcam + mic.

```bash
# 1. Pull the local model
ollama pull llama3.1:8b

# 2. Install the local speech-to-text
pip install faster-whisper

# 3. Run the server (serves the app + all endpoints)
python3 server.py
```

Open **http://localhost:8010**, press **Begin**, and just talk. (Prefer not to go hands-free? Hold the **⌥ hold to talk** button, or type.)

The face-api model weights ship in `models/`, so the app runs out of the box.

---

## Grounded in research

Resonance is built on, and honest about, the affective-computing literature:

- **Appraisal theory & EMA** — Marsella & Gratch (2009); Scherer (2001); Ortony, Clore & Collins (1988). *The read's dimensions are appraisal variables; EMA is the model it approximates.*
- **The limits of faces** — Barrett, Adolphs, Marsella, Martinez & Pollak (2019). *Why the face is a soft, confidence-gated cue.*
- **Bias in facial affect** — Rhue (2018). *Why it's down-weighted, and audited as future work.*
- **Multimodal fusion** — D'Mello & Kory (2015). *Gains are modest and reliability-dependent — hence the ranked hierarchy.*
- **Music & emotion / regulation** — Juslin & Västfjäll (2008); Saarikallio & Erkkilä (2007); Gross (1998); the iso-principle (Altshuler, 1948).

Full citations are in the [project paper](#).

---

## Honest limitations

Resonance is a **preliminary, single-developer system**, not a validated affect classifier.

- The appraisal is **LLM-estimated**, not computed by a cognitive model like EMA.
- Facial-emotion recognition is contested and demographically biased — mitigated (confidence-gating, words-primary) but not solved.
- Voice features are heuristic (speaker-relative, but uncalibrated against ground truth); transcription is English-only (`base.en`).
- The feedback loop calibrates per user but does not retrain the model.
- No large-scale evaluation yet.

---

## Roadmap

- [ ] A labeled evaluation set (SAM valence + arousal) with a second rater
- [ ] Confidence-weighted fusion *learned* from data rather than instructed
- [ ] A genuine EMA-style appraisal process under the hood
- [ ] Multilingual speech
- [ ] A controlled within-subjects study of match vs. lift on self-reported mood
- [ ] (Optional) a serverless web demo, clearly separated from the local version

---

## Repo layout

```
server.py      # local HTTP server: /transcribe, /suggest, /itunes + appraisal prompt & calibration
index.html     # single-page client: sensing, appraisal bars, match/lift, memory, playlist
models/        # face-api.js weights (TinyFaceDetector + FaceExpressionNet)
docs/          # screenshots
```

---

## Credits

Built by **Reha Bhalchandra Jambavadekar** — Khoury College of Computer Sciences, Northeastern University.
CS 6130 Affective Computing. Uses Ollama + Llama 3.1, faster-whisper, face-api.js, and the Apple iTunes Search API.

Licensed under the [MIT License](LICENSE).
