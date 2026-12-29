#!/usr/bin/env python3
"""Sutradara Agent — Fly.io Hackmas entry.
Personal AI-film director agent in a gloriously tacky ugly-sweater UI.
Runs anywhere Python 3.10+ runs (incl. a Fly.io Sprite), stdlib only.

Connector: when deployed on a Sprite with a Sprites connector attached,
set SPRITES_GATEWAY_URL / CONNECTOR_PROVIDER / CONNECTOR_CONNECTION_ID
and the agent calls the model through the Sprites gateway — the API key
never enters the Sprite. Without it, a local directing engine answers.
"""
import json, os, re, math, urllib.request, urllib.error
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).parent
PORT = int(os.environ.get("PORT", "8080"))

GATEWAY = os.environ.get("SPRITES_GATEWAY_URL", "").rstrip("/")  # e.g. http://sprite.internal/v1/gateway
PROVIDER = os.environ.get("CONNECTOR_PROVIDER", "openrouter")
CONNECTION_ID = os.environ.get("CONNECTOR_CONNECTION_ID", "")
MODEL = os.environ.get("CONNECTOR_MODEL", "openai/gpt-4o-mini")

def connector_configured():
    return bool(GATEWAY and CONNECTION_ID)

def call_connector(idea, opts):
    """Call an OpenAI-compatible chat endpoint through the Sprites gateway.
    No Authorization header: the gateway identifies the calling Sprite and
    attaches the stored credential itself."""
    url = f"{GATEWAY}/{PROVIDER}/{CONNECTION_ID}/chat/completions"
    system = (
        "You are Sutradara, a serious AI film director agent. Given one idea, "
        "return ONLY JSON with keys: title, logline, concept, hook, shots "
        "(array of {time, shot, camera, action, audio}), prompt9 (string, "
        "9 labelled paragraphs: FORMAT/REFERENCE ROLES/STYLE/CHARACTER/"
        "SCREEN GEOGRAPHY/SHOT LIST/ANTI-STAGNAN/AUDIO/RESTRICTIONS), "
        "checklist (array of strings, layered verification), caption "
        "(no hashtags, never starts with 'I made'). Dialogue language: "
        + opts.get("language", "Indonesian") + "."
    )
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": f"Idea: {idea}\nOptions: {json.dumps(opts)}"}],
        "temperature": 0.8,
    }).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    text = data["choices"][0]["message"]["content"]
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(text)

# ---------- Local directing engine (fallback, no key needed) ----------
GENRE_STYLE = {
    "horror": ("slow dread, practical shadows, one warm light source dying",
               "desaturated teal-black grade, lifted blacks, fine grain"),
    "comedy": ("bright timing, reaction beats, visual gag escalating",
               "warm saturated grade, clean daylight, snappy contrast"),
    "drama": ("restrained emotion, faces before plot, silence as dialogue",
              "warm desaturated grade, soft window light, gentle grain"),
    "action": ("clear geography, cause-effect hits, camera plays",
               "high-contrast grade, hard directional light, crisp motion"),
    "ads": ("specific problem in 0.5s, one transformation, proof, payoff",
            "clean commercial light, true skin texture, no beauty filter"),
    "fantasy": ("one impossible rule, everything else obeyed literally",
                "painterly layered depth, golden practicals, storybook grade"),
}

def local_direct(idea, opts):
    genre = opts.get("genre", "drama")
    dur = int(opts.get("duration", 30))
    fmt = opts.get("format", "9:16")
    lang = opts.get("language", "Indonesian")
    style, grade = GENRE_STYLE.get(genre, GENRE_STYLE["drama"])
    clean = idea.strip().rstrip(".")
    title = " ".join(clean.split()[:5]).title() or "Untitled"
    # shot plan: hook / build / turn / payoff, 2-4s shots, hard cuts
    beats = [
        (0.00, "HOOK", "extreme close-up, slow push-in",
         f"The problem is visible before any word: {clean}. One specific, readable detail fills the frame.",
         "room tone + one sharp practical sound, no music yet"),
        (0.12, "WORLD", "wide establishing, gentle arc",
         "Reveal the world and the character inside it. Geography locked: entrance left, light source right, never reversed.",
         "ambient bed fades in, distant life"),
        (0.30, "WANT", "medium close-up, over-shoulder",
         "Character acts on the want, not the camera. Hands busy, face deciding. Emotion changes once, clearly.",
         f"one line in {lang}, spoken exactly once, then silence"),
        (0.52, "TURN", "hard cut, low angle, whip pan to the reveal",
         "The turn: the thing the hook promised arrives, bigger than expected. Reaction held a beat too long.",
         "music enters on the cut, single motif"),
        (0.74, "PROOF", "insert close-ups x2, match cuts",
         "Proof beats: hands, object, consequence. No text explains it; the image proves it.",
         "practical sounds forward, music ducks"),
        (0.90, "PAYOFF", "slow pull-back to wide, hold",
         "Payoff image rhymes with the hook, transformed. Character exits frame or looks past camera. Hold 1s past comfort.",
         "motif resolves, room tone returns, cut to black"),
    ]
    shots = []
    for i, (frac, name, cam, action, audio) in enumerate(beats):
        start = round(frac * dur, 1)
        end = round(beats[i + 1][0] * dur, 1) if i + 1 < len(beats) else float(dur)
        shots.append({"time": f"{start:.1f}-{end:.1f}s", "shot": name,
                      "camera": cam, "action": action, "audio": audio})
    shot_lines = "\n".join(
        f"SHOT {i+1} ({s['time']}) {s['shot']}: {s['camera']}. {s['action']} Audio: {s['audio']}."
        for i, s in enumerate(shots))
    prompt9 = f"""FORMAT: {fmt} vertical micro-film, exactly {dur} seconds, hard cuts, no subtitles burned in, no watermark, no AI label in frame (label goes on the post).
REFERENCE ROLES: @Image1 owns the character face, age, hair and outfit exactly. @Image2 owns the location, light direction and props. References own identity and geography only, never pose or expression.
STYLE: {genre}, {style}. {grade}. Photoreal skin texture with pores, no retouch, no plastic sheen, no HDR glow.
CHARACTER: one locked character from @Image1, same face in every shot, same outfit, exact age held. Character faces the scene, never the camera, except the final payoff beat.
SCREEN GEOGRAPHY: entrance screen-left, key light screen-right, axis never crossed, eyelines match across cuts, background in shot N+1 continues shot N.
SHOT LIST:
{shot_lines}
ANTI-STAGNAN: camera moves in every shot (push, arc, whip, pull-back), shot sizes vary, no static wide except opening world and closing payoff, one emotion change per shot.
AUDIO: dialogue in {lang} only, each line spoken exactly once by its named speaker, stop after the final word, then silence; no repeated words, no filler, no narrator. Music motif enters only at the turn.
RESTRICTIONS: no readable text, no logos, no extra people, no duplicated hands, exactly five fingers, no morphing props, no face drift, no theatrical shouting."""
    checklist = [
        "LAYER 1 STORY: hook readable in 0.5s without text? one want, one turn, one payoff?",
        "LAYER 2 CHARACTER: face vs reference sheet crop-zoomed, age held, outfit identical every shot?",
        "LAYER 3 GEOGRAPHY: axis never crossed, light direction constant, background continues across cuts?",
        "LAYER 4 PROMPT: dialogue literal, each line once, language locked, duration written = duration generated?",
        "LAYER 5 COST: model, duration and credit cost quoted and approved before any paid generate?",
        "LAYER 6 RESULT: every second audited — faces, hands, mouths, subtitles on the actual spoken word?",
        "LAYER 7 POST: AI label ticked on the post (never burned in), caption has no hashtags?",
    ]
    caption = (f"{clean[0].upper() + clean[1:]}. "
               f"Shot by shot, no shortcuts: concept first, camera second, prompt last. "
               f"Full breakdown in the replies if you want the recipe.")
    return {
        "title": title.upper(),
        "logline": f"{clean} — told in {dur} seconds, one turn, no wasted frame.",
        "concept": (f"A {genre} micro-film built on one rule: the hook shows the problem, "
                    f"the turn breaks the expectation, the payoff rhymes with the first frame. "
                    f"Directing approach: {style}."),
        "hook": shots[0]["action"],
        "shots": shots,
        "prompt9": prompt9,
        "checklist": checklist,
        "caption": caption,
    }


# ---------- Project Bible (persistent on disk) ----------
BIBLE_PATH = Path(os.environ.get("BIBLE_PATH", str(ROOT / "data" / "project-bible.json")))
BOX_PROVIDER = os.environ.get("BOX_CONNECTOR_PROVIDER", "box")
BOX_CONNECTION_ID = os.environ.get("BOX_CONNECTOR_CONNECTION_ID", "")
BOX_FOLDER_ID = os.environ.get("BOX_FOLDER_ID", "0")

DEFAULT_BIBLE = {
  "project": "SUAMI YANG PULANG SETELAH 15 TAHUN (demo locks)",
  "characters": [
    {"name":"Wulan","age":42,"face":"mature oval face, long wavy black hair","outfit":"deep teal midi dress + cream cardigan","voice":"warm mature female, restrained"},
    {"name":"Dedi","age":45,"face":"weathered lean face, thin scar left temple, clean left cheek","outfit":"navy shirt + brown trousers + old dark jacket","voice":"low raspy weathered male, slow"},
    {"name":"Fajar","age":44,"face":"fuller clean-shaven face, black rectangular glasses","outfit":"olive shirt sleeves rolled + beige trousers","voice":"calm warm baritone, steady"},
    {"name":"Rian","age":20,"face":"slim tall, short textured black hair, strong jaw","outfit":"maroon crew-neck sweater + dark jeans","voice":"clear youthful tenor, earnest"},
    {"name":"Tia","age":16,"face":"round youthful face, long black hair low ponytail","outfit":"mustard blouse + long cream skirt","voice":"bright clear youthful female, quick"},
  ],
  "locations": [
    {"name":"Ruang tengah","lock":"teal sofa screen-left, sheer curtains + key light screen-right, axis never crossed"},
    {"name":"Teras malam","lock":"teak bench, green gate, warm lantern practical, rain-wet floor"},
    {"name":"Kamar Tia","lock":"pink bed, wooden desk, soft window light left"},
  ],
  "dialogue_owners": {"Kamu benar curiga, Nak. Saya juga akan curiga.":"Dedi",
                      "Ledakan, grafting, patah tangan. Semua ada jawabannya.":"Fajar",
                      "Masuk akal!":"Rian"},
  "progress": {"minutes_done": [], "clips_done": 0, "credits_spent": 0, "tracker": []},
  "updated_at": None,
}

def load_bible():
    try:
        if BIBLE_PATH.exists():
            return json.loads(BIBLE_PATH.read_text())
    except Exception:
        pass
    return json.loads(json.dumps(DEFAULT_BIBLE))

def save_bible(bible):
    bible["updated_at"] = datetime.now(timezone.utc).isoformat()
    BIBLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    BIBLE_PATH.write_text(json.dumps(bible, indent=2, ensure_ascii=False))
    return bible

def box_configured():
    return bool(GATEWAY and BOX_CONNECTION_ID)

def save_bible_to_box(bible):
    """Bonus path: upload bible JSON through the Sprites gateway to Box.
    Only runs when BOX_CONNECTOR_CONNECTION_ID is set; errors are reported
    honestly, never faked. Key stays off the Sprite (gateway attaches it)."""
    if not box_configured():
        return {"box": "not-configured", "detail": "set BOX_CONNECTOR_CONNECTION_ID to enable"}
    url = f"{GATEWAY}/{BOX_PROVIDER}/{BOX_CONNECTION_ID}/upload/files/content"
    boundary = "----sutradara-bible"
    payload = json.dumps(bible, ensure_ascii=False).encode()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"attributes\"\r\n\r\n"
            + json.dumps({"name":"project-bible.json","parent":{"id":BOX_FOLDER_ID}})
            + f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"project-bible.json\"\r\nContent-Type: application/json\r\n\r\n").encode()            + payload + f"\r\n--{boundary}--\r\n".encode()
    def _post(u):
        req = urllib.request.Request(u, data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    try:
        return {"box": "uploaded", "status": _post(url)}
    except urllib.error.HTTPError as e:
        if e.code != 409:
            return {"box": "failed", "detail": f"HTTPError: {e}"}
        # File exists: find it and replace content via Box upload API.
        try:
            list_url = f"{GATEWAY}/{BOX_PROVIDER}/{BOX_CONNECTION_ID}/2.0/folders/{BOX_FOLDER_ID}/items?fields=id,name"
            with urllib.request.urlopen(list_url, timeout=30) as r:
                entries = json.loads(r.read()).get("entries", [])
            fid = next((x["id"] for x in entries if x.get("name") == "project-bible.json"), None)
            if not fid:
                return {"box": "failed", "detail": "409 but file not found in folder"}
            rep_url = f"{GATEWAY}/{BOX_PROVIDER}/{BOX_CONNECTION_ID}/upload/files/{fid}/content"
            return {"box": "uploaded", "status": _post(rep_url), "replaced": fid}
        except Exception as e2:
            return {"box": "failed", "detail": f"{type(e2).__name__}: {e2}"}
    except Exception as e:
        return {"box": "failed", "detail": f"{type(e).__name__}: {e}"}

def fetch_bible_from_box():
    if not box_configured():
        return {"box": "not-configured"}
    try:
        list_url = f"{GATEWAY}/{BOX_PROVIDER}/{BOX_CONNECTION_ID}/2.0/folders/{BOX_FOLDER_ID}/items?fields=id,name"
        with urllib.request.urlopen(list_url, timeout=30) as r:
            entries = json.loads(r.read()).get("entries", [])
        fid = next((x["id"] for x in entries if x.get("name") == "project-bible.json"), None)
        if not fid:
            return {"box": "not-found"}
        url = f"{GATEWAY}/{BOX_PROVIDER}/{BOX_CONNECTION_ID}/2.0/files/{fid}/content"
        with urllib.request.urlopen(url, timeout=30) as r:
            bible = json.loads(r.read())
        save_bible(bible)
        return {"box": "fetched", "file_id": fid, "project": bible.get("project"),
                "characters": [c["name"] for c in bible.get("characters", [])]}
    except Exception as e:
        return {"box": "failed", "detail": f"{type(e).__name__}: {e}"}

def roast(idea):
    idea=(idea or "").strip()
    weak=[]
    if len(idea.split())<8: weak.append("one sentence is not a story yet: who wants what, and what blocks them?")
    if not any(w in idea.lower() for w in ["but","tapi","namun","secret","rahasia","dead","mati","return","pulang","choose","pilih"]):
        weak.append("no turn visible: add a BUT that breaks the first expectation")
    if not any(w in idea.lower() for w in ["home","rumah","family","keluarga","mother","ibu","father","ayah","love","cinta"]):
        weak.append("no heart visible: name what the character stands to lose")
    verdict = "Not slop. But not a film yet either." if weak else "This has a spine. Now prove it in the first 3 seconds."
    return {"verdict": verdict, "weak_points": weak or ["hook must show the problem before any dialogue"],
            "director_order": "Concept first. Lock character, place, camera, light. Prompt last. No hashtags."}

def captions(idea):
    base=(idea or "a small film with a big turn").strip().rstrip(".")
    return {"captions":[
      f"He came home to a house that was never his. {base}.",
      f"The first frame lies. The last one pays it off. {base}.",
      f"lagi belajar bikin film AI yang nggak kaku, hook-nya harus kena di 3 detik pertama. {base}."],
      "rule":"no hashtags, conflict first, never beg for engagement"}

def bible_lock_lines(bible):
    chars = "; ".join(f"{c['name']} ({c['age']}): {c['face']}; outfit {c['outfit']}; voice {c['voice']}"
                      for c in bible.get("characters", []))
    locs = "; ".join(f"{l['name']}: {l['lock']}" for l in bible.get("locations", []))
    return chars, locs

# ---------- Continuity checker (the star) ----------
def parse_scene(text):
    """One beat per line: Name | outfit | voice | dialogue"""
    beats = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split("|")]
        while len(parts) < 4:
            parts.append("")
        beats.append({"name": parts[0], "outfit": parts[1], "voice": parts[2], "line": parts[3].strip('"')})
    return beats

def check_continuity(beats, bible):
    chars = {c["name"].lower(): c for c in bible.get("characters", [])}
    owners = bible.get("dialogue_owners", {})
    violations = []
    for i, b in enumerate(beats):
        c = chars.get(b["name"].lower())
        if not c:
            violations.append({"beat": i+1, "type": "unknown-character", "name": b["name"],
                "detail": f"{b['name']} is not in the Project Bible cast lock.",
                "lock": "Cast is locked in the bible; no extra people."})
            continue
        if b["outfit"] and b["outfit"].lower() not in c["outfit"].lower() and c["outfit"].lower() not in b["outfit"].lower():
            # token overlap check so partial descriptions pass
            want = set(re.findall(r"[a-z]+", c["outfit"].lower()))
            got = set(re.findall(r"[a-z]+", b["outfit"].lower()))
            if len(want & got) < max(2, len(want)//3):
                violations.append({"beat": i+1, "type": "outfit-changed", "name": c["name"],
                    "detail": f"{c['name']} wears '{b['outfit']}' but the lock is '{c['outfit']}'.",
                    "lock": f"Outfit lock ({c['name']}): {c['outfit']} — same every shot in the pilot."})
        if b["voice"]:
            # voice swapped if it matches another character's voice better
            for other in bible.get("characters", []):
                if other["name"] == c["name"]:
                    continue
                ow = set(re.findall(r"[a-z]+", other["voice"].lower()))
                gw = set(re.findall(r"[a-z]+", b["voice"].lower()))
                cw = set(re.findall(r"[a-z]+", c["voice"].lower()))
                exact = b["voice"].strip().lower() == other["voice"].strip().lower()
                if exact or (len(ow & gw) >= 3 and len(ow & gw) > len(cw & gw) + 1):
                    violations.append({"beat": i+1, "type": "voice-swapped", "name": c["name"],
                        "detail": f"{c['name']} speaks with {other['name']}'s voice ('{b['voice']}').",
                        "lock": f"Voice lock ({c['name']}): {c['voice']}."})
                    break
        if b["line"] and b["line"] in owners and owners[b["line"]] != c["name"]:
            violations.append({"beat": i+1, "type": "wrong-speaker", "name": c["name"],
                "detail": f"'{b['line']}' is spoken by {c['name']} but belongs to {owners[b['line']]}.",
                "lock": f"Dialogue owner lock: this line is {owners[b['line']]}'s, exactly once."})
    return violations

def fix_continuity(beats, bible):
    chars = {c["name"].lower(): c for c in bible.get("characters", [])}
    owners = bible.get("dialogue_owners", {})
    fixed = []
    for b in beats:
        c = chars.get(b["name"].lower())
        if not c:
            continue
        nb = dict(b)
        nb["outfit"] = c["outfit"]
        nb["voice"] = c["voice"]
        if nb["line"] in owners:
            nb["name"] = owners[nb["line"]]
            oc = chars[owners[nb["line"]].lower()]
            nb["outfit"], nb["voice"] = oc["outfit"], oc["voice"]
        fixed.append(nb)
    return fixed

def plant_errors(bible):
    """Demo scene with 3 planted continuity errors."""
    return [
      {"name":"Dedi","outfit":"red hoodie + shorts","voice":"low raspy weathered male, slow",
       "line":"Kamu benar curiga, Nak. Saya juga akan curiga."},
      {"name":"Fajar","outfit":"olive shirt sleeves rolled + beige trousers","voice":"bright clear youthful female, quick",
       "line":"Ledakan, grafting, patah tangan. Semua ada jawabannya."},
      {"name":"Tia","outfit":"mustard blouse + long cream skirt","voice":"bright clear youthful female, quick",
       "line":"Masuk akal!"},
    ]

def beats_to_text(beats):
    return "\n".join(f"{b['name']} | {b['outfit']} | {b['voice']} | {b['line']}" for b in beats)

# ---------- Estimate + tracker ----------
def estimate(opts):
    dur = float(opts.get("duration", 60))
    clip = float(opts.get("clip_seconds", 30))
    shots = int(opts.get("shots", max(1, round(dur/10))))
    frame_cost = float(opts.get("frame_cost", 1))
    credit_per_second = float(opts.get("credit_per_second", 6))
    clips = math.ceil(dur/clip)
    frames = shots  # one start frame per shot
    video_credits = dur * credit_per_second
    frame_credits = frames * frame_cost
    return {"duration_seconds": dur, "clip_seconds": clip, "clips": clips,
            "frames": frames, "shots": shots,
            "video_credits": video_credits, "frame_credits": frame_credits,
            "total_credits": video_credits + frame_credits,
            "note": "Quote before generate; retry budget not included."}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT / "static"), **kw)
    def log_message(self, *a):
        pass
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path == "/api/status":
            bible = load_bible()
            return self._json(200, {
                "agent": "Sutradara Agent", "connector_configured": connector_configured(),
                "provider": PROVIDER if connector_configured() else None,
                "mode": "sprites-connector" if connector_configured() else "local-engine",
                "box_configured": box_configured(),
                "bible_project": bible.get("project"), "bible_path": str(BIBLE_PATH),
                "progress": bible.get("progress"),
            })
        if self.path == "/api/bible":
            return self._json(200, load_bible())
        if self.path == "/":
            self.path = "/index.html"
        return super().do_GET()
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/bible":
                bible = save_bible(payload.get("bible") or payload)
                return self._json(200, {"saved": True, "bible": bible,
                                        "box": save_bible_to_box(bible)})
            if self.path == "/api/box/fetch":
                return self._json(200, fetch_bible_from_box())
            if self.path == "/api/box/save":
                bible = load_bible()
                return self._json(200, {"saved": True, "box": save_bible_to_box(bible)})
            if self.path == "/api/roast":
                return self._json(200, roast(payload.get("idea","")))
            if self.path == "/api/captions":
                return self._json(200, captions(payload.get("idea","")))
            if self.path == "/api/plant":
                bible = load_bible(); beats = plant_errors(bible)
                return self._json(200, {"scene": beats_to_text(beats), "beats": beats,
                    "hint": "3 errors planted: outfit changed, voice swapped, wrong speaker. Run the check."})
            if self.path == "/api/check":
                bible = load_bible()
                beats = payload.get("beats") or parse_scene(payload.get("scene",""))
                v = check_continuity(beats, bible)
                return self._json(200, {"violations": v, "clean": not v, "beats": beats,
                    "stamp": "🦌✅ CONTINUITY APPROVED" if not v else None})
            if self.path == "/api/fix":
                bible = load_bible()
                beats = payload.get("beats") or parse_scene(payload.get("scene",""))
                fixed = fix_continuity(beats, bible)
                v = check_continuity(fixed, bible)
                return self._json(200, {"scene": beats_to_text(fixed), "beats": fixed,
                    "violations_after": v, "stamp": "🦌✅ CONTINUITY APPROVED — reindeer stamp"})
            if self.path == "/api/estimate":
                return self._json(200, estimate(payload))
            if self.path == "/api/track":
                bible = load_bible(); prog = bible.setdefault("progress",
                    {"minutes_done": [], "clips_done": 0, "credits_spent": 0, "tracker": []})
                entry = {"label": payload.get("label","clip"),
                         "credits": float(payload.get("credits",0)),
                         "at": datetime.now(timezone.utc).isoformat()}
                prog["tracker"].append(entry)
                prog["credits_spent"] = prog.get("credits_spent",0) + entry["credits"]
                if payload.get("minute") is not None and payload["minute"] not in prog["minutes_done"]:
                    prog["minutes_done"].append(payload["minute"])
                prog["clips_done"] = prog.get("clips_done",0) + int(payload.get("clips",0))
                save_bible(bible)
                return self._json(200, {"progress": prog})
            if self.path != "/api/direct":
                return self._json(404, {"error": "not found"})
            idea = (payload.get("idea") or "").strip()
            if not idea:
                return self._json(400, {"error": "idea is required"})
            opts = payload.get("options") or {}
            source = "local-engine"
            if connector_configured():
                try:
                    result = call_connector(idea, opts)
                    source = f"sprites-connector:{PROVIDER}"
                except Exception as e:  # gateway down -> never dead-end the demo
                    result = local_direct(idea, opts)
                    source = f"local-engine (connector fallback: {type(e).__name__})"
            else:
                result = local_direct(idea, opts)
            bible = load_bible()
            chars, locs = bible_lock_lines(bible)
            result["prompt9"] = (result.get("prompt9","") +
                f"\nPROJECT BIBLE LOCKS (persistent, auto-applied): {chars}. Locations: {locs}.")
            result["checklist"] = (result.get("checklist") or []) + [
                "LAYER 8 CONTINUITY: run the bible check — outfit, voice and dialogue owner locks unbroken?"]
            result["estimate"] = estimate({"duration": opts.get("duration",30),
                                           "shots": len(result.get("shots") or []) or 6})
            result["bible_applied"] = bible.get("project")
            result["source"] = source
            return self._json(200, result)
        except Exception as e:
            return self._json(500, {"error": str(e)})

if __name__ == "__main__":
    print(f"Sutradara Agent on :{PORT} mode={'connector' if connector_configured() else 'local'}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
