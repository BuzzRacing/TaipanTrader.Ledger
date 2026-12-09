"""Video Test Bench (6 Dec 2026): the workflow graphs, the one-render-at-a-time rule, polishing, the loop-seam
check and the history store, against a pretend ComfyUI farm. Runs in a scratch copy of the folders.
Run:  python tests/video_bench_test.py"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import imagegen    # noqa: E402
import videobench  # noqa: E402

HOLD = threading.Event()      # while set, the pretend farm never finishes a render
PROMPTS = []
LISTS = {
    "UNETLoader": ("unet_name", ["wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", "qwen_image.safetensors"]),
    "UnetLoaderGGUF": ("unet_name", ["Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf", "Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf"]),
    "CheckpointLoaderSimple": ("ckpt_name", ["ltxv-13b-0.9.8-distilled-fp8.safetensors", "juggernaut.safetensors", "ltx-2.3-22b-dev-fp8.safetensors", "ltx-2.3-22b-distilled-fp8.safetensors"]),
    "LoraLoaderModelOnly": ("lora_name", ["wan2.2_i2v_A14b_high_noise_lora_rank64_lightx2v_4step_1022.safetensors",
                                          "wan2.2_i2v_A14b_low_noise_lora_rank64_lightx2v_4step_1022.safetensors",
                                          "DR34ML4Y_I2V_14B_HIGH_V2.safetensors", "DR34ML4Y_I2V_14B_LOW_V2.safetensors"]),
    "CLIPLoader": ("clip_name", ["umt5_xxl_fp8_e4m3fn_scaled.safetensors", "t5xxl_fp16.safetensors"]),
    "VAELoader": ("vae_name", ["wan_2.1_vae.safetensors"]),
    "FrameInterpolationModelLoader": ("model_name", []),
    "LTXAVTextEncoderLoader": ("text_encoder", ["clip_l.safetensors", "gemma_3_12B_it_fp4_mixed.safetensors"]),
    "LatentUpscaleModelLoader": ("model_name", ["ltx-2.3-spatial-upscaler-x2-1.1.safetensors"]),
}


def make_mp4(path, frames=17, drift=0):
    import numpy as np
    arrs = []
    for i in range(frames):
        a = np.zeros((96, 64, 3), dtype="uint8")
        a[:, :, 0] = 40
        x = (i * 2 + drift) % 50
        a[20:40, x:x + 12, :] = 230
        arrs.append(a)
    videobench._encode(arrs, 16, path)


class Farm(BaseHTTPRequestHandler):
    clip = b""

    def log_message(self, *a):
        pass

    def _json(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/upload/image":
            return self._json({"name": "up.png", "subfolder": ""})
        if self.path == "/prompt":
            PROMPTS.append(json.loads(body)["prompt"])
            return self._json({"prompt_id": "p{}".format(len(PROMPTS))})
        return self._json({})

    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/object_info/"):
            node = path.rsplit("/", 1)[1]
            if node not in LISTS:
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            field, opts = LISTS[node]
            return self._json({node: {"input": {"required": {field: [opts]}}}})
        if path == "/queue":
            return self._json({"queue_running": [], "queue_pending": []})
        if path.startswith("/history/"):
            pid = path.rsplit("/", 1)[1]
            if HOLD.is_set():
                return self._json({})
            return self._json({pid: {"status": {"status_str": "success"}, "outputs": {"9": {"gifs": [{"filename": "c.mp4", "subfolder": "", "type": "output"}]}}}})
        if path == "/view":
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(Farm.clip)))
            self.end_headers()
            self.wfile.write(Farm.clip)
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()


def wait(cond, secs=40):
    end = time.time() + secs
    while time.time() < end:
        v = cond()
        if v:
            return v
        time.sleep(0.2)
    raise AssertionError("timed out")


def refs_ok(graph):
    for key, node in graph.items():
        for name, val in node["inputs"].items():
            if isinstance(val, list) and len(val) == 2 and isinstance(val[0], str) and isinstance(val[1], int):
                assert val[0] in graph, (key, name, val)


tmp = tempfile.mkdtemp()
farm = ThreadingHTTPServer(("127.0.0.1", 0), Farm)
threading.Thread(target=farm.serve_forever, daemon=True).start()
try:
    from PIL import Image
    cfgfile = os.path.join(tmp, "imagegen.json")
    with open(cfgfile, "w", encoding="utf-8") as f:
        json.dump({"base_url": "http://127.0.0.1:{}".format(farm.server_address[1]), "workflow": "imagegen/qwen_image_2_1_portrait.json"}, f)
    imagegen.CONFIG_FILE = cfgfile
    videobench.STORE = os.path.join(tmp, "video_bench.json")
    videobench.CLIP_DIR = os.path.join(tmp, "clips")
    src = os.path.join(tmp, "src.mp4")
    make_mp4(src)
    Farm.clip = open(src, "rb").read()
    png = os.path.join(tmp, "pic.png")
    Image.new("RGB", (768, 1024), (120, 80, 60)).save(png)
    pic = {"id": "i1", "url": "/media/persona/x/pic.png", "title": "Test", "path": png, "width": 768, "height": 1024, "nsfw": False}

    # 1. What the farm offers.
    cat = videobench.catalogue(videobench.farm_choices(force=True))
    ids = [m["id"] for m in cat["wan"]["models"]]
    assert ids == ["wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf"], ids
    assert cat["wan"]["ready"] == {"single": True, "fast": True, "chained": True}, cat["wan"]["ready"]
    assert cat["wan"]["speed_lora"].startswith("wan2.2_i2v_A14b_high"), cat["wan"]["speed_lora"]
    assert [m["id"] for m in cat["ltx"]["models"]] == ["ltxv-13b-0.9.8-distilled-fp8.safetensors"]
    assert [m["id"] for m in cat["ltx2"]["models"]] == ["ltx-2.3-22b-distilled-fp8.safetensors", "ltx-2.3-22b-dev-fp8.safetensors"]
    assert cat["ltx2"]["ready"]["i2v"] is True and cat["ltx2"]["missing"] == [] and cat["ltx2"]["distilled_lora"] == ""
    assert cat["h3"]["ready"]["fl2va"] is False and len(cat["h3"]["missing"]) == 4, cat["h3"]["missing"]
    assert {m["kind"] for m in cat["h3"]["missing"]} == {"unet", "clip", "vae"}

    # 2. The graphs only point at nodes that exist, and carry what was asked for.
    base = {"model": ids[0], "low": "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", "image": "up.png", "prompt": "She waves.", "negative": "blur",
            "seed": 5, "width": 320, "height": 432, "loras_high": [("a.safetensors", 0.8)], "loras_low": [("b.safetensors", 0.7)], "prefix": "x/y",
            "clips": ["t5xxl_fp16.safetensors"]}
    for method in ("single", "fast"):
        pr = videobench.profile("wan", method, "draft")
        g = videobench.build_wan(base, pr)
        refs_ok(g)
        kinds = [n["class_type"] for n in g.values()]
        assert kinds.count("LoraLoaderModelOnly") == 2 and "WanImageToVideo" in kinds and kinds[-1] == "SaveVideo", kinds
        assert pr["frames"] % 4 == 1
    assert videobench.profile("wan", "fast", "final")["steps"] == 4 and videobench.profile("wan", "single", "final")["steps"] == 20
    gg = videobench.build_wan(dict(base, model="a-HighNoise.gguf", low="a-LowNoise.gguf"), videobench.profile("wan", "single", "final"))
    assert sum(1 for n in gg.values() if n["class_type"] == "UnetLoaderGGUF") == 2
    assert {"ImageScaleBy", "ImageSharpen"} <= {n["class_type"] for n in gg.values()}
    gl = videobench.build_ltx(dict(base, model="ltx.safetensors", width=384, height=512), videobench.profile("ltx", "i2v", "draft"))
    refs_ok(gl)
    assert gl[[k for k, n in gl.items() if n["class_type"] == "CLIPLoader"][0]]["inputs"]["type"] == "ltxv"
    gh = videobench.build_h3(dict(base, model="minimax_h3.safetensors", width=512, height=704), videobench.profile("h3", "fl2va", "final", turbo=True))
    refs_ok(gh)
    assert gh[[k for k, n in gh.items() if n["class_type"] == "CLIPLoader"][0]]["inputs"]["type"] == "minimax"
    gs = videobench.build_h3(dict(base, model="minimax_h3.safetensors", width=512, height=704, silent=True), videobench.profile("h3", "fl2va", "final", turbo=True))
    refs_ok(gs)
    ks = [n["class_type"] for n in gs.values()]
    assert "VAEDecodeAudio" not in ks and ks.count("VAELoader") == 1 and "audio" not in gs[[k for k, n in gs.items() if n["class_type"] == "CreateVideo"][0]]["inputs"], ks

    # The game default: saved from a finished H3 run, and a broken one falls back instead of failing.
    videobench.DEFAULT_STORE = os.path.join(tmp, "video_default.json")
    assert videobench.game_default() is None
    for bad_id in ("rnope",):
        try:
            videobench.set_game_default(bad_id)
        except videobench.BenchError as exc:
            assert "finished MiniMax H3" in str(exc)
        else:
            raise AssertionError("accepted a missing run")
    fake = {"id": "rh3test", "kind": "render", "workflow": "h3", "status": "done", "model": "minimax_h3.safetensors", "quality": "final",
            "frames": 362, "fps": 24, "seed": 9, "opts": {"turbo": False, "seconds": 15.0, "lora2": "b.safetensors", "lora2_strength": 0.5},
            "lora_pairs": [["a.safetensors", 0.9], ["b.safetensors", 0.5]], "picture": "x", "prompt": "x", "file": ""}
    data = videobench._load()
    data["runs"].insert(0, fake)
    videobench._save(data)
    d = videobench.set_game_default("rh3test")
    assert d["seconds"] == 15.08 and d["turbo"] is False and d["loras"] == [["a.safetensors", 0.9], ["b.safetensors", 0.5]], d
    assert videobench.game_default()["model"] == "minimax_h3.safetensors"
    try:
        videobench.game_video(videobench.game_default(), "x.png", "She waves at the camera.", 512, 672, 5, "p", lambda t: None, None)
    except videobench.BenchError as exc:
        assert "not ready on the farm" in str(exc), str(exc)
    else:
        raise AssertionError("H3 ran without its files")
    videobench.clear_game_default()
    assert videobench.game_default() is None
    data = videobench._load()
    data["runs"] = [r for r in data["runs"] if r["id"] != "rh3test"]
    videobench._save(data)
    assert videobench.profile("h3", "fl2va", "final")["frames"] % 17 == 5 and videobench.profile("h3", "fl2va", "draft")["frames"] % 17 == 5
    l2 = dict(base, model="ltx-2.3-22b-dev-fp8.safetensors", distilled_lora="ltx-2.3-22b-distilled-lora-384.safetensors",
              text_encoder="gemma_3_12B_it_fp4_mixed.safetensors", upscaler="ltx-2.3-spatial-upscaler-x2-1.1.safetensors", width=768, height=1024)
    g2 = videobench.build_ltx2(l2, videobench.profile("ltx2", "i2v", "draft"))
    refs_ok(g2)
    k2 = [n["class_type"] for n in g2.values()]
    assert k2.count("SamplerCustomAdvanced") == 2 and k2.count("LoraLoaderModelOnly") == 2 and "LTXVLatentUpsampler" in k2 and k2[-1] == "SaveVideo", k2
    assert videobench.profile("ltx2", "i2v", "draft")["frames"] % 8 == 1 and videobench.ltx2_frames(15) % 8 == 1
    assert videobench.h3_frames(15) == 362 and videobench.h3_frames(12) == 294

    # LoRA files are told apart by their header, not their name.
    import struct, tempfile
    def lora_file(folder, fname, keys, meta=None):
        head = {k: {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]} for k in keys}
        if meta:
            head["__metadata__"] = meta
        raw = json.dumps(head).encode()
        with open(os.path.join(folder, fname), "wb") as f:
            f.write(struct.pack("<Q", len(raw)) + raw + b"\0\0\0\0")
    with tempfile.TemporaryDirectory() as lora_dir:
        old_dir, videobench.LORA_DIR = videobench.LORA_DIR, lora_dir
        try:
            lora_file(lora_dir, "h3a.safetensors", ["diffusion_model.audio_patch_proj.lora_A.weight"])
            lora_file(lora_dir, "h3b.safetensors", ["diffusion_model.blocks.0.attn.out_proj.alpha"])
            lora_file(lora_dir, "wan.safetensors", ["diffusion_model.blocks.0.cross_attn.k.lora_A.weight"])
            lora_file(lora_dir, "sdxl.safetensors", ["lora_te1_text_model_encoder_layers_0_mlp_fc1.alpha"], {"ss_base_model_version": "sdxl_base_v1-0"})
            with open(os.path.join(lora_dir, "broken.safetensors"), "wb") as f:
                f.write(b"nope")
            fam = {n: videobench.lora_family(n + ".safetensors") for n in ("h3a", "h3b", "wan", "sdxl", "broken", "missing")}
            assert fam == {"h3a": "h3", "h3b": "h3", "wan": "wan", "sdxl": "other", "broken": "", "missing": ""}, fam
        finally:
            videobench.LORA_DIR = old_dir
    gc = videobench.build_chained(dict(base), videobench.profile("wan", "chained", "draft"))
    assert any(n["class_type"] == "WanFirstLastFrameToVideo" for n in gc.values()) and "{{" not in json.dumps(gc)
    for wf, mult in (("wan", 16), ("ltx", 32), ("h3", 32), ("ltx2", 64)):
        w, h = videobench.clip_size(768, 1024, 480, mult)
        assert w % mult == 0 and h % mult == 0 and h > w, (wf, w, h)

    # 3. Requests are checked before anything is sent.
    ok = {"workflow": "wan", "method": "fast", "model": ids[0], "quality": "draft", "prompt": "She waves at the camera.", "seed": 77}
    for bad, why in ((dict(ok, prompt="short"), "10 characters"), (dict(ok, model="nope"), "models the farm has"),
                     (dict(ok, workflow="h3", method="fl2va", model="x"), "Missing"), (dict(ok, lora="ghost.safetensors"), "no LoRA"),
                     (dict(ok, quality="ultra"), "Draft or Final"), (dict(ok, method="warp"), "method"),
                     (dict(ok, workflow="ltx2", method="i2v", model="ltx-2.3-22b-dev-fp8.safetensors"), "distilled")):
        try:
            videobench.make_spec(bad, pic)
        except videobench.BenchError as exc:
            assert why in str(exc), (bad, str(exc))
        else:
            raise AssertionError("accepted: {}".format(bad))
    spec = videobench.make_spec(dict(ok, lora="DR34ML4Y_I2V_14B_HIGH_V2.safetensors", lora_low="DR34ML4Y_I2V_14B_LOW_V2.safetensors"), pic)
    assert spec["seed"] == 77 and spec["low"].endswith("low_noise_14B_fp8_scaled.safetensors")
    assert [n for n, _s in spec["loras_high"]] == ["wan2.2_i2v_A14b_high_noise_lora_rank64_lightx2v_4step_1022.safetensors", "DR34ML4Y_I2V_14B_HIGH_V2.safetensors"]
    assert spec["loras_low"][1][0] == "DR34ML4Y_I2V_14B_LOW_V2.safetensors"
    # a single LoRA given for high noise is used for low noise too
    assert videobench.make_spec(dict(ok, method="single", lora="DR34ML4Y_I2V_14B_HIGH_V2.safetensors"), pic)["loras_low"][0][0] == "DR34ML4Y_I2V_14B_HIGH_V2.safetensors"

    # 4. A whole render: sent to the farm, downloaded, seam-checked and filed.
    [rid] = videobench.submit(ok, pic, "idle", False)
    run = wait(lambda: (lambda r: r if r and r["status"] in ("done", "failed") else None)(videobench.get_run(rid)))
    assert run["status"] == "done", run
    assert os.path.isfile(os.path.join(videobench.CLIP_DIR, run["file"])) and run["took"] >= 0
    assert run["seam"]["verdict"] in ("clean", "slight", "jump") and run["seed"] == 77
    sent = PROMPTS[-1]
    assert any(n["class_type"] == "LoraLoaderModelOnly" for n in sent.values()) and sent["1"]["inputs"]["unet_name"] == ids[0]
    assert [n for n in sent.values() if n["class_type"] == "LoadImage"][0]["inputs"]["image"] == "up.png"
    assert [n for n in sent.values() if n["class_type"] == "KSamplerAdvanced"][0]["inputs"]["noise_seed"] == 77

    # 5. A final render reuses the draft's seed and prompt.
    [fid] = videobench.final_of(rid, pic)
    final = wait(lambda: (lambda r: r if r and r["status"] in ("done", "failed") else None)(videobench.get_run(fid)))
    assert final["status"] == "done" and final["quality"] == "final" and final["seed"] == 77 and final["parent"] == rid
    assert final["prompt"] == run["prompt"] and final["width"] > run["width"], (final["width"], run["width"])

    # 6. One render at a time: one running, one waiting, a third is refused; a pair needs both slots.
    HOLD.set()
    [a] = videobench.submit(ok, pic)
    wait(lambda: videobench.get_run(a)["status"] == "running")
    [b] = videobench.submit(ok, pic)
    assert videobench.get_run(b)["status"] == "queued"
    try:
        videobench.submit(ok, pic)
    except videobench.BenchError as exc:
        assert "already running" in str(exc)
    else:
        raise AssertionError("a third render was accepted")
    assert "waiting" in videobench.stop() and videobench.get_run(b)["status"] == "stopped"
    try:
        videobench.submit(ok, pic, extra_prompts=(("clean twin", "She waves politely.", False),))
    except videobench.BenchError:
        pass
    else:
        raise AssertionError("a pair was accepted with a render running")
    assert "Stopping" in videobench.stop()
    wait(lambda: videobench.get_run(a)["status"] == "stopped", 30)
    HOLD.clear()
    wait(lambda: videobench._current["run"] is None)
    pair = videobench.submit(ok, pic, "hitch", True, extra_prompts=(("clean twin", "She waves politely at the camera.", False),))
    assert len(pair) == 2
    first, second = (wait(lambda i=i: (lambda r: r if r["status"] in ("done", "failed") else None)(videobench.get_run(i))) for i in pair)
    assert first["status"] == second["status"] == "done" and first["seed"] == second["seed"] == 77
    assert first["nsfw"] is True and second["nsfw"] is False and second["label"] == "clean twin" and second["prompt"] != first["prompt"]

    # 7. Polishing a finished clip: smoothed to 24 fps, upscaled, sharpened, with no new render.
    before = len(PROMPTS)
    pid = videobench.polish(rid, ["smooth", "upscale", "sharpen"])
    pol = wait(lambda: (lambda r: r if r["status"] in ("done", "failed") else None)(videobench.get_run(pid)))
    assert pol["status"] == "done", pol
    assert pol["kind"] == "polish" and pol["parent"] == rid and pol["fps"] == 24 and pol["width"] > 0
    assert len(PROMPTS) == before
    out = os.path.join(videobench.CLIP_DIR, pol["file"])
    frames, fps, _np = videobench._decode(out)
    assert round(fps) == 24 and len(frames) == round(17 / 16.0 * 24), (fps, len(frames))
    try:
        videobench.polish(rid, [])
    except videobench.BenchError:
        pass
    else:
        raise AssertionError("polish with nothing to do was accepted")

    # 8. The loop seam: a clip that ends where it began is clean; one that does not is flagged.
    loop = os.path.join(tmp, "loop.mp4")
    import numpy as np
    base_frame = np.zeros((96, 64, 3), dtype="uint8")
    moving = base_frame.copy()
    moving[10:70, 5:60] = 255
    videobench._encode([base_frame] * 6 + [moving] * 6 + [base_frame] * 6, 16, loop)
    assert videobench.loop_seam(loop)["verdict"] == "clean"
    jump = os.path.join(tmp, "jump.mp4")
    videobench._encode([base_frame] * 8 + [moving] * 8, 16, jump)
    assert videobench.loop_seam(jump)["verdict"] == "jump"

    # 9. Defect marks, notes and keeping; deleting removes the file; sets and presets.
    videobench.rate(rid, {"face": "ok", "hands": "bad", "motion": "jitter", "seam": "jitter", "body": "wrong"}, "stiff arm", True)
    got = videobench.get_run(rid)
    assert got["defects"]["face"] == "ok" and got["defects"]["hands"] == "bad" and got["defects"]["motion"] == "jitter"
    assert got["defects"]["seam"] == "" and got["defects"]["body"] == "" and got["note"] == "stiff arm" and got["keep"] is True
    assert videobench.delete_run(pid) and not os.path.exists(out) and videobench.get_run(pid) is None
    videobench.save_set("Portraits", ["a", "b"])
    videobench.save_preset("Slow wave", "She waves slowly at the camera, twice.")
    st = videobench.state()
    assert st["sets"][0]["name"] == "Portraits" and st["presets"][0]["prompt"].startswith("She waves") and st["ok"]
    assert all(r["url"].startswith("/bench_clips/") for r in st["runs"] if r["file"])
    assert st["estimates"]["wan|fast|draft"] > 0
    videobench.delete_set(st["sets"][0]["id"])
    videobench.delete_preset(st["presets"][0]["id"])
    assert videobench.state()["sets"] == [] and videobench.state()["presets"] == []

    # 10. A restart marks work that never finished as failed instead of leaving it "running".
    data = videobench._load()
    data["runs"].insert(0, {"id": "rghost", "status": "running", "kind": "render"})
    videobench._save(data)
    videobench._started = False
    videobench.start()
    assert videobench.get_run("rghost")["status"] == "failed"
    print("OK: video bench checks passed ({} farm renders)".format(len(PROMPTS)))
finally:
    farm.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
