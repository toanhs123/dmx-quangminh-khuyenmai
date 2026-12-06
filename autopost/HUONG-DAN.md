# Bot AI tự đăng bài khuyến mãi (Facebook · TikTok · Zalo OA)

## Bot làm gì?

1. Cứ 30 phút (07:00 – 22:30 giờ VN), GitHub Actions chạy bot.
2. Bot tìm ảnh **đã tới giờ đăng** trong `anh/YYYYMMDD/`, đặt tên theo mẫu:

   ```
   anh/20261206/km-1800-qm-20261206.jpg   → 18:00 ngày 6/12, cửa hàng Quang Minh
   anh/20261206/km-2000-vk-20261206.jpg   → 20:00 ngày 6/12, cửa hàng Văn Khê
   ```
   Ảnh đặt tên khác (vd `gv-1.jpg`) sẽ bị bỏ qua.
3. Viết caption cho Facebook, TikTok, Zalo:
   - **Mặc định (miễn phí):** ghép caption theo mẫu: câu mở đầu theo khung giờ + địa chỉ, hotline, hashtag.
   - **Tùy chọn AI (trả phí):** đặt `ai.enabled: true` trong `config.yaml` và thêm secret
     `ANTHROPIC_API_KEY`; Claude sẽ đọc ảnh và viết caption nêu cụ thể sản phẩm, giá.
   *Muốn tự viết caption:* đặt file `.txt` cùng tên cạnh ảnh (vd `km-1800-qm-20261206.txt`).
4. Đăng lên **Facebook Page** (ảnh + caption), **TikTok** (ảnh được ghép thành video dọc 8 giây)
   và **Zalo OA** (bài viết có ảnh bìa).
5. Ghi lại vào `autopost/state/posted.json` để không bao giờ đăng trùng.
   Ảnh trễ quá 120 phút sẽ không được đăng bù (đổi `max_late_minutes` trong `config.yaml`).

> Ảnh phải được đẩy (push) lên nhánh **main** trước giờ đăng. Lịch chạy tự động của GitHub
> chỉ hoạt động trên nhánh mặc định (main).

## Cài đặt (làm một lần)

Vào GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**,
rồi thêm các secret dưới đây. Nền tảng nào **chưa có secret thì bot tự bỏ qua**, nên bạn
có thể bật dần từng nền tảng.

### 1. (Không bắt buộc) AI viết caption: `ANTHROPIC_API_KEY`
Chỉ cần khi bật `ai.enabled: true`. Tạo API key tại https://console.anthropic.com → API Keys,
nạp tiền ở mục Billing. Không có key thì bot dùng caption mẫu miễn phí.

### 2. Facebook Page: `FB_PAGE_ID_QM`, `FB_PAGE_TOKEN_QM` (và `_VK` cho Văn Khê)
1. Tạo app tại https://developers.facebook.com (loại **Business**).
2. Mở **Graph API Explorer**, chọn app, cấp quyền `pages_show_list`, `pages_read_engagement`,
   `pages_manage_posts`, rồi bấm Generate Access Token.
3. Đổi sang token dài hạn (Access Token Debugger → *Extend Access Token*), sau đó gọi
   `GET /me/accounts` bằng token dài hạn này. Mỗi Page trả về `id` (→ `FB_PAGE_ID_…`) và
   `access_token` (→ `FB_PAGE_TOKEN_…`). Page token lấy theo cách này **không hết hạn**.

### 3. TikTok: `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_QM_REFRESH_TOKEN`, `TIKTOK_VK_REFRESH_TOKEN`
1. Tạo app tại https://developers.tiktok.com, thêm sản phẩm **Login Kit** và **Content Posting API**
   (bật *Direct Post*), xin scope `video.publish`.
2. Đăng nhập TikTok của từng cửa hàng qua OAuth để lấy `refresh_token` (thời hạn 365 ngày).
3. **Quan trọng:** khi app **chưa được TikTok duyệt (audit)**, video chỉ đăng ở chế độ
   **riêng tư** (`privacy_level: SELF_ONLY` trong `config.yaml`). Sau khi được duyệt, đổi thành
   `PUBLIC_TO_EVERYONE`.

### 4. Zalo OA: `ZALO_APP_ID`, `ZALO_APP_SECRET`, `ZALO_QM_REFRESH_TOKEN`, `ZALO_VK_REFRESH_TOKEN`
1. Tạo app tại https://developers.zalo.me, liên kết với Official Account của cửa hàng,
   cấp quyền quản lý bài viết.
2. Lấy `refresh_token` của OA qua luồng OAuth v4.
3. Lưu ý: API này **tạo bài viết** trên trang OA. Gửi bài tới người quan tâm (broadcast) là
   tính năng tính phí riêng của Zalo.

### 5. Tự gia hạn token: `GH_SECRETS_PAT` (bắt buộc nếu dùng TikTok hoặc Zalo)
Refresh token của Zalo (và đôi khi của TikTok) **chỉ dùng được 1 lần**. Bot cần ghi token mới
vào GitHub Secrets sau mỗi lần dùng:
GitHub → Settings → Developer settings → **Fine-grained personal access token** → chỉ chọn repo
này → quyền **Secrets: Read and write**. Lưu token đó vào secret `GH_SECRETS_PAT`.

### 6. Điền thông tin cửa hàng
Mở `autopost/config.yaml`, điền `address`, `hotline`, `hashtags` cho từng cửa hàng.
Muốn tắt một nền tảng, đặt `enabled: false`.

## Chạy thử

- Trên GitHub: tab **Actions → "Tự đăng bài khuyến mãi" → Run workflow**, giữ `dry_run` = true
  để xem AI viết caption mà **không đăng**. Có thể nhập ngày/khung giờ cụ thể (vd `20261206`, `1800`).
- Trên máy:
  ```bash
  pip install -r autopost/requirements.txt
  export ANTHROPIC_API_KEY=...
  python -m autopost --dry-run --date 20261206 --slot 1800   # xem caption
  python -m autopost --no-ai --dry-run --date 20261206       # chỉ xem lịch đăng
  ```
- Đăng ngay một khung giờ (bỏ qua giới hạn giờ): Run workflow với `dry_run` = false,
  nhập `date` và `slot`.
