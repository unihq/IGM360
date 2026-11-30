# GIẤY PHÉP BÊN THỨ BA

IGM360 phát hành theo giấy phép AGPL-3.0-only (toàn văn ở tệp `LICENSE` gốc kho). Bản quyền: Copyright (c) 2026 U.N.I SERVICE AND TRADING CO., LTD.

Danh sách nguồn mà IGM360 được phép lấy đoạn mã hoặc dữ liệu. Toàn văn giấy phép và dòng bản quyền chép nguyên văn từ tệp gốc vào thư mục này ngay khi lấy đoạn đầu tiên từ nguồn đó.

| Nguồn | Phiên bản | Giấy phép | Dòng bản quyền (theo tệp gốc) | Dùng cho | Trạng thái |
|---|---|---|---|---|---|
| JAVIS OS | 0.617.1 (commit 84b8cff); commit 40774792 (0.11.0 P12); commit ac82eeb (0.11.0 P13); commit 4f7eb280 (0.11.0 P21); commit 2ef49ede (0.11.0 P15 – server/share_store.py, server/share_render.py, server/share_stats.py, server/bot_shield.py: học cách làm link chia sẻ hội thoại, viết lại) | MIT | Copyright (c) 2026 Nguyễn Minh Quý (blogminhquy) | 19 tính năng F32-F50; 0.11.0 P12 PD41 – khuôn 03 bước so băm vùng khóa từ `server/improvement_skill_patch.py` → `maychu/hethong/mohinh/quytac.py` (dòng ghi nguồn đầu khối P12); 0.11.0 P13 T3-01, T3-02 – khung mồi lịch sử + tóm gộp từ `server/compaction.py` → `maychu/hethong/mohinh/lichsu.py` (dòng ghi nguồn đầu tệp); 0.11.0 P13 T3-07 PD43, PD44 – mẫu dò tiếng Việt câu cần tra web / câu chào từ `server/lexicon/vi.py`, `server/fast_path_runtime.py` (commit ac82eeb) → `maychu/hethong/mohinh/loc_cau.py` (dòng ghi nguồn đầu tệp); 0.11.0 P21 T4-03 PD105 – biểu thức dò đường tệp / tệp chạy được + hàm liệt kê không trùng từ `server/improvement_skill_patch.py` (`_REFERENCES`, `reference_inventory`, commit 4f7eb280) → `maychu/hethong/mohinh/kynang.py` (dòng ghi nguồn đầu khối cảnh báo P21) | Đã học khuôn, viết lại – không chép nguyên văn đoạn mã, trừ mẫu dò từ ngữ của `loc_cau.py` (chép rồi sửa, QĐ563) (khớp `tailieu/Songuongoc.md` dòng commit 40774792, dòng commit ac82eeb, dòng commit 4f7eb280; QĐ471, QĐ721). Toàn văn MIT: `tailieu/Giayphep_Javis_MIT.txt` (chép nguyên tệp LICENSE ở commit 40774792; LICENSE ở commit ac82eeb, commit 4f7eb280 trùng từng byte) |
| UNI MATE | 0.455.0 (commit 764206b) | AGPL-3.0-only (cùng giấy phép với IGM360). Đoạn UNI MATE kế thừa từ JAVIS OS vẫn kèm thông báo MIT | Copyright (c) 2026 U.N.I SERVICE AND TRADING CO., LTD. | 19 tính năng F32-F50 | Chưa lấy đoạn nào |
| Harness² (Google LLC) | Theo bản mã gốc đang kèm | Apache-2.0 | Giữ thông báo gốc | F49 lớp 2 | Chưa lấy |
| CMU Pronouncing Dictionary (Carnegie Mellon University) | Theo bản mã gốc đang kèm | Kiểu BSD | Giữ thông báo gốc | F50 lớp 1 (từ điển phát âm) | Chưa lấy |
| Phông UNI Sans (phát triển từ Be Vietnam Pro) | Theo bản vẽ giao diện đợt 1 đã duyệt | SIL Open Font License 1.1 (toàn văn: `tailieu/Giayphep_Phongchu_OFL.txt`) | Copyright 2021 The Be Vietnam Pro Project Authors (https://github.com/bettergui/BeVietnamPro) | Chữ của giao diện, nhúng trong `maychu/web/giaodien/index.html` | Đã dùng từ ngày 04 |
| Bộ icon Lucide | Theo bản vẽ giao diện đợt 1 đã duyệt | ISC (toàn văn: `tailieu/Giayphep_Icon_Lucide.txt`) | Copyright (c) 2026 Lucide Icons and Contributors | Icon của giao diện, nhúng trong `maychu/web/giaodien/` | Đã dùng từ ngày 04 |
| Simple Icons (logo hãng, QĐ92) | 16.38.0 (commit 32e0300, 19/11/2026) | Dự án phát hành theo CC0 1.0 Universal (toàn văn: `tailieu/Giayphep_Logo_SimpleIcons_CC0.txt`). Dữ liệu Simple Icons không ghi giấy phép riêng cho 09 logo dưới; lời miễn trừ của dự án ghi CC0 không có nghĩa mọi logo đều CC0 | Không có dòng bản quyền (CC0). Nhãn hiệu thuộc chủ sở hữu, chỉ dùng để chỉ dịch vụ kết nối | 09 logo hãng trong `maychu/web/giaodien/logo/` | Đã chép ngày 05 |
| Kho ComposioHQ/composio (logo Composio, QĐ92) | Nhánh mặc định, commit f44ef8e (20/11/2026) | MIT (toàn văn: `tailieu/Giayphep_Logo_Composio_MIT.txt`) là giấy phép của kho mã; logo là nhãn hiệu của Composio | Copyright (c) 2025 Sampark Inc. Nhãn hiệu thuộc chủ sở hữu, chỉ dùng để chỉ dịch vụ kết nối | `maychu/web/giaodien/logo/composio.svg` (chép nguyên `docs/public/Composio Logo.svg`) | Đã chép ngày 05 |
| pypdf (thư viện Python, `requirements.txt`) | 7.1.1 (PyPI) | BSD-3-Clause – đọc bằng `importlib.metadata` khi cài 7.1.1: trường License-Expression = BSD-3-Clause, trường License trống, không có Classifier giấy phép; tệp giấy phép trong gói `pypdf-7.1.1.dist-info/licenses/LICENSE` | Copyright (c) 2006-2008, Mathieu Fenniak. Tệp LICENSE còn 02 dòng "Some contributions copyright (c)" năm 2007 (Ashish Kulkarni) và năm 2014 (Steve Witham); không chép địa chỉ email của 02 dòng này (kho công khai không ghi email) | Đọc chữ tệp PDF (PD20, đợt 2; QĐ459, QĐ460) | Đã ghim ở 0.11.0, chưa dùng trong mã |

## Logo hãng (QĐ92)

Nhãn hiệu thuộc chủ sở hữu, chỉ dùng để chỉ dịch vụ kết nối; IGM360 không có quan hệ đối tác, không được các hãng bảo trợ. Tệp SVG chép nguyên từ `icons/` của Simple Icons, không sửa; màu hãng đặt bằng CSS lúc dùng. Hãng không có trong Simple Icons lấy từ nguồn chính thức của hãng: Composio từ kho GitHub chính thức ComposioHQ/composio (đã chép); ChatGPT/OpenAI, Pancake, Vietcombank, logo riêng TikTok Shop lấy từ trang nhận diện chính thức của hãng khi có tệp; trước đó giữ ô chữ tên hãng.

| Tệp | Hãng | Màu hãng | Nguồn Simple Icons ghi | Hướng dẫn nhận diện | Mã băm sha256 (12 ký tự đầu) |
|---|---|---|---|---|---|
| `logo/tiktok.svg` | TikTok | #000000 | https://tiktok.com | Simple Icons không ghi | 6f54ac8d325f |
| `logo/shopee.svg` | Shopee | #EE4D2D | https://shopee.com | Simple Icons không ghi | b51a59e14639 |
| `logo/gmail.svg` | Gmail | #EA4335 | https://fonts.gstatic.com/s/i/productlogos/gmail_2020q4/v8/192px.svg | Simple Icons không ghi | a537f5d85d9a |
| `logo/googlesheets.svg` | Google Sheets | #34A853 | https://sheets.google.com | Simple Icons không ghi | 5f28308c62e3 |
| `logo/googledrive.svg` | Google Drive | #4285F4 | https://developers.google.com/drive/web/branding | Simple Icons không ghi | 7e678aba9e46 |
| `logo/claude.svg` | Claude | #D97757 | https://claude.ai | Simple Icons không ghi | 2d6fda79eb18 |
| `logo/telegram.svg` | Telegram | #26A5E4 | https://telegram.org/tour/screenshots | Simple Icons không ghi | 147fd8f8923e |
| `logo/zalo.svg` | Zalo | #0068FF | https://zalo.me | Simple Icons không ghi | 633300dd5d7b |
| `logo/whatsapp.svg` | WhatsApp | #25D366 | https://about.meta.com/brand/resources/whatsapp/whatsapp-brand | https://about.meta.com/brand/resources/whatsapp/whatsapp-brand | 8fb209a53a61 |
| `logo/composio.svg` | Composio | Theo màu trong tệp | Kho ComposioHQ/composio, `docs/public/Composio Logo.svg` | Kho không ghi | f73ac7a3c4e9 |
| `logo/chatgpt.svg` | ChatGPT (nhãn hiệu thuộc OpenAI) | Đen theo tệp; **không thêm màu, không tô màu bằng CSS** (Hướng dẫn thương hiệu OpenAI: không đổi màu Blossom; nền tối dùng bản trắng) | Trang thương hiệu chính thức https://openai.com/brand, nút "Tải logo": `https://cdn.openai.com/brand/openai-logos.zip` (70.258 byte, sha256 đầu `c54e85ab5884`), tệp `OpenAI-logos/SVGs/OAI_OpenAI-Blossom_Black.svg` chép nguyên (QĐ169, 23/11/2026) | https://openai.com/brand | 75c1e9fffa5e |
