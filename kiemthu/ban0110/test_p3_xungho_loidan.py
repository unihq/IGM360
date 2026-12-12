"""Bài kiểm 0.11.0 phần P3 – xưng hô QĐ598 + hàm ghép lời dặn (T30, T23; phiếu dựng PD06–PD12).

PD06 nhãn vai trung tính · PD07 hồ sơ theo người · PD08 khối ẩn xưng hô · PD09 chữ cố định thành mẫu (67 chỗ theo
danh sách chữ có xưng hô của CDO) · PD10 ghép lời dặn · PD11 gắn lời dặn vào 03 đường gọi AI · PD12 lượt kiểm không mang
lời dặn. Dữ liệu tạm, CLI giả (giả `_chay`, `_chay_as`), 0 mạng, 0 ghi `/dulieu` thật.
"""
import contextlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from maychu.dulieu import hoso, ketnoi, khoitao, maso, songuoi
from maychu.hethong import capnhat
from maychu.hethong.mohinh import congai, loidan, luot, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from maychu.hethong.mohinh import nangcli
from kiemthu.ban075.test_y31 import Nen as NenCong

GOC = Path(__file__).resolve().parents[2]
MC = GOC / "maychu"
TU_ANH = __import__("re").compile(r"(?<![\w-])[Aa]nh(?![\w-])")   # như test_y38.py 1204
NODE = shutil.which("node") or (r"C:\Program Files\nodejs\node.exe" if os.name == "nt" else None)
TRA = {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None, "tien_ma": "USD", "hanmuc": {},
       "mohinh_bao": None}


class NenDl(unittest.TestCase):
    """Thư mục dữ liệu tạm + 01 người dùng F01 nối A18 (hồ sơ theo `nguoi_id`)."""
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))
        with luot._KHOA:
            luot._DANG.clear()
            luot._DA_XONG.clear()
        self.a18 = songuoi.tao("Người thử", "nhanvien", "hethong", self.dl)["id"]
        self.ng = maso.tao()
        cn = ketnoi.mo("Baomat", self.dl)
        try:
            cn.execute("INSERT INTO nguoidung (id, ma, ten, vaitro, nguoi_id) VALUES (?, 'thu', 'Người thử', 'chu', ?)",
                       (self.ng, self.a18))
        finally:
            cn.close()

    def sql(self, ten, cau, ts=()):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()


# ---------------- PD06 ----------------
class KiemPD06(NenDl):
    def test_pd06_nhan_vai(self):
        self.assertEqual(trochuyen.VAI_CHU, {"nguoi": "Người dùng", "ai": "Trợ lý"})   # Bổ sung QĐ598 lần 2 (B)
        cau = []
        goi = mock.Mock(side_effect=lambda c, **k: cau.append(c) or {"chu": "Chào bạn", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            kq = trochuyen.gui(None, self.ng, "Câu 01", self.dl)
            trochuyen.gui(kq["hoithoai_id"], self.ng, "Câu 02", self.dl)
        self.assertEqual(cau[0], "Câu 01")
        self.assertIn("Người dùng: Câu 01", cau[1])
        self.assertIn("Trợ lý: Chào bạn", cau[1])
        self.assertIn("\n\nCâu hỏi tiếp:\nCâu 02", cau[1])
        self.assertNotIn("Bạn hỏi tiếp", cau[1])
        self.assertIsNone(TU_ANH.search(cau[1]))   # giữ ý test_y38.py 932


# ---------------- PD07 ----------------
class KiemPD07(NenDl):
    def test_pd07_hoso(self):
        self.assertEqual({k: hoso.doc(self.a18, self.dl)[k] for k in ("goi", "xung")}, {"goi": "bạn", "xung": "tôi"})
        tep = hoso.duong_hoso(self.a18, self.dl)
        self.assertEqual(tep, self.dl / "hoso" / f"{self.a18}.md")
        self.assertFalse(tep.exists())
        hoso.ghi_xungho(self.a18, "Anh", "em", self.dl)
        hoso.ghi_xungho(self.a18, "mày", "tao", self.dl)                       # lần mới nhất thắng
        h = hoso.doc(self.a18, self.dl)
        self.assertEqual((h["goi"], h["xung"]), ("mày", "tao"))
        self.assertTrue(h["luc"])
        self.assertTrue(tep.read_text(encoding="utf-8").startswith("---\ngoi: mày\nxung: tao\nluc: "))
        tep.write_text(tep.read_text(encoding="utf-8") + "Thích báo cáo ngắn.\n", encoding="utf-8")   # phần tự do (PD13)
        hoso.ghi_xungho(self.a18, "bạn", "tôi", self.dl)                       # "gọi tôi là bạn" → về mặc định
        h = hoso.doc(self.a18, self.dl)
        self.assertEqual((h["goi"], h["xung"], h["tudo"]), ("bạn", "tôi", "Thích báo cáo ngắn.\n"))
        self.assertEqual(hoso.cua_nguoidung(self.ng, self.dl)["goi"], "bạn")
        hoso.ghi_xungho(self.a18, "chị", "em", self.dl)
        self.assertEqual(hoso.cua_nguoidung(self.ng, self.dl)["goi"], "chị")   # F01 → A18 → hồ sơ
        self.assertEqual(hoso.cua_nguoidung("khong-co", self.dl)["goi"], "bạn")
        for sai in ("../x", "a/b", "", "a b"):
            with self.assertRaises(ValueError):
                hoso.duong_hoso(sai, self.dl)
        for goi in ("anh ấy nhé", "a1", "", "<b>"):                             # mỗi bên 01–02 tiếng, chỉ chữ cái
            with self.assertRaises(ValueError):
                hoso.ghi_xungho(self.a18, goi, "em", self.dl)
        self.assertEqual(sorted(p.name for p in (self.dl / "hoso").iterdir()), [f"{self.a18}.md"])   # 0 tệp tạm sót
        if os.name != "nt":   # quyền tệp: máy GitHub (Linux) là chuẩn
            self.assertEqual(tep.stat().st_mode & 0o777, 0o600)
            self.assertEqual((self.dl / "hoso").stat().st_mode & 0o777, 0o700)


# ---------------- PD08 ----------------
class KiemPD08(NenDl):
    def tra_loi(self, chu):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            ht = maso.tao()
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, 'x', 'dung', '2026-11-29T10:00:00+07:00', '2026-11-29T10:00:00+07:00')",
                       (ht, self.ng))
            hoi = trochuyen._ghi_tin(cn, ht, "nguoi", "Câu hỏi")["id"]
        finally:
            cn.close()
        tl = trochuyen._tra_loi({"chu": chu, "nhatky_ai_id": None, "nguon": "thu"}, ht, hoi, self.dl, self.ng)
        luu = self.sql("Bot", "SELECT noidung FROM tinnhan WHERE id = ?", (tl["id"],))[0][0]
        return tl, luu

    def test_pd08_khoi_an(self):
        tl, luu = self.tra_loi('Dạ, em chào anh.\n\n<!--IGM360_XUNGHO {"goi": "anh", "xung": "em"}-->')
        self.assertEqual(luu, "Dạ, em chào anh.")                               # bỏ khối trước khi lưu tin
        self.assertEqual(tl["xungho"], {"goi": "anh", "xung": "em"})
        h = hoso.doc(self.a18, self.dl)
        self.assertEqual((h["goi"], h["xung"]), ("anh", "em"))
        for hong in ('<!--IGM360_XUNGHO {"goi": "mày", "xung": -->',                      # JSON hỏng
                     '<!--IGM360_XUNGHO {"goi": "mày", "xung": "tao", "ten": "x"}-->',    # trường lạ
                     '<!--IGM360_XUNGHO {"goi": "mày"}-->',                                # thiếu trường
                     '<!--IGM360_XUNGHO {"goi": "ông chủ lớn", "xung": "tôi"}-->',          # quá 02 tiếng
                     '<!--IGM360_XUNGHO ["mày", "tao"]-->',                                # không phải object
                     '<!--IGM360_XUNGHO {"goi": "mày", "xung": "tao"'):                   # câu bị cắt, thiếu dấu đóng
            tl, luu = self.tra_loi("Trả lời." + hong)
            self.assertEqual(luu, "Trả lời.", hong)
            self.assertNotIn("xungho", tl, hong)
            self.assertEqual(hoso.doc(self.a18, self.dl)["goi"], "anh", hong)            # không ghi
        chu = "Tin không có khối, giữ  khoảng trắng  \n"
        tl, luu = self.tra_loi(chu)
        self.assertEqual(luu, chu)                                                 # không đổi chữ
        self.assertNotIn("xungho", tl)
        self.assertEqual(trochuyen._tach_khoi_xungho("a <!--IGM360_XUNGHO {\"goi\": \"bạn\", \"xung\": \"tôi\"}--> b"),
                         ("a b", {"goi": "bạn", "xung": "tôi"}))                  # khối giữa câu; "gọi tôi là bạn"


# ---------------- PD09 ----------------
# (tệp, chuỗi mẫu) – Danhsach_Xungho_Mau (a) 57, (b) 05, (c) 02, (d) 03 = 67; dòng mã đổi theo bản, chuỗi ghim từng ký tự.
A = [("hethong/antoan.py", "có nâng dữ liệu: {gọi} xác nhận"),
     ("hethong/caidat/thongso.py", "mọi việc chờ {gọi} bấm."),
     ("hethong/capnhat.py", "kho ảnh, {gọi} bấm Kiểm tra lại sau"),
     ("hethong/capnhat.py", "đóng gói xong, {gọi} chờ vài phút"),
     ("hethong/mohinh/dangnhap_goi.py", "{taikhoan:02d}: {{gọi}} thử lại sau ít phút"),       # chuỗi f: ra "{gọi}"
     ("hethong/mohinh/luot.py", "khởi động lại. {Gọi} gửi lại câu hỏi."),
     ("hethong/mohinh/luot.py", "Câu hỏi vẫn ở ô nhập, {gọi} gửi lại sau khi cập nhật xong."),
     ("hethong/mohinh/madaihan.py", '"trong": "{Gọi} dán mã dài hạn vào ô"'),
     ("hethong/mohinh/madaihan.py", '"{{Gọi}} vừa đăng nhập tài khoản đã kết nối'),          # qua .format: ra "{Gọi}"
     ("hethong/mohinh/trochuyen.py", "câu hỏi trước. {Gọi} gửi câu mới"),
     ("hethong/taikhoan/nguoidung.py", "Đã quá thời gian, {gọi} bấm Đổi máy"),
     ("ketnoi/drive.py", "(có thể {gọi} đã gỡ quyền)"),
     ("web/api.py", '"{Gọi} chưa cấp quyền cho IGM360 trên Google."'),
     ("web/api.py", "không còn chạy. {Gọi} mở lại cuộc trò chuyện"),
     ("web/giaodien/app.js", "{Gọi} thử lại khi đã nối"),
     ("web/giaodien/app.js", "(' thông số {gọi} chưa đặt')"),
     ("web/giaodien/app.js", "('{Gọi} đã đặt đủ thông số')"),
     ("web/giaodien/app.js", "(' · {Gọi} đổi')"),
     ("web/giaodien/app.js", "('{Gọi} gõ ngày"),
     ("web/giaodien/app.js", "('{Gọi} nhập đủ 06 số.')"),
     ("web/giaodien/app.js", "mật khẩu của {gọi} là"),
     ("web/giaodien/app.js", "mật khẩu của {gọi} là"),
     ("web/giaodien/app.js", "phần mềm. {Gọi} nhập mật khẩu"),
     ("web/giaodien/app.js", "('{Gọi} nhập đủ 06 số.')"),
     ("web/giaodien/app.js", "chờ {gọi} chọn')"),
     ("web/giaodien/app.js", "{Gọi} không cần bấm gì thêm."),
     ("web/giaodien/app.js", "chờ {gọi} chọn')"),
     ("web/giaodien/app.js", "{Gọi} không cần bấm gì thêm."),
     ("web/giaodien/app.js", "{Gọi} không cần bấm gì thêm."),
     ("web/giaodien/app.js", "('{Gọi} chọn ở hộp đang mở.')"),
     ("web/giaodien/app.js", "{gọi} bấm Nâng công cụ AI"),
     ("web/giaodien/app.js", "Tự nâng tạm dừng: {gọi} đã quay về"),
     ("web/giaodien/app.js", "chỉ cấp khi {gọi} đăng nhập"),
     ("web/giaodien/app.js", "mỗi ngày; {gọi} bấm"),
     ("web/giaodien/app.js", "tự chạy lệnh; {gọi} chỉ đăng nhập"),
     ("web/giaodien/app.js", "gói Claude của {gọi}:"),
     ("web/giaodien/app.js", "Két khóa; {gọi} không cần chép"),
     ("web/giaodien/app.js", "('{Gọi} dán mã dài hạn vào ô')"),
     ("web/giaodien/app.js", "chặn chép. {Gọi} bôi đen"),
     ("web/giaodien/app.js", "Claude của&nbsp;{gọi}."),
     ("web/giaodien/app.js", "Claude của {gọi} để tạo"),
     ("web/giaodien/app.js", "Dùng khi {gọi} đã tạo"),
     ("web/giaodien/app.js", "Claude của {gọi}.'"),
     ("web/giaodien/app.js", "Đang chờ {gọi} xác nhận"),
     ("web/giaodien/app.js", "Dùng khi {gọi} có 02"),
     ("web/giaodien/app.js", "('{Gọi} dán mã trang Claude"),
     ("web/giaodien/app.js", "danh sách mô hình, {gọi} thử lại."),
     ("web/giaodien/app.js", "lần đăng nhập, {gọi} đăng nhập lại"),
     ("web/giaodien/app.js", "('{Gọi} dán mã trang Claude"),
     ("web/giaodien/app.js", "tới khi {gọi} thu hồi"),
     ("web/giaodien/app.js", "('{Gọi} chép tay mã ')"),
     ("web/giaodien/index.html", 'data-xh="{Gọi} muốn hỏi gì?">Bạn muốn hỏi gì?<'),
     ("web/giaodien/index.html", 'data-xh="Nguồn AI {gọi} dùng:'),
     ("web/giaodien/index.html", 'data-xh="Bot báo {gọi} và giao việc'),
     ("web/giaodien/index.html", 'việc nào phải hỏi {gọi}">'),
     ("web/giaodien/index.html", "từ ngày {gọi} chọn"),
     ("web/giaodien/index.html", 'data-xh="Trang tự tải lại khi xong. {Gọi} không cần bấm gì thêm.">')]
B = [("hethong/taikhoan/nguoidung.py", '"Phiên đăng nhập đã hết hạn, bạn đăng nhập lại"'),
     ("web/giaodien/app.js", "hienLoiDn('Bạn nhập tên đăng nhập và mật khẩu.'"),
     ("web/giaodien/app.js", "bao('Bạn nhập đủ 06 số.'"),
     ("web/giaodien/index.html", "Bạn đăng&nbsp;nhập lại để làm tiếp."),
     ("web/giaodien/index.html", "AI làm, bạn duyệt rồi mới ghi sổ")]
C = [("hethong/capnhat.py", 'hoso.ghep_xungho("{gọi} hủy: bản sao Drive quá 10 phút", hoso.cua_nguoidung(nguoi_id, thumuc))'),
     ("web/api.py", 'ly_do=hoso.ghep_xungho("{gọi} bật lại công tắc", _hs(p))')]
D = [("hethong/mohinh/trochuyen.py", 'VAI_CHU = {"nguoi": "Người dùng", "ai": "Trợ lý"}'),
     ("hethong/mohinh/trochuyen.py", 'NOI_HOI_TIEP = "Câu hỏi tiếp:"'),
     ("web/giaodien/app.js", "'đề xuất', 'chờ {gọi}', 'tự áp dụng'")]
XA = "(typeof xh === 'function' ? xh : String)"


def doc(rel):
    return (MC / rel).read_text(encoding="utf-8")


class KiemPD09(NenDl):
    def test_pd09_mau_xungho(self):
        self.assertEqual((len(A), len(B), len(C), len(D)), (57, 5, 2, 3))
        self.assertEqual(len(A) + len(B) + len(C) + len(D), 67)
        for nhom, ds in (("a", A), ("b", B), ("c", C), ("d", D)):
            for (rel, chu), n in Counter(ds).items():
                self.assertEqual(doc(rel).count(chu), n, f"({nhom}) {rel}: {chu}")
        for rel, chu in A:
            self.assertTrue(hoso.co_mau(chu.replace("{{", "{").replace("}}", "}")), chu)   # (a) có mẫu
        for rel, chu in B:
            self.assertFalse(hoso.co_mau(chu), chu)                                     # (b) giữ "bạn"
        html = doc("web/giaodien/index.html")
        s01 = html[html.index('<section id="s01"'):html.index("</section>", html.index('<section id="s01"'))]
        self.assertFalse(hoso.co_mau(s01))                                              # (b) trang đăng nhập 0 mẫu
        # index.html: mẫu chỉ nằm ở thuộc tính data-xh (06 phần tử), chữ hiện sẵn là bản mặc định "bạn"
        self.assertEqual(len(re.findall(r'data-xh="[^"]*\{[Gg]ọi\}[^"]*"', html)), 6)
        self.assertFalse(hoso.co_mau(re.sub(r'data-xh="[^"]*"', "", html)))
        # app.js: mọi dòng mã có mẫu đều thay TẠI CHỖ (dạng an toàn), trừ chú thích, cụm CUM, mảng iDong (bọc ở chỗ dùng)
        for d in doc("web/giaodien/app.js").splitlines():
            if hoso.co_mau(d) and not d.lstrip().startswith("//") and "'chờ {gọi}', " not in d \
                    and not re.match(r"\s*\['[\w-]+', '", d) and "xh = t =>" not in d \
                    and not re.match(r"\s*(baoTat|hopTatThan): \"", d):   # CHU_2LOP: bọc ở chỗ dùng
                self.assertIn(XA, d, d)
        self.assertIn("+ cum(" + XA + "(c)).replace(CHU_Z15.lenh,", doc("web/giaodien/app.js"))
        for k in ("baoTat", "hopTatThan"):
            self.assertIn("cum(" + XA + "(C." + k + "))", doc("web/giaodien/app.js"))
        # máy chủ: KHÔNG còn lớp thay mẫu ở cả router (bỏ cách thay diện rộng)
        api_py = doc("web/api.py")
        for cam in ("route_class", "fastapi.routing", "_DuongXungho"):
            self.assertNotIn(cam, api_py)
        # ghép theo hồ sơ
        mau = "{Gọi} có muốn chạy quy trình làm việc chuẩn cho dự án này không? {Xưng} chờ {gọi} chọn."
        self.assertEqual(hoso.ghep_xungho(mau, {"goi": "anh", "xung": "em"}),
                         "Anh có muốn chạy quy trình làm việc chuẩn cho dự án này không? Em chờ anh chọn.")
        self.assertEqual(hoso.ghep_xungho(mau), "Bạn có muốn chạy quy trình làm việc chuẩn cho dự án này không? Tôi chờ bạn chọn.")
        self.assertEqual(hoso.ghep_xungho("Không đại từ."), "Không đại từ.")

    def test_pd09_ham_tra_cau_da_ghep(self):
        """Hàm máy chủ trả chữ cố định: nhận hồ sơ (mặc định "bạn") và trả câu ĐÃ ghép – bài gọi thẳng hàm nhận câu thường."""
        from maychu.hethong.mohinh import dangnhap_goi, madaihan
        anh = {"goi": "anh", "xung": "em"}
        self.assertEqual(madaihan.chu_loi_dan(""), "Bạn dán mã dài hạn vào ô")
        self.assertEqual(madaihan.chu_loi_dan("", anh), "Anh dán mã dài hạn vào ô")
        self.assertEqual(hoso.ghep_xungho(madaihan.CHU_DAN["trung_dang_nhap_lai"].format(tk=1))[:21], "Bạn vừa đăng nhập tài")
        with mock.patch.object(dangnhap_goi, "_kiem"), mock.patch.object(dangnhap_goi, "trang_thai", return_value={"da_noi": True}), \
                mock.patch.object(dangnhap_goi, "_dang_xuat", return_value=False):
            self.assertEqual(dangnhap_goi.go("chatgpt", 1, self.dl)["loi"], "Chưa đăng xuất được tài khoản 01: bạn thử lại sau ít phút")
            self.assertEqual(dangnhap_goi.go("chatgpt", 1, self.dl, xungho=anh)["loi"],
                             "Chưa đăng xuất được tài khoản 01: anh thử lại sau ít phút")
        from maychu.hethong.caidat import thongso
        khi = {x["ten"]: x["khi_trong"] for x in thongso.doc_het(self.dl, xungho=anh)["thongso"]}
        self.assertEqual(khi["nguong_tien_ai_tuapdung"], "GĐ 1: AI chỉ đề xuất, mọi việc chờ anh bấm.")
        khi = {x["ten"]: x["khi_trong"] for x in thongso.doc_het(self.dl)["thongso"]}
        self.assertEqual(khi["nguong_tien_ai_tuapdung"], "GĐ 1: AI chỉ đề xuất, mọi việc chờ bạn bấm.")

    def test_pd09_f04_thay_luc_ghi(self):
        """(c): chữ F04 thay theo xưng hô của người bấm LÚC GHI – dòng đã ghi không còn mẫu."""
        hoso.ghi_xungho(self.a18, "anh", "em", self.dl)
        with mock.patch.dict(capnhat._SAO, {"buoc": "qua_gio"}), mock.patch("maychu.hethong.tiendo.huy"):
            self.assertEqual(capnhat.tiep_tuc(self.ng, False, self.dl), {"ok": True, "huy": True})
        ly = self.sql("Nhatky", "SELECT lydo_chan FROM nhatky_thaotac WHERE congcu = 'capnhat' AND lenhcon = 'capnhat_ngay'")
        self.assertEqual(ly[-1][0], "anh hủy: bản sao Drive quá 10 phút")
        self.assertFalse(hoso.co_mau(ly[-1][0]))

    def api(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "phien_id": "p1", "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def test_pd09_may_chu_ghep_tai_cho(self):
        """Câu cố định máy chủ ghép ĐÚNG tại chỗ sinh câu theo hồ sơ người gọi; chưa có hồ sơ → "Bạn"."""
        c = self.api()
        r = c.get("/api/trochuyen/luot/khong-co/sukien")
        self.assertEqual((r.status_code, r.json()["detail"]),
                         (404, "Câu trả lời này đã xong hoặc không còn chạy. Bạn mở lại cuộc trò chuyện để xem"))
        hoso.ghi_xungho(self.a18, "anh", "em", self.dl)
        r = c.get("/api/trochuyen/luot/khong-co/sukien")
        self.assertEqual(r.json()["detail"], "Câu trả lời này đã xong hoặc không còn chạy. Anh mở lại cuộc trò chuyện để xem")
        with mock.patch.object(capnhat, "dang_cho", return_value=True):
            r = c.post("/api/trochuyen", json={"noidung": "Câu"}, headers={"X-IGM360": "1"})
        self.assertEqual(r.status_code, 409)
        self.assertIn("Câu hỏi vẫn ở ô nhập, anh gửi lại sau khi cập nhật xong.", r.json()["detail"])
        toi = c.get("/api/toi").json()
        self.assertEqual((toi["goi"], toi["xung"]), ("anh", "em"))                  # giao diện lấy xưng hô cho xh()

    def test_pd09_noi_dung_giu_nguyen_van(self):
        """(a) Nội dung tin người dùng, tin AI, tên cuộc có chữ "{gọi}" → API trả NGUYÊN VĂN (không qua ghép);
        (b) thân tệp quy tắc chứa "{Gọi}" đi nguyên văn vào lời dặn (màn 27 hiện thân tệp là việc P7 – PD24)."""
        hoso.ghi_xungho(self.a18, "anh", "em", self.dl)
        c = self.api()
        hoi, dap = "Thử {gọi} và {Gọi} giúp tôi", "Mẫu {Gọi} / {gọi} là chữ trong tệp."
        with mock.patch.object(congai, "goi", return_value={"chu": dap, "nhatky_ai_id": None, "nguon": "thu"}):
            r = c.post("/api/trochuyen", json={"noidung": hoi}, headers={"X-IGM360": "1"}).json()
        self.assertEqual((r["hoi"]["noidung"], r["tra_loi"]["noidung"]), (hoi, dap))
        ht = c.get("/api/trochuyen/" + r["hoithoai_id"]).json()
        self.assertEqual([t["noidung"] for t in ht["tinnhan"]], [hoi, dap])
        self.assertEqual(ht["tieude"], hoi)
        self.assertEqual(c.get("/api/trochuyen").json()["hoithoai"][0]["tieude"], hoi)
        than = "# Bộ quy tắc\nViết mẫu {Gọi} có muốn… thì giữ nguyên chữ {gọi}."
        with mock.patch.object(loidan, "nap_quytac", return_value=than), \
                mock.patch.object(loidan, "nap_hoso", return_value=""):   # P4 (PD13): lớp (2) hồ sơ có chữ – bài này chỉ xét lớp (1)
            self.assertEqual(loidan.ghep("trochuyen", self.a18, self.dl)["codinh"], than + "\n\n" + loidan.CHU_DAN_TC)   # QĐ711 PD111: + K19 sau lõi; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)

    @unittest.skipUnless(NODE and Path(NODE).exists(), "chưa có node")
    def test_pd09_giaodien_xh(self):
        """xh() thay mẫu trong chữ cố định; datXh() chỉ thay phần tử có data-xh; tin AI / tin người dùng có "{gọi}" giữ nguyên."""
        from kiemthu.ban087 import test_n0_giaodien as n0g
        js = doc("web/giaodien/app.js")
        chu = js[js.index("const esc = "):js.index("const cau = ")] + js[js.index("const cau = "):js.index("\n", js.index("const cau = ")) + 1]
        luot = js[js.index("// <LUOT>"):js.index("// </LUOT>")]
        tin = js[js.index("function tinHtml(x) {"):js.index("function veTin(ds, giu)")]
        dat = js[js.index("function datXh(o)"):js.index("\n", js.index("  document.querySelectorAll('[data-xh]')")) + 1]
        ma = n0g.GIA_DOM + chu + dat + luot + tin + r"""
const kq = [xh('{Gọi} muốn hỏi gì?'), xh('chờ {gọi} chọn'), xh('Không đại từ'), xh(null), cum(xh('đang chờ {gọi} chọn'))];
const co = {textContent: 'Bạn muốn hỏi gì?', getAttribute: a => a === 'data-xh' ? '{Gọi} muốn hỏi gì?' : null};
const khong = {textContent: 'Chữ {gọi} của phần tử thường'};
document.querySelectorAll = q => q === '[data-xh]' ? [co] : [khong];
datXh({goi: 'anh', xung: 'em'});
kq.push(co.textContent, khong.textContent, xh('{Gọi} muốn hỏi gì? {Xưng} chờ {gọi}, {xưng} ghi.'), cum(xh('đang chờ {gọi} chọn')), cum('nội dung chờ {gọi} giữ'));
kq.push(tinHtml({vai: 'nguoi', noidung: 'Hỏi {gọi} nhé'}), tinHtml({vai: 'hethong', noidung: 'Tin {Gọi}', phu: {loai: 'luot_cat'}}));
LUOT.chu = 'AI viết {gọi} và {Gọi}<!--IGM360_XUNGHO {"goi": "anh", "xung": "em"}-->'; veChay(); kq.push(noi.innerHTML);
console.log(JSON.stringify(kq));
"""
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "xh.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        kq = json.loads(r.stdout)
        self.assertEqual(kq[:9], ["Bạn muốn hỏi gì?", "chờ bạn chọn", "Không đại từ", "", "đang chờ&nbsp;bạn chọn",
                                  "Anh muốn hỏi gì?", "Chữ {gọi} của phần tử thường", "Anh muốn hỏi gì? Em chờ anh, em ghi.",
                                  "đang chờ&nbsp;anh chọn"])
        self.assertEqual(kq[9], "nội dung chờ {gọi} giữ")                     # cum() không thay mẫu trong chữ đưa vào
        self.assertIn("Hỏi {gọi} nhé", kq[10])                                # tin người dùng: không thay
        self.assertIn("Tin {Gọi}", kq[11])                                    # tin hệ thống lưu sẵn: không thay
        self.assertIn("AI viết {gọi} và {Gọi}", kq[12])                       # chữ AI đang chạy dần: không thay
        self.assertNotIn("IGM360_XUNGHO", kq[12])                             # khối ẩn không hiện
        for chu in ("if (typeof datXh === 'function') datXh(toi);",
                    "if (tl && tl.xungho && typeof datXh === 'function') datXh(tl.xungho);", "cum(boKhoiAn(LUOT.chu))"):
            self.assertIn(chu, js, chu)
        for cam in ("xhNut", "XH_GOC", "xhNut(document.body)"):                 # bỏ cách quét mọi nút chữ
            self.assertNotIn(cam, js)


# ---------------- PD10 ----------------
class KiemPD10(unittest.TestCase):
    def test_pd10_ghep(self):
        with tempfile.TemporaryDirectory() as t:
            dl = Path(t)
            gio = [datetime(2026, 11, 29, 10, 5, tzinfo=timezone(timedelta(hours=7)))]
            with mock.patch.object(loidan.muigio, "bay_chon", side_effect=lambda *a, **k: gio[0]):
                mac = loidan.ghep("trochuyen", None, dl)
                self.assertEqual((mac["codinh"], mac["mac_dinh"]), (loidan.CHU_DAN_TC, True))   # chưa có bộ quy tắc chung: phần cố định mặc định – QĐ711 PD111: + K19; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
                self.assertEqual(mac["dong"], "Ngày giờ hiện tại: Chủ Nhật, 29/11/2026 10:05 (UTC+07:00)")   # T7-03 QĐ636: + thứ như mã gốc (múi cố định không tên)
                with mock.patch.object(loidan, "nap_quytac", return_value="# Quy tắc\nPhần 1"), \
                        mock.patch.object(loidan, "nap_hoso", return_value="Hồ sơ: gọi «anh»"), \
                        mock.patch.object(loidan, "nap_rieng", return_value="Lời dặn riêng"):
                    a = loidan.ghep("trochuyen", "n1", dl)
                    gio[0] = gio[0] + timedelta(minutes=7)
                    b = loidan.ghep("trochuyen", "n1", dl)
            self.assertEqual(a["codinh"], "# Quy tắc\nPhần 1\n\n" + loidan.CHU_DAN_TC + "\n\nHồ sơ: gọi «anh»\n\nLời dặn riêng")   # (1) → (2) → (4); QĐ711 PD111: + K19 trong (1) sau lõi; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
            self.assertEqual(a["codinh"].encode("utf-8"), b["codinh"].encode("utf-8"))   # giống từng byte giữa 02 lượt
            self.assertNotEqual(a["dong"], b["dong"])                                     # đổi giờ chỉ đổi `dong`
            self.assertNotIn(a["dong"], a["codinh"])
            self.assertFalse(a["mac_dinh"])
            self.assertFalse([x for x in dir(loidan) if "bonao" in x.lower()])          # không có lớp "Bộ não của cuộc" (R5)

    def test_pd10_ngay_gio_theo_mui_chon(self):
        """CPO P3-NHAN: giờ và nhãn UTC của dòng ngày giờ lấy theo múi đang chọn ở Cài đặt (thông số `muigio`, QĐ636)."""
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        from maychu.dulieu import khoitao as kt, muigio
        from maychu.hethong.caidat import thongso
        khuon = re.compile(r"Ngày giờ hiện tại: (?:Thứ (?:Hai|Ba|Tư|Năm|Sáu|Bảy)|Chủ Nhật), (\d\d/\d\d/\d{4} \d\d:\d\d) \((?:[A-Za-z_]+/[A-Za-z_/+-]+, )?(UTC[+-]\d\d:\d\d)\)")   # T7-03 QĐ636: + thứ, tên múi như mã gốc
        with tempfile.TemporaryDirectory() as t:
            dl = Path(t)
            kt.tao_het(dl)
            muigio.xoa_dem()
            self.addCleanup(muigio.xoa_dem)
            m = khuon.fullmatch(loidan.dong_ngay_gio(dl))                               # múi mặc định
            self.assertEqual(m.group(2), "UTC+07:00")
            try:
                tokyo = ZoneInfo("Asia/Tokyo")
            except ZoneInfoNotFoundError:   # Windows chưa cài cơ sở múi giờ: giả múi chọn; ảnh Linux (máy GitHub) chạy thật
                tokyo = None
            if tokyo is not None:
                self.assertNotIn("loi", thongso.doi_muigio(muigio.TEN, "Asia/Tokyo", "hethong", dl))
                chon = contextlib.nullcontext()   # đọc thật múi đã ghi ở P01
            else:
                tokyo = timezone(timedelta(hours=9))
                chon = mock.patch.object(muigio, "chon", return_value=tokyo)
            with chon:
                truoc = datetime.now(tokyo).strftime("%d/%m/%Y %H:%M")
                m = khuon.fullmatch(loidan.dong_ngay_gio(dl))
                sau = datetime.now(tokyo).strftime("%d/%m/%Y %H:%M")
            self.assertEqual(m.group(2), "UTC+09:00")                                   # nhãn đổi theo múi chọn
            self.assertIn(m.group(1), (truoc, sau))                                      # giờ đổi theo múi chọn


# ---------------- PD11, PD12 ----------------
class NenGoi(NenCong):
    def setUp(self):
        self.enterContext(mock.patch.object(nangcli, "ban_trong_goi", return_value=None))   # SUA-MOC-AI (CPO cách A): móc GOI_AI_THAT – không chạy `claude --version` thật (nangcli.ban_trong_goi gọi tên trần); đặt trước mọi lần dm.danh_sach
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_CLAUDE": str(self.g / "claude"), "IGM360_LICH": "tat"}))
        self.dl = self.g / "dulieu"
        self.lenh, self.vao, self.tep = [], [], []
        self.enterContext(mock.patch.object(loidan, "nap_quytac", return_value="# Bộ quy tắc chung\n## Phần 1. Vai"))

    def chay(self, lenh, env, vao=None, giay=None):
        self.lenh.append(lenh)
        self.vao.append(vao)
        if congai.CO_LOIDAN_CLAUDE in lenh:
            p = Path(lenh[lenh.index(congai.CO_LOIDAN_CLAUDE) + 1])
            self.tep.append((p, p.exists() and p.read_text(encoding="utf-8"), p.exists() and p.stat().st_mode & 0o777))
        if "exec" in lenh:
            dong = [{"type": "item.completed", "item": {"type": "agent_message", "text": "ok"}},
                    {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}]
        else:
            dong = [{"type": "result", "subtype": "success", "result": "ok", "usage": {"input_tokens": 1, "output_tokens": 1}}]
        return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x) for x in dong), "")


class KiemPD11(NenGoi):
    def test_pd11_ba_duong(self):
        c1 = self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        ma = maso.tao()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            self.assertEqual(congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=ma)["chu"], "ok")
        l, vao = self.lenh[-1], self.vao[-1]
        tep, noidung, quyen = self.tep[-1]
        self.assertEqual(tep, self.dl / "tam_luot" / "_loidan" / f"{ma}.md")           # cạnh thư mục lượt (CDA-S4)
        self.assertNotIn(self.dl / "tam_luot" / ma, tep.parents)                          # không nằm trong thư mục lượt
        self.assertEqual(noidung, "# Bộ quy tắc chung\n## Phần 1. Vai\n\n" + loidan.CHU_DAN_TC)   # nội dung = codinh; QĐ711 PD111: + K19; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
        if os.name != "nt":
            self.assertEqual(quyen, 0o600)
        self.assertTrue(vao.startswith("Ngày giờ hiện tại: ") and vao.endswith("\n\nCâu hỏi"))   # ngày giờ đi riêng ở đầu tin
        self.assertNotIn("Bộ quy tắc chung", vao)
        self.assertFalse(tep.exists())                                                    # xóa ngay sau lượt
        self.assertEqual(l.count(congai.CO_LOIDAN_CLAUDE), 1)
        # dọn tệp sót quá 03 ngày; tệp bị giữ (Windows) → bỏ qua, không lỗi (G03)
        goc = loidan.thumuc_loidan(self.dl)
        goc.mkdir(parents=True, exist_ok=True)
        cu, moi = goc / "cu.md", goc / "moi.md"
        for p in (cu, moi):
            p.write_text("x", encoding="utf-8")
        bay = time.time()
        os.utime(cu, (bay - 72 * 3600 - 60, bay - 72 * 3600 - 60))
        os.utime(moi, (bay - 71 * 3600, bay - 71 * 3600))
        with mock.patch.object(Path, "unlink", side_effect=PermissionError(32, "đang bị giữ")):
            self.assertEqual(loidan.don_tam_luot(self.dl, bay), 0)
        self.assertTrue(cu.exists())
        self.assertEqual(loidan.don_tam_luot(self.dl, bay), 1)
        self.assertEqual((cu.exists(), moi.exists()), (False, True))
        self.assertIsNone(congai._LOIDAN.get())                                           # trả lại như cũ sau lượt gọi

    def test_pd11_codex_exec_va_app_server(self):
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu hỏi", loai_viec="trochuyen")
        vao = self.vao[-1]
        self.assertTrue(vao.startswith("# Bộ quy tắc chung\n## Phần 1. Vai\n\n" + loidan.CHU_DAN_TC + "\n\nNgày giờ hiện tại: "), vao)   # mở đầu bằng codinh; QĐ711 PD111: + K19; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
        self.assertTrue(vao.endswith("\n\nCâu hỏi"))
        self.assertNotIn(congai.CO_LOIDAN_CLAUDE, self.lenh[-1])
        cau = []
        as_tra = {"chu": ["ok"], "loi": None, "hanmuc": {"x": 1}, "vao": 1, "ra": 1, "mohinh_bao": "gpt"}
        tok = congai._NGHE.set(congai.Nghe())
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=lambda l, e, c, *a, **k: cau.append(c) or dict(as_tra)):
                self.assertEqual(congai.goi("Câu hỏi", loai_viec="trochuyen")["chu"], "ok")
        finally:
            congai._NGHE.reset(tok)
        self.assertTrue(cau[-1].startswith("# Bộ quy tắc chung\n## Phần 1. Vai\n\n" + loidan.CHU_DAN_TC + "\n\nNgày giờ hiện tại: "))   # QĐ711 PD111: + K19; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
        self.assertTrue(cau[-1].endswith("\n\nCâu hỏi"))


class KiemPD12(NenGoi):
    def test_pd12_luot_kiem(self):
        c1 = self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("x", chi_nguon_id=c1)                                            # Gọi thử
            self.assertNotIn(congai.CO_LOIDAN_CLAUDE, self.lenh[-1])
            self.assertEqual(self.vao[-1], "x")                                           # câu gửi nguyên văn
            tok = congai._LOIDAN.set({"codinh": "LD", "dong": "GIO", "tep": self.dl / "tam_luot" / "_loidan" / "k.md"})
            try:
                congai._goi_claude(1, "x", None, cli="claude-ban-moi")                   # kiểm bản CLI mới
                self.assertNotIn(congai.CO_LOIDAN_CLAUDE, self.lenh[-1])
                self.assertEqual(self.vao[-1], "x")
                congai._goi_chatgpt(1, "x", None, cli="codex-ban-moi")
                self.assertEqual(self.vao[-1], "x")
                cau = []
                with mock.patch.object(congai, "_chay_as", side_effect=lambda l, e, c, *a, **k: cau.append(c) or
                                       {"chu": ["ok"], "loi": None, "hanmuc": {}, "vao": 0, "ra": 0, "mohinh_bao": None}):
                    congai.kiem_app_server(1, "x", "codex-ban-moi")
                self.assertEqual(cau, ["x"])
            finally:
                congai._LOIDAN.reset(tok)
        self.assertFalse((self.dl / "tam_luot" / "_loidan").exists())                    # lượt kiểm 0 tệp lời dặn


if __name__ == "__main__":
    unittest.main()
