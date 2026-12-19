"""Bài kiểm 0.12.8 T128-07 – thông tin tệp cho AI, loại lạ (QĐ888, QĐ889): mọi tệp kèm có khối thông tin; tệp nhị phân thêm chuỗi
chữ đọc được + 256 byte đầu. Không chạy tệp, không đưa byte thô cho AI. Số giả, tên giả."""
import hashlib
import random
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p6_thumuc_luot import docx_mau
from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from maychu.dulieu import ketnoi, muigio, songuoi
from maychu.hethong import congnap, loaitep
from maychu.hethong.mohinh import docchu, trochuyen

W = "http://schemas." + "openxmlformats" + ".org/wordprocessingml/2006/main"
DOCX = f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Điều khoản giao hàng</w:t></w:r></w:p></w:body></w:document>'
EXE = (b"MZ\x90\0" + bytes(range(256)) + b"\0Phien ban 4.2 gia\0\x01\x02" + "Cảnh báo giả".encode() + b"\0\xff"
       + "Tệp cài đặt thử".encode("utf-16-le") + b"\0\0\x07abc\0")


class NenTep(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def tep(self, ten, than: bytes) -> dict:
        bam = hashlib.sha256(than).hexdigest()
        duoi = Path(ten).suffix.lower()
        (self.d / (bam + duoi)).write_bytes(than)
        return {"ma_tep": bam, "ten": ten, "co": len(than), "tep": bam + duoi}

    def chuan(self, *ds, **k):
        return trochuyen._chuan_bi_tep(list(ds), self.d, **k)


class KiemThongTin(NenTep):
    def test_moi_tep_co_khoi_thong_tin(self):
        a, b, c = self.tep("so.csv", b"a,5\n"), self.tep("anh.png", b"\x89PNG\r\n\x1a\n" + b"\0" * 40), self.tep("la", b"\0\1\2\xfe" * 900)
        kq = self.chuan(a, b, c)
        for chu in (kq["ds"], kq["chen"], kq["chen_cc"]):
            for t, loai, co in ((a, "CSV", "4"), (b, "Ảnh PNG", "48"), (c, "Loại khác", "3.600")):
                dong = docchu.CHU_DINHKEM["tt_dong"].format(ten=t["ten"], loai=loai, co=co, bam=t["ma_tep"])
                self.assertEqual(chu.count(dong), 1, dong)
        self.assertIn("a,5", kq["chen"])

    def test_exe_chuoi_chu_va_byte_dau(self):
        t = self.tep("cai.exe", EXE)
        with mock.patch.object(subprocess, "Popen", side_effect=AssertionError("không chạy tiến trình")):
            kq = self.chuan(t)
        ban = (self.d / (t["ma_tep"] + ".chu.txt")).read_text(encoding="utf-8")
        for x in ("Phien ban 4.2 gia", "Cảnh báo giả", "Tệp cài đặt thử", "4d 5a 90 00"):
            self.assertIn(x, ban)
            self.assertIn(x, kq["chen"])
        self.assertNotIn("abc", ban.split("\n"), "chuỗi ngắn hơn 06 ký tự bỏ")
        self.assertIn(t["ma_tep"] + ".chu.txt", kq["ds"])
        self.assertNotIn("\0", kq["chen"])
        self.assertIn(EXE[:256].hex(" "), ban.replace("\n", " "))
        self.assertNotIn(EXE[:260].hex(" "), ban.replace("\n", " "), "chỉ 256 byte đầu")

    def test_doan_chu_rat_dai(self):
        """CDA 13:29: 01 đoạn chữ liền dài không được phình bộ nhớ, không được mất cả đoạn."""
        import tracemalloc
        for than in (b"\0" + b"a" * (3 * docchu.MB), b"\0\1" + "bán 5 ".encode("utf-16-le") * (docchu.MB // 2) + b"\0\0"):
            t = self.tep("dai.dat", than)
            tracemalloc.start()
            chu, con = docchu.chuoi_trong_tep(self.d / t["tep"], docchu.CHUOI_KYTU_TOIDA)
            dinh = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            self.assertLess(dinh, docchu.CHUOI_QUET + 4 * docchu.MB)
            self.assertLessEqual(len(chu), docchu.CHUOI_KYTU_TOIDA)
            self.assertTrue(con)
        self.chuan(self.tep("a.dat", b"\0" + b"b" * 19_000))
        chu, con = docchu.chuoi_trong_tep(self.d / self.tep("a.dat", b"\0" + b"b" * 19_000)["tep"], docchu.CHUOI_KYTU_TOIDA)
        self.assertEqual((chu, con), ("b" * docchu.CHUOI_KYTU_TOIDA, True))
        dai = "Đoạn dài giả " * 800   # dài hơn 01 lần khớp: nối lại đủ, không ngắt giữa từ
        self.assertEqual(docchu.chuoi_trong_tep(self.d / self.tep("b.dat", b"\0" + dai.encode() + b"\0")["tep"], 18_000), (dai.strip(), False))

    def test_do_tung_khoi_nho_ket_qua_nhu_do_ca_tep(self):
        """QA LOI-0128-QA-2: 01 lần dò giữ khóa luồng của Python tới khi xong; dò cả 20 MB làm máy chủ đứng. Mỗi lần dò chỉ xét 01
        khối nhỏ, kết quả giống hệt dò cả tệp, kể cả đoạn chữ nằm vắt qua mép khối."""
        K = docchu.CHUOI_KHOI
        self.assertLessEqual(K, 256 * 1024)
        nen = random.Random(128)
        for mau, ma, chu in ((docchu._CHUOI_8, "utf-8", "Đơn hàng giả số 4, kho Bắc Ninh " * 9), (docchu._CHUOI_16, "utf-16-le", "Phiếu nhập giả số 7 kho Huế " * 9)):
            b = bytearray(nen.randbytes(3 * K + 999))
            doan = chu.encode(ma)
            for moc in (K, 2 * K):
                for lech in (0, 1, 5, 8, len(doan) // 2, len(doan)):
                    dau = moc - lech
                    b[dau:dau + len(doan)] = doan
                    self.assertEqual([m.span() for m in docchu._khop_tung_khoi(mau, bytes(b))], [m.span() for m in mau.finditer(bytes(b))], (ma, moc, lech))
            b[K - 100:K - 100 + 5 * 4096] = (b"a\0" if ma == "utf-16-le" else b"ab") * (5 * 2048)   # đoạn dài hơn 01 lần khớp, vắt qua mép
            self.assertEqual([m.span() for m in docchu._khop_tung_khoi(mau, bytes(b))], [m.span() for m in mau.finditer(bytes(b))])

        class Ghi:   # mọi lần dò thật đều qua khối nhỏ
            def __init__(self, mau):
                self.mau, self.rong = mau, []

            def finditer(self, b, tu=0, den=None):
                self.rong.append((len(b) if den is None else min(den, len(b))) - tu)
                return self.mau.finditer(b, tu, *([] if den is None else [den]))
        m8, m16 = Ghi(docchu._CHUOI_8), Ghi(docchu._CHUOI_16)
        with mock.patch.object(docchu, "_CHUOI_8", m8), mock.patch.object(docchu, "_CHUOI_16", m16):
            docchu.chuoi_trong_tep(self.d / self.tep("phim.mp4", b"\0\0\0\x18ftyp" + nen.randbytes(2 * docchu.MB))["tep"], docchu.CHUOI_KYTU_TOIDA)
        for m in (m8, m16):
            self.assertTrue(m.rong)
            self.assertLessEqual(max(m.rong), K + docchu.CHUOI_MEP)

    def test_chu_utf16_co_phan_rieng(self):
        viet = "Bảng kê bán hàng giả"
        rac = b"".join(b"rac anh %06d\0\1" % i for i in range(5_000))
        kq = self.chuan(self.tep("cu.doc", bytes.fromhex("d0cf11e0a1b11ae1") + rac + viet.encode("utf-16-le") + b"\0\0"))
        self.assertIn(viet, kq["chen"])
        self.assertIn("rac anh 000000", kq["chen"])

    def test_tep_chu_co_dau_pdf(self):
        """Tệp chữ nhắc tới "%PDF-" vẫn đọc là chữ, kể cả nằm ngay đầu tệp."""
        for ten, chu, loai in (("a.csv", "Mã,Ghi chú\nA1,đầu tệp là %PDF-1.7\n", "csv"), ("b.txt", "%PDF-1.7 là dấu đầu tệp\nDòng hai", "pdf")):
            with self.subTest(ten):
                t = self.tep(ten, chu.encode())
                kq = self.chuan(t)
                self.assertEqual(loaitep.nhan_dien(self.d / t["tep"], ten), loai)
                self.assertIn(chu, kq["chen"])
                self.assertNotIn(docchu.CHU_DINHKEM["loi_doc"].format(ten=ten), kq["ds"])

    def test_loai_chua_co_bo_doc(self):
        ole = bytes.fromhex("d0cf11e0a1b11ae1") + b"\0" * 600 + "Bảng kê bán hàng giả".encode("utf-16-le") + b"\0\0"
        kq = self.chuan(self.tep("cu.xls", ole))
        self.assertIn(docchu.CHU_DINHKEM["chuoi_dau"], kq["chen"])
        self.assertIn("Bảng kê bán hàng giả", kq["chen"])

    def test_tran_chuoi(self):
        self.assertLess(docchu.CHUOI_KYTU_TOIDA + 1_500, docchu.NGUONG_CONGCU, "chèn thẳng, không phải đọc theo đoạn")
        kq = self.chuan(self.tep("to.bin", b"\0" + b"".join(b"chuoi so %07d\0" % i for i in range(20_000))))
        self.assertLess(len(kq["chen"]), docchu.NGUONG_CONGCU)
        self.assertIn(docchu.CHU_DINHKEM["chuoi_cat"], kq["chen"])
        self.assertIn("chuoi so 0000000", kq["chen"])
        self.assertEqual(docchu.chuoi_trong_tep(self.d / "khong_co", 10), ("", False))

    def test_doc_theo_loai_that_khi_lech_duoi(self):
        than = docx_mau(self.d / "x.docx", DOCX).read_bytes()
        for ten in ("hopdong", "hopdong.pdf", "hopdong.txt"):
            with self.subTest(ten):
                t = self.tep(ten, than)
                kq = self.chuan(t)
                self.assertIn("Điều khoản giao hàng", kq["chen"])
                self.assertIn(t["ma_tep"] + ".chu.txt", kq["ds"])
        kq = self.chuan(self.tep("gia.docx", EXE))
        self.assertIn("Phien ban 4.2 gia", kq["chen"], "đuôi Word nhưng là tệp chạy: vẫn có chuỗi chữ")

    def test_tep_hong_khong_lam_hong_luot(self):
        with mock.patch("maychu.hethong.loaitep.nhan_dien", side_effect=OSError):
            self.assertIn("a,5", self.chuan(self.tep("so.csv", b"a,5\n"))["chen"])


class KiemTuCongNap(NenNap):
    def test_ngay_nap_nguoi_nap(self):
        """Tệp từng nạp ở Cổng nạp: thêm giờ nạp, người nạp – chỉ khi người hỏi được xem lô đó."""
        than = "Mã,Số\nA1,5\n".encode()

        nguoi = songuoi.tao("Người thử", "nhanvien", "hethong", self.dl)["id"]

        def vai(v):
            cn = ketnoi.mo("Baomat", self.dl)
            cn.execute("INSERT INTO nguoidung (id, ma, ten, vaitro, nguoi_id) VALUES (?, 'thu', 'Người thử', ?, ?)"
                       " ON CONFLICT(id) DO UPDATE SET vaitro = excluded.vaitro", (self.ng, v, nguoi))
            cn.close()
        vai("chu")
        lo = self.nap("so.csv", than).json()["lonap_id"]
        dong = self.c.get("/api/congnap/lo").json()["ds"][0]
        kem = self.c.post(f"/api/congnap/lo/{lo}/hoi_ai", headers=H).json()
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})

        def hoi(c, ma):
            with mock.patch.object(trochuyen.congai, "goi", goi):
                r = c.post("/api/trochuyen", json={"noidung": "Tệp này nạp khi nào?", "tep": [ma]}, headers=H)
            self.assertEqual(r.status_code, 200, r.text)
            return goi.call_args.kwargs["tep"]
        kq = hoi(self.c, kem["ma_tep"])
        luc = muigio.gio_hien(dong["tao_luc"], self.dl).strftime("%H:%M %d/%m/%Y")
        for chu in (kq["ds"], kq["chen"]):
            self.assertIn(docchu.CHU_DINHKEM["tt_nap"].format(luc=luc, nguoi=dong["nguoi"] or docchu.CHU_DINHKEM["tt_chuaro"]), chu)
        self.assertIn("Người thử", kq["ds"])
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        cn.execute("UPDATE lonap SET nguoi_id = NULL")   # lô của người khác
        cn.close()
        vai("nhanvien")
        c = self.khach("nhanvien")
        ma = c.post("/api/trochuyen/tep", content=than, headers={**H, "x-ten-tep": "so.csv"}).json()["ma_tep"]
        self.assertNotIn(luc, hoi(c, ma)["ds"])

    def test_loi_doc_so_lo_khong_hong_luot(self):
        with mock.patch.object(congnap, "_loc", side_effect=RuntimeError):
            self.assertEqual(congnap.thong_tin_nap(["a" * 64], "khong-co", self.dl), {})


if __name__ == "__main__":
    unittest.main()
