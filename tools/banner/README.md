# Banner khuyến mãi (mẫu mới, không logo)

Mẫu theo ảnh người dùng gửi ngày 08/12/2026: nền phòng sáng (`room`) hoặc trời xanh + bàn gỗ (`sky`), 2 sản phẩm đặt trực tiếp trên nền, tên máy chữ xanh đậm, giá hồng trong khung trắng. Đầu ảnh là tên shop, chân ảnh là địa chỉ + SĐT. KHÔNG có logo Điện Máy Xanh.

## Dùng

```
python3 render.py posts.json <thư-mục-ra> [hậu-tố]
```

`posts.json` dạng `{"0800": ["room", ["FX","FV"]], "1200": ["sky", ["HIT","RS"]], ...}` — xen kẽ room/sky.
Ra 3 ảnh mỗi khung giờ: `dmx-HHMM-qm|vk|un<hậu-tố>.jpg` (Quang Minh, Văn Khê, Uy Nỗ).

## Sản phẩm

`products.json`: mỗi mã có `loai` (dòng tiêu đề, vd "Tủ lạnh Side by Side"), `dungtich`, `model`, `hang`, `gia`, `giagoc`, `anh` (file trong `img/`), `ten` (tên đầy đủ cho caption).
Cập nhật `gia`/`giagoc` mỗi sáng theo giá thường Hà Nội trên dienmayxanh.com trước khi render.

Thêm sản phẩm mới: lấy ảnh sạch trong bộ ảnh sản phẩm (không chữ đè), cắt sát, lưu PNG vào thư mục này rồi chạy `python3 cut.py` để tách nền trắng → `*_a.png`, chuyển vào `img/`, thêm mục vào `products.json`.
Máy màu trắng: cần tự tách nền + viền xám mảnh (xem `img/lg_fx1411_a.png`).
