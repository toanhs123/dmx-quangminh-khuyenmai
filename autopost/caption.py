"""AI (Claude) đọc ảnh khuyến mãi và viết caption tiếng Việt cho từng nền tảng."""
from __future__ import annotations

import base64
import json
import mimetypes

import anthropic

from .core import PostItem

SYSTEM_PROMPT = """Bạn là người viết nội dung mạng xã hội cho một cửa hàng Điện Máy Xanh ở Việt Nam.
Nhiệm vụ: nhìn ảnh khuyến mãi và viết caption tiếng Việt để đăng bài.

Quy tắc bắt buộc:
- CHỈ dùng thông tin nhìn thấy trong ảnh (tên sản phẩm, giá, % giảm, thời gian áp dụng, quà tặng).
  Không bịa giá, không bịa quà, không bịa thời hạn. Nếu không đọc rõ con số thì không nêu con số đó.
- Ghi đúng tên cửa hàng, địa chỉ, hotline được cung cấp; bỏ qua phần nào để trống.
- Giọng văn thân thiện, gây chú ý, có lời kêu gọi ghé cửa hàng/nhắn tin. Dùng emoji vừa phải.
- facebook: 3-8 dòng, liệt kê ưu đãi nổi bật, kết thúc bằng thông tin cửa hàng và hashtag được cung cấp.
- tiktok: ngắn (tối đa 300 ký tự), câu mở đầu gây tò mò, kèm 3-6 hashtag.
- zalo_title: tiêu đề bài viết, tối đa 100 ký tự.
- zalo_description: tóm tắt tối đa 250 ký tự.
- zalo_body: nội dung bài viết, 3-8 dòng, không dùng hashtag."""

SCHEMA = {
    "type": "object",
    "properties": {
        "facebook": {"type": "string"},
        "tiktok": {"type": "string"},
        "zalo_title": {"type": "string"},
        "zalo_description": {"type": "string"},
        "zalo_body": {"type": "string"},
    },
    "required": ["facebook", "tiktok", "zalo_title", "zalo_description", "zalo_body"],
    "additionalProperties": False,
}


def _store_info(cfg: dict, item: PostItem) -> str:
    store = cfg["stores"][item.store]
    tags = " ".join(store.get("hashtags", []) + cfg.get("brand_hashtags", []))
    return (f"Cửa hàng: {store['name']}\n"
            f"Địa chỉ: {store.get('address') or '(trống)'}\n"
            f"Hotline: {store.get('hotline') or '(trống)'}\n"
            f"Hashtag: {tags}\n"
            f"Khung giờ đăng: {item.hhmm[:2]}h{item.hhmm[2:]} ngày "
            f"{item.date[6:]}/{item.date[4:6]}/{item.date[:4]}")


def manual_caption(text: str) -> dict:
    """Caption viết tay (file .txt cạnh ảnh) dùng cho mọi nền tảng."""
    first_line = text.splitlines()[0] if text else ""
    return {"facebook": text, "tiktok": text[:2000], "zalo_title": first_line[:100],
            "zalo_description": text[:250], "zalo_body": text}


def generate_caption(cfg: dict, item: PostItem) -> dict:
    override = item.caption_override()
    if override:
        return manual_caption(override)

    media_type = mimetypes.guess_type(item.path.name)[0] or "image/jpeg"
    data = base64.standard_b64encode(item.path.read_bytes()).decode()

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=cfg["ai"]["model"],
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={
            "effort": cfg["ai"].get("effort", "medium"),
            "format": {"type": "json_schema", "schema": SCHEMA},
        },
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": data}},
                {"type": "text", "text": _store_info(cfg, item) + "\n\nHãy viết caption cho ảnh này."},
            ],
        }],
    )
    if response.stop_reason in ("refusal", "max_tokens"):
        raise RuntimeError(f"AI không tạo được caption (stop_reason={response.stop_reason})")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)
