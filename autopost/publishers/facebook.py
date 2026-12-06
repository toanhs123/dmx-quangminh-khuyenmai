"""Đăng ảnh lên Facebook Page qua Graph API (/{page-id}/photos)."""
from __future__ import annotations

from datetime import datetime, timezone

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


def check(cfg: dict, store_cfg: dict) -> str:
    """Kiểm tra khóa Page (không đăng gì): tên Page, quyền, hạn dùng."""
    page_id = env(store_cfg["page_id_env"])
    token = env(store_cfg["token_env"])
    mask(token)
    base = f"https://graph.facebook.com/{cfg['facebook']['graph_version']}"
    page = requests.get(f"{base}/{page_id}", params={"fields": "name", "access_token": token}, timeout=30).json()
    if "error" in page:
        return f"LỖI: {page['error'].get('message')}"
    info = requests.get(f"{base}/debug_token", params={"input_token": token, "access_token": token},
                        timeout=30).json().get("data", {})
    scopes = info.get("scopes", [])
    exp = info.get("expires_at", 0)
    hạn = "không hết hạn" if not exp else f"hết hạn lúc {datetime.fromtimestamp(exp, timezone.utc):%Y-%m-%d %H:%M} UTC"
    ok = "pages_manage_posts" in scopes
    return (f"Page '{page.get('name')}' | {'CÓ' if ok else 'THIẾU'} quyền đăng bài | {hạn} | "
            f"loại: {info.get('type')}")
