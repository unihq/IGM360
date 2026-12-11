"""Bài kiểm 0.12.1a T121a-06 – kho: kiểm Drive → nạp → đẩy Drive → bóc → `sources/` → commit `kho:` → chỉ mục
(QĐ812, QĐ813, QĐ506, QĐ810; CDA phiếu 24 K4, K5, K7, K8, mục 6.7.7 S1–S8).

Drive giả (thay `drive.day_tep_kho`), 0 mạng, 0 CLI AI. Đường gọi thật qua TestClient.
"""
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from kiemthu.ban0110.khung_p7 import NenP7
from kiemthu.ban0110.test_p6_thumuc_luot import DOCX, docx_mau, pdf_mau, xlsx_mau
from maychu.dulieu import bonao, chimuc, ketnoi, kho, maso
from maychu.ketnoi import drive

H = {"X-IGM360": "1"}


class DriveGia:
    def __init__(self, loi=0):
        self.loi, self.goi, self.khoa = loi, [], threading.Lock()

    def __call__(self, tep, ten, h15, thumuc=None, client=None):
        with self.khoa:
            self.goi.append((Path(tep).stat().st_size, ten, h15))
            if self.loi:
                self.loi -= 1
                raise OSError("mạng giả lỗi")
            return f"drive-{len(self.goi)}"


class NenKho(NenP7):
    def setUp(self):
        super().setUp()
        self.can_git()
        self.h15 = self.project()
        self.gia = DriveGia()
        self.bat = self.enterContext(mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=True))
        self.noi = self.enterContext(mock.patch.object(drive, "dang_noi", return_value=True))
        self.enterContext(mock.patch.object(drive, "day_tep_kho", side_effect=lambda *a, **k: self.gia(*a, **k)))
        self.c = self.khach("chu")

    def project(self, nguoi=None):
        h15 = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai) VALUES (?, 'P', ?, 'dung')", (h15, nguoi or self.ng))
        finally:
            cn.close()
        return h15

    def nap(self, ten, than: bytes, h15=None):
        r = self.c.post(f"/api/nhomtc/{h15 or self.h15}/kho", content=than, headers={**H, "x-ten-tep": quote(ten)})
        kho.cho_nen(30)
        return r

    def sql(self, ten, cau, *ts):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def h16(self):
        return self.sql("Bot", "SELECT id, nhom_id, boc_trangthai, filegoc_id, duongdan, boc_ghichu, mota FROM tailieu_gan"
                               " WHERE loai = 'kho' ORDER BY rowid")

    def tep_tam(self):
        p = self.dl / kho.THUMUC_TAM
        return sorted(x.name for x in p.iterdir()) if p.is_dir() else []

    def md(self):
        p = self.dl / "bonao" / "chung" / "sources"
        return sorted(x.relative_to(p).as_posix() for x in p.rglob("*.md")) if p.is_dir() else []

    def commit_kho(self):
        return [d for d in self.git("-C", "chung", "log", "--format=%s").splitlines() if d.startswith("kho:")]

    def pdf(self):
        return pdf_mau(["Doanh thu thang mot", None, "Chi phi van chuyen"])


class KiemTuChoi(NenKho):
    def kiem_0_dau_vet(self):
        self.assertEqual((self.h16(), self.sql("Hotho", "SELECT id FROM filegoc"), self.tep_tam(), self.md()), ([], [], [], []))
        self.assertEqual(self.gia.goi, [])

    def test_drive_chua_noi_chu(self):
        self.noi.return_value = False
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"ma": "can_drive", "chu": kho.CHU["can_drive_chu"]}))
        self.kiem_0_dau_vet()
        self.assertTrue(any(x[1] == "nap" and "can_drive" in x[2] for x in self.f04("kho")))

    def test_cong_tac_tat_nguoi_khac(self):
        self.bat.return_value = False
        self.c = self.khach("nhanvien")
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((r.status_code, r.json()["detail"]["chu"]), (409, kho.CHU["can_drive_khac"]))
        self.kiem_0_dau_vet()

    def test_project_nguoi_khac_404(self):
        r = self.nap("BaoCao.pdf", self.pdf(), h15=self.project(nguoi=maso.tao()))
        self.assertEqual(r.status_code, 404)
        r = self.nap("BaoCao.pdf", self.pdf(), h15="KHONGCO")
        self.assertEqual(r.status_code, 404)
        self.kiem_0_dau_vet()

    def test_sai_loai(self):
        r = self.nap("anh.png", b"\x89PNG")
        self.assertEqual((r.status_code, r.json()["detail"]), (415, {"ma": "sai_loai", "chu": "anh.png: kho chỉ nhận PDF, Word, Excel."}))   # CDO 151 mục 6 (duyệt QĐ816)
        self.kiem_0_dau_vet()

    def test_o_trong_duoi_5gb(self):
        with mock.patch.object(kho, "_o_trong", return_value=kho.TRAN_TEP + kho.O_TRONG_TOITHIEU - 1):
            r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((r.status_code, r.json()["detail"]), (507, {"ma": "o_day", "chu": "Ổ trống máy chủ không đủ để nhận BaoCao.pdf (luôn giữ 5\u00a0GB trống). Dọn bớt rồi nạp lại."}))
        self.kiem_0_dau_vet()

    def test_dang_nhan_tinh_vao_o_trong(self):                        # S7: 02 lượt cùng lúc khi ổ sát 5 GB
        kho._cong_dang_nhan(10)
        self.addCleanup(kho._cong_dang_nhan, -10)
        with mock.patch.object(kho, "_o_trong", return_value=kho.TRAN_TEP + kho.O_TRONG_TOITHIEU + 5):
            r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual(r.status_code, 507)

    def test_qua_300mb_413(self):
        with mock.patch.object(kho, "TRAN_TEP", 1000):
            r = self.nap("BaoCao.pdf", b"x" * 1001)
        self.assertEqual((r.status_code, r.json()["detail"]), (413, {"ma": "qua_lon", "chu": "BaoCao.pdf quá lớn: mỗi tệp tối đa 300\u00a0MB. Tách nhỏ tệp rồi nạp lại."}))
        self.kiem_0_dau_vet()
        self.assertEqual(kho.dang_nhan(), 0)


class KiemNap(NenKho):
    def test_pdf_xong(self):
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((r.status_code, r.json()["ketqua"]), (200, "dang_nap"), r.text)
        h16 = r.json()["tailieu_id"]
        (ma, nhom, tt, fg, duong, ghichu, mota), = self.h16()
        self.assertEqual((ma, nhom, tt, mota), (h16, self.h15, "xong", "BaoCao.pdf"))
        self.assertEqual(duong, f"sources/{self.h15}/{h16}.md")
        b02 = self.sql("Hotho", "SELECT id, drive_file_id, noi_luu, trangthai_day, ten_file FROM filegoc")
        self.assertEqual(b02, [(fg, "drive-1", "drive", "da_day", "BaoCao.pdf")])
        self.assertEqual(self.gia.goi, [(len(self.pdf()), "BaoCao.pdf", self.h15)])
        md = (self.dl / "bonao" / "chung" / duong).read_text(encoding="utf-8")
        self.assertIn("## trang 1\n\nDoanh thu thang mot", md)
        self.assertIn("## trang 3\n\nChi phi van chuyen", md)
        self.assertNotIn("[Trang", md)
        self.assertEqual(self.commit_kho(), [f"kho: nạp {h16}"])                      # QĐ810: 01 commit kho:
        self.assertEqual(self.git("-C", "chung", "show", "--name-only", "--format=", "HEAD").split(), [duong])
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        self.assertEqual(self.tep_tam(), [])
        cn = chimuc.mo("chung", self.dl)
        try:
            self.assertEqual(cn.execute("SELECT count(*) FROM chimuc_doan WHERE duong = ?", (duong,)).fetchone()[0], 2)
        finally:
            cn.close()
        for _c, _l, tomtat, _n in self.f04("kho"):                                   # F04 không chữ tài liệu, không tên tệp
            self.assertNotIn("Doanh", tomtat)
            self.assertNotIn("BaoCao", tomtat)

    def test_excel_word(self):
        x = xlsx_mau(self.dl / "x.xlsx", 150).read_bytes()
        d = docx_mau(self.dl / "d.docx", DOCX).read_bytes()
        r1, r2 = self.nap("Bang.xlsx", x), self.nap("HopDong.docx", d)
        self.assertEqual([t[2] for t in self.h16()], ["xong", "xong"])
        g = self.dl / "bonao" / "chung" / "sources" / self.h15
        mx = (g / f"{r1.json()['tailieu_id']}.md").read_text(encoding="utf-8")
        self.assertIn("## trang tính Doanh thu, hàng 1–100", mx)
        self.assertIn("## trang tính Doanh thu, hàng 101–150", mx)
        mw = (g / f"{r2.json()['tailieu_id']}.md").read_text(encoding="utf-8")
        self.assertTrue(mw.startswith("## văn bản\n\nĐoạn một"))
        self.assertEqual(len(self.commit_kho()), 2)

    def test_excel_cat_hang(self):
        r = self.nap("Lon.xlsx", xlsx_mau(self.dl / "x.xlsx", 5_002).read_bytes())
        (_m, _n, tt, _f, _d, ghichu, _t), = self.h16()
        self.assertEqual(tt, "cat")
        self.assertIn("5.000 hàng", ghichu)
        self.assertTrue(chimuc.kiem("chung", self.dl))
        _ = r

    def test_tran_ky_tu_pdf_cat(self):                                  # QĐ815: trần 2.000.000 ký tự / tệp, dừng bóc, H16 cat
        from maychu.hethong.mohinh import docchu
        with mock.patch.object(kho, "TRAN_KYTU", 30):
            self.nap("Dai.pdf", pdf_mau(["Doanh thu thang mot " * 3, "Chi phi van chuyen " * 3, "Trang ba khong doc"]))
        (_m, _n, tt, _f, duong, ghichu, _t), = self.h16()
        self.assertEqual(tt, "cat")
        self.assertIn("Dai.pdf: chỉ đọc 2.000.000\u00a0ký\u00a0tự đầu. Tách tệp để nạp phần còn lại.", ghichu)   # CDO 151 mục 7 (duyệt QĐ816)
        noi = (self.dl / "bonao" / "chung" / duong).read_text(encoding="utf-8")
        self.assertNotIn("Trang ba", noi)
        self.assertNotIn("## trang 3", noi)
        kq = docchu.boc(self.dl / "khong_co.txt")                          # gọi cũ (không trần) giữ nguyên
        self.assertIsNone(kq)

    def test_tran_dung_bang_trang_mot(self):                           # CDA N5: trần rơi vào khe ngăn trang vẫn báo cắt, 01 lần đọc trang
        from pypdf import PageObject
        from maychu.hethong.mohinh import docchu
        tep = self.dl / "Ba_trang.pdf"
        tep.write_bytes(pdf_mau(["Doanh thu thang mot " * 3, "Chi phi van chuyen " * 3, "Trang ba khong doc"]))
        dai = docchu.boc(tep)["chu"].index("\n\n[Trang 2]")             # độ dài khối trang 1
        goc = PageObject.extract_text
        for tran in (dai, dai + 1, dai + 2):
            with mock.patch.object(PageObject, "extract_text", autospec=True, side_effect=goc) as dem:
                kq = docchu.boc(tep, tran_kytu=tran)
            self.assertEqual((kq.get("cat_tran"), dem.call_count), (True, 1), tran)   # CDA M3: thôi đọc trang 2, 3
            self.assertNotIn("[Trang 2]", kq["chu"])
            self.assertLessEqual(len(kq["chu"]), tran)

    def test_tran_word_dung_som(self):                                # CDA N6 (QĐ815): Word đủ trần thì thôi đọc sự kiện sau
        from maychu.hethong.mohinh import docchu
        doan = "".join(f"<w:p><w:r><w:t>Doan so {i:03d} co chu</w:t></w:r></w:p>" for i in range(200))
        tep = docx_mau(self.dl / "Dai.docx", DOCX.replace("<w:body>", "<w:body>" + doan, 1))
        goc = docchu._su_kien
        def dem_su_kien(dem):
            def boc_lai(*a, **k):
                for x in goc(*a, **k):
                    dem.append(1)
                    yield x
            return boc_lai
        du, cat = [], []
        with mock.patch.object(docchu, "_su_kien", dem_su_kien(du)):
            kq_du = docchu.boc(tep)                                         # không trần: đọc hết (đính kèm trò chuyện, QĐ460)
        with mock.patch.object(docchu, "_su_kien", dem_su_kien(cat)):
            kq = docchu.boc(tep, tran_kytu=100)
        self.assertIn("Đoạn cuối", kq_du["chu"])
        self.assertNotIn("cat_tran", kq_du)
        self.assertEqual(kq.get("cat_tran"), True)
        self.assertLessEqual(len(kq["chu"]), 100)
        self.assertTrue(kq_du["chu"].startswith(kq["chu"]))
        self.assertLess(len(cat) * 10, len(du))                             # dừng sớm: đọc < 1/10 số sự kiện
        kq_vua = docchu.boc(tep, tran_kytu=len(kq_du["chu"]) + 5)            # trần lớn hơn cả tệp: đọc đủ, không cắt
        self.assertEqual((kq_vua["chu"], kq_vua.get("cat_tran")), (kq_du["chu"], None))

    def test_tran_ky_tu_cau_bao_dung_dau(self):                       # QA LOI-0121a-QA-1: nhiều trang ảnh quét không đẩy câu QĐ815 ra ngoài 500 ký tự
        # QĐ824: trang liền nhau gộp dải ("1–110" ngắn) → dùng trang quét xen kẽ (1, 3, … 279) để ghi chú vẫn dài quá 500 ký tự
        with mock.patch.object(kho, "TRAN_KYTU", 4300):
            self.nap("Quet.pdf", pdf_mau([None, "Trang chu ngan du"] * 140 + ["Doanh thu thang mot " * 5] * 20))
        (_m, _n, tt, _f, _d, ghichu, _t), = self.h16()
        self.assertEqual(tt, "cat")
        self.assertGreater(len("; ".join(["x" * 400, ghichu])), 500)          # ca có ghi chú dài (danh sách trang ảnh quét)
        self.assertTrue(ghichu.startswith(kho.CHU["cat_tran"].format(ten="Quet.pdf")), ghichu[:120])
        self.assertLessEqual(len(ghichu), 500)
        self.assertTrue(ghichu.endswith("…"), ghichu[-40:])                     # cắt gọn, không cắt giữa số trang
        self.assertRegex(ghichu[:-1], r"\d$")

    def test_trung_cung_project(self):
        self.nap("BaoCao.pdf", self.pdf())
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((r.json()["ketqua"], r.json()["chu"]), ("giong_het", kho.CHU["giong_het"].format(ten="BaoCao.pdf")))
        r = self.nap("Ten_Moi.pdf", self.pdf())
        self.assertEqual(r.json()["chu"], kho.CHU["giong_het_ten_khac"].format(ten="Ten_Moi.pdf", ten_cu="BaoCao.pdf"))
        self.assertEqual((len(self.h16()), len(self.gia.goi), self.tep_tam()), (1, 1, []))

    def test_project_khac_dung_b02_san(self):                           # S1: B02 sẵn → không đẩy Drive lần 2
        self.nap("BaoCao.pdf", self.pdf())
        self.nap("BaoCao.pdf", self.pdf(), h15=self.project())
        self.assertEqual([t[2] for t in self.h16()], ["xong", "xong"])
        self.assertEqual((len(self.gia.goi), len(self.sql("Hotho", "SELECT id FROM filegoc"))), (1, 1))
        self.assertEqual(len({t[3] for t in self.h16()}), 1)

    def test_drive_loi_3_lan(self):
        self.gia.loi = 3
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual(r.json()["ketqua"], "dang_nap")
        (_m, _n, tt, fg, _d, ghichu, _t), = self.h16()
        self.assertEqual((tt, fg, ghichu), ("loi", None, kho.CHU["chua_day"].format(ten="BaoCao.pdf")))   # S8: giữ dòng
        self.assertEqual((len(self.gia.goi), self.sql("Hotho", "SELECT id FROM filegoc"), self.md(), self.tep_tam()),
                         (3, [], [], []))
        self.gia.loi = 2                                               # lỗi 02 lần rồi đạt: vẫn xong trong lượt
        self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual(self.h16()[-1][2], "xong")

    def test_boc_loi_roi_nap_lai(self):                                 # S1: lần trước bóc lỗi → không đẩy lại
        with mock.patch("maychu.hethong.mohinh.docchu.boc", return_value={"chu": None, "bao": ["x: chưa đọc được"]}):
            self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual(self.h16()[0][2], "loi")
        self.assertEqual(len(self.sql("Hotho", "SELECT id FROM filegoc")), 1)        # B02 đã có (tệp gốc ở Drive)
        r = self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual(r.json()["ketqua"], "dang_nap")
        self.assertEqual([t[2] for t in self.h16()], ["loi", "xong"])
        self.assertEqual(len(self.gia.goi), 1)

    def test_commit_loi_xoa_md(self):
        that = bonao.ghi_va_commit

        def hong(ma, phan, chu, thongdiep, thumuc_dl=None):
            p = bonao.duong_trong(ma, *phan, thumuc_dl=thumuc_dl)
            bonao._ghi_nguyen_tu(p, chu)
            raise bonao.LoiGhi("git commit lỗi")
        with mock.patch.object(bonao, "ghi_va_commit", side_effect=hong):
            self.nap("BaoCao.pdf", self.pdf())
        self.assertEqual((self.h16()[0][2], self.md(), self.commit_kho(), self.tep_tam()), ("loi", [], [], []))
        self.assertEqual(self.git("-C", "chung", "status", "--porcelain"), "")
        _ = that

    def test_hai_luot_cung_tep_cung_luc(self):                          # S3: 01 lần đẩy, 01 dòng B02
        a, b = self.project(), self.project()
        cho = threading.Event()
        goc = self.gia.__call__

        def cham(*x, **k):
            cho.wait(5)
            return goc(*x, **k)
        with mock.patch.object(drive, "day_tep_kho", side_effect=cham):
            t = [threading.Thread(target=self.c.post, args=(f"/api/nhomtc/{h}/kho",),
                                  kwargs={"content": self.pdf(), "headers": {**H, "x-ten-tep": "A.pdf"}}) for h in (a, b)]
            for x in t:
                x.start()
            for x in t:
                x.join(10)
            cho.set()
            kho.cho_nen(30)
        self.assertEqual(len(self.gia.goi), 1)
        self.assertEqual(len(self.sql("Hotho", "SELECT id FROM filegoc")), 1)
        self.assertEqual([t[2] for t in self.h16()], ["xong", "xong"])


class KiemPhu(NenKho):
    def test_thoat_k4(self):
        chu = "---\n# Tiêu đề giả\n  ## con\nxem [[trang mat]] nhé\n--- giữa\n"
        ra = kho.thoat(chu)
        self.assertNotIn("[[", ra)
        self.assertNotIn("]]", ra)
        for d in ra.splitlines():
            self.assertFalse(d.lstrip().startswith(("#", "---")), d)
        md = kho.dung_md("[Trang 1]\n# chen\n\n[Trang 1]\ngia\n\n[Trang 7]\nthat", "a.pdf")
        self.assertEqual([d for d in md.splitlines() if d.startswith("## ")], ["## trang 1", "## trang 7"])

    def test_khoi_dong_s2(self):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            for tt in ("cho", "dang", "xong"):
                cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, boc_trangthai) VALUES (?, ?, 'kho', ?)", (maso.tao(), self.h15, tt))
        finally:
            cn.close()
        (kho.thumuc_tam(self.dl) / ".nap_sot").write_bytes(b"x")
        self.assertEqual(kho.don_khoi_dong(self.dl), {"h16_loi": 2, "tep_tam_xoa": 1})
        self.assertEqual(sorted(t[2] for t in self.h16()), ["loi", "loi", "xong"])
        self.assertEqual(sorted(t[5] or "" for t in self.h16())[1:], [kho.CHU["may_dung"]] * 2)        # CDO 151 mục 6 (duyệt QĐ816)
        self.assertEqual(self.tep_tam(), [])

    def test_tep_tam_ngoai_thumuc_sao_luu(self):                        # S6
        from maychu.dulieu import saoluu
        self.assertNotIn(kho.THUMUC_TAM, saoluu.CAC_THUMUC)
        w = kho.TepNhan(".pdf", self.dl)
        try:
            self.assertEqual(w.tam.parent, self.dl / kho.THUMUC_TAM)
        finally:
            w.huy()


if __name__ == "__main__":
    unittest.main()
