"""Cấu hình, tìm ảnh tới giờ đăng, và lưu lịch sử đã đăng."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = Path(__file__).resolve().parent / "config.yaml"
STATE_PATH = Path(__file__).resolve().parent / "state" / "posted.json"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class PostItem:
    path: Path          # đường dẫn ảnh trên máy
    rel_path: str       # đường dẫn tương đối trong repo (anh/...)
    store: str
    date: str           # YYYYMMDD
    hhmm: str           # HHMM
    scheduled: datetime

    @property
    def key(self) -> str:
        return f"{self.date}-{self.hhmm}-{self.store}"

    def public_url(self) -> str:
        """URL công khai của ảnh (repo public trên GitHub)."""
        repo = os.environ.get("GITHUB_REPOSITORY", "toanhs123/dmx-quangminh-khuyenmai")
        branch = os.environ.get("AUTOPOST_BRANCH") or os.environ.get("GITHUB_REF_NAME") or "main"
        return f"https://raw.githubusercontent.com/{repo}/{branch}/{self.rel_path}"

    def caption_override(self) -> str | None:
        txt = self.path.with_suffix(".txt")
        if txt.exists():
            return txt.read_text(encoding="utf-8").strip()
        return None


def find_items(cfg: dict, now: datetime, date: str | None = None, slot: str | None = None,
               ignore_window: bool = False) -> list[PostItem]:
    """Tìm ảnh cần đăng. Mặc định: ảnh hôm nay, đã tới giờ, trễ không quá max_late_minutes."""
    tz = ZoneInfo(cfg["timezone"])
    date = date or now.strftime("%Y%m%d")
    folder = REPO_ROOT / cfg["image_root"] / date
    if not folder.is_dir():
        return []
    pattern = re.compile(cfg["filename_pattern"])
    max_late = timedelta(minutes=cfg.get("max_late_minutes", 120))
    items = []
    for p in sorted(folder.iterdir()):
        m = pattern.match(p.name)
        if not m or m["date"] != date or m["store"] not in cfg["stores"]:
            continue
        if slot and m["hhmm"] != slot:
            continue
        sched = datetime.strptime(date + m["hhmm"], "%Y%m%d%H%M").replace(tzinfo=tz)
        if not ignore_window and not (sched <= now <= sched + max_late):
            continue
        items.append(PostItem(p, p.relative_to(REPO_ROOT).as_posix(), m["store"], date, m["hhmm"], sched))
    return items


class State:
    """Lưu những bài đã đăng để không đăng trùng (file JSON được commit lại vào repo)."""

    def __init__(self, path: Path = STATE_PATH):
        self.path = path
        self.data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def done(self, item: PostItem, platform: str) -> bool:
        return platform in self.data.get(item.key, {}).get("platforms", {})

    def caption(self, item: PostItem) -> dict | None:
        return self.data.get(item.key, {}).get("caption")

    def set_caption(self, item: PostItem, caption: dict) -> None:
        self.data.setdefault(item.key, {})["caption"] = caption
        self.save()

    def mark(self, item: PostItem, platform: str, result: dict) -> None:
        entry = self.data.setdefault(item.key, {})
        entry.setdefault("platforms", {})[platform] = {
            **result, "posted_at": datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds")}
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8")
