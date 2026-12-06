"""Đăng ảnh lên Facebook Page qua Graph API (/{page-id}/photos).

Hai cách cấu hình (chọn 1):
  A. Đơn giản: 1 secret FB_USER_TOKEN (mã người dùng dài hạn, có quyền pages_manage_posts).
     Bot tự tìm Page theo tên (page_match trong config.yaml) và lấy khóa Page.
  B. Từng Page: FB_PAGE_ID_xx + FB_PAGE_TOKEN_xx.
"""
from __future__ import annotations

import os
import unicodedata
from datetime import datetime, timezone

import requests

from ..creds import MissingSecret, env, mask


def _base(cfg: dict) -> str:
    return f"https://graph.facebook.com/{cfg['facebook']['graph_version']}"


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower()


def _pages_from_user_token(cfg: dict, user_token: str) -> list[dict]:
    r = requests.get(f"{_base(cfg)}/me/accounts", timeout=30,
                     params={"fields": "id,name,access_token", "limit": 100, "access_token": user_token}).json()
    if "error" in r:
        raise RuntimeError(f"FB_USER_TOKEN lỗi: {r['error'].get('message')}")
    for p in r.get("data", []):
        mask(p.get("access_token", ""))
    return r.get("data", [])


def resolve_page(cfg: dict, store_cfg: dict) -> tuple[str, str]:
    """Trả về (page_id, page_token) cho cửa hàng."""
    user_token = os.environ.get("FB_USER_TOKEN", "").strip()
    if user_token:
        mask(user_token)
        keys = [_norm(k) for k in store_cfg.get("page_match", [])]
        pages = _pages_from_user_token(cfg, user_token)
        for p in pages:
            if any(k in _norm(p["name"]) for k in keys):
                return p["id"], p["access_token"]
        names = ", ".join(p["name"] for p in pages) or "(không có Page nào)"
        raise RuntimeError(f"Không tìm thấy Page khớp {store_cfg.get('page_match')}. Mã thấy các Page: {names}")
    page_id = env(store_cfg["page_id_env"])
    token = env(store_cfg["token_env"])
    mask(token)
    return page_id, token


def publish(cfg: dict, store_cfg: dict, item, caption: dict) -> dict:
    page_id, token = resolve_page(cfg, store_cfg)
    with open(item.path, "rb") as f:
        r = requests.post(
            f"{_base(cfg)}/{page_id}/photos",
            data={"message": caption["facebook"], "published": "true", "access_token": token},
            files={"source": (item.path.name, f)},
            timeout=120,
        )
    body = r.json()
    if r.status_code != 200 or "error" in body:
        raise RuntimeError(f"Facebook lỗi {r.status_code}: {body.get('error', body)}")
    return {"id": body.get("post_id") or body.get("id")}


def _token_info(cfg: dict, token: str) -> str:
    info = requests.get(f"{_base(cfg)}/debug_token", params={"input_token": token, "access_token": token},
                        timeout=30).json().get("data", {})
    exp = info.get("expires_at", 0)
    han = "không hết hạn" if not exp else f"hết hạn {datetime.fromtimestamp(exp, timezone.utc):%Y-%m-%d %H:%M} UTC"
    quyen = "CÓ" if "pages_manage_posts" in info.get("scopes", []) else "THIẾU"
    return f"loại {info.get('type')} | {quyen} quyền đăng bài (pages_manage_posts) | {han}"


def check(cfg: dict, store_cfg: dict) -> str:
    """Kiểm tra cấu hình (không đăng gì)."""
    user_token = os.environ.get("FB_USER_TOKEN", "").strip()
    prefix = ""
    if user_token:
        mask(user_token)
        prefix = f"FB_USER_TOKEN: {_token_info(cfg, user_token)} || "
    try:
        page_id, token = resolve_page(cfg, store_cfg)
    except MissingSecret:
        raise
    except Exception as e:  # noqa: BLE001
        return prefix + f"LỖI: {e}"
    page = requests.get(f"{_base(cfg)}/{page_id}", params={"fields": "name", "access_token": token},
                        timeout=30).json()
    if "error" in page:
        return prefix + f"LỖI ID/khóa Page: {page['error'].get('message')}"
    return prefix + f"Page '{page.get('name')}': {_token_info(cfg, token)}"
