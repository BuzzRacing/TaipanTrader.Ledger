"""Video Test Bench (Anthony, 6 Dec 2026): try one library picture through different video models and
methods, one render at a time, and compare the clips. Admin page: web/video-bench.js.

Everything renders on the image farm's ComfyUI (imagegen.py); this module builds the ComfyUI graph for each
workflow, runs exactly one render at a time (plus one waiting in a "next" slot), keeps the clips in
web/bench_clips/ and the run history in config/video_bench.json. Bench clips are not in the Media Library
until the admin saves one. Polishing a finished clip (blend smoothing, upscale, sharpen) and the loop-seam
check run on this computer with PyAV, so they need no new render.

Workflows: "wan" (Wan 2.2 14B: single pass, single pass with the 4-step speed LoRAs, or the game's current
three chained passes), "ltx" (LTX-Video 0.9.x checkpoints), "h3" (MiniMax H3 first-frame-to-video; graph
taken from ComfyUI's own "Image to Video (MiniMax H3)" blueprint)."""
import json
import os
import re
import secrets
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import imagegen

ROOT = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(ROOT, "config", "video_bench.json")
CLIP_DIR = os.path.join(ROOT, "web", "bench_clips")
CLIP_URL = "/bench_clips/"

WORKFLOWS = ("wan", "ltx", "h3", "ltx2")
QUALITIES = ("draft", "final")
DEFECT_KEYS = ("face", "hands", "body", "motion", "seam", "prompt")
DEFECT_VALUES = ("", "ok", "bad", "jitter")
OPS = ("smooth", "upscale", "sharpen")
MAX_RUNS = 400
TIMEOUT_SECONDS = 3600

# Where each kind of model file lives under the farm's model folders (D:\StabilityMatrix\Data\Models).
FOLDERS = {"unet": "DiffusionModels", "clip": "TextEncoders", "vae": "VAE", "lora": "Lora", "ckpt": "StableDiffusion",
           "ltxte": "TextEncoders", "upscale": "D:\\StabilityMatrix\\Data\\Packages\\ComfyUI\\models\\latent_upscale_models"}

# From ComfyUI's own "Image to Video (MiniMax H3)" blueprint on the farm.
LORA_DIR = r"D:\StabilityMatrix\Data\Models\Lora"
_family_cache = {}


FARM_PATHS = r"D:\StabilityMatrix\Data\Packages\ComfyUI\extra_model_paths.yaml"


def lora_dirs():
    """Every folder the farm reads LoRAs from: the main one plus those in its extra_model_paths.yaml."""
    dirs = [LORA_DIR]
    try:
        import yaml
        with open(FARM_PATHS, encoding="utf-8") as f:
            sections = yaml.safe_load(f) or {}
        for sec in sections.values():
            if not isinstance(sec, dict) or not sec.get("loras"):
                continue
            base = str(sec.get("base_path") or "")
            for line in str(sec["loras"]).splitlines():
                line = line.strip()
                if line:
                    dirs.append(os.path.normpath(os.path.join(base, line)))
    except (ImportError, OSError, ValueError, AttributeError):
        pass
    seen = []
    for d in dirs:
        if d not in seen and os.path.isdir(d):
            seen.append(d)
    return seen


def lora_family(name):
    """Which model a LoRA file is built for, read from its header: "h3", "wan" or "other". "" if it cannot be read."""
    path, stamp = "", 0
    for folder in lora_dirs():
        cand = os.path.join(folder, name.replace("/", os.sep).replace("\\", os.sep))
        if os.path.isfile(cand):
            path, stamp = cand, os.path.getmtime(cand)
            break
    if not path:
        return ""
    hit = _family_cache.get(name)
    if hit and hit[0] == stamp:
        return hit[1]
    try:
        with open(path, "rb") as f:
            size = int.from_bytes(f.read(8), "little")
            if not 2 <= size <= 64 * 1024 * 1024:
                return ""
            head = json.loads(f.read(size))
    except (OSError, ValueError):
        return ""
    meta = head.pop("__metadata__", None) or {}
    keys = " ".join(head)
    base = str(meta.get("ss_base_model_version", "")).lower()
    if "minimax_h3" in base or "audio_patch_proj" in keys or "adaln_proj" in keys or (
            "blocks" in keys and "attn" in keys and "out_proj" in keys and not re.search("cross_attn|layers|transformer_blocks", keys)):
        fam = "h3"
    elif "cross_attn" in keys and "blocks" in keys:
        fam = "wan"
    else:
        fam = "other"
    _family_cache[name] = (stamp, fam)
    return fam


H3_FILES = {"unet":"minimax_h3_fl2va_pruned_int8_convrot.safetensors",
            "clip": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
            "vae": "minimax_h3_video_vae_fp16.safetensors",
            "avae": "minimax_h3_audio_vae_fp32.safetensors"}
# From ComfyUI's own "Image to Video (LTX-2.3)" blueprint on the farm.
LTX2_TEXT_ENCODER = "gemma_3_12B_it_fp4_mixed.safetensors"
LTX2_UPSCALER = "ltx-2.3-spatial-upscaler-x2-1.1.safetensors"
LTX2_DISTILLED_LORA = "ltx-2.3-22b-distilled-lora-384"
LTX2_NEGATIVE = "pc game, console game, video game, cartoon, childish, ugly"
LTX2_NAME = re.compile(r"ltx-?2|10eros", re.I)
H3_TURBO_LORA = "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors"

METHODS = {
    "wan": [("single", "Image to video, one pass"),
            ("fast", "One pass with the 4-step speed LoRA (much quicker)"),
            ("chained", "Three chained passes, looping (the game's current way)")],
    "ltx": [("i2v", "Image to video, first frame (LTX-Video 0.9.x)")],
    "h3": [("fl2va", "First frame to video")],
    "ltx2": [("i2v", "Image to video, two stages with a 2x upscale")],
}
LABELS = {"wan": "Wan 2.2 14B", "ltx": "LTX-Video", "h3": "MiniMax H3", "ltx2": "LTX 2.3"}

# Guesses until a workflow has finished runs of its own: seconds per clip.
GUESS_SECONDS = {("wan", "single", "draft"): 150, ("wan", "single", "final"): 420, ("wan", "fast", "draft"): 45,
                 ("wan", "fast", "final"): 120, ("wan", "chained", "draft"): 420, ("wan", "chained", "final"): 1500,
                 ("ltx", "i2v", "draft"): 40, ("ltx", "i2v", "final"): 120, ("h3", "fl2va", "draft"): 240,
                 ("h3", "fl2va", "final"): 600, ("ltx2", "i2v", "draft"): 300, ("ltx2", "i2v", "final"): 900}

_lock = threading.RLock()
_wake = threading.Condition(_lock)
_cache = {"at": 0.0, "data": None}
_current = {"run": None, "image": None, "stop": False, "prompt_id": ""}
_next = {"run": None, "image": None}
_started = False
_polish_busy = threading.Event()


class BenchError(Exception):
    pass


# ------------------------------------------------------------------ store --
def _load():
    try:
        with open(STORE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    out = {"runs": data.get("runs") if isinstance(data.get("runs"), list) else [],
           "sets": data.get("sets") if isinstance(data.get("sets"), list) else [],
           "presets": data.get("presets") if isinstance(data.get("presets"), list) else []}
    return out


def _save(data):
    data["runs"] = data["runs"][:MAX_RUNS]
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    tmp = STORE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, STORE)


def _update(run_id, **fields):
    with _lock:
        data = _load()
        for r in data["runs"]:
            if r["id"] == run_id:
                r.update(fields)
                _save(data)
                return r
    return None


def get_run(run_id):
    with _lock:
        return next((r for r in _load()["runs"] if r["id"] == run_id), None)


# ------------------------------------------------------------------ farm --
def _options(spec):
    first = spec[0]
    if isinstance(first, list):
        return list(first)
    if first == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
        return list(spec[1].get("options") or [])
    return []


def _farm_list(base, node, field):
    info = imagegen._json(base + "/object_info/" + node, timeout=20)
    return _options(info[node]["input"]["required"][field])


_last_good = {"data": None}


def farm_choices(force=False):
    """The model files the farm can use right now. Cached for 15 seconds."""
    with _lock:
        if not force and _cache["data"] is not None and time.time() - _cache["at"] < 15:
            return _cache["data"]
    base = imagegen._settings()[1]
    out = {"error": ""}
    for key, node, field in (("unet", "UNETLoader", "unet_name"), ("gguf", "UnetLoaderGGUF", "unet_name"),
                             ("ckpt", "CheckpointLoaderSimple", "ckpt_name"),
                             ("lora", "LoraLoaderModelOnly", "lora_name"), ("clip", "CLIPLoader", "clip_name"),
                             ("vae", "VAELoader", "vae_name"), ("interp", "FrameInterpolationModelLoader", "model_name"),
                             ("ltxte", "LTXAVTextEncoderLoader", "text_encoder"),
                             ("upscale", "LatentUpscaleModelLoader", "model_name")):
        try:
            out[key] = _farm_list(base, node, field)
        except (imagegen.ImageGenError, KeyError, TypeError, IndexError) as exc:
            out[key] = list((_last_good.get("data") or {}).get(key) or [])
            if key == "unet":
                out["error"] = str(exc)[:200] if isinstance(exc, imagegen.ImageGenError) else \
                    "The image farm did not list its models."
    with _lock:
        _cache.update(at=time.time(), data=out)
        if not out["error"]:
            _last_good["data"] = out
    return out


def _has(lst, name):
    return name in lst


def _low_twin(name):
    """The low-noise file's name for a high-noise one: high -> low, High -> Low, HIGH -> LOW."""
    def swap(m):
        w = m.group(0)
        return "LOW" if w.isupper() else "Low" if w[0].isupper() else "low"
    return re.sub("high", swap, name, count=1, flags=re.I)


def wan_pairs(ch):
    """(high-noise file, low-noise file) pairs of Wan I2V models the farm has."""
    pairs = []
    files = ch.get("unet", []) + [g for g in ch.get("gguf", []) if g not in ch.get("unet", [])]
    for name in files:
        low = name.lower()
        if "i2v" in low and "high" in low:
            other = _low_twin(name)
            if other in files:
                pairs.append((name, other))
    return pairs


def speed_loras(ch):
    """The Wan 2.2 4-step (lightx2v) LoRA pair: (high, low), or None."""
    for name in ch.get("lora", []):
        low = name.lower()
        if "lightx2v" in low and "high" in low and "i2v" in low:
            other = _low_twin(name)
            if other in ch.get("lora", []):
                return name, other
    return None


def _distilled_lora(ch):
    for name in ch.get("lora", []):
        if LTX2_DISTILLED_LORA in name.lower():
            return name
    return ""


def _is_h3_lora(name):
    """H3 by header when the file can be read here; by name when it cannot (the Pi has no copy of the farm's files)."""
    fam = lora_family(name)
    return fam == "h3" or (fam == "" and bool(re.search(r"h3", name, re.I)))


def catalogue(ch=None):
    """What the page offers: per workflow its methods, models, and any files still missing."""
    ch = ch or farm_choices()
    wan = [{"id": h, "label": os.path.splitext(h)[0], "low": lo} for h, lo in wan_pairs(ch)]
    wan_missing = []
    if not wan:
        wan_missing.append({"kind": "unet", "file": imagegen.VIDEO_DEFAULTS["high_noise"]})
    for kind, name in (("clip", imagegen.VIDEO_DEFAULTS["text_encoder"]), ("vae", imagegen.VIDEO_DEFAULTS["vae"])):
        if not _has(ch.get(kind, []), name):
            wan_missing.append({"kind": kind, "file": name})
    ltx = [{"id": c, "label": os.path.splitext(c)[0], "note": ""} for c in ch.get("ckpt", [])
           if "ltx" in c.lower() and not LTX2_NAME.search(c)]
    ltx.sort(key=lambda m: "distilled" not in m["id"].lower())
    ltx_missing = [] if ltx else [{"kind": "ckpt", "file": "an LTX-Video checkpoint (for example the Eros merge)"}]
    if not any(re.search(r"t5xxl", c, re.I) for c in ch.get("clip", [])):
        ltx_missing.append({"kind": "clip", "file": "t5xxl_fp16.safetensors"})
    ltx2 = [{"id": c, "label": os.path.splitext(c)[0]} for c in ch.get("ckpt", []) if LTX2_NAME.search(c)]
    ltx2.sort(key=lambda m: "distilled" not in m["id"].lower())
    ltx2_missing = [] if ltx2 else [{"kind": "ckpt", "file": "an LTX 2.3 checkpoint (ltx-2.3-22b-distilled-fp8, or the 10Eros merge)"}]
    if not any("gemma" in t.lower() for t in ch.get("ltxte", [])):
        ltx2_missing.append({"kind": "ltxte", "file": LTX2_TEXT_ENCODER})
    if not ch.get("upscale"):
        ltx2_missing.append({"kind": "upscale", "file": LTX2_UPSCALER})
    h3 = [{"id": u, "label": os.path.splitext(u)[0]} for u in ch.get("unet", []) if "minimax_h3" in u.lower()]
    h3_missing = []
    for key in ("unet", "clip", "vae", "avae"):
        kind = {"avae": "vae"}.get(key, key)
        have = ch.get(kind, [])
        if key == "unet" and h3:
            continue
        if not _has(have, H3_FILES[key]):
            h3_missing.append({"kind": kind, "file": H3_FILES[key]})
    speed = speed_loras(ch)
    return {
        "wan": {"label": LABELS["wan"], "methods": [{"id": i, "label": l} for i, l in METHODS["wan"]], "models": wan,
                "missing": wan_missing, "speed_lora": speed[0] if speed else "",
                "ready": {"single": not wan_missing, "fast": not wan_missing and bool(speed), "chained": not wan_missing}},
        "ltx": {"label": LABELS["ltx"], "methods": [{"id": i, "label": l} for i, l in METHODS["ltx"]], "models": ltx,
                "missing": ltx_missing, "ready": {"i2v": not ltx_missing}},
        "h3": {"label": LABELS["h3"], "methods": [{"id": i, "label": l} for i, l in METHODS["h3"]], "models": h3,
               "missing": h3_missing, "turbo_lora": H3_TURBO_LORA if _has(ch.get("lora", []), H3_TURBO_LORA) else "",
               "ready": {"fl2va": not h3_missing}},
        "ltx2": {"label": LABELS["ltx2"], "methods": [{"id": i, "label": l} for i, l in METHODS["ltx2"]], "models": ltx2,
                 "missing": ltx2_missing, "distilled_lora": _distilled_lora(ch), "ready": {"i2v": not ltx2_missing}},
        "folders": FOLDERS,
        "loras": [n for n in ch.get("lora", []) if "/" not in n and "\\" not in n],
        "loras_h3": [n for n in ch.get("lora", []) if "/" not in n and "\\" not in n and _is_h3_lora(n)],
        "loras_ltx2":[n for n in ch.get("lora", []) if re.search(r"ltx", n, re.I)],
        "interp_models": ch.get("interp", []),
    }


# ------------------------------------------------------------------ graphs --
class _Graph:
    def __init__(self):
        self.nodes = {}

    def add(self, cls, **inputs):
        key = str(len(self.nodes) + 1)
        self.nodes[key] = {"class_type": cls, "inputs": inputs}
        return key


def _r(key, slot=0):
    return [key, slot]


def _mult(n, m):
    return max(m, int(round(n / float(m))) * m)


def clip_size(width, height, short_side, multiple):
    w, h = int(width or 0), int(height or 0)
    if w <= 0 or h <= 0:
        w, h = 3, 4
    if w <= h:
        return _mult(short_side, multiple), _mult(short_side * h / w, multiple)
    return _mult(short_side * w / h, multiple), _mult(short_side, multiple)


def _lora_chain(g, model, loras):
    for name, strength in loras:
        model = _r(g.add("LoraLoaderModelOnly", model=model, lora_name=name, strength_model=float(strength)))
    return model


def h3_frames(seconds):
    """H3 works on a 17k+5 frame grid at 24 fps."""
    k = max(0, -(-(int(round(seconds * 24)) - 5) // 17))
    return 17 * k + 5


def ltx2_frames(seconds, fps=24):
    """LTX 2.3 works on a 8k+1 frame grid."""
    return 8 * max(1, int(round(seconds * fps / 8.0))) + 1


def profile(workflow, method, quality, turbo=False):
    """Settings for a workflow at draft or final quality."""
    d = quality == "draft"
    if workflow == "wan":
        if method == "fast":
            return {"short": 320 if d else 480, "frames": 49 if d else 81, "steps": 4, "split": 2, "cfg": 1.0,
                    "shift": 5.0, "fps": 16, "upscale": 1.0 if d else 1.5, "sharpen": 0.0 if d else 0.4}
        return {"short": 320 if d else 480, "frames": 49 if d else 81, "steps": 10 if d else 20, "split": 5 if d else 10,
                "cfg": 3.5, "shift": 8.0, "fps": 16, "upscale": 1.0 if d else 1.5, "sharpen": 0.0 if d else 0.4}
    if workflow == "ltx":
        return {"short": 384 if d else 512, "frames": 49 if d else 121, "steps": 8, "cfg": 1.0, "fps": 24}
    if workflow == "ltx2":
        return {"short": 512 if d else 768, "frames": ltx2_frames(3 if d else 5), "steps": 8, "cfg": 1.0, "fps": 24}
    steps = (4 if d else 6) if turbo else (10 if d else 20)
    return {"short": 512 if d else 704, "frames": 56 if d else 124, "steps": steps, "fps": 24}


def build_wan(p, pr):
    g = _Graph()
    def loader(name):
        if name.lower().endswith(".gguf"):
            return g.add("UnetLoaderGGUF", unet_name=name)
        return g.add("UNETLoader", unet_name=name, weight_dtype="default")
    hi, lo = loader(p["model"]), loader(p["low"])
    mh = _lora_chain(g, _r(hi), p["loras_high"])
    ml = _lora_chain(g, _r(lo), p["loras_low"])
    clip = g.add("CLIPLoader", clip_name=imagegen.VIDEO_DEFAULTS["text_encoder"], type="wan", device="default")
    vae = g.add("VAELoader", vae_name=imagegen.VIDEO_DEFAULTS["vae"])
    img = g.add("LoadImage", image=p["image"])
    pos = g.add("CLIPTextEncode", clip=_r(clip), text=p["prompt"])
    neg = g.add("CLIPTextEncode", clip=_r(clip), text=p["negative"])
    sh = g.add("ModelSamplingSD3", model=mh, shift=pr["shift"])
    sl = g.add("ModelSamplingSD3", model=ml, shift=pr["shift"])
    i2v = g.add("WanImageToVideo", positive=_r(pos), negative=_r(neg), vae=_r(vae), start_image=_r(img),
                width=p["width"], height=p["height"], length=pr["frames"], batch_size=1)
    k1 = g.add("KSamplerAdvanced", model=_r(sh), add_noise="enable", noise_seed=p["seed"], steps=pr["steps"],
               cfg=pr["cfg"], sampler_name="euler", scheduler="simple", positive=_r(i2v, 0), negative=_r(i2v, 1),
               latent_image=_r(i2v, 2), start_at_step=0, end_at_step=pr["split"], return_with_leftover_noise="enable")
    k2 = g.add("KSamplerAdvanced", model=_r(sl), add_noise="disable", noise_seed=p["seed"], steps=pr["steps"],
               cfg=pr["cfg"], sampler_name="euler", scheduler="simple", positive=_r(i2v, 0), negative=_r(i2v, 1),
               latent_image=_r(k1), start_at_step=pr["split"], end_at_step=10000, return_with_leftover_noise="disable")
    frames = _r(g.add("VAEDecode", samples=_r(k2), vae=_r(vae)))
    if pr["upscale"] > 1.0:
        frames = _r(g.add("ImageScaleBy", image=frames, upscale_method="lanczos", scale_by=pr["upscale"]))
    if pr["sharpen"] > 0:
        frames = _r(g.add("ImageSharpen", image=frames, sharpen_radius=1, sigma=1.0, alpha=pr["sharpen"]))
    video = g.add("CreateVideo", images=frames, fps=pr["fps"])
    g.add("SaveVideo", video=_r(video), filename_prefix=p["prefix"], format="mp4", codec="h264")
    return g.nodes


def build_ltx(p, pr):
    g = _Graph()
    ckpt = g.add("CheckpointLoaderSimple", ckpt_name=p["model"])
    model = _lora_chain(g, _r(ckpt, 0), p["loras_high"])
    clip_name = next((c for c in p["clips"] if "t5xxl" in c.lower()), "t5xxl_fp16.safetensors")
    clip = g.add("CLIPLoader", clip_name=clip_name, type="ltxv", device="default")
    img = g.add("LoadImage", image=p["image"])
    pre = g.add("LTXVPreprocess", image=_r(img), img_compression=35)
    pos = g.add("CLIPTextEncode", clip=_r(clip), text=p["prompt"])
    neg = g.add("CLIPTextEncode", clip=_r(clip), text=p["negative"])
    i2v = g.add("LTXVImgToVideo", positive=_r(pos), negative=_r(neg), vae=_r(ckpt, 2), image=_r(pre), width=p["width"],
                height=p["height"], length=pr["frames"], batch_size=1, strength=1.0)
    cond = g.add("LTXVConditioning", positive=_r(i2v, 0), negative=_r(i2v, 1), frame_rate=float(pr["fps"]))
    sched = g.add("LTXVScheduler", steps=pr["steps"], max_shift=2.05, base_shift=0.95, stretch=True, terminal=0.1,
                  latent=_r(i2v, 2))
    samp = g.add("KSamplerSelect", sampler_name="euler")
    run = g.add("SamplerCustom", model=model, add_noise=True, noise_seed=p["seed"], cfg=pr["cfg"],
                positive=_r(cond, 0), negative=_r(cond, 1), sampler=_r(samp), sigmas=_r(sched), latent_image=_r(i2v, 2))
    frames = g.add("VAEDecode", samples=_r(run, 0), vae=_r(ckpt, 2))
    video = g.add("CreateVideo", images=_r(frames), fps=pr["fps"])
    g.add("SaveVideo", video=_r(video), filename_prefix=p["prefix"], format="mp4", codec="h264")
    return g.nodes


def build_h3(p, pr):
    g = _Graph()
    unet = g.add("UNETLoader", unet_name=p["model"], weight_dtype="default")
    model = _lora_chain(g, _r(unet), p["loras_high"])
    clip = g.add("CLIPLoader", clip_name=H3_FILES["clip"], type="minimax", device="default")
    vae = g.add("VAELoader", vae_name=H3_FILES["vae"])
    avae = None if p.get("silent") else g.add("VAELoader", vae_name=H3_FILES["avae"])
    img = g.add("LoadImage", image=p["image"])
    i2v = g.add("MiniMaxH3ImageToVideo", clip=_r(clip), vae=_r(vae), prompt=p["prompt"], width=p["width"],
                height=p["height"], length=pr["frames"], first_frame=_r(img))
    noise = g.add("RandomNoise", noise_seed=p["seed"])
    samp = g.add("KSamplerSelect", sampler_name="res_multistep")
    sched = g.add("BasicScheduler", model=model, scheduler="simple", steps=pr["steps"], denoise=1.0)
    guide = g.add("BasicGuider", model=model, conditioning=_r(i2v, 0))
    run = g.add("SamplerCustomAdvanced", noise=_r(noise), guider=_r(guide), sampler=_r(samp), sigmas=_r(sched),
                latent_image=_r(i2v, 1))
    frames = g.add("VAEDecode", samples=_r(run, 0), vae=_r(vae))
    if avae is None:
        video = g.add("CreateVideo", images=_r(frames), fps=pr["fps"])
    else:
        audio = g.add("VAEDecodeAudio", samples=_r(run, 0), vae=_r(avae))
        video = g.add("CreateVideo", images=_r(frames), audio=_r(audio), fps=pr["fps"])
    g.add("SaveVideo", video=_r(video), filename_prefix=p["prefix"], format="mp4", codec="h264")
    return g.nodes


def build_ltx2(p, pr):
    """ComfyUI's "Image to Video (LTX-2.3)" blueprint: a quick half-size pass, a 2x spatial upscale, then a short refine pass."""
    g = _Graph()
    fps, frames, w, h = pr["fps"], pr["frames"], p["width"], p["height"]
    ckpt = g.add("CheckpointLoaderSimple", ckpt_name=p["model"])
    vae = _r(ckpt, 2)
    model = _r(ckpt)
    if p.get("distilled_lora"):
        model = _r(g.add("LoraLoaderModelOnly", model=model, lora_name=p["distilled_lora"], strength_model=0.5))
    model = _lora_chain(g, model, p["loras_high"])
    te = g.add("LTXAVTextEncoderLoader", text_encoder=p["text_encoder"], ckpt_name=p["model"], device="default")
    avae = g.add("LTXVAudioVAELoader", ckpt_name=p["model"])
    pos = g.add("CLIPTextEncode", clip=_r(te), text=p["prompt"])
    neg = g.add("CLIPTextEncode", clip=_r(te), text=p["negative"])
    cond = g.add("LTXVConditioning", positive=_r(pos), negative=_r(neg), frame_rate=float(fps))
    img = g.add("LoadImage", image=p["image"])
    sized = g.add("ImageScale", image=_r(img), upscale_method="lanczos", width=w, height=h, crop="center")
    pre = g.add("LTXVPreprocess", image=_r(sized), img_compression=18)
    empty = g.add("EmptyLTXVLatentVideo", width=w // 2, height=h // 2, length=frames, batch_size=1)
    v1 = g.add("LTXVImgToVideoInplace", vae=vae, image=_r(pre), latent=_r(empty), strength=0.7, bypass=False)
    audio = g.add("LTXVEmptyLatentAudio", audio_vae=_r(avae), frames_number=frames, frame_rate=int(fps), batch_size=1)
    cat1 = g.add("LTXVConcatAVLatent", video_latent=_r(v1), audio_latent=_r(audio))
    guide1 = g.add("CFGGuider", model=model, positive=_r(cond, 0), negative=_r(cond, 1), cfg=1.0)
    noise1 = g.add("RandomNoise", noise_seed=p["seed"])
    samp1 = g.add("KSamplerSelect", sampler_name="euler_ancestral_cfg_pp")
    sig1 = g.add("ManualSigmas", sigmas="1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0")
    run1 = g.add("SamplerCustomAdvanced", noise=_r(noise1), guider=_r(guide1), sampler=_r(samp1), sigmas=_r(sig1),
                 latent_image=_r(cat1))
    sep1 = g.add("LTXVSeparateAVLatent", av_latent=_r(run1))
    crop = g.add("LTXVCropGuides", positive=_r(cond, 0), negative=_r(cond, 1), latent=_r(sep1, 0))
    up_model = g.add("LatentUpscaleModelLoader", model_name=p["upscaler"])
    up = g.add("LTXVLatentUpsampler", samples=_r(sep1, 0), upscale_model=_r(up_model), vae=vae)
    v2 = g.add("LTXVImgToVideoInplace", vae=vae, image=_r(pre), latent=_r(up), strength=1.0, bypass=False)
    cat2 = g.add("LTXVConcatAVLatent", video_latent=_r(v2), audio_latent=_r(sep1, 1))
    guide2 = g.add("CFGGuider", model=model, positive=_r(crop, 0), negative=_r(crop, 1), cfg=1.0)
    noise2 = g.add("RandomNoise", noise_seed=p["seed"])
    samp2 = g.add("KSamplerSelect", sampler_name="euler_cfg_pp")
    sig2 = g.add("ManualSigmas", sigmas="0.85, 0.7250, 0.4219, 0.0")
    run2 = g.add("SamplerCustomAdvanced", noise=_r(noise2), guider=_r(guide2), sampler=_r(samp2), sigmas=_r(sig2),
                 latent_image=_r(cat2))
    sep2 = g.add("LTXVSeparateAVLatent", av_latent=_r(run2))
    frames_out = g.add("VAEDecodeTiled", samples=_r(sep2, 0), vae=vae, tile_size=768, overlap=64, temporal_size=4096,
                       temporal_overlap=4)
    audio_out = g.add("LTXVAudioVAEDecode", samples=_r(sep2, 1), audio_vae=_r(avae))
    video = g.add("CreateVideo", images=_r(frames_out), audio=_r(audio_out), fps=float(fps))
    g.add("SaveVideo", video=_r(video), filename_prefix=p["prefix"], format="mp4", codec="h264")
    return g.nodes


def build_chained(p, pr):
    """The game's own three-pass workflow file, with a draft that is smaller and quicker."""
    v, _base, wf_path = imagegen.video_settings()
    with open(wf_path, encoding="utf-8") as f:
        wf = json.load(f)
    n = imagegen.pass_frame_count(pr["frames"])
    values = {"IMAGE": p["image"], "PROMPT": p["prompt"], "NEGATIVE": p["negative"], "SEED": p["seed"],
              "WIDTH": p["width"], "HEIGHT": p["height"], "FRAMES": n, "LAST_FRAME": n - 1, "FRAMES_B": n - 2,
              "FPS": int(v["playback_fps"]), "UPSCALE": pr["upscale"], "SHARPEN": pr["sharpen"], "STEPS": pr["steps"],
              "SPLIT": pr["split"], "CFG": float(v["cfg"]), "SHIFT": float(v["shift"]), "PREFIX": p["prefix"],
              "HIGH_MODEL": p["model"], "LOW_MODEL": p["low"], "TEXT_ENCODER": v["text_encoder"], "VAE": v["vae"]}
    return imagegen.fill_placeholders(wf, values)


# ------------------------------------------------------------------ runs --
def _estimates(runs):
    out = {}
    for wf, method, quality in GUESS_SECONDS:
        took = [r["took"] for r in runs if r.get("kind") == "render" and r.get("status") == "done" and r.get("took")
                and (r["workflow"], r["method"], r["quality"]) == (wf, method, quality)]
        out["{}|{}|{}".format(wf, method, quality)] = int(sum(took) / len(took)) if took else GUESS_SECONDS[(wf, method, quality)]
    return out


def _clean_text(value, limit):
    return " ".join(str(value or "").split())[:limit]


def make_spec(body, picture):
    """Check a request from the page. `picture` is {id, path, width, height, nsfw}. Returns the run's settings."""
    ch = farm_choices()
    cat = catalogue(ch)
    wf = str(body.get("workflow") or "")
    method = str(body.get("method") or "")
    quality = str(body.get("quality") or "draft")
    if wf not in WORKFLOWS or method not in [m[0] for m in METHODS[wf]]:
        raise BenchError("Choose a workflow and a method.")
    if quality not in QUALITIES:
        raise BenchError("Quality is Draft or Final.")
    if not cat[wf]["ready"].get(method):
        need = ", ".join(m["file"] for m in cat[wf]["missing"]) or "the speed LoRA"
        raise BenchError("{} is not ready on the farm. Missing: {}.".format(cat[wf]["label"], need))
    prompt = _clean_text(body.get("prompt"), 3000)
    if len(prompt) < 10:
        raise BenchError("Describe the movement (at least 10 characters) first.")
    model = str(body.get("model") or "")
    models = {m["id"]: m for m in cat[wf]["models"]}
    if model not in models:
        raise BenchError("Choose one of the models the farm has for this workflow.")
    if wf == "ltx" and models[model].get("note"):
        raise BenchError(models[model]["note"])
    try:
        seed = int(body.get("seed"))
    except (TypeError, ValueError):
        seed = -1
    if not 0 <= seed < 2 ** 53:
        seed = secrets.randbits(48)
    loras_high, loras_low = [], []
    known = set(ch.get("lora", []))
    for key, dest in (("lora", loras_high), ("lora_low", loras_low)):
        name = str(body.get(key) or "")
        if name:
            if name not in known:
                raise BenchError("The farm has no LoRA called {}.".format(name))
            try:
                strength = max(0.0, min(2.0, float(body.get("lora_strength", 0.8))))
            except (TypeError, ValueError):
                strength = 0.8
            dest.append((name, strength))
    opts = {}
    if wf in ("h3", "ltx2"):
        name2 = str(body.get("lora2") or "")
        if name2:
            if name2 not in known:
                raise BenchError("The farm has no LoRA called {}.".format(name2))
            try:
                strength2 = max(0.0, min(2.0, float(body.get("lora2_strength", 0.8))))
            except (TypeError, ValueError):
                strength2 = 0.8
            loras_high.append((name2, strength2))
            opts["lora2"], opts["lora2_strength"] = name2, strength2
    if wf == "h3":
        for n, _s in loras_high:
            fam = lora_family(n)
            if fam and fam != "h3":
                raise BenchError("{} is a {} LoRA, not an H3 one. H3 would ignore it. Pick an H3 LoRA or None.".format(
                    n, "Wan" if fam == "wan" else "different-model"))
    if wf == "wan" and loras_high and not loras_low:
        loras_low = list(loras_high)
    turbo = False
    if wf == "h3" and cat["h3"]["turbo_lora"] and body.get("turbo", True):
        loras_high = [(cat["h3"]["turbo_lora"], 1.0)] + loras_high
        turbo = True
    if wf == "wan" and method == "fast":
        high, low = speed_loras(ch)
        loras_high = [(high, 1.0)] + loras_high
        loras_low = [(low, 1.0)] + loras_low
    distilled = text_encoder = upscaler = ""
    if wf == "ltx2":
        text_encoder = next((t for t in ch.get("ltxte", []) if "gemma" in t.lower()), "")
        upscaler = next((u for u in sorted(ch.get("upscale", []), reverse=True) if "spatial" in u.lower() and "x2" in u.lower()),
                        (ch.get("upscale") or [""])[0])
        if "distilled" not in model.lower():
            distilled = cat["ltx2"]["distilled_lora"]
            if not distilled:
                raise BenchError("{} is not a distilled checkpoint. Add {}.safetensors to the Lora folder, or use a distilled checkpoint.".format(
                    model, LTX2_DISTILLED_LORA))
    pr = profile(wf, method, quality, turbo=turbo)
    if wf in ("h3", "ltx2"):
        if wf == "h3" and body.get("turbo") is False:
            opts["turbo"] = False
        try:
            seconds = float(body.get("seconds") or 0)
        except (TypeError, ValueError):
            raise BenchError("Length must be a number of seconds.")
        if seconds:
            if not 2 <= seconds <= 15:
                raise BenchError("H3 was trained for about 5 to 15 seconds. Use 2 to 15.")
            pr = dict(pr, frames=h3_frames(seconds) if wf == "h3" else ltx2_frames(seconds, pr["fps"]))
            opts["seconds"] = seconds
        for key, lo, hi in ((("steps", 2, 40),) if wf == "h3" else ()) + (("short", 320, 768),):
            if body.get(key) not in (None, "", 0, "0"):
                try:
                    val = int(body[key])
                except (TypeError, ValueError):
                    raise BenchError("{} must be a whole number.".format(key.capitalize()))
                if not lo <= val <= hi:
                    raise BenchError("{} must be between {} and {}.".format(key.capitalize(), lo, hi))
                pr = dict(pr, **{key: val})
                opts[key] = val
    if wf == "ltx" and "distilled" not in model.lower():
        pr = dict(pr, steps=25, cfg=3.0)       # only the distilled checkpoints work in 8 steps at cfg 1
    mult = 64 if wf == "ltx2" else 32 if wf in ("ltx", "h3") else 16
    width, height = clip_size(picture["width"], picture["height"], pr["short"], mult)
    warn = size_warning(wf, width, height, pr["frames"])
    return {"warn": warn,"workflow": wf, "method": method, "quality": quality, "model": model, "low": models[model].get("low", ""),
            "prompt": prompt, "negative": (LTX2_NEGATIVE if wf == "ltx2" and _clean_text(body.get("negative"), 1500) in ("", imagegen.VIDEO_DEFAULTS["negative_prompt"])
                         else _clean_text(body.get("negative"), 1500) or imagegen.VIDEO_DEFAULTS["negative_prompt"]),
            "seed": seed, "loras_high": loras_high, "loras_low": loras_low, "width": width, "height": height,
            "distilled_lora": distilled, "text_encoder": text_encoder, "upscaler": upscaler,
            "profile": pr, "turbo": turbo, "opts": opts, "panel": str(body.get("panel") or "")[:1], "clips": ch.get("clip", [])}


def size_warning(wf, width, height, frames):
    """A heads-up when this render is much bigger than anything that has finished on this farm (the farm has 16 GB)."""
    with _lock:
        runs = _load()["runs"]
    done = [r["width"] * r["height"] * r["frames"] for r in runs
            if r.get("workflow") == wf and r.get("status") == "done" and r.get("width") and r.get("height") and r.get("frames")]
    if not done:
        return ""
    if width * height * frames > 1.3 * max(done):
        return "Bigger than any {} clip finished here so far. It may run out of video memory; if it fails, lower the size or length.".format(
            LABELS.get(wf, wf))
    return ""


def _record(spec, picture, motion_key, parent="", nsfw=False, label=""):
    return {"id": "r" + secrets.token_hex(4), "kind": "render", "status": "queued", "progress": "", "at": time.time(),
            "picture": picture["id"], "picture_url": picture["url"], "picture_title": picture.get("title", ""),
            "motion_key": motion_key, "workflow": spec["workflow"], "method": spec["method"], "model": spec["model"],
            "quality": spec["quality"], "prompt": spec["prompt"], "negative": spec["negative"], "seed": spec["seed"],
            "loras": [n for n, _s in spec["loras_high"] if n != H3_TURBO_LORA and "lightx2v" not in n.lower()],
            "lora_low": [n for n, _s in spec["loras_low"] if "lightx2v" not in n.lower()],
            "lora_strength": spec["loras_high"][-1][1] if spec["loras_high"] else 0,
            "width": spec["width"], "height": spec["height"], "frames": spec["profile"]["frames"],
            "fps": spec["profile"]["fps"], "nsfw": bool(nsfw), "parent": parent, "label": label, "file": "", "took": 0,
            "error": "", "defects": {k: "" for k in DEFECT_KEYS}, "seam": None, "keep": False, "note": "", "ops": [],
            "opts": spec.get("opts") or {}, "panel": spec.get("panel", ""), "warn": spec.get("warn", ""),
            "lora_pairs": [[n, st] for n, st in spec["loras_high"] if n != H3_TURBO_LORA and "lightx2v" not in n.lower()],
            "_spec": spec}


def submit(body, picture, motion_key="", nsfw=False, parent="", extra_prompts=()):
    """Queue one render (or, with extra_prompts, a pair that uses both slots). Returns the run ids."""
    start()
    with _lock:
        need = 1 + len(extra_prompts)
        free = (1 if _current["run"] is None else 0) + (1 if _next["run"] is None else 0)
        if free < need:
            raise BenchError("A render is already running and one is waiting. Wait for one to finish.")
    spec = make_spec(body, picture)
    specs = [(spec, picture, nsfw, "")]
    for label, text, flag in extra_prompts:
        twin = dict(spec, prompt=text)
        specs.append((twin, picture, flag, label))
    ids = []
    with _lock:
        data = _load()
        for sp, pic, flag, label in specs:
            rec = _record(sp, pic, motion_key, parent, flag, label)
            data["runs"].insert(0, {k: v for k, v in rec.items() if k != "_spec"})
            ids.append(rec["id"])
            slot = _current if _current["run"] is None else _next
            slot["run"], slot["image"] = rec["id"], dict(pic, spec=sp)
        _save(data)
        _wake.notify_all()
    return ids


def final_of(run_id, picture):
    run = get_run(run_id)
    if not run or run.get("kind") != "render":
        raise BenchError("That run is not in the history any more.")
    body = {"workflow": run["workflow"], "method": run["method"], "model": run["model"], "quality": "final",
            "prompt": run["prompt"], "negative": run["negative"], "seed": run["seed"],
            "lora": run["loras"][0] if run.get("loras") else "",
            "lora_low": run["lora_low"][0] if run.get("lora_low") else "", "lora_strength": run.get("lora_strength") or 0.8}
    body.update(run.get("opts") or {})
    body["panel"] = run.get("panel", "")
    return submit(body, picture, run.get("motion_key", ""), run.get("nsfw", False), parent=run_id)


def stop():
    """Stop the render that is running, or drop the one that is waiting."""
    with _lock:
        if _next["run"]:
            rid = _next["run"]
            _next["run"] = _next["image"] = None
            _update(rid, status="stopped", error="Taken off the waiting slot.")
            return "Removed the waiting render."
        if _current["run"]:
            _current["stop"] = True
            _wake.notify_all()
            return "Stopping the render."
    return "Nothing is running."


# ------------------------------------------------------------------ worker --
def start():
    global _started
    with _lock:
        if _started:
            return
        _started = True
        data = _load()
        for r in data["runs"]:
            if r.get("status") in ("queued", "running"):
                r["status"] = "failed"
                r["error"] = "The server restarted before this finished."
        _save(data)
    threading.Thread(target=_worker, name="video-bench", daemon=True).start()


def _worker():
    while True:
        with _lock:
            while _current["run"] is None:
                if _next["run"]:
                    _current.update(run=_next["run"], image=_next["image"], stop=False, prompt_id="")
                    _next["run"] = _next["image"] = None
                    break
                _wake.wait(5)
            run_id, pic = _current["run"], _current["image"]
            _current["stop"] = False
        try:
            _run(run_id, pic)
        except _Stopped:
            _update(run_id, status="stopped", error="Stopped.", progress="")
        except Exception as exc:       # a failed render must never end the worker
            _update(run_id, status="failed", error=str(exc)[:300], progress="")
        with _lock:
            _current.update(run=None, image=None, prompt_id="")
            if _next["run"]:
                _current.update(run=_next["run"], image=_next["image"], stop=False)
                _next["run"] = _next["image"] = None
            _wake.notify_all()


class _Stopped(Exception):
    pass


def _run(run_id, pic):
    spec = pic["spec"]
    started = time.time()
    _update(run_id, status="running", progress="sending the picture", started=started)
    base = imagegen._settings()[1]
    if _last_wf["wf"] and _last_wf["wf"] != spec["workflow"]:
        _free_farm(base)
    _last_wf["wf"] = spec["workflow"]
    image = _upload_with_retry(base, pic["path"], lambda note: _update(run_id, progress=note))
    spec = dict(spec, image=image, prefix="seatrader/bench-" + run_id)
    pr = spec["profile"]
    builder = {"wan": build_chained if spec["method"] == "chained" else build_wan, "ltx": build_ltx, "h3": build_h3, "ltx2": build_ltx2}[spec["workflow"]]
    graph = builder(spec, pr)
    result = imagegen._json(base + "/prompt", "POST", {"prompt": graph}, 60)
    if result.get("node_errors"):
        raise imagegen.ImageGenError("The farm rejected the workflow (a model file or node is missing?): {}".format(
            json.dumps(result["node_errors"])[:300]))
    prompt_id = str(result.get("prompt_id") or "")
    if not prompt_id:
        raise imagegen.ImageGenError("The farm did not accept the render.")
    with _lock:
        _current["prompt_id"] = prompt_id
    deadline = time.time() + TIMEOUT_SECONDS
    found = None
    silent = 0
    while time.time() < deadline:
        with _lock:
            stopping = _current["stop"]
        if stopping:
            _interrupt(base, prompt_id)
            raise _Stopped()
        try:
            history = imagegen._json(base + "/history/" + prompt_id, timeout=30).get(prompt_id) or {}
            silent = 0
        except imagegen.ImageGenError:
            silent += 1
            if silent >= 5:
                raise imagegen.ImageGenError("The farm stopped answering while rendering. Is ComfyUI still running?")
            time.sleep(4)
            continue
        status = history.get("status") or {}
        if status.get("status_str") == "error":
            msgs = [m for m in status.get("messages") or [] if isinstance(m, list) and m and m[0] == "execution_error"]
            why = (msgs[0][1].get("exception_message") or "") if msgs and isinstance(msgs[0][1], dict) else ""
            _free_farm(base)
            if "out of memory" in str(why).lower():
                raise imagegen.ImageGenError("The farm ran out of video memory. Lower the size or the length and run again.")
            raise imagegen.ImageGenError("The farm could not render the clip. {}".format(str(why)[:240]).strip())
        found = imagegen._find_video(history)
        if found:
            break
        secs = int(time.time() - started)
        _update(run_id, progress="rendering on the farm, {} min {:02d} s".format(secs // 60, secs % 60))
        time.sleep(4)
    if not found:
        raise imagegen.ImageGenError("The render took longer than {} minutes.".format(TIMEOUT_SECONDS // 60))
    _update(run_id, progress="downloading")
    query = urlencode({"filename": found["filename"], "subfolder": found.get("subfolder", ""), "type": found.get("type", "output")})
    try:
        with urlopen(base + "/view?" + query, timeout=300) as res:
            data = res.read(imagegen.MAX_VIDEO_BYTES + 1)
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise imagegen.ImageGenError("The clip rendered but could not be downloaded.") from exc
    if not data or len(data) > imagegen.MAX_VIDEO_BYTES:
        raise imagegen.ImageGenError("The clip file is empty or too large.")
    os.makedirs(CLIP_DIR, exist_ok=True)
    name = run_id + ".mp4"
    with open(os.path.join(CLIP_DIR, name), "wb") as f:
        f.write(data)
    seam = None
    try:
        seam = loop_seam(os.path.join(CLIP_DIR, name))
    except Exception as exc:
        seam = {"error": str(exc)[:120]}
    _update(run_id, status="done", progress="", file=name, took=int(time.time() - started), seam=seam)


_last_wf = {"wf": ""}


def _upload_with_retry(base, path, say):
    """Send the picture; if the farm is restarting, wait and try again for about a minute."""
    for attempt in range(5):
        try:
            return imagegen._upload_image(base, path)
        except imagegen.ImageGenError:
            if attempt == 4:
                raise
            say("the farm is not answering, waiting to retry ({} of 4)".format(attempt + 1))
            time.sleep(15)


def _free_farm(base):
    """Ask the farm to drop loaded models, so a failed or different-model run starts with clean video memory."""
    try:
        imagegen._json(base + "/free", "POST", {"unload_models": True, "free_memory": True}, 20)
    except imagegen.ImageGenError:
        pass


def _interrupt(base, prompt_id):
    """Stop the farm's render only if it is ours: the running one in the farm's queue."""
    try:
        queue = imagegen._json(base + "/queue", timeout=20)
        running = [r[1] for r in queue.get("queue_running") or [] if isinstance(r, list) and len(r) > 1]
        if prompt_id in running:
            imagegen._json(base + "/interrupt", "POST", {}, 20)
        else:
            imagegen._json(base + "/queue", "POST", {"delete": [prompt_id]}, 20)
    except imagegen.ImageGenError:
        pass


# --------------------------------------------------------------- local video --
def _decode(path):
    import av
    import numpy as np
    frames = []
    with av.open(path) as c:
        stream = c.streams.video[0]
        fps = float(stream.average_rate or 16)
        for f in c.decode(video=0):
            frames.append(f.to_ndarray(format="rgb24"))
    if not frames:
        raise BenchError("The clip has no frames.")
    return frames, fps, np


def _encode(frames, fps, path):
    import av
    h, w = frames[0].shape[:2]
    w, h = w - w % 2, h - h % 2
    with av.open(path, "w") as c:
        st = c.add_stream("libx264", rate=int(round(fps)))
        st.width, st.height, st.pix_fmt = w, h, "yuv420p"
        st.options = {"crf": "18", "preset": "medium"}
        for arr in frames:
            fr = av.VideoFrame.from_ndarray(arr[:h, :w], format="rgb24")
            for pkt in st.encode(fr):
                c.mux(pkt)
        for pkt in st.encode():
            c.mux(pkt)


def loop_seam(path):
    """How big the jump is where the clip loops: mean pixel difference between its last and first frame, in percent."""
    from PIL import Image
    frames, _fps, np = _decode(path)

    def small(a):
        im = Image.fromarray(a).convert("L")
        im = im.resize((96, max(1, int(96 * im.height / im.width))))
        return np.asarray(im, dtype="float32")
    diff = float(np.abs(small(frames[0]) - small(frames[-1])).mean() / 255.0 * 100.0)
    verdict = "clean" if diff < 4 else "slight" if diff < 10 else "jump"
    return {"percent": round(diff, 1), "verdict": verdict}


def _polish_run(src_path, ops, out_path):
    from PIL import Image, ImageFilter
    frames, fps, np = _decode(src_path)
    if "smooth" in ops:
        target = 24.0
        n_out = max(2, int(round(len(frames) / fps * target)))
        out = []
        for k in range(n_out):
            t = k * fps / target
            i = min(int(t), len(frames) - 1)
            a = t - int(t)
            j = min(i + 1, len(frames) - 1)
            out.append(frames[i] if a < 0.02 or i == j else
                       (frames[i].astype("float32") * (1 - a) + frames[j].astype("float32") * a).astype("uint8"))
        frames, fps = out, target
    if "upscale" in ops or "sharpen" in ops:
        done = []
        for arr in frames:
            im = Image.fromarray(arr)
            if "upscale" in ops:
                im = im.resize((int(im.width * 1.5) // 2 * 2, int(im.height * 1.5) // 2 * 2), Image.LANCZOS)
            if "sharpen" in ops:
                im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=2))
            done.append(np.asarray(im))
        frames = done
    _encode(frames, fps, out_path)
    h, w = frames[0].shape[:2]
    return w, h, fps


def polish(run_id, ops):
    """Make a new version of a finished clip (no new render). Runs in the background, one at a time."""
    ops = [o for o in OPS if o in (ops or [])]
    if not ops:
        raise BenchError("Choose what to do to the clip.")
    run = get_run(run_id)
    if not run or run.get("status") != "done" or not run.get("file"):
        raise BenchError("Only a finished clip can be polished.")
    if _polish_busy.is_set():
        raise BenchError("Another clip is being polished. Wait for it to finish.")
    rid = "r" + secrets.token_hex(4)
    rec = dict(run, id=rid, kind="polish", status="running", progress="polishing", at=time.time(), parent=run_id,
               ops=ops, file="", took=0, error="", defects={k: "" for k in DEFECT_KEYS}, seam=None, keep=False, note="")
    with _lock:
        data = _load()
        data["runs"].insert(0, rec)
        _save(data)
    _polish_busy.set()

    def work():
        t0 = time.time()
        try:
            out = os.path.join(CLIP_DIR, rid + ".mp4")
            w, h, fps = _polish_run(os.path.join(CLIP_DIR, run["file"]), ops, out)
            _update(rid, status="done", progress="", file=rid + ".mp4", took=int(time.time() - t0), width=w, height=h,
                    fps=fps, seam=loop_seam(out))
        except Exception as exc:
            _update(rid, status="failed", error=str(exc)[:240], progress="")
        finally:
            _polish_busy.clear()
    threading.Thread(target=work, name="video-bench-polish", daemon=True).start()
    return rid


# ------------------------------------------------------------------ admin edits --
def rate(run_id, defects=None, note=None, keep=None):
    run = get_run(run_id)
    if not run:
        raise BenchError("That run is not in the history any more.")
    fields = {}
    if isinstance(defects, dict):
        merged = dict(run.get("defects") or {})
        for k, v in defects.items():
            if k in DEFECT_KEYS and v in DEFECT_VALUES and (v != "jitter" or k == "motion"):
                merged[k] = v
        fields["defects"] = merged
    if note is not None:
        fields["note"] = _clean_text(note, 400)
    if keep is not None:
        fields["keep"] = bool(keep)
    return _update(run_id, **fields)


def delete_run(run_id):
    with _lock:
        data = _load()
        run = next((r for r in data["runs"] if r["id"] == run_id), None)
        if not run:
            return False
        if run["status"] in ("queued", "running"):
            raise BenchError("Stop that render first.")
        data["runs"] = [r for r in data["runs"] if r["id"] != run_id]
        _save(data)
    if run.get("file"):
        try:
            os.remove(os.path.join(CLIP_DIR, os.path.basename(run["file"])))
        except OSError:
            pass
    return True


def save_set(name, items, set_id=""):
    name = _clean_text(name, 40)
    items = [str(i)[:40] for i in (items or [])][:12]
    if not name or not items:
        raise BenchError("Give the set a name and at least one picture.")
    with _lock:
        data = _load()
        found = next((s for s in data["sets"] if s["id"] == set_id), None)
        if found:
            found.update(name=name, items=items)
        else:
            data["sets"].append({"id": "s" + secrets.token_hex(3), "name": name, "items": items})
        _save(data)


def delete_set(set_id):
    with _lock:
        data = _load()
        data["sets"] = [s for s in data["sets"] if s["id"] != set_id]
        _save(data)


def save_preset(name, prompt):
    name = _clean_text(name, 40)
    prompt = _clean_text(prompt, 3000)
    if not name or len(prompt) < 10:
        raise BenchError("Give the preset a name and a prompt of at least 10 characters.")
    with _lock:
        data = _load()
        data["presets"] = [p for p in data["presets"] if p["name"] != name]
        data["presets"].append({"id": "p" + secrets.token_hex(3), "name": name, "prompt": prompt})
        _save(data)


def delete_preset(preset_id):
    with _lock:
        data = _load()
        data["presets"] = [p for p in data["presets"] if p["id"] != preset_id]
        _save(data)


def state():
    start()
    data = _load()
    with _lock:
        cur = {"run": _current["run"], "next": _next["run"]}
    try:
        cat = catalogue()
        farm_error = farm_choices().get("error", "")
    except (BenchError, imagegen.ImageGenError, KeyError) as exc:
        cat, farm_error = None, str(exc)[:200]
    for r in data["runs"]:
        r["url"] = CLIP_URL + r["file"] + "?nocount=1" if r.get("file") else ""
    return {"ok": True, "runs": data["runs"][:200], "sets": data["sets"], "presets": data["presets"], "queue": cur,
            "catalogue": cat, "farm_error": farm_error, "estimates": _estimates(data["runs"]),
            "polish_busy": _polish_busy.is_set(), "defect_keys": list(DEFECT_KEYS),
            "negative": imagegen.VIDEO_DEFAULTS["negative_prompt"], "game_default": game_default()}


# ---------------------------------------------------------- game default --
DEFAULT_STORE = os.path.join(ROOT, "config", "video_default.json")


def game_default():
    """The H3 setup the game renders its clips with, or None to use the game's own Wan chain."""
    try:
        with open(DEFAULT_STORE, encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise BenchError("config/video_default.json is unreadable: {}".format(exc))
    return d if isinstance(d, dict) and d.get("engine") == "h3" and d.get("model") else None


def _write_default(d):
    os.makedirs(os.path.dirname(DEFAULT_STORE), exist_ok=True)
    tmp = DEFAULT_STORE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, DEFAULT_STORE)


def set_game_default(run_id):
    """Make a finished H3 render's settings the game's way of making clips."""
    run = get_run(run_id)
    if not run or run.get("kind") != "render" or run.get("workflow") != "h3" or run.get("status") != "done":
        raise BenchError("Only a finished MiniMax H3 render can become the game's default.")
    opts = run.get("opts") or {}
    pairs = run.get("lora_pairs")
    if pairs is None:
        names = list(run.get("loras") or [])
        pairs = [[n, run.get("lora_strength") or 0.8] for n in names[:1]]
        if opts.get("lora2"):
            pairs.append([opts["lora2"], opts.get("lora2_strength", 0.8)])
    d = {"engine": "h3", "model": run["model"], "quality": run["quality"], "loras": pairs[:2],
         "turbo": opts.get("turbo", True), "seconds": min(15.0, int(run["frames"] / float(run["fps"]) * 10) / 10.0),
         "steps": opts.get("steps") or 0, "short": opts.get("short") or 0, "from_run": run_id,
         "from_seed": run.get("seed"), "saved_at": time.strftime("%Y-%m-%d %H:%M")}
    _write_default(d)
    return d


def clear_game_default():
    try:
        os.remove(DEFAULT_STORE)
    except FileNotFoundError:
        pass


def game_video(dflt, image_path, motion, width, height, seed, prefix, say, submitted, length=0):
    """Render one game clip with the saved H3 default. Returns (video_bytes, info) like imagegen.generate_video.
    Raises BenchError before anything is sent if the default cannot be used (model or LoRA gone, bad settings).
    length (seconds), when given, replaces the default's own length."""
    body = {"workflow": "h3", "method": "fl2va", "quality": dflt.get("quality") or "final", "model": dflt["model"],
            "prompt": motion, "seed": seed, "seconds": length or dflt.get("seconds") or 0, "turbo": bool(dflt.get("turbo", True)),
            "steps": dflt.get("steps") or 0, "short": dflt.get("short") or 0}
    loras = dflt.get("loras") or []
    if loras:
        body["lora"], body["lora_strength"] = loras[0]
    if len(loras) > 1:
        body["lora2"], body["lora2_strength"] = loras[1]
    spec = make_spec(body, {"id": "game", "path": image_path, "width": width, "height": height, "nsfw": False})
    base = imagegen._settings()[1]
    say("sending the picture")
    name = _upload_with_retry(base, image_path, say)
    spec = dict(spec, image=name, prefix=prefix, silent=True)
    graph = build_h3(spec, spec["profile"])
    result = imagegen._json(base + "/prompt", "POST", {"prompt": graph}, 60)
    if result.get("node_errors"):
        raise imagegen.ImageGenError("The image farm rejected the H3 workflow: {}".format(json.dumps(result["node_errors"])[:240]))
    prompt_id = str(result.get("prompt_id") or "")
    if not prompt_id:
        raise imagegen.ImageGenError("The image farm did not accept the video job.")
    pr = spec["profile"]
    info = {"model": "MiniMax H3", "seconds": int(round(pr["frames"] / float(pr["fps"]))),
            "width": spec["width"], "height": spec["height"]}
    if submitted:
        submitted({"prompt_id": prompt_id, "seed": spec["seed"], "at": time.time(), "info": info})
    return imagegen._collect_video({"timeout_seconds": TIMEOUT_SECONDS}, base, prompt_id, info, say)
