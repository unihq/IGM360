"""Bài kiểm 0.11.0 – L-C1-1 (QA lượt A cụm ①, KQ-LUOTA-CUM1; CPO SUALOI-C1-1; QĐ681 (4)).

Lỗi: màn 13 "Thứ tự dùng" không lưu được thứ tự – giao diện gửi A38 `thutu` = `ma` dòng G06 ("goi_claude_01"), máy chủ
`dangnhap_goi.dat_thu_tu` so theo `id` dòng → mọi lần kéo / Lên / Xuống / Đổi chỗ đều 400 tap_sai. Bài M23 / M24 chặn fetch
trong trang, bài PD93 tự gửi id, nên 02 đầu chưa từng gặp nhau trong bài nào.

Bài này đi ĐÚNG ĐƯỜNG THẬT, không giả lời gọi A38: (1) lấy `nguon` từ máy chủ thật (`GET /api/mohinh`); (2) chạy hàm giao
diện thật `nutTtd` (khối THUTU của app.js, bằng node) trên dữ liệu đó, ghi lại thân mà `api('/mohinh/thutu', …)` gửi;
(3) POST nguyên thân đó lên A38 thật → 200, thứ tự G06 đổi đúng.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from kiemthu.ban0110.khung_p20 import NenP20
from kiemthu.ban0110.test_p20_thutu_nguon import CO_NODE, DUNG_SAN, NODE, doc, khoi_ttd
from maychu.hethong.mohinh import dangnhap_goi

H = {"X-IGM360": "1"}


def than_giao_dien(nguon: list, bam: dict) -> dict:
    """Chạy `nutTtd(null, bam)` của app.js với `D.md.nguon` = `nguon` (dữ liệu máy chủ thật); trả thân A38 giao diện gửi."""
    # DUNG_SAN (bài P20) có sẵn api giả ghi GOI_API, bao, napMoHinh; ở đây chỉ ghi lại thân – không tự gửi đi đâu
    ma = (DUNG_SAN + "const NGUON_GOC = " + json.dumps(nguon, ensure_ascii=False) + ";\n"
          "function veMoHinh() {}\n"
          "const D = {md: {nguon: NGUON_GOC.map(n => ({...n}))}};\n"
          + khoi_ttd(doc("app.js")) + "\n"
          "(async () => { await nutTtd(null, " + json.dumps(bam) + ");"
          " const g = GOI_API.filter(x => x[0] === '/mohinh/thutu');"
          " console.log(JSON.stringify(g.length ? {u: g[0][0], b: g[0][1]} : {})); })();\n")
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "t.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemLC11(NenP20):
    def khach(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def test_lc1_1_doi_cho_the_luu_duoc_that(self):
        c = self.khach()
        truoc = [d["ma"] for d in dangnhap_goi.danh_sach() if d["trangthai"] == "dung"]
        self.assertEqual(truoc, ["goi_claude_01", "goi_chatgpt_01"])
        nguon = c.get("/api/mohinh", headers=H).json()["nguon"]          # (1) dữ liệu máy chủ thật
        gui = than_giao_dien(nguon, {"ttdDoi": ""})                         # (2) nút ⇅ Đổi chỗ – hàm giao diện thật
        self.assertEqual(gui["u"], "/mohinh/thutu")
        r = c.post("/api/mohinh/thutu", json=gui["b"], headers=H)           # (3) nguyên thân giao diện gửi → A38 thật
        self.assertEqual(r.status_code, 200, r.text)
        sau = [d["ma"] for d in dangnhap_goi.danh_sach() if d["trangthai"] == "dung"]
        self.assertEqual(sau, ["goi_chatgpt_01", "goi_claude_01"])

    def test_lc1_1_len_xuong_tai_khoan_luu_duoc_that(self):
        self.nguon("goi_claude_02", "goi", 3, "anthropic")                  # Claude 02 tài khoản → nút Lên / Xuống
        c = self.khach()
        nguon = c.get("/api/mohinh", headers=H).json()["nguon"]
        gui = than_giao_dien(nguon, {"ttdLen": "goi_claude_02"})
        r = c.post("/api/mohinh/thutu", json=gui["b"], headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        sau = [d["ma"] for d in dangnhap_goi.danh_sach() if d["trangthai"] == "dung"]
        self.assertLess(sau.index("goi_claude_02"), sau.index("goi_claude_01"))


if __name__ == "__main__":
    unittest.main()
