"""Đăng lên TikTok qua Content Posting API (Direct Post).

Ảnh được ghép thành video dọc bằng ffmpeg rồi tải lên bằng FILE_UPLOAD,
nên không cần xác minh tên miền như chế độ đăng ảnh PULL_FROM_URL.
"""
from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import requests

from ..creds import env, mask, save_rotated_secret

API = "https://open.tiktokapis.com/v2"


def _access_token(prefix: str) -> str:
    client_key = env("TIKTOK_CLIENT_KEY")
    client_secret = env("TIKTOK_CLIENT_SECRET")
    refresh_name = f"{prefix}_REFRESH_TOKEN"
    r = requests.post(f"{API}/oauth/token/", timeout=30, data={
        "client_key": client_key, "client_secret": client_secret,
        "grant_type": "refresh_token", "refresh_token": env(refresh_name)})
    body = r.json()
    if "access_token" not in body:
        raise RuntimeError(f"TikTok refresh token lỗi: {body.get('error_description') or body}")
    mask(body["access_token"])
    if body.get("refresh_token") and body["refresh_token"] != env(refresh_name):
        save_rotated_secret(refresh_name, body["refresh_token"])
    return body["access_token"]


def _make_video(image: Path, seconds: int, out: Path) -> None:
    vf = ("scale=1080:1920:force_original_aspect_ratio=decrease,"
          "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=white,format=yuv420p")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-i", str(image),
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", str(seconds), "-vf", vf, "-r", "30",
        "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest",
        str(out)], check=True)


def _check(r: requests.Response, what: str) -> dict:
    body = r.json()
    err = body.get("error", {})
    if r.status_code != 200 or err.get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok {what} lỗi {r.status_code}: {err}")
    return body.get("data", {})


def publish(cfg: dict, store_cfg: dict, item, caption: dict) -> dict:
    token = _access_token(store_cfg["prefix"])
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}

    creator = _check(requests.post(f"{API}/post/publish/creator_info/query/", headers=headers, timeout=30),
                     "creator_info")
    privacy = cfg["tiktok"]["privacy_level"]
    options = creator.get("privacy_level_options", [])
    if options and privacy not in options:
        print(f"  ! TikTok không cho privacy {privacy}, dùng {options[-1]}")
        privacy = options[-1]

    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "post.mp4"
        _make_video(item.path, cfg["tiktok"]["video_seconds"], video)
        size = video.stat().st_size
        init = _check(requests.post(f"{API}/post/publish/video/init/", headers=headers, timeout=30, json={
            "post_info": {"title": caption["tiktok"][:2200], "privacy_level": privacy,
                          "disable_comment": False, "disable_duet": False, "disable_stitch": False},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                            "chunk_size": size, "total_chunk_count": 1},
        }), "init")
        r = requests.put(init["upload_url"], data=video.read_bytes(), timeout=300, headers={
            "Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"})
        if r.status_code not in (200, 201):
            raise RuntimeError(f"TikTok upload lỗi {r.status_code}: {r.text[:300]}")

    publish_id = init["publish_id"]
    status = "PROCESSING"
    for _ in range(20):
        time.sleep(6)
        data = _check(requests.post(f"{API}/post/publish/status/fetch/", headers=headers, timeout=30,
                                    json={"publish_id": publish_id}), "status")
        status = data.get("status", status)
        if status == "PUBLISH_COMPLETE":
            break
        if status == "FAILED":
            raise RuntimeError(f"TikTok xử lý video thất bại: {data.get('fail_reason')}")
    return {"id": publish_id, "status": status, "privacy": privacy}
