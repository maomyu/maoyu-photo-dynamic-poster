"""VidMuse CLI wrapper for AI Image Re-imagination (Seedream 5.5) + Video Generation (Seedance 2.5).

Used by Mode B (蒙版视界 / 蒙版动态海报) for chained 2-stage AI re-imagination and motion synthesis:
  1) `edit_image()` — bold AI image-to-image transformation (Seedream 5.5, 3 credits/1080p) to
     reimagine character pose, clothing/material metamorphosis (e.g. 2D->3D sculpture, marble->gold,
     calm->dramatic wing-spread/mudra), or surreal world invasions (flooded aquarium, cosmic moon)
     while keeping plates 100% text-free.
  2) `generate_i2v()` — Seedance 2.5 Flash single-frame or First-Last-Frame (`images_to_video`)
     living video generation via `--async` + polling (avoiding sync 502 timeouts).

Both stages use deterministic SHA-1 local caching so typography / graphic tweaks cost 0 credits.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

DEFAULT_VIDEO_MODEL = "seedance-2.5-flash"
DEFAULT_IMAGE_MODEL = "bytedance/seedream/v5.5"
DEFAULT_MODEL = DEFAULT_VIDEO_MODEL  # backward-compatible alias


def find_vidmuse() -> str | None:
    """Locate the installed vidmuse CLI binary."""
    hit = shutil.which("vidmuse")
    if hit:
        return hit
    for cand in (
        Path.home() / ".gemini" / "antigravity-cli" / "bin" / "vidmuse",
        Path.home() / ".local" / "bin" / "vidmuse",
        Path("/usr/local/bin/vidmuse"),
        Path("/opt/homebrew/bin/vidmuse"),
    ):
        if cand.exists() and os.access(cand, os.X_OK):
            return str(cand)
    return None


def _extract_media_url(obj, kind: str = "video") -> str | None:
    """Recursively locate generated video or image download URL inside VidMuse JSON."""
    list_key = "videos" if kind == "video" else "images"
    preferred_keys = (
        ("video_url", "videoUrl", "download_url", "downloadUrl", "output_url", "outputUrl", "media_url", "url")
        if kind == "video"
        else ("image_url", "imageUrl", "download_url", "downloadUrl", "output_url", "outputUrl", "media_url", "url")
    )
    if isinstance(obj, str):
        s = obj.strip()
        if s.startswith(("http://", "https://")):
            return s
        return None
    if isinstance(obj, dict):
        if list_key in obj and isinstance(obj[list_key], list) and obj[list_key]:
            for item in obj[list_key]:
                found = _extract_media_url(item, kind=kind)
                if found:
                    return found
        for k in preferred_keys:
            v = obj.get(k)
            if isinstance(v, str) and v.strip().startswith(("http://", "https://")):
                return v.strip()
        for k, v in obj.items():
            if k in ("image_urls", "input", "request", "params", "cover_url", "thumbnail_url"):
                continue
            found = _extract_media_url(v, kind=kind)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _extract_media_url(item, kind=kind)
            if found:
                return found
    return None


def _parse_json_output(raw: str):
    raw = raw.strip()
    if not raw:
        raise RuntimeError("vidmuse returned empty stdout")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"([{\[][\s\S]*[}\]])\s*$", raw)
        if m:
            return json.loads(m.group(1))
        raise RuntimeError(f"failed to parse vidmuse JSON output:\n{raw[:800]}")


def _extract_task_id(raw: str) -> str:
    s = raw.strip()
    if not s:
        raise RuntimeError("vidmuse --async returned empty stdout")
    if s.startswith("{"):
        obj = _parse_json_output(s)
        for k in ("task_id", "taskId", "id"):
            if isinstance(obj.get(k), str) and obj[k].strip():
                return obj[k].strip()
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    return lines[-1].strip('"').strip("'")


def _run_async_and_download(
    exe: str,
    req: dict,
    out_path: Path,
    meta_json: Path,
    *,
    kind: str,
    label: str,
    timeout_sec: int = 480,
    poll_interval: float = 4.0,
) -> Path:
    submit_cmd = [exe, "model", "run", "--async", "-o", "json", "--param", json.dumps(req, ensure_ascii=False)]
    print(f"[vidmuse] submitting {label}...", file=sys.stderr)
    sub = subprocess.run(submit_cmd, capture_output=True, text=True, timeout=120)
    if sub.returncode != 0:
        err = (sub.stderr or sub.stdout or "").strip()
        raise RuntimeError(f"vidmuse async submit failed ({label}, exit {sub.returncode}): {err[:1200]}")

    task_id = _extract_task_id(sub.stdout)
    print(f"[vidmuse] {label} task_id={task_id}, polling every {int(poll_interval)}s...", file=sys.stderr)

    deadline = time.time() + timeout_sec
    payload = None
    last_status = ""
    while time.time() < deadline:
        time.sleep(poll_interval)
        res = subprocess.run([exe, "model", "result", task_id, "-o", "json"],
                             capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            print(f"[vidmuse] poll warning: {(res.stderr or res.stdout).strip()[:200]}", file=sys.stderr)
            continue
        payload = _parse_json_output(res.stdout)
        if isinstance(payload, list):
            if _extract_media_url(payload, kind=kind):
                print(f"[vidmuse] {label} status=succeeded", file=sys.stderr)
                break
            continue
        status = str(payload.get("task_status") or payload.get("status") or "").lower()
        if status != last_status:
            print(f"[vidmuse] {label} status={status or 'unknown'}", file=sys.stderr)
            last_status = status
        if status in ("succeeded", "succeed", "success", "completed", "done"):
            break
        if status in ("failed", "error", "canceled", "cancelled", "rejected"):
            msg = payload.get("task_status_msg") or payload.get("error_code") or json.dumps(payload, ensure_ascii=False)
            meta_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            raise RuntimeError(f"vidmuse task {task_id} failed: {msg}")
        if _extract_media_url(payload, kind=kind):
            break
    else:
        raise TimeoutError(f"vidmuse task {task_id} timed out after {timeout_sec}s (last status: {last_status})")

    meta_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    url = _extract_media_url(payload, kind=kind)
    if not url:
        raise RuntimeError(
            f"vidmuse task {task_id} finished but no {kind} URL found (saved at {meta_json}):\n"
            f"{json.dumps(payload, ensure_ascii=False)[:1000]}"
        )

    tmp_part = out_path.with_suffix(out_path.suffix + ".part")
    print(f"[vidmuse] downloading -> {out_path.name}", file=sys.stderr)
    req_dl = urllib.request.Request(url, headers={"User-Agent": "photo-dynamic-poster/5.0"})
    with urllib.request.urlopen(req_dl, timeout=180) as resp, open(tmp_part, "wb") as fp:
        shutil.copyfileobj(resp, fp)
    if tmp_part.stat().st_size < 4096:
        tmp_part.unlink(missing_ok=True)
        raise RuntimeError(f"downloaded {kind} too small from {url}")
    tmp_part.replace(out_path)
    print(f"[vidmuse] ready -> {out_path} ({out_path.stat().st_size // 1024} KB)", file=sys.stderr)
    return out_path


def edit_image(
    image_paths: list[Path],
    prompt: str,
    cache_dir: Path,
    *,
    model: str = DEFAULT_IMAGE_MODEL,
    resolution: str = "1080p",
    aspect_ratio: str = "3:4",
    force: bool = False,
    timeout_sec: int = 240,
) -> Path:
    """Reimagine / transform a text-free poster keyframe via VidMuse image-to-image (Seedream 5.5, 3 credits)."""
    exe = find_vidmuse()
    if not exe:
        raise RuntimeError("vidmuse CLI not found; install/login vidmuse first.")
    if not image_paths:
        raise ValueError("image_paths must contain at least 1 reference image")

    abs_paths = [Path(p).expanduser().resolve() for p in image_paths]
    for p in abs_paths:
        if not p.exists():
            raise FileNotFoundError(f"reference image not found: {p}")

    cache_dir.mkdir(parents=True, exist_ok=True)
    gen_type = "images_to_image" if len(abs_paths) > 1 else "image_to_image"

    h = hashlib.sha1()
    h.update(json.dumps(dict(
        model=model, gen_type=gen_type, res=resolution, ar=aspect_ratio, prompt=prompt.strip(),
    ), sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for p in abs_paths:
        h.update(hashlib.sha1(p.read_bytes()).digest())
    key = h.hexdigest()[:14]

    out_png = cache_dir / f"img_{key}.png"
    meta_json = cache_dir / f"img_{key}.json"
    if not force and out_png.exists() and out_png.stat().st_size > 16_384:
        print(f"[vidmuse] image cache hit -> {out_png}", file=sys.stderr)
        return out_png

    req: dict = {
        "model_name": model,
        "generation_type": gen_type,
        "prompt": prompt.strip(),
        "image_urls": [str(p) for p in abs_paths],
        "resolution": resolution,
        "aspect_ratio": aspect_ratio,
    }
    if "seedream" in model.lower():
        req["output_format"] = "png"

    return _run_async_and_download(
        exe, req, out_png, meta_json,
        kind="image",
        label=f"{model} ({gen_type}, {resolution})",
        timeout_sec=timeout_sec,
        poll_interval=3.0,
    )


def default_motion_prompt(treatment: str, pipeline: str = "live_bg", keyframes: str = "single") -> str:
    """Bold cinematic motion prompts when spec.i2v.prompt is omitted."""
    base = (
        "Locked static tripod camera, zero camera shake, zero zoom, strictly zero text or letters. "
        "Bold dramatic cinematic 24fps physical motion, rich volumetric lighting, fluid garment and particle physics. "
    )
    if keyframes == "first_last":
        return (
            base
            + "Dramatic seamless physical metamorphosis from the first frame to the final frame: "
              "the subject actively changes posture and expression with bold presence, garments, ribbons, wings "
              "or architectural elements surge dynamically with wind, billowing light mist, glowing energy ribbons, "
              "floating embers or surreal floating objects erupting smoothly across the frame."
        )
    if pipeline == "styled_plate":
        if treatment == "prism_halo":
            return (
                base
                + "The central figure awakens boldly in 3D: turning head with commanding gaze, raising hand gracefully, "
                  "flowing silk robes, hair and ornate fabrics whipping smoothly in dramatic studio wind, "
                  "while molten golden sparks, luminous petals and the glowing 3D iridescent orbital ring swirl "
                  "dynamically around the body casting vivid shifting reflections."
            )
        if treatment == "eclipse_cut":
            return (
                base
                + "The colossal glowing crimson moon erupts into a blazing golden eclipse behind the living scene: "
                  "dramatic storm clouds race across the dark sky, golden sparks and glowing lanterns rise upward, "
                  "water mirrors the blazing solar flare, and foreground subjects move boldly in the sweeping wind."
            )
    if treatment == "neg_frame":
        return (
            base
            + "Bold dramatic subject action: the main subject lunges, turns dynamically or spreads wings/garments wide "
              "with flying water droplets, wind-whipped fabric and luminous glowing light particles swirling across "
              "the scene."
        )
    return (
        base
        + "Bold living world in dramatic continuous motion: surging wind-blown clouds, shimmering glowing waves, "
          "swaying masts and rising flocks of birds or glowing floating particles illuminating the entire scene."
    )


def generate_i2v(
    image_paths: list[Path],
    prompt: str,
    cache_dir: Path,
    *,
    model: str = DEFAULT_VIDEO_MODEL,
    duration: int = 5,
    resolution: str = "720p",
    aspect_ratio: str | None = None,
    generate_audio: bool = False,
    force: bool = False,
    timeout_sec: int = 480,
    poll_interval: float = 5.0,
) -> Path:
    """Generate (or reuse cached) AI living video from 1 or 2 local frame PNGs via vidmuse CLI (--async + poll)."""
    exe = find_vidmuse()
    if not exe:
        raise RuntimeError(
            "vidmuse CLI not found in PATH or ~/.gemini/antigravity-cli/bin/vidmuse. "
            "Install/login vidmuse or set i2v.enabled=false to use the smooth offline renderer."
        )
    if not image_paths:
        raise ValueError("image_paths must contain 1 (I2V) or 2 (first-last frame) paths")

    abs_paths = [Path(p).expanduser().resolve() for p in image_paths]
    for p in abs_paths:
        if not p.exists():
            raise FileNotFoundError(f"I2V plate not found: {p}")

    dur = max(4, min(15, int(round(duration))))
    cache_dir.mkdir(parents=True, exist_ok=True)
    gen_type = "images_to_video" if len(abs_paths) > 1 else "image_to_video"

    h = hashlib.sha1()
    h.update(json.dumps(dict(
        model=model, gen_type=gen_type, dur=dur, res=resolution,
        audio=bool(generate_audio), prompt=prompt.strip(),
    ), sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for p in abs_paths:
        h.update(hashlib.sha1(p.read_bytes()).digest())
    key = h.hexdigest()[:14]

    out_mp4 = cache_dir / f"i2v_{key}.mp4"
    meta_json = cache_dir / f"i2v_{key}.json"
    if not force and out_mp4.exists() and out_mp4.stat().st_size > 16_384:
        print(f"[vidmuse] video cache hit -> {out_mp4}", file=sys.stderr)
        return out_mp4

    # First-frame / first-last-frame I2V automatically inherits exact 3:4 aspect ratio of the plate!
    req: dict = {
        "model_name": model,
        "generation_type": gen_type,
        "prompt": prompt.strip(),
        "image_urls": [str(p) for p in abs_paths],
        "duration": dur,
        "resolution": resolution,
        "generate_audio": bool(generate_audio),
    }

    return _run_async_and_download(
        exe, req, out_mp4, meta_json,
        kind="video",
        label=f"{model} ({gen_type}, {dur}s {resolution}, {len(abs_paths)}kf)",
        timeout_sec=timeout_sec,
        poll_interval=poll_interval,
    )
