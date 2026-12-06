"""Đọc secret từ biến môi trường và lưu lại refresh token mới (TikTok/Zalo xoay vòng token)."""
from __future__ import annotations

import os
import subprocess


class MissingSecret(Exception):
    pass


def env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise MissingSecret(name)
    return value


def mask(value: str) -> None:
    """Ẩn giá trị khỏi log GitHub Actions."""
    if os.environ.get("GITHUB_ACTIONS") == "true" and value:
        print(f"::add-mask::{value}")


def save_rotated_secret(name: str, value: str) -> None:
    """Refresh token cũ hết hiệu lực sau khi dùng, nên phải ghi token mới vào GitHub Secrets.

    Cần secret GH_SECRETS_PAT (fine-grained token, quyền Secrets: Read and write cho repo này).
    """
    mask(value)
    os.environ[name] = value
    pat = os.environ.get("GH_SECRETS_PAT", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not pat or not repo:
        print(f"  ! Chưa có GH_SECRETS_PAT: không lưu được {name} mới. Lần chạy sau có thể lỗi token.")
        return
    subprocess.run(["gh", "secret", "set", name, "--repo", repo],
                   input=value, text=True, check=True,
                   env={**os.environ, "GH_TOKEN": pat}, capture_output=True)
    print(f"  Đã cập nhật secret {name}.")
