"""Đăng ảnh lên Facebook Page qua Graph API (/{page-id}/photos)."""
from __future__ import annotations

import requests

from ..creds import env, mask


def publish(cfg: dict, store_cfg: dict, item, caption: dict) -> dict:
    page_id = env(store_cfg["page_id_env"])
    token = env(store_cfg["token_env"])
    mask(token)
    version = cfg["facebook"]["graph_version"]
    with open(item.path, "rb") as f:
        r = requests.post(
            f"https://graph.facebook.com/{version}/{page_id}/photos",
            data={"message": caption["facebook"], "published": "true", "access_token": token},
            files={"source": (item.path.name, f)},
            timeout=120,
        )
    body = r.json()
    if r.status_code != 200 or "error" in body:
        raise RuntimeError(f"Facebook lỗi {r.status_code}: {body.get('error', body)}")
    return {"id": body.get("post_id") or body.get("id")}
