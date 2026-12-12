"""Bài kiểm 0.11.0 phần P5 – chép chữ đã duyệt bằng chương trình (T12, T35; phiếu dựng PD14, PD15).

Bảng chữ trong khối `// <TROCHUYEN>` của app.js do công cụ chép chữ sinh từ bảng chữ đã duyệt (không gõ tay). Bài này ghim
từng ký tự: CHU_TC – TK-CHAT cột A (QĐ455) 26 dòng + chữ theo QĐ mới hơn (QĐ546 (14), QĐ566 (11), QĐ568 (8), QĐ687) +
QĐ698 (hết TẠM P04); CHU_G1 – gói G1 (QĐ568) 14 dòng; CHU_G3 – gói G3 (QĐ569) dòng 1–8 (dòng 9 = 05 icon mới, dòng 10 = icon dùng
lại); icon `speech` (QĐ566 (11)) + 05 icon G3 trong icon.js. Chuỗi mong đợi lấy từ kết quả công cụ lúc chép (29/11/2026).
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
GD = GOC / "maychu" / "web" / "giaodien"
NODE = shutil.which("node") or (r"C:\Program Files\nodejs\node.exe" if os.name == "nt" else None)
CO_NODE = bool(NODE and Path(NODE).exists())


def doc(ten):
    return (GD / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


def khoi(js):
    i = js.index("// <TROCHUYEN>")
    return js[i:js.index("// </TROCHUYEN>", i)]


def icon_js():
    dong = doc("icon.js").split("\n")[3]
    return json.loads(dong[len("const ICON="):-1])


def chay_node(ma):
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


MONG_TC = {
    "1": "ĐÃ GHIM · HÔM NAY · HÔM QUA · 07 NGÀY QUA · CŨ HƠN",
    "2": "Tất cả cuộc trò chuyện · Tìm cuộc trò chuyện cũ · Tạo thư mục",
    "3": "Ghim lên đầu · Chuyển vào thư mục ▸ · Đổi tên · Chia sẻ link · Xuất ra tệp .md · Đánh dấu chưa đọc · Lưu trữ · Xóa",
    "3b": "Link chia sẻ cuộc trò chuyện · Ai có link đều đọc được, không cần đăng nhập. Link chỉ chứa các tin tới lúc chia sẻ; tin gõ sau không tự hiện ra. · Chép link · Mở xem · Cập nhật tới tin mới nhất · Thu hồi link · Quản lý ở danh sách link chia sẻ →",
    "3c": "Thu hồi link? · Thu hồi link \"{tên}\"? Ai đang giữ link sẽ không mở được nữa. · Link đang chia sẻ · {nn} link đang sống · Ai có link đều xem được, không cần đăng nhập và không có hạn dùng. Thu hồi là link chết ngay với tất cả mọi người. · Tạo {giờ} · {nn} lượt xem · 7 ngày: {nn} · Chưa ai xem · Thu hồi · Cuộc trò chuyện được chia sẻ · chỉ đọc · Các tin tới lúc chia sẻ: {giờ · ngày}",
    "4": "Xóa cuộc trò chuyện? · \"{tên}\" chuyển vào mục Đã xóa, lấy lại được trong 30 ngày. Muốn giữ mà cho gọn thì chọn Lưu trữ.",
    "4b": "Đã lưu trữ · Đã xóa · 30 ngày",
    "4c": "Tua lại từ câu này? · Xóa câu này và mọi thứ bên dưới? Không lấy lại được. Câu hỏi sẽ quay về ô nhập để sửa rồi gửi lại. · Hủy · Tua lại",
    "4d": "Thêm tệp · Gợi ý câu tiếp theo (công tắc) · chữ gợi ý xám + dấu \">\" ngay sau chữ, gõ theo thì phần còn lại vẫn xám · nhãn đọc: Gợi ý câu tiếp theo, bấm Tab để nhận",
    "5": "Đang suy nghĩ… · {nn} giây",
    "6": "Đang chạy công cụ ({nn} bước) · {bước mới nhất} · Đã chạy {nn} bước · {nn} giây",
    "7": "Dừng · Esc",
    "8": "Đã dừng trả lời. · Thử lại",
    "9": "tròn, nhãn đọc \"Tin mới nhất\"; có tin mới: \"Tin mới\"",
    "10": "{NHÃN} {câu hỏi} · {lựa chọn} · Ý khác…",
    "11": "{giờ} · {thứ} · Tua lại từ câu này · Trích dẫn để hỏi tiếp · Sao chép · Ghim tin · Nghe đọc · Bày tỏ cảm xúc (06 cảm xúc)",
    "12": "Đã ghim · {câu trả lời mới ghim nhất} · +{nn}",
    "13": "Câu hỏi trong cuộc trò chuyện · nút \"{nn}/{nn}\"",
    "14": "Nguồn · {nn}",
    "15": "Mức suy nghĩ · Nghĩ kỹ hơn thì trả lời chậm hơn, dùng nhiều hạn mức hơn. · Nhanh hơn ↔ Kỹ hơn · Vừa · Khuyên dùng · Áp cho cuộc trò chuyện này · {nguồn}",
    "15b": "Gửi sau lượt này · Esc vẫn dừng lượt đang chạy · Đang chờ · sẽ gửi sau lượt này · Hủy (nhãn đọc: Hủy câu chờ)",
    "16": "Hạn mức gói · {nguồn} · Phiên 05 giờ · Tuần · Làm mới lúc {giờ} · Vòng tròn theo số cao hơn: dưới 50% xanh lá, 50–79% vàng, từ 80% đỏ.",
    "17": "Đang nghe… · Tiếng nói được gửi tới dịch vụ nhận dạng giọng nói của trình duyệt (máy chủ của hãng) để chuyển thành chữ; phần mềm không lưu tiếng.",
    "18": "Nội dung tệp được gửi tới hãng AI của mô hình đang chọn để đọc. · Đang tải lên… {nn}% · Tải lên chưa được. · Tải lại · Thả tệp vào đây để thêm vào câu hỏi · Mọi loại tệp · có thể dán ảnh bằng Ctrl+V · {tên ảnh} không còn xem lại được · File tạm đã được dọn sau vài ngày. Lúc gửi thì AI vẫn đọc được ảnh, chỉ là ảnh không lưu lại lâu dài.",
    "19": "Thu gọn danh sách · Mở danh sách · Kéo đổi độ rộng danh sách",
    "20": "Thêm tệp · Ghi âm thành chữ · Gửi · Hạn mức gói: {nn}% · Thao tác · Danh sách cuộc trò chuyện · Đóng · Gỡ tệp",
}

MONG_TC_THEM = {"chua_doc": "Chưa đọc", "chua_xep": "Chưa xếp thư mục"}

MONG_G1 = {
    "1": "Trả lời nhanh",
    "2": "Tính thêm tín dụng ngoài gói",
    "3": "Tốn hạn mức gói nhiều hơn",
    "4": "Hãng chưa nhận Trả lời nhanh, đã chạy ở tốc độ thường.",
    "5": "Tiếng nói được gửi thẳng tới OpenAI (máy chủ ở nước ngoài) trong lúc gọi; phần mềm không lưu tiếng.",
    "6": "Giọng nói · Đọc câu trả lời · Giọng đọc · Thử mic · Thử loa",
    "7": "Chữ\u00a0câu\u00a0trả\u00a0lời được\u00a0gửi\u00a0tới Microsoft để\u00a0đọc thành\u00a0tiếng.",   # 0.11.2 T11-03 (QĐ793 bỏ lùi giọng trình duyệt): chữ anh duyệt R3 cột A (QĐ800)
    "8": "Ghim tin",
    "9": "Tin nhắn · +{n} ghim · Danh sách ghim ({n}) · Thu gọn · Tùy chọn ghim · Đưa lên đầu · Bỏ ghim · Đi tới tin đã ghim: {chữ} · Tin này không còn trong lịch sử đã lưu",
    "10": "Cuộc này đã có 100 ghim. Bỏ bớt 01 ghim để ghim tin mới.",
    "11": "{Hãng} ({mô hình}) kết thúc lượt mà không viết chữ nào, kể cả khi được hỏi lại. Thử gửi lại, hoặc chọn mô hình khác: mô hình này có thể chưa dùng được với gói đang đăng nhập.",
    "12": "Chưa làm tin này: lượt đã bị dừng",
    "13": "tra web",
    "14": "Có: \"Đã tra web\"",
}

MONG_G3 = {
    "1": "Bật mic / Tắt mic · Gọi bằng giọng · Trò chuyện mới · Tìm cuộc trò chuyện · Trả lời nhanh · Chế độ màu · Tắt linh vật",
    "2": "Màn này chưa có · Chế độ an toàn: chỉ mở được Cài đặt · Trình duyệt chưa cho dùng micro · Mô hình đang chọn không có Trả lời nhanh · Mở 01 cuộc trò chuyện trước",
    "3": "Tạo câu hỏi mẫu · Tạo lối tắt",
    "4": "Điền vào ô nhập (mặc định) · Gửi ngay",
    "5": "Nhãn (tối đa 40 ký tự) · Nội dung câu hỏi (tối đa 2.000 ký tự) · Menu đã đủ 30 mục. Bỏ bớt 01 mục để thêm mục mới.",
    "6": "Mở màn · Kèm bộ lọc đang chọn",
    "7": "Tải ảnh lên · Về linh vật gốc · Chỉ nhận ảnh PNG, JPEG, WEBP, GIF, tối đa 2 MB.",
    "8": "Tên miền đang dùng · Múi giờ: Việt Nam (UTC+7), cố định",
}

MONG_ICON = {
    "speech": "<svg\n  style=\"flex:none;vertical-align:middle;color:var(--phu)\" class=\"lucide lucide-speech\"\n  xmlns=\"http://www.w3.org/2000/svg\"\n  width=\"16\"\n  height=\"16\"\n  viewBox=\"0 0 24 24\"\n  fill=\"none\"\n  stroke=\"currentColor\"\n  stroke-width=\"2\"\n  stroke-linecap=\"round\"\n  stroke-linejoin=\"round\"\n>\n  <path d=\"M8.8 20v-4.1l1.9.2a2.3 2.3 0 0 0 2.164-2.1V8.3A5.37 5.37 0 0 0 2 8.25c0 2.8.656 3.054 1 4.55a5.77 5.77 0 0 1 .029 2.758L2 20\" />\n  <path d=\"M19.8 17.8a7.5 7.5 0 0 0 .003-10.603\" />\n  <path d=\"M17 15a3.5 3.5 0 0 0-.025-4.975\" />\n</svg>",
    "power": "<svg\n  style=\"flex:none;vertical-align:middle;color:var(--chu)\" class=\"lucide lucide-power\"\n  xmlns=\"http://www.w3.org/2000/svg\"\n  width=\"16\"\n  height=\"16\"\n  viewBox=\"0 0 24 24\"\n  fill=\"none\"\n  stroke=\"currentColor\"\n  stroke-width=\"2\"\n  stroke-linecap=\"round\"\n  stroke-linejoin=\"round\"\n>\n  <path d=\"M12 2v10\" />\n  <path d=\"M18.4 6.6a9 9 0 1 1-12.77.04\" />\n</svg>",
    "audio-lines": "<svg\n  style=\"flex:none;vertical-align:middle;color:var(--chu)\" class=\"lucide lucide-audio-lines\"\n  xmlns=\"http://www.w3.org/2000/svg\"\n  width=\"16\"\n  height=\"16\"\n  viewBox=\"0 0 24 24\"\n  fill=\"none\"\n  stroke=\"currentColor\"\n  stroke-width=\"2\"\n  stroke-linecap=\"round\"\n  stroke-linejoin=\"round\"\n>\n  <path d=\"M2 10v3\" />\n  <path d=\"M6 6v11\" />\n  <path d=\"M10 3v18\" />\n  <path d=\"M14 8v7\" />\n  <path d=\"M18 5v13\" />\n  <path d=\"M22 10v3\" />\n</svg>",
    "message-square-text": "<svg\n  style=\"flex:none;vertical-align:middle;color:var(--chu)\" class=\"lucide lucide-message-square-text\"\n  xmlns=\"http://www.w3.org/2000/svg\"\n  width=\"16\"\n  height=\"16\"\n  viewBox=\"0 0 24 24\"\n  fill=\"none\"\n  stroke=\"currentColor\"\n  stroke-width=\"2\"\n  stroke-linecap=\"round\"\n  stroke-linejoin=\"round\"\n>\n  <path d=\"M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z\" />\n  <path d=\"M13 8H7\" />\n  <path d=\"M17 12H7\" />\n</svg>",
    "corner-down-right": "<svg\n  style=\"flex:none;vertical-align:middle;color:var(--chu)\" class=\"lucide lucide-corner-down-right\"\n  xmlns=\"http://www.w3.org/2000/svg\"\n  width=\"16\"\n  height=\"16\"\n  viewBox=\"0 0 24 24\"\n  fill=\"none\"\n  stroke=\"currentColor\"\n  stroke-width=\"2\"\n  stroke-linecap=\"round\"\n  stroke-linejoin=\"round\"\n>\n  <path d=\"m15 10 5 5-5 5\" />\n  <path d=\"M4 4v7a4 4 0 0 0 4 4h12\" />\n</svg>",
    "image-up": "<svg\n  style=\"flex:none;vertical-align:middle;color:var(--chu)\" class=\"lucide lucide-image-up\"\n  xmlns=\"http://www.w3.org/2000/svg\"\n  width=\"16\"\n  height=\"16\"\n  viewBox=\"0 0 24 24\"\n  fill=\"none\"\n  stroke=\"currentColor\"\n  stroke-width=\"2\"\n  stroke-linecap=\"round\"\n  stroke-linejoin=\"round\"\n>\n  <path d=\"M10.3 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10l-3.1-3.1a2 2 0 0 0-2.814.014L6 21\" />\n  <path d=\"m14 19.5 3-3 3 3\" />\n  <path d=\"M17 22v-5.5\" />\n  <circle cx=\"9\" cy=\"9\" r=\"2\" />\n</svg>",
}


DONG_TC = ["1", "2", "3", "3b", "3c", "4", "4b", "4c", "4d"] + [str(i) for i in range(5, 16)] + ["15b"] + [str(i) for i in range(16, 21)]
NHAN_NHOM = ["ĐÃ GHIM", "HÔM NAY", "HÔM QUA", "07 NGÀY QUA", "CŨ HƠN"]   # QĐ455 dòng 1 + QĐ546 (14), viết hoa


class KiemPD14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.html = doc("app.js"), doc("index.html")

    def bang(self):
        return chay_node(khoi(self.js) + "\nconsole.log(JSON.stringify({CHU_TC, CHU_G1, CHU_G3}));")

    def test_pd14_khoi_01_cho(self):
        self.assertEqual(self.js.count("// <TROCHUYEN>"), 1)
        self.assertEqual(self.js.count("// </TROCHUYEN>"), 1)
        k = khoi(self.js)
        for ten in ("CHU_TC", "CHU_G1", "CHU_G3"):
            self.assertEqual(self.js.count(f"const {ten} = "), 1, ten)
            self.assertIn(f"const {ten} = ", k)
        self.assertIn("SINH BẰNG CÔNG CỤ CHÉP CHỮ", k)

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd14_chu_qd455(self):
        tc = self.bang()["CHU_TC"]
        self.assertEqual(list(tc), [k for k in DONG_TC if k.isdigit()] + [k for k in DONG_TC if not k.isdigit()] + ["chua_doc", "chua_xep"])
        self.assertEqual(len([k for k in tc if k in DONG_TC]), 26)
        for k in DONG_TC:   # ghim từng ký tự từng dòng (mục nối lại bằng " · " = nguyên ô cột A sau khi thay theo QĐ)
            with self.subTest(dong=k):
                self.assertEqual(" · ".join(tc[k]), MONG_TC[k])
                self.assertTrue(all(x and x.strip() == x for x in tc[k]))
        self.assertEqual({k: tc[k] for k in MONG_TC_THEM}, MONG_TC_THEM)
        self.assertEqual(tc["3c"][-1], "Các tin tới lúc chia sẻ: {giờ · ngày}")                           # " · " trong {} không tách
        self.assertNotIn("Tối đa", " ".join(tc["18"]))                              # QĐ458
        self.assertNotIn("Trước đó", self.js)                                       # cột B, không duyệt
        self.assertIn("function nhomNgay(iso)", self.js)                            # ban0100/test_muigio.py 78 ghim tên hàm

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd14_nhom_chu_moi(self):
        lay = lambda dau: self.js[self.js.index(dau):self.js.index("\n", self.js.index(dau))]
        ham = self.js[self.js.index("function nhomNgay(iso)"):self.js.index("\n", self.js.index("  const N = CHU_TC['1'];"))]
        ma = "\n".join([khoi(self.js), lay("let MUI = "), lay("const theoMui = "), lay("const hien = "), lay("const homNay = "), ham,
                        "const BAY = Date.parse('2026-11-29T10:00:00+07:00'); Date.now = () => BAY;",
                        "const truoc = n => new Date(BAY - n * 86400e3).toISOString().replace('Z', '+00:00');",
                        "console.log(JSON.stringify([0, 1, 3, 6, 7, 10, 40].map(n => nhomNgay(truoc(n))).concat([nhomNgay(null), CHU_TC['1']])));"])
        ra = chay_node(ma)
        self.assertEqual(ra[:7], ["HÔM NAY", "HÔM QUA", "07 NGÀY QUA", "07 NGÀY QUA", "CŨ HƠN", "CŨ HƠN", "CŨ HƠN"])   # 10 ngày KHÔNG vào 07 ngày qua
        self.assertEqual(ra[7], "CŨ HƠN")
        self.assertEqual(ra[8], NHAN_NHOM)
        self.assertTrue(all(x == x.upper() for x in ra[8]))
        for chu in ("Đọc thành tiếng", "Tìm trong mọi hội thoại", "Chưa xếp nhóm"):
            self.assertNotIn(chu, self.js, chu)
            self.assertNotIn(chu, self.html, chu)
        self.assertIn('<input placeholder="Tìm cuộc trò chuyện cũ">', self.html)          # QĐ687
        self.assertEqual(self.bang()["CHU_TC"]["11"][6], "Nghe đọc")                 # QĐ566 (11)
        self.assertEqual(icon_js()["speech"], MONG_ICON["speech"])                   # icon speech cho nút loa
        dong = [d for d in self.js.split("\n") if "Chưa xếp thư mục" in d]
        self.assertEqual(len(dong), 1)                                              # 01 chỗ (QĐ698 – hết TẠM P04)
        self.assertIn("// QĐ698", dong[0])


class KiemPD15(unittest.TestCase):
    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_pd15_chu_g1_g3(self):
        b = chay_node(khoi(doc("app.js")) + "\nconsole.log(JSON.stringify({CHU_G1, CHU_G3}));")
        self.assertEqual(list(b["CHU_G1"]), [str(i) for i in range(1, 15)])          # gói G1: 14 dòng cột A
        self.assertEqual(list(b["CHU_G3"]), [str(i) for i in range(1, 9)])           # gói G3: 10 dòng, 08 dòng chữ
        for ten, mong in (("CHU_G1", MONG_G1), ("CHU_G3", MONG_G3)):
            for k, v in mong.items():
                with self.subTest(bang=ten, dong=k):
                    self.assertEqual(" · ".join(b[ten][k]), v)

    def test_pd15_icon(self):
        ico = icon_js()
        self.assertEqual(list(MONG_ICON), ["speech", "power", "audio-lines", "message-square-text", "corner-down-right", "image-up"])
        for ten, svg in MONG_ICON.items():
            with self.subTest(icon=ten):
                self.assertEqual(ico[ten], svg)
                self.assertIn('stroke="currentColor"', svg)
                self.assertIn(f'class="lucide lucide-{ten}"', svg)
        self.assertNotIn("#", "".join(MONG_ICON.values()))                           # màu theo biến, không mã màu
        self.assertEqual(ico["pin"].count("<path"), 2)                                # pin (G1) đã có sẵn – dùng lại
        self.assertEqual(json.dumps(ico, ensure_ascii=False), doc("icon.js").split("\n")[3][len("const ICON="):-1])


if __name__ == "__main__":
    unittest.main()
