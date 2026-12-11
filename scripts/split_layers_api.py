#!/usr/bin/env python3
"""Split layers via the Gemini API directly (no Antigravity needed).

Reads <task_dir>/prompts.json (written in Step 2 of SKILL.md) and calls
`gemini-nano-banana-3` once per layer with `original_clean.png` as reference.
Runs at most 3 requests at a time (same cap as the Antigravity flow), then
resizes each result back to the clean image size and writes layers/L*.png.

API key: set GEMINI_API_KEY (or GOOGLE_API_KEY) in your environment.

Usage:
    python split_layers_api.py --task-dir ./25d-tasks/20261211_170030 [--model gemini-nano-banana-3]
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import io
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
ALPHA_RULE = (
    "Output a PNG with a 100% true transparent alpha background "
    "(no solid color fill, no white background, no black background, no checkerboard pattern)."
)


def load_layers(task_dir: Path) -> list[dict]:
    data = json.loads((task_dir / "prompts.json").read_text(encoding="utf-8"))
    layers = data["layers"] if isinstance(data, dict) else data
    out = []
    for i, layer in enumerate(layers, start=1):
        lid = str(layer.get("id") or f"L{i}")
        if not lid.upper().startswith("L"):
            lid = f"L{i}"
        out.append({"id": lid.upper(), "prompt": layer["prompt"], "opaque": i == 1})
    return out


def call(model: str, key: str, image_b64: str, prompt: str, aspect: str | None) -> bytes:
    gen_cfg: dict = {"responseModalities": ["IMAGE"]}
    if aspect:
        gen_cfg["imageConfig"] = {"aspectRatio": aspect}
    body = {
        "contents": [{"parts": [
            {"inline_data": {"mime_type": "image/png", "data": image_b64}},
            {"text": prompt},
        ]}],
        "generationConfig": gen_cfg,
    }
    req = urllib.request.Request(
        API.format(model=model),
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.load(resp)
    for part in data["candidates"][0]["content"]["parts"]:
        blob = part.get("inlineData") or part.get("inline_data")
        if blob:
            return base64.b64decode(blob["data"])
    raise RuntimeError("model returned no image: " + json.dumps(data)[:300])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-dir", required=True)
    ap.add_argument("--model", default="gemini-nano-banana-3")
    ap.add_argument("--aspect-ratio", default=None, help="e.g. 9:16 (from init_task.py)")
    ap.add_argument("--only", nargs="*", help="only these layer ids, e.g. L4 L5")
    args = ap.parse_args()

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        print("Set GEMINI_API_KEY first.", file=sys.stderr)
        return 2

    task_dir = Path(args.task_dir)
    clean = task_dir / "original_clean.png"
    size = Image.open(clean).size
    image_b64 = base64.b64encode(clean.read_bytes()).decode()
    (task_dir / "layers").mkdir(exist_ok=True)

    layers = load_layers(task_dir)
    if args.only:
        wanted = {x.upper() for x in args.only}
        layers = [l for l in layers if l["id"] in wanted]

    def run(layer: dict) -> tuple[str, str]:
        prompt = layer["prompt"]
        if not layer["opaque"] and "transparent" not in prompt.lower():
            prompt += " " + ALPHA_RULE
        try:
            raw = call(args.model, key, image_b64, prompt, args.aspect_ratio)
        except urllib.error.HTTPError as e:
            return layer["id"], f"FAILED HTTP {e.code}: {e.read()[:200]!r}"
        except Exception as e:  # noqa: BLE001
            return layer["id"], f"FAILED {e}"
        img = Image.open(io.BytesIO(raw))
        img = img.convert("RGB" if layer["opaque"] else "RGBA").resize(size, Image.LANCZOS)
        img.save(task_dir / "layers" / f"{layer['id']}.png")
        return layer["id"], f"ok {img.mode} {img.size}"

    failed = False
    # batches of 3, wait for each batch (rate-limit safe, fail fast on quota errors)
    for i in range(0, len(layers), 3):
        batch = layers[i:i + 3]
        with cf.ThreadPoolExecutor(len(batch)) as ex:
            for lid, msg in ex.map(run, batch):
                print(lid, msg)
                if msg.startswith("FAILED"):
                    failed = True
                    if "429" in msg or "503" in msg:
                        print("Quota/capacity error: stopping. Re-run with --only for the rest.", file=sys.stderr)
                        return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
