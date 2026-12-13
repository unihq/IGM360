"""Bài kiểm 0.10.0 – hộp báo nhanh (QĐ413, QĐ417 A, QĐ419 – Quychuan dòng 208; QĐ575 0 vạch trái; tin CPO HOPBAO-TAM):
mọi lời gọi bao() ghi rõ loại 'loi' / 'xong' / 'thongtin'; lỗi có icon tròn đỏ + nút ✕ "Đóng", giữ tới khi bấm; xong icon xanh lá,
tự tắt 3,2 giây; thông tin (QĐ667) icon badge-info màu Thông tin, giữ tới ✕."""

import re
import unittest
from pathlib import Path

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


def _loi_goi(js: str):
    """Mỗi lời gọi bao(...) (trừ dòng khai báo hàm) → đối số đầy đủ, dò ngoặc có tính chuỗi."""
    for m in re.finditer(r"(?<![\w.])bao\(", js):
        if js[max(0, m.start() - 9):m.start()] == "function ":
            continue
        sau, j, q = 0, m.end() - 1, None
        while True:
            c = js[j]
            if q:
                if c == "\\":
                    j += 2
                    continue
                if c == q:
                    q = None
            elif c in "'\"`":
                q = c
            elif c in "([{":
                sau += 1
            elif c in ")]}":
                sau -= 1
                if sau == 0:
                    break
            j += 1
        yield js[m.end():j]


class KiemHopBao(unittest.TestCase):
    def setUp(self):
        self.js = (GD / "app.js").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.h = (GD / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n")

    def test_moi_cho_goi_co_nhan_loai(self):
        ds = list(_loi_goi(self.js))
        self.assertGreater(len(ds), 70)
        thieu = [a.strip()[:70] for a in ds if not re.search(r",\s*'(loi|xong|thongtin)'\s*$", a.strip())]
        self.assertEqual(thieu, [])
        dem = {k: sum(1 for a in ds if a.strip().endswith(f"'{k}'")) for k in ("loi", "xong", "thongtin")}
        self.assertEqual(dem["thongtin"], 25)   # +01 0.12.6 SOLA-TYGIA (QĐ877 M7-12 nút (i) thông số "Ngưỡng lệch tỷ giá", cùng cách Z12; CPO DEM-SOLA duyệt); +01 0.12.5 T125-02 (S5 QĐ509 + QĐ859; CPO DEM-T12502 duyệt): lbTheo – dòng tiến độ "Đang chưng cất mẻ {i}/{s}"; +01 0.12.4 T124-11 (QĐ667 + T8-30 CDO 5.810; CPO DEM-T12411-2 DUYỆT): hocHoanTac – bộ não đang học, chưa hoàn tác được (CHU_HOC.dangChan TẠM); +01 0.12.1b M11 (QĐ820 phiếu dựng A4; CPO DEM-M11 DUYỆT): khnNguon – bấm mục nguồn của tài liệu đã gỡ (CHU_KHN.daGo TẠM, QĐ822 gom trình lúc duyệt gộp); +01 0.12.1b T121b-06 (QĐ816 c09, bản vẽ cuối CDO M5 trạng thái "trung"): khnGiong – tệp giống hệt tài liệu đã có, máy chủ không nạp; +01 0.11.1 T10-12b (QĐ776 "tự chuyển Cơ bản, 01 câu báo"; QĐ691 T5): goiCoBan – Live không mở được báo 01 lần chuyển đường Cơ bản (CHU_GOI_CB.bao); +01 P19 T10-08 (CPO DEM-1008-DUYET): lvmChay tat_linhvat – tắt linh vật báo nơi bật lại (CHU_LVM.tat, QĐ692 L12); +02 P18 T9-03a (CPO T903a-DEM-DUYET): gtLoi 404 + gtDi tin đã ghim không còn trong lịch sử (CHU_G1 (9), QĐ568); +01 P17 T8-07 (CPO DEM-T807-DUYET): lhChay /stop khi không có lượt (CHU_LH.khongDung TẠM P17-09); +01 P17 T8-07 (CPO DEM-T807-DUYET): /export cuộc chưa có tin (CHU_LH.xuatRong F17b QĐ702); +01 P17 T8-05 (CPO T804-DEM-DUYET): tkChan – chờ tệp tải xong rồi gửi (P17-04); +01 P17 T8-04 (CPO T804-DEM-DUYET): hcTuXem – câu chờ mất khi máy chủ khởi động lại (P17-06); danh sách gửi DM vẽ icon (HOPBAO-TAM); +01 QĐ718 (CDA L-P8-1-CDA (3)): moCuocTb – cuộc đã xóa báo nhẹ; +01 QĐ748 P16-03 (T7-07 cụm b, CPO T707-BAICU-DUYET): ttTrich – trích > 1.200 báo nhẹ

    def test_hinh_theo_quychuan(self):
        i = self.js.index("function bao(t, loai) {")
        ham = self.js[i:self.js.index("\n}\n", i)]
        for x in ("giu = loai !== 'xong'", "aria-label=\"Đóng\"", "e.setAttribute('role', loi ? 'alert' : 'status');",
                  "if (!giu) bao.h = setTimeout(() => { e.hidden = true; }, 3200);"):
            self.assertIn(x, ham, x)
        # QĐ667 (anh "Chọn B"): thông tin = badge-info màu --tin, giữ tới ✕; lỗi đỏ, xong xanh lá (Quychuan dòng 208)
        self.assertIn("const MAU_BAO = {loi: ['circle-alert', 'var(--canh)'], xong: ['circle-check', 'var(--dat)'], thongtin: ['badge-info', 'var(--tin)']};", self.js)
        self.assertIn("ICON['badge-info'] = ICON['badge-info'] || svgLucide('badge-info',", self.js)
        self.assertLess(self.js.index("const svgLucide = "), self.js.index("ICON['badge-info'] = "))   # khai báo trước khi dùng
        self.assertNotIn("TẠM (QĐ648 – icon chờ anh duyệt)", self.js)
        self.assertIn(".hb-dong{width:24px;height:24px;", self.h)
        self.assertIn(".mb .hb-dong{width:44px;height:44px;", self.h)

    def test_ten_lop_khong_trung_dong_tin_chuong(self):   # CDO 5.372 P1: .tb-dong là dòng tin chuông – nút ✕ hộp báo phải khác tên
        i = self.js.index("function bao(t, loai) {")
        ham = self.js[i:self.js.index("\n}\n", i)]
        self.assertNotIn("tb-dong", ham)
        self.assertIn("class=\"nut-ico hb-dong\"", ham)
        self.assertNotIn(".tb-dong{width", self.h)

    def test_vi_tri_quychuan_208(self):   # CDO 5.372 P2: cách đáy khối đang mở / thanh nút đáy 08 px
        i = self.js.index("function viTriBao() {")
        ham = self.js[i:self.js.index("\n}\n", i)]
        for x in ("$('nav.tab-duoi')", "innerHeight - r['top'] + 8", "innerHeight - cd.getBoundingClientRect().bottom + 8"):
            self.assertIn(x, ham, x)
        self.assertIn("e.style['bottom'] = viTriBao();", self.js)


if __name__ == "__main__":
    unittest.main()
