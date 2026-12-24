"""Bài kiểm 0.12.5 – đóng bản (QĐ862 "Có gì mới" anh duyệt nguyên văn; QĐ861 chữ 15 mã duyệt theo cột CDO, bỏ TẠM): VERSION
0.12.5 + mục THAYDOI (Tóm tắt + 05 dòng). "Nâng dữ liệu: không" (0 bảng, 0 cột), lược đồ giữ bản 5. Tóm tắt dưới 50 ký tự;
cụm từ giữ liền (U+00A0); mục 0.12.4 đọc được ngay sau; tệp lấy mã bên thứ ba của 0.12.5 có dòng nguồn + giấy phép + sổ nguồn gốc;
chú thích chữ 0.12.5 hết dấu TẠM. 0 CLI thật, 0 mạng.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.6 (QĐ880): VERSION lên 0.12.6 – đọc VERSION, THAYDOI ở mốc main 0.12.5 (cùng cách test_dongban_0124); câu kiểm giữ
# nguyên; bản 0.12.6 kiểm ở kiemthu/ban0126/test_dongban_0126.py
MOC_0125 = "71dc1dc"
TOMTAT = 'Lệnh /memory, lưu tài liệu vào bộ não'
DONG = ['Trò chuyện AI có lệnh /memory: xem mục lục điều AI đã nhớ trong bộ não của cuộc đang mở, nhóm theo 04 loại sổ, mỗi loại tối đa 20 mục, mục Ưu tiên đứng trước. Chỉ tài khoản Chủ thấy lệnh; lệnh chỉ đọc, không gửi AI.', 'Gõ "lưu vào bộ não" trong tin nhắn: tệp đính kèm được nạp vào kho của thư mục rồi AI chưng cất thành tri thức. Không đính kèm thì dùng tài liệu kho mà câu trả lời liền trước đã đọc. Chỉ tài khoản Chủ; cuộc trò chuyện phải nằm trong 01 thư mục.', 'Tài liệu dài cần nhiều mẻ thì phần mềm hỏi trước khi chạy. Xong có bong bóng báo số mục đã ghi, nút Xem (mở Bộ não › Tự học) và Hoàn tác.', 'Gõ "lưu vào bộ não" lúc AI đang trả lời: câu vào hàng chờ, tới lượt câu đó thì tự chạy.', 'Menu chọn thư mục: tên thư mục dài cắt gọn bằng "…" trong khung, di chuột vào thấy tên đầy đủ.']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0125 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0125)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0125(unittest.TestCase):
    def test_version_0125(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.5")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.5", "0.12.4"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], False)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Bộ não: cây tệp, thư mục, AI tự học")
        self.assertFalse(capnhat.co_nang_dulieu("0.12.4", "0.12.5", ds))   # 0.12.4 → 0.12.5 không nâng dữ liệu

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0125), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này

    def test_nguon_ben_thu_ba(self):   # QĐ471: tệp lấy mã 0.12.5 có dòng nguồn, giấy phép + sổ nguồn gốc ghi phần 0.12.5
        for tep in ("maychu/hethong/mohinh/sotrithuc.py", "maychu/hethong/mohinh/chungcat.py", "maychu/web/giaodien/app.js"):
            self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 838ea70", (GOC / tep).read_text(encoding="utf-8"), tep)
        sn = (GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        for t in ("0.12.5 T125-01", "0.12.5 T125-02"):
            self.assertIn(t, sn)

    def test_chu_0125_het_tam(self):   # QĐ861: 15 mã chữ /memory và "lưu vào bộ não" không còn dấu TẠM, chữ B đã áp
        app = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        for dong in app.splitlines():
            if "['memory'," in dong or "mcTieu:" in dong or "mcRong()" in dong or "mcLoi:" in dong or "QĐ861 LB-" in dong:
                self.assertNotIn("TẠM", dong)
        self.assertEqual(app.count("QĐ861"), 12)   # 10 dòng chữ + dòng mô tả khối LB + dòng cum() mcRong (CDO mục 8)
        self.assertIn("['memory', 'Mục lục bộ não', 'Xem các mục bộ não đang nhớ']", app)
        self.assertNotIn("bộ nhớ của bộ não", app)


if __name__ == "__main__":
    unittest.main()
