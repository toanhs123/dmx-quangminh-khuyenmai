"""Đăng bài viết (article) lên Zalo Official Account.

Lưu ý: tạo bài viết chỉ hiển thị trên trang OA; gửi bài tới người quan tâm (broadcast)
là tính năng riêng, tính phí theo gói của Zalo.
"""
from __future__ import annotations

import requests

from ..creds import env, mask, save_rotated_secret


def _access_token(prefix: str) -> str:
    refresh_name = f"{prefix}_REFRESH_TOKEN"
    r = requests.post("https://oauth.zaloapp.com/v4/oa/access_token", timeout=30,
                      headers={"secret_key": env("ZALO_APP_SECRET")},
                      data={"app_id": env("ZALO_APP_ID"), "grant_type": "refresh_token",
                            "refresh_token": env(refresh_name)})
    body = r.json()
    if "access_token" not in body:
        raise RuntimeError(f"Zalo refresh token lỗi: {body}")
    mask(body["access_token"])
    # Refresh token của Zalo chỉ dùng được 1 lần: luôn lưu token mới.
    if body.get("refresh_token"):
        save_rotated_secret(refresh_name, body["refresh_token"])
    return body["access_token"]


def publish(cfg: dict, store_cfg: dict, item, caption: dict) -> dict:
    token = _access_token(store_cfg["prefix"])
    image_url = item.public_url()
    body_blocks = [{"type": "text", "content": line}
                   for line in caption["zalo_body"].splitlines() if line.strip()]
    body_blocks.append({"type": "image", "url": image_url})
    r = requests.post("https://openapi.zalo.me/v2.0/article/create", timeout=60,
                      headers={"access_token": token, "Content-Type": "application/json"},
                      json={
                          "type": "normal",
                          "title": caption["zalo_title"][:150],
                          "author": cfg["zalo"]["author"],
                          "cover": {"cover_type": "photo", "photo_url": image_url, "status": "show"},
                          "description": caption["zalo_description"][:300],
                          "body": body_blocks,
                          "status": "show",
                          "comment": "show",
                      })
    body = r.json()
    if body.get("error", 0) != 0:
        raise RuntimeError(f"Zalo lỗi: {body}")
    return {"id": body.get("data", {}).get("token")}
