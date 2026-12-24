"""Bài kiểm 0.12.4 – đóng bản (QĐ853 "Có gì mới" anh duyệt nguyên văn; QĐ854 chữ TẠM duyệt theo cột CDO): VERSION 0.12.4 + mục
THAYDOI (Tóm tắt + 08 dòng). "Nâng dữ liệu: có": lần khởi động đầu thêm giá trị `sotrithuc` vào danh sách thông số nguồn sự
việc (dsmorong.bo_sung – 0 bảng, 0 cột), lược đồ giữ bản 5. Tóm tắt dưới 50 ký tự; cụm từ giữ liền (U+00A0); mục 0.12.3 đọc được
ngay sau; tệp lấy mã bên thứ ba có dòng nguồn + giấy phép + sổ nguồn gốc ghi phần 0.12.4; chú thích chữ 0.12.4 hết dấu TẠM.
0 CLI thật, 0 mạng.
"""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from kiemthu.luocdo_moc import phienban_luocdo
from maychu.hethong import capnhat

GOC = Path(__file__).resolve().parents[2]
# 0.12.5 (QĐ862): VERSION lên 0.12.5 – đọc VERSION, THAYDOI ở mốc main 0.12.4 (cùng cách test_dongban_0123); câu kiểm giữ
# nguyên; bản 0.12.5 kiểm ở kiemthu/ban0125/test_dongban_0125.py
MOC_0124 = "9070d03"
TOMTAT = 'Bộ não: cây tệp, thư mục, AI tự học'
DONG = [
    'Mục "Bộ não" mới trên thanh trái, ngay sau Trò chuyện AI, có 02 thẻ Tệp tin và Tự học.',
    'Tệp tin: cây tệp của bộ não – tạo tệp, tạo thư mục con, ghim, luôn mở sẵn, tải thư mục, đổi tên, xóa (hoàn tác được); tìm theo Tên hoặc Nội dung.',
    'Sổ tri thức: xem từng mục AI đã học; sửa, gỡ (ghi lý do nếu muốn), Ưu tiên tối đa 03 mục để AI luôn đọc trước, Khóa / Mở khóa; mọi thao tác hoàn tác được.',
    'AI tự học từ trò chuyện: khi nhắn lại sau lúc nghỉ, khi trò chuyện liền thì 02 giờ 01 lần, khi nhờ ghi nhớ thì học ngay. Không gửi tin vào khung trò chuyện.',
    'Trang Tự học: 04 số, các lần ghi sổ gần đây, nhật ký học, nút Hoàn tác lần học gần nhất (chỉ Chủ). Sự việc học hỏng 03 lần thì có chuông và khối báo với nút Nhờ AI xử lý, Học lại.',
    'Thư mục trò chuyện: menu ⋯ thêm Đổi icon (28 icon) và Xóa thư mục – các cuộc trò chuyện ra ngoài thư mục, tài liệu kho của thư mục được gỡ.',
    'Khung thư mục 03 thẻ Hướng dẫn · Đã học · Tài liệu: hướng dẫn riêng ghép vào mọi lượt; ghim tài liệu để AI đọc trước; thêm tài liệu từ máy, từ Bộ não hoặc dán link.',
    'Khi trả lời, AI tự mở tệp trong bộ não khi cần. Thay tài liệu bằng bản mới thì mục tri thức dựa vào bản cũ được học lại: giữ, sửa hoặc hết hiệu lực.']


def doc_moc(tc, tep):
    r = subprocess.run(["git", "show", MOC_0124 + ":" + tep], cwd=GOC, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        tc.skipTest("máy chạy không có commit mốc " + MOC_0124)
    return r.stdout


@unittest.skipUnless(shutil.which("git"), "máy không có git")
class DongBan0124(unittest.TestCase):
    def test_version_0124(self):
        self.assertEqual(doc_moc(self, "VERSION").strip(), "0.12.4")

    def test_thaydoi_khop_version(self):
        ds = capnhat.phan_tich_thaydoi(doc_moc(self, "THAYDOI.md"))
        self.assertEqual([m["ban"] for m in ds[:2]], ["0.12.4", "0.12.3"])   # mục mới nhất đứng đầu
        muc = ds[0]
        self.assertIs(muc["nang_dulieu"], True)
        self.assertEqual(muc["tomtat"].replace("\u00a0", " "), TOMTAT)
        self.assertLess(len(muc["tomtat"]), 50)
        self.assertEqual([d.replace("\u00a0", " ") for d in muc["dong"]], DONG)
        self.assertTrue(all("\u00a0" in d for d in muc["dong"]))   # cụm từ giữ liền
        self.assertEqual(ds[1]["tomtat"].replace("\u00a0", " "), "Nền bộ não: sổ tri thức, sổ sự việc")
        self.assertTrue(capnhat.co_nang_dulieu("0.12.3", "0.12.4", ds))   # 0.12.3 → 0.12.4 nâng dữ liệu (sao lưu trước)

    def test_luoc_do_giu_ban_5(self):
        self.assertEqual(phienban_luocdo(self, MOC_0124), 5)   # QĐ905: bản hiện hành lên lược đồ 6 – đọc số ở mốc đóng bản này

    def test_nguon_ben_thu_ba(self):   # QĐ471: tệp lấy mã có dòng nguồn, giấy phép + sổ nguồn gốc ghi phần 0.12.4
        for tep in ("maychu/dulieu/caytep.py", "maychu/hethong/mohinh/bonao_tep.py", "maychu/hethong/mohinh/khungthumuc.py",
                    "maychu/hethong/mohinh/hoc.py", "maychu/web/giaodien/app.js"):
            self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 838ea70", (GOC / tep).read_text(encoding="utf-8"), tep)
        gp = (GOC / "tailieu" / "Giayphep_Benthuba.md").read_text(encoding="utf-8")
        self.assertIn("commit 838ea70c (0.12.4 T124-09", gp)
        sn = (GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        for t in ("0.12.4 T124-09", "0.12.4 T124-10", "0.12.4 T124-12", "0.12.4 T124-11"):
            self.assertIn(t, sn)

    def test_chu_0124_het_tam(self):   # QĐ854: chú thích chữ màn 0.12.4 (mã danh sách CDO) không còn dấu TẠM
        app = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        for cu in ("// T1-01 TẠM", "// T1-02…T1-06 TẠM", "// T1-18…T1-25 TẠM", "// T7-03 TẠM", "// T7-08 TẠM", "T1-28 TẠM",
                   "// T8-01…T8-04 TẠM", "// T8-20 TẠM", "// T8-30 TẠM", "TẠM CTO", "TẠM T8-28", "chữ TẠM T9-01", "// T9-09 TẠM"):
            self.assertNotIn(cu, app)
        self.assertEqual(app.count("QĐ854"), 58)   # 57 dòng chú thích (dòng T7-08 có 02 chỗ)
        # dấu "TAM" không dấu ở khối T6 / T9: T6-04, T9-11 đã chốt (QĐ855); chỉ còn câu lỗi
        # hướng dẫn ngoài danh sách (CTO HOI-T12412 (4))
        con = sorted(set(re.findall(r"// TAM (T[69]-\d\d[ab]?|\(CTO HOI-T12412)", app)))
        self.assertEqual(con, ["(CTO HOI-T12412"])
        tb = (GOC / "maychu" / "hethong" / "giamsat" / "thongbao.py").read_text(encoding="utf-8")
        self.assertNotIn("TẠM T8-27", tb)
        self.assertEqual(tb.count("QĐ854"), 3)


if __name__ == "__main__":
    unittest.main()
