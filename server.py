import json, urllib.request, urllib.parse, http.server, socketserver, mimetypes, tempfile, os
from pathlib import Path
from urllib.parse import urlparse, parse_qs

OLLAMA = "http://localhost:11434/v1/chat/completions"
MODEL  = "llama3.1:8b"
PORT   = 8010
HERE   = Path(__file__).resolve().parent
PAGE   = HERE / "index.html"
MODELS = HERE / "models"
MEDIA_ENT = {"music":("music","song"),"movie":("movie","movie"),"show":("tvShow","tvSeason"),"book":("ebook","ebook"),"podcast":("podcast","podcast")}

SYS = "You are a warm companion grounded in appraisal theory, with great taste across music, film, books and podcasts. Return ONLY JSON, no prose."
PROMPT = '''A person tells you what's happening. You also sense how they sound and look.

Their words: "{text}"
Voice cues: {voice}
Face cues: {face}
Recent context this sitting (continuity only; may be empty): {history}
Calibration for THIS person (may be empty): {calib}

Read the emotion with appraisal theory. The channels are RANKED and you must respect the ranking:
1. WORDS are primary. They carry WHAT happened — the event, who caused it, the situation. They set the emotional territory and its sign (positive / negative / mixed). Take them at face value unless they are vague.
2. VOICE is a secondary cue. It refines the SHADE within what the words set (energetic vs. flat, steady vs. shaky) — never the territory.
3. FACE is the WEAKEST cue. Trust it only when its stated confidence is high; treat a low-confidence or neutral face as no signal. Facial expression is unreliable, so it may only nudge.
HARD RULES:
- Voice and face may shift the shade but must NOT flip the sign of a clearly stated event.
- If the words describe a clear loss, bad news, or distress, then a positive or animated voice/face is COPING or MASKING — read it as bittersweet, holding-it-together, or a brave face; NEVER as happy or celebratory.
- Only let the body lead when the WORDS themselves are vague ("I'm fine", "it's whatever").
- Do NOT assume a hidden darker feeling: a plainly positive statement with a neutral face is simply positive. People don't smile constantly, so a neutral face is never negative.
Use recent context only to follow the thread (e.g. 'something more upbeat' refers to the last set); weight the CURRENT message most. If a calibration note is given, this person tends to rate their own feeling differently from a literal read — nudge the pleasantness toward their tendency.
Rate the appraisals (1-5). Then recommend five things for this mood.
- Default to MUSIC. If they ask for a different medium, switch: a movie, a TV show, a book, or a podcast.
- If they name a GENRE, style, era, language, or artist, it is a FIRM constraint: EVERY pick MUST be in it. Let the sensed mood only steer WHICH ones within that genre (e.g. bittersweet pop, not a ballad from another genre). If their words and their tone/face disagree, honor the genre and choose ones that hold BOTH the bright and the heavy.
Pick REAL, well-known titles that are easy to find.

Return ONLY this JSON:
{{
 "mood": "<one or two words>",
 "medium": "music" | "movie" | "show" | "book" | "podcast",
 "appraisal": {{"pleasantness": <1-5>, "arousal": <1-5>, "control": <1-5>, "self_responsibility": <1-5>, "other_responsibility": <1-5>}},
 "sensed": "<one short line: what their voice/face added; '' if typed only>",
 "note": "<one warm, specific sentence, no cliches>",
 "strategy": "match",
 "songs": [ {{"title":"<title>","artist":"<artist / author / director / host>","reason":"<6-10 words>"}} ]
}}
Give exactly 5.'''

_WH = None
def whisper():
    global _WH
    if _WH is None:
        from faster_whisper import WhisperModel
        _WH = WhisperModel("base.en", device="cpu", compute_type="int8")
    return _WH

def transcribe(raw, ext):
    f = tempfile.NamedTemporaryFile(suffix=ext, delete=False); f.write(raw); f.close()
    try:
        segs, _ = whisper().transcribe(f.name, vad_filter=True)
        return " ".join(s.text.strip() for s in segs).strip()
    finally:
        try: os.unlink(f.name)
        except: pass

def ask(text, voice, face, history, prefer, calib="", calib_bias=0):
    want = detect_medium(text)
    mline = f"IMPORTANT: the person is asking for a {want}, NOT music. Every pick MUST be a real {want}." if want else "Default to MUSIC unless they clearly ask for a movie, show, book or podcast."
    pline = ((" The person CHOSE to be lifted: pick genuinely UPLIFTING, warm, energizing songs that gently raise the mood (NOT sad or heavy ones); strategy MUST be \"lift\"." if prefer=="lift" else " The person CHOSE to sit with it: pick songs that meet and validate the feeling; strategy MUST be \"match\".") if prefer in ("match","lift") else "")
    body = json.dumps({"model": MODEL, "temperature": 0.4,
        "messages":[{"role":"system","content":SYS},
                    {"role":"user","content":PROMPT.format(text=text, voice=voice or "(none)", face=face or "(camera off)", history=history or "(none)", calib=calib or "(none)") + "\n" + mline + pline}]}).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        c = json.load(r)["choices"][0]["message"]["content"]
    st,e = c.find("{"), c.rfind("}")
    out = json.loads(c[st:e+1])
    try:                                      # deterministic per-user calibration from SAM feedback
        b = float(calib_bias or 0)
        ap = out.get("appraisal")
        if b and isinstance(ap, dict) and ap.get("pleasantness"):
            ap["pleasantness"] = max(1, min(5, round(ap["pleasantness"] + 0.5*b)))
            out["calibrated"] = round(b, 1)
    except Exception: pass
    if want: out["medium"] = want
    if prefer in ("match","lift"): out["strategy"] = prefer
    return out

def detect_medium(t):
    t=(t or "").lower()
    if any(w in t for w in ["movie","film"," cinema","watch a film"]): return "movie"
    if any(w in t for w in ["tv show","series","a show","sitcom","episode","something to watch"]): return "show"
    if any(w in t for w in ["book","novel","to read","something to read","audiobook"]): return "book"
    if any(w in t for w in ["podcast"]): return "podcast"
    return None

def itunes(term, media):
    md,ent = MEDIA_ENT.get(media, ("music","song"))
    u = "https://itunes.apple.com/search?" + urllib.parse.urlencode({"term":term,"media":md,"entity":ent,"limit":1,"explicit":"No"})
    with urllib.request.urlopen(u, timeout=20) as r:
        d = json.load(r)
    if d.get("results"):
        x = d["results"][0]
        art = (x.get("artworkUrl100") or x.get("artworkUrl60") or "").replace("100x100","400x400")
        return {"preview":x.get("previewUrl"), "art":art,
                "track":x.get("trackName") or x.get("collectionName"),
                "artist":x.get("artistName"),
                "url":x.get("trackViewUrl") or x.get("collectionViewUrl")}
    return {}

class H(http.server.SimpleHTTPRequestHandler):
    def _send(self, code, obj):
        p = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(p)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/","/index.html"):
            self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers()
            self.wfile.write(PAGE.read_bytes()); return
        if u.path.startswith("/models/"):
            f = (MODELS / u.path[len("/models/"):]).resolve()
            if f.is_file() and MODELS.resolve() in f.parents:
                ct = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
                self.send_response(200); self.send_header("Content-Type",ct)
                self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(f.read_bytes()); return
            self.send_error(404); return
        if u.path == "/itunes":
            q = parse_qs(u.query); term=q.get("term",[""])[0]; media=q.get("media",["music"])[0]
            try: self._send(200, itunes(term, media))
            except Exception as ex: self._send(500, {"error":str(ex)[:200]})
            return
        self.send_error(404)
    def do_POST(self):
        n = int(self.headers.get("Content-Length",0)); raw = self.rfile.read(n)
        if self.path == "/transcribe":
            ct = self.headers.get("Content-Type",""); ext = ".webm" if "webm" in ct else (".ogg" if "ogg" in ct else ".m4a")
            try: self._send(200, {"text": transcribe(raw, ext)})
            except Exception as ex: self._send(500, {"error":str(ex)[:200]})
            return
        if self.path == "/suggest":
            d = json.loads(raw)
            try: self._send(200, ask(d.get("text",""), d.get("voice",""), d.get("face",""), d.get("history",""), d.get("prefer",""), d.get("calib",""), d.get("calib_bias",0)))
            except Exception as ex: self._send(500, {"error":str(ex)[:200]})
            return
        self.send_error(404)
    def log_message(self,*a): pass

if __name__ == "__main__":
    import threading
    threading.Thread(target=lambda: whisper(), daemon=True).start()
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("",PORT), H) as h:
        print(f"Resonance running at http://localhost:{PORT}")
        h.serve_forever()
