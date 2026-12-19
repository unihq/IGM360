"""Bài kiểm 0.12.8 T128-09 – giải nén để đọc khi hỏi AI (QĐ888; Z1–Z7). Tệp dựng trong bài, số giả, tên giả; mật khẩu giả ghép lúc chạy."""
import bz2
import gzip
import io
import logging
import lzma
import os
import secrets
import tarfile
import unittest
import zipfile
import zlib
from collections import namedtuple
from unittest import mock

from kiemthu.ban0110.test_p6_thumuc_luot import docx_mau
from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from kiemthu.ban0128.test_t12807_thongtin import DOCX, NenTep
from maychu.hethong.mohinh import docchu, giainen, trochuyen

C = docchu.CHU_DINHKEM
MK = "gia" + secrets.token_hex(6)
O = namedtuple("O", "total used free")
_BANG = [0] * 256
for _i in range(256):
    _c = _i
    for _ in range(8):
        _c = (_c >> 1) ^ 0xEDB88320 if _c & 1 else _c >> 1
    _BANG[_i] = _c


def ma_hoa(than: bytes, mk: bytes, crc: int) -> bytes:
    """ZipCrypto (thư viện chuẩn chỉ mở được, không tạo được)."""
    k = [0x12345678, 0x23456789, 0x34567890]

    def doi(b):
        k[0] = (k[0] >> 8) ^ _BANG[(k[0] ^ b) & 255]
        k[1] = ((k[1] + (k[0] & 255)) * 134775813 + 1) & 0xFFFFFFFF
        k[2] = (k[2] >> 8) ^ _BANG[(k[2] ^ (k[1] >> 24)) & 255]

    for b in mk:
        doi(b)
    ra = bytearray()
    for b in os.urandom(11) + bytes([crc >> 24]) + than:
        t = k[2] | 2
        ra.append(b ^ (((t * (t ^ 1)) >> 8) & 255))
        doi(b)
    return bytes(ra)


def zip_(muc: dict, mk: str | None = None, aes=()) -> bytes:
    """Tệp .zip; `mk`: mọi mục khóa kiểu cũ; `aes`: tên mục khai kiểu AES (99)."""
    import struct
    b, muc_luc, n = io.BytesIO(), b"", 0
    for ten, than in muc.items():
        than = than if isinstance(than, bytes) else than.encode()
        crc, nen = zlib.crc32(than), zlib.compressobj(9, zlib.DEFLATED, -15)
        d, kieu, co = nen.compress(than) + nen.flush(), 8, 0x800
        if mk:
            d, co = ma_hoa(d, mk.encode(), crc), co | 1
        if ten in aes:
            kieu, co = 99, co | 1
        t, vi = ten.encode(), b.tell()
        dau = struct.pack("<HHHHHIIIHH", 20, co, kieu, 0, 33, crc, len(d), len(than), len(t), 0)
        b.write(b"PK\x03\x04" + dau + t + d)
        muc_luc += b"PK\x01\x02" + struct.pack("<H", 20) + dau + struct.pack("<HHHII", 0, 0, 0, 0, vi) + t
        n += 1
    vi = b.tell()
    b.write(muc_luc + b"PK\x05\x06" + struct.pack("<HHHHIIH", 0, 0, n, n, len(muc_luc), vi, 0))
    return b.getvalue()


def tar_(muc: dict, them=()) -> bytes:
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w") as t:
        for ten, than in muc.items():
            i = tarfile.TarInfo(ten)
            i.size = len(than)
            t.addfile(i, io.BytesIO(than))
        for i in them:
            t.addfile(i)
    return b.getvalue()


class NenNen(NenTep):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(giainen.shutil, "disk_usage", return_value=O(0, 0, 50 * 1024 ** 3))
        self.o = p.start()
        self.addCleanup(p.stop)

    def tren_dia(self, t):
        """Tệp trong thư mục lượt ngoài chính tệp kèm và bản danh sách mục."""
        return sorted(x.name for x in self.d.iterdir() if x.name not in (t["tep"], t["ma_tep"] + ".chu.txt"))


class KiemDoc(NenNen):
    def test_zip_doc_nhu_tep_kem(self):
        x = xlsx(self.d / "g.xlsx", [("Đơn hàng", '<row r="1"><c r="A1" t="s"><v>0</v></c></row>')], ["<t>Áo thun</t>"]).read_bytes()
        (self.d / "g.xlsx").unlink()
        w = docx_mau(self.d / "x.docx", DOCX).read_bytes()
        (self.d / "x.docx").unlink()
        t = self.tep("ho so.zip", zip_({"tháng 1/": b"", "tháng 1/don.xlsx": x, "tháng 1/hop dong.docx": w, "ghi chú.txt": "Ghi chú giả", "anh.png": b"\x89PNG\r\n\x1a\n",
                                        "la.bin": b"\0\1\2\xfe" * 50}))
        kq = self.chuan(t)
        for chu in (kq["chen"], kq["chen_cc"]):
            for s in ("[Đơn hàng]\nÁo thun", "Điều khoản giao hàng", "Ghi chú giả", C["nen_dau"].format(ten="ho so.zip", n="5", k="5"), "tháng 1/don.xlsx"):
                self.assertIn(s, chu)
            self.assertEqual(chu.count(t["ma_tep"] + ".\n"), 0)
            self.assertNotIn(C["chen_khong_chu"], chu, "ảnh, loại lạ trong tệp nén: chỉ nằm trong danh sách mục")
        self.assertIn("ho so.zip › tháng 1/don.xlsx: " + t["ma_tep"] + ".n0001.xlsx", kq["ds"])
        self.assertIn(t["ma_tep"] + ".n0004.png", kq["ds"])
        self.assertIn(t["ma_tep"] + ".chu.txt", kq["ds"])
        self.assertEqual(kq["ds"].count("SHA-256"), 1, "khối thông tin chỉ ghi tệp người dùng gửi")

    def test_tar_gz_bz2_xz(self):
        goc = tar_({"./a/doc.txt": "Nội dung giả".encode(), "./b.csv": b"Ma,So\nA1,5\n"}, (self._thumuc("./"), self._thumuc("./a")))
        for ten, than in (("g.tar", goc), ("g.tar.gz", gzip.compress(goc)), ("g.tar.bz2", bz2.compress(goc)), ("g.tar.xz", lzma.compress(goc)),
                          ("hai.tar.xz", lzma.compress(goc[:700]) + lzma.compress(goc[700:]))):
            with self.subTest(ten):
                t = self.tep(ten, than)
                kq = self.chuan(t)
                self.assertIn("Nội dung giả", kq["chen"])
                self.assertIn("A1,5", kq["chen"])
                self.assertIn("- a/doc.txt (Văn bản, ", kq["chen"])
                self.assertEqual(self.tren_dia(t), [t["ma_tep"] + x for x in (".n0001.txt", ".n0002.csv")])
                for x in self.tren_dia(t):
                    (self.d / x).unlink()
                for x in (t["tep"], t["ma_tep"] + ".chu.txt"):
                    (self.d / x).unlink()

    def _thumuc(self, ten):
        i = tarfile.TarInfo(ten)
        i.type = tarfile.DIRTYPE
        return i

    def test_mot_tep_nen_don(self):
        t = self.tep("so lieu.csv.gz", gzip.compress("Mã,Tên\nA1,Áo\n".encode()))
        kq = self.chuan(t)
        self.assertIn("A1,Áo", kq["chen"])
        self.assertIn("so lieu.csv.gz › so lieu.csv", kq["ds"])

    def test_nhieu_muc_uu_tien_ten_trong_cau(self):
        w = docx_mau(self.d / "x.docx", DOCX).read_bytes()
        (self.d / "x.docx").unlink()
        t = self.tep("nhieu.zip", zip_({f"tep{i:03d}.docx": w for i in range(40)}))
        with mock.patch.object(trochuyen, "NEN_DOC_TOIDA", 3):
            kq = self.chuan(t, cau="Xem giúp TEP037.docx")
        self.assertEqual(kq["chen"].count("Điều khoản giao hàng"), 3)
        self.assertIn(C["chen_dau"].format(ten="nhieu.zip › tep037.docx"), kq["chen"])
        self.assertIn(C["nen_con"].format(ten="nhieu.zip", n="37"), kq["chen"])
        self.assertEqual(len([x for x in self.tren_dia(t) if x.endswith(".docx")]), 40, "mọi mục đều đã giải, AI mở được")

    def test_tong_chu_chen(self):
        t = self.tep("dai.zip", zip_({f"{i}.txt": f"{i} " + "x" * 15_000 for i in range(30)}))
        kq = self.chuan(t)
        self.assertLess(len(kq["chen"]), 2 * trochuyen.CAT_CODEX)
        self.assertLess(len(kq["chen_cc"]), 2 * trochuyen.CAT_CODEX)
        self.assertIn("chưa chèn chữ", kq["chen"])
        ten = t["ma_tep"] + ".n0030.txt"
        self.assertIn(ten, [x["tep"] for x in kq["cc"]])
        self.assertTrue(docchu.doc_tep(kq["cc"], self.d, {"tep": ten, "doan": 1})["ok"])


class KiemAnToan(NenNen):
    def test_z1_duong_ra_ngoai(self):
        lk = tarfile.TarInfo("lk")
        lk.type, lk.linkname = tarfile.SYMTYPE, "/etc/hosts"
        tb = tarfile.TarInfo("tb")
        tb.type = tarfile.CHRTYPE
        for ten, than in (("a.zip", zip_({"tot.txt": b"tot", "../x.txt": b"x"})), ("b.zip", zip_({"tot.txt": b"tot", "a\\..\\..\\x": b"x"})),
                          ("c.zip", zip_({"tot.txt": b"tot", "/x": b"x"})), ("d.zip", zip_({"tot.txt": b"tot", "C:/x": b"x"})),
                          ("e.tar", tar_({"tot.txt": b"tot", "../x": b"x"})), ("f.tar", tar_({"tot.txt": b"tot", "/x": b"x"})),
                          ("g.tar", tar_({"tot.txt": b"tot"}, (lk,))), ("h.tar", tar_({"tot.txt": b"tot"}, (tb,)))):
            with self.subTest(ten):
                t = self.tep(ten, than)
                kq = self.chuan(t)
                self.assertEqual(self.tren_dia(t), [])
                self.assertIn(C["nen_loi_duong_sai"].format(ten=ten), kq["ds"])
                self.assertIn("- tot.txt", kq["chen"])
                for x in (t["tep"], t["ma_tep"] + ".chu.txt"):
                    (self.d / x).unlink()

    def test_z2_bom(self):
        bom = zip_({"a.txt": b"a", "bom.txt": b"\0" * 3_000_000})
        khai_nho = bom.replace((3_000_000).to_bytes(4, "little"), (100).to_bytes(4, "little"))   # khai nhỏ hơn thật
        tep = [("a.zip", bom), ("b.tar.gz", gzip.compress(tar_({"bom": b"\0" * 3_000_000}))), ("c.xz", lzma.compress(b"\0" * 3_000_000)),
               ("d.bz2", bz2.compress(b"\0" * 3_000_000)), ("e.tar", tar_({"bom": b"\0" * 3_000_000}))]
        with mock.patch.object(giainen, "TONG_TOIDA", 1_000_000):
            for ten, than in tep:
                with self.subTest(ten):
                    t = self.tep(ten, than)
                    kq = self.chuan(t)
                    self.assertEqual(self.tren_dia(t), [])
                    self.assertIn(C["nen_loi_qua_lon"].format(ten=ten), kq["ds"])
                    for x in (t["tep"], t["ma_tep"] + ".chu.txt"):
                        (self.d / x).unlink(missing_ok=True)
            t = self.tep("f.zip", khai_nho)
            self.chuan(t)
            self.assertLess(sum((self.d / x).stat().st_size for x in self.tren_dia(t)), 1_000_000)

    def test_zip_kieu_nen_khac(self):
        """CDA 13:44: mục .zip nén BZIP2 / LZMA chỉ liệt kê; khai cỡ nhỏ không lừa được, bộ nhớ không phình."""
        import tracemalloc
        for kieu in (zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w", kieu) as z:
                z.writestr("bom.txt", b"0" * 60 * docchu.MB)
                z.writestr("thuong.txt", "chữ thường", zipfile.ZIP_DEFLATED)
            t = self.tep("a.zip", b.getvalue())
            tracemalloc.start()
            kq = giainen.giai(self.d / t["tep"], "a.zip", "zip", self.d, t["ma_tep"])
            dinh = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            self.assertLess(dinh, 8 * docchu.MB)
            self.assertEqual([m["ghi"] for m in kq["muc"]], ["kieu_nen", None])

    def test_don_tep_qua_gio(self):
        with mock.patch.object(giainen, "GIAY_TOIDA", -1):
            kq = self.chuan(self.tep("a.txt.gz", gzip.compress(b"chu")))
        self.assertIn(C["nen_loi_het_gio"].format(ten="a.txt.gz"), kq["ds"])

    def test_tran_gio_doc_muc(self):
        with mock.patch.object(trochuyen, "NEN_GIAY_TOIDA", -1):
            kq = self.chuan(self.tep("a.zip", zip_({"a.txt": "chữ a", "b.txt": "chữ b"})))
        self.assertNotIn("chữ a", kq["chen"])
        self.assertIn(C["nen_con"].format(ten="a.zip", n="2"), kq["chen"])

    def test_z2_so_muc_va_o_trong(self):
        for ten, than in (("a.zip", zip_({f"{i}": b"" for i in range(1_001)})), ("b.tar", tar_({f"{i}": b"" for i in range(1_001)}))):
            t = self.tep(ten, than)
            self.assertIn(C["nen_loi_nhieu_muc"].format(ten=ten), self.chuan(t)["ds"])
            self.assertEqual([x for x in self.tren_dia(t) if t["ma_tep"] in x], [])
        self.o.return_value = O(0, 0, 5 * 1024 ** 3 + 10)
        t = self.tep("c.zip", zip_({"a.txt": b"x" * 1_000}))
        self.assertIn(C["nen_loi_het_cho"].format(ten="c.zip"), self.chuan(t)["ds"])
        self.assertFalse([x for x in self.tren_dia(t) if x.startswith(t["ma_tep"])])

    def test_dau_tar_khai_co_gia(self):
        """Đầu mục .tar khai phần mở rộng rất lớn: không cấp bộ nhớ theo số khai."""
        i = tarfile.TarInfo("././@PaxHeader")
        i.type, i.size = tarfile.XHDTYPE, 200 * 1024 ** 2
        t = self.tep("a.tar", i.tobuf(tarfile.USTAR_FORMAT) + b"\0" * 20_000)
        self.assertIn(C["nen_loi_hong"].format(ten="a.tar"), self.chuan(t)["ds"])

    def test_xz_tu_dien_lon(self):
        than = lzma.compress(b"abc", filters=[{"id": lzma.FILTER_LZMA2, "dict_size": 256 * 1024 ** 2}])
        self.assertIn(C["nen_loi_hong"].format(ten="a.xz"), self.chuan(self.tep("a.xz", than))["ds"])

    def test_z3_nen_long(self):
        t = self.tep("a.zip", zip_({"trong.zip": zip_({"sau.txt": "chữ tầng hai"}), "tot.txt": "chữ tầng một"}))
        kq = self.chuan(t)
        self.assertIn("chữ tầng một", kq["chen"])
        self.assertNotIn("chữ tầng hai", kq["chen"])
        self.assertIn(C["nen_nen_long"], kq["chen"])
        self.assertEqual(self.tren_dia(t), [t["ma_tep"] + ".n0002.txt"])

    def test_z4_mat_khau(self):
        t = self.tep("k.zip", zip_({"luong.txt": "Số giả 5.000", "b.txt": "hai"}, mk=MK))
        with self.assertNoLogs("igm360", logging.DEBUG):
            kq = self.chuan(t)
            self.assertIn(C["nen_bao_mat_khau"].format(ten="k.zip", n="2"), kq["ds"])
            self.assertIn("luong.txt", kq["chen"])
            sai = self.chuan(t, mk={t["ma_tep"]: MK + "x"})
        self.assertTrue(C["nen_bao_mk_sai"].format(ten="k.zip") in sai["ds"], "mật khẩu sai")
        self.assertNotIn("Số giả", sai["chen"])
        kq = self.chuan(t, mk={t["ma_tep"]: MK})
        self.assertIn("Số giả 5.000", kq["chen"])
        self.assertNotIn(MK, str(kq))
        for x in self.d.iterdir():
            self.assertNotIn(MK.encode(), x.read_bytes() + x.name.encode())

    def test_aes(self):
        t = self.tep("k.zip", zip_({"kin.txt": b"abc", "tot.txt": "chữ mở được"}, aes=("kin.txt",)))
        kq = self.chuan(t, mk={t["ma_tep"]: MK})
        self.assertIn(C["nen_bao_mk_khac"].format(ten="k.zip", n="1"), kq["ds"])
        self.assertIn(C["nen_dong_0"].format(ten="kin.txt", co="3", ghi=C["nen_mk_khac"]), kq["chen"])
        self.assertIn("chữ mở được", kq["chen"])
        self.assertFalse(giainen.can_mat_khau(self.d / t["tep"]), "kiểu AES: không hiện ô mật khẩu")

    def test_tep_hong(self):
        tot = zip_({"a.txt": b"abc" * 100, "b.txt": "còn tốt"})
        hong = bytearray(tot)
        hong[40] ^= 0xFF
        kq = self.chuan(self.tep("a.zip", bytes(hong)))
        self.assertIn("còn tốt", kq["chen"], "01 mục hỏng không làm mất mục khác")
        for ten, than in (("b.zip", tot[:60]), ("c.gz", gzip.compress(b"x" * 99)[:-12]), ("d.xz", lzma.compress(b"x" * 99)[:-20]), ("e.bz2", b"BZh9hong")):
            with self.subTest(ten):
                self.assertIn(C["nen_loi_hong"].format(ten=ten), self.chuan(self.tep(ten, than))["ds"])

    def test_het_gio(self):
        t = self.tep("a.zip", zip_({"a.txt": b"a", "b.txt": b"b"}))
        with mock.patch.object(giainen, "GIAY_TOIDA", -1):
            kq = self.chuan(t)
        self.assertIn(C["nen_bao_het_gio"].format(ten="a.zip", n="2"), kq["ds"])
        self.assertEqual(self.tren_dia(t), [])

    def test_can_mat_khau(self):
        p = self.d / "a"
        for than, dung in ((zip_({"a": b"1"}, mk=MK), True), (zip_({"a": b"1"}), False), (b"PKhong", False), (b"", False)):
            p.write_bytes(than)
            self.assertEqual(giainen.can_mat_khau(p), dung)


class KiemDuongGui(NenNap):
    """Đường thật: tải tệp lên → gửi tin kèm `mk_nen`. Mật khẩu không nằm trong CSDL, tệp, nhật ký, câu gửi AI, câu trả lời."""

    def setUp(self):
        super().setUp()
        p = mock.patch.object(giainen.shutil, "disk_usage", return_value=O(0, 0, 50 * 1024 ** 3))
        p.start()
        self.addCleanup(p.stop)

    def tai(self, than):
        r = self.c.post("/api/trochuyen/tep", content=than, headers={**H, "x-ten-tep": "k.zip"})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def gui(self, **k):
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        with mock.patch.object(trochuyen.congai, "goi", goi):
            r = self.c.post("/api/trochuyen", json={"noidung": "Tổng là bao nhiêu?", **k}, headers=H)
        return r, goi

    def test_mat_khau_khong_lot(self):
        than = zip_({"luong.txt": "Số giả 5.000"}, mk=MK)
        kem = self.tai(than)
        self.assertIs(kem["can_mk"], True)
        r, goi = self.gui(tep=[kem["ma_tep"]])
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn(C["nen_bao_mat_khau"].format(ten="k.zip", n="1"), goi.call_args.kwargs["tep"]["ds"])
        self.tai(than)
        with self.assertLogs(level=logging.DEBUG) as nk:
            logging.getLogger("igm360.thu").debug("bắt đầu")
            r, goi = self.gui(tep=[kem["ma_tep"]], mk_nen={kem["ma_tep"]: MK, "0" * 64: MK + "khac"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn("Số giả 5.000", goi.call_args.kwargs["tep"]["chen"])
        for x in (str(goi.call_args), r.text, "\n".join(nk.output)):
            self.assertNotIn(MK, x)
        so = [x for x in self.dl.rglob("*") if x.is_file()]
        self.assertGreater(len(so), 5)
        for x in so:
            self.assertNotIn(MK.encode(), x.read_bytes(), x.name)

    def test_loi_422_khong_tra_lai_mat_khau(self):
        for than in ({"noidung": 5, "mk_nen": {"a": MK}}, {"noidung": "x", "mk_nen": MK}, {"noidung": "x", "mk_nen": {"a": [MK]}}):
            r = self.c.post("/api/trochuyen", json=than, headers=H)
            self.assertEqual(r.status_code, 422)
            self.assertNotIn(MK, r.text)
            self.assertIn("loc", r.json()["detail"][0])

    def test_tep_thuong_khong_co_can_mk(self):
        self.assertNotIn("can_mk", self.tai(zip_({"a": b"1"})))

    def test_mk_sai_kieu(self):
        r, goi = self.gui(mk_nen={"a": {"b": 1}})
        self.assertEqual(r.status_code, 422)
        goi.assert_not_called()


if __name__ == "__main__":
    unittest.main()
