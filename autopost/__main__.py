"""Chạy bot:  python -m autopost [--dry-run] [--date YYYYMMDD] [--slot HHMM] [--store qm] [--platform facebook]

Mặc định: tìm ảnh hôm nay đã tới giờ đăng (trễ không quá max_late_minutes), viết caption bằng AI,
đăng lên mọi nền tảng đã bật và có đủ secret, rồi ghi lại vào autopost/state/posted.json.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from .caption import generate_caption
from .core import State, find_items, load_config
from .creds import MissingSecret
from .publishers import PUBLISHERS


def main() -> int:
    ap = argparse.ArgumentParser(prog="autopost")
    ap.add_argument("--dry-run", action="store_true", help="Chỉ in caption, không đăng")
    ap.add_argument("--no-ai", action="store_true", help="Dry-run không gọi AI (kiểm tra lịch)")
    ap.add_argument("--date", help="Ngày YYYYMMDD (mặc định hôm nay)")
    ap.add_argument("--slot", help="Khung giờ HHMM; khi có --date/--slot sẽ bỏ qua giới hạn giờ")
    ap.add_argument("--store", help="Chỉ đăng cho cửa hàng này (vd qm)")
    ap.add_argument("--platform", choices=list(PUBLISHERS), help="Chỉ đăng lên nền tảng này")
    ap.add_argument("--check", action="store_true", help="Chỉ kiểm tra khóa Facebook, không đăng")
    args = ap.parse_args()

    if args.check:
        from .publishers import facebook
        cfg = load_config()
        for code, store in cfg["stores"].items():
            try:
                print(f"[{code}] {facebook.check(cfg, store['platforms']['facebook'])}")
            except MissingSecret as e:
                print(f"[{code}] Chưa có secret {e}")
        return 0

    cfg = load_config()
    now = datetime.now(ZoneInfo(cfg["timezone"]))
    items = find_items(cfg, now, date=args.date, slot=args.slot,
                       ignore_window=bool(args.date or args.slot))
    if args.store:
        items = [i for i in items if i.store == args.store]
    print(f"[{now:%Y-%m-%d %H:%M}] Tìm thấy {len(items)} ảnh tới giờ đăng.")

    state = State()
    failures = 0
    for item in items:
        store = cfg["stores"][item.store]
        platforms = [p for p, pc in store["platforms"].items()
                     if pc.get("enabled") and (not args.platform or p == args.platform)]
        pending = [p for p in platforms if args.dry_run or not state.done(item, p)]
        print(f"- {item.rel_path} ({store['name']}, {item.hhmm}): cần đăng {pending or 'không còn gì'}")
        if not pending:
            continue
        if args.no_ai:
            continue

        caption = state.caption(item)
        if caption is None:
            try:
                caption = generate_caption(cfg, item)
            except Exception as e:  # noqa: BLE001
                print(f"  ✗ Lỗi tạo caption: {e}")
                failures += 1
                continue
            if not args.dry_run:
                state.set_caption(item, caption)

        if args.dry_run:
            for k, v in caption.items():
                print(f"  [{k}]\n    " + v.replace("\n", "\n    "))
            continue

        for p in pending:
            try:
                result = PUBLISHERS[p](cfg, store["platforms"][p], item, caption)
            except MissingSecret as e:
                print(f"  - {p}: bỏ qua, chưa cấu hình secret {e}")
                continue
            except Exception as e:  # noqa: BLE001
                print(f"  ✗ {p}: {e}")
                failures += 1
                continue
            state.mark(item, p, result)
            print(f"  ✓ {p}: {result}")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
