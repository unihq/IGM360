"""Bài kiểm 0.12.8 T128-11 – hỏi AI về tệp đã nạp, trọn đường cho mọi nhóm tệp: nạp ở Cổng nạp → "Hỏi AI về tệp này" → gửi tin →
chữ hoặc thông tin tệp tới AI (QĐ888, QĐ889, QĐ891). Drive giả, AI giả, 0 mạng, 0 CLI; số giả, tên giả."""
import bz2
import gzip
import lzma
import subprocess
import time
import unittest
from contextlib import closing
from unittest import mock

from kiemthu.ban0110.test_p6_thumuc_luot import docx_mau, pdf_mau
from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from kiemthu.ban0128.test_t12807_thongtin import DOCX, EXE
from kiemthu.ban0128.test_t12808_docthem import doan, odf, pptx
from kiemthu.ban0128.test_t12809_giainen import O, tar_, zip_
from maychu.dulieu import ketnoi
from maychu.hethong import loaitep
from maychu.hethong.mohinh import docchu, giainen, loidan, tepcuoc, trochuyen

C = docchu.CHU_DINHKEM
CHU = "Doanh thu giả 5.000"
OLE = bytes.fromhex("d0cf11e0a1b11ae1") + b"\0" * 600


class KiemMoiLoai(NenNap):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(giainen.shutil, "disk_usage", return_value=O(0, 0, 50 * 1024 ** 3)))

    def hoi(self, ten, than):
        """Nạp → hỏi → trả phần tệp AI nhận."""
        lo = self.nap(ten, than).json()["lonap_id"]
        kem = self.c.post(f"/api/congnap/lo/{lo}/hoi_ai", headers=H)
        self.assertEqual(kem.status_code, 200, kem.text)
        goi = mock.Mock(return_value={"chu": "Đã đọc", "nhatky_ai_id": None, "nguon": "thu"})
        that = trochuyen._chuan_bi_tep

        def doc(*a, **k):   # bước đọc tệp không được mở tiến trình con (lệnh git kiểm bộ não ở bước khác của lượt thì bình thường)
            with mock.patch.object(subprocess, "Popen") as p:
                kq = that(*a, **k)
            p.assert_not_called()
            return kq
        with mock.patch.object(trochuyen.congai, "goi", goi), mock.patch.object(trochuyen, "_chuan_bi_tep", side_effect=doc):
            r = self.c.post("/api/trochuyen", json={"noidung": "Trong tệp có gì?", "tep": [kem.json()["ma_tep"]]}, headers=H)
        self.assertEqual((r.status_code, r.json()["tra_loi"]["noidung"]), (200, "Đã đọc"), r.text)
        self.luot = self.dl / "tam_luot" / goi.call_args.kwargs["ma_luot"]
        return goi.call_args.kwargs["tep"]

    def test_moi_loai_deu_toi_ai(self):
        chu = CHU.encode()
        hang = f'<row r="1"><c r="A1" t="inlineStr"><is><t>{CHU}</t></is></c></row>'
        svg = f"<svg xmlns='x'><script>alert(1)</script><text>{CHU}</text></svg>".encode()
        o_ods = f'<table:table table:name="T"><table:table-row><table:table-cell><text:p>{CHU}</text:p></table:table-cell></table:table-row></table:table>'
        doc_duoc = {
            "a.xlsx": self.xlsx(hang), "a.csv": b"1," + chu, "a.md": b"# " + chu, "a.svg": svg, "a.html": b"<html>" + svg + b"</html>", "a.json": b'{"a": "' + chu + b'"}',
            "utf16.txt": CHU.encode("utf-16"), "a.pptx": pptx([doan(CHU)]), "a.odt": odf("odt", f"<text:p>{CHU}</text:p>"), "a.ods": odf("ods", o_ods),
            "a.zip": zip_({"trong.txt": chu}), "a.tar": tar_({"trong.txt": chu}), "a.txt.gz": gzip.compress(chu), "a.txt.bz2": bz2.compress(chu), "a.txt.xz": lzma.compress(chu),
            "cu.xls": OLE + CHU.encode("utf-16-le") + b"\0\0", "khong_duoi": b"\0\1" + chu + b"\0"}
        for ten, than in doc_duoc.items():
            with self.subTest(ten):
                k = self.hoi(ten, than)
                self.assertIn(CHU, k["chen"])
                self.assertIn(CHU, k["chen_cc"])
                self.assertIn(f"- {ten}: ", k["ds"], "khối thông tin tệp")
        k = self.hoi("a.docx", docx_mau(self.dl / "g.docx", DOCX).read_bytes())
        self.assertIn("Điều khoản giao hàng", k["chen"])
        self.assertIn("Trang mot", self.hoi("a.pdf", pdf_mau(["Trang mot co chu du dai de khong bi coi la trang quet anh"]))["chen"])

    def test_loai_chua_doc_noi_dung(self):
        """Tệp .xls, tệp chạy: AI biết loại tệp, có đoạn chữ dò được và biết đó chưa phải nội dung đầy đủ."""
        for ten, than, loai in (("cu.xls", OLE + "Workbook".encode("utf-16-le") + b"\0" * 40 + CHU.encode("utf-16-le") + b"\0\0", None), ("cai.exe", EXE, "exe")):
            with self.subTest(ten):
                k = self.hoi(ten, than)
                self.assertIn(C["chuoi_dau"], k["chen"])
                if loai:
                    self.assertIn(loaitep.ten_loai(loai), k["ds"])

    def test_anh(self):
        k = self.hoi("a.png", b"\x89PNG\r\n\x1a\n" + b"\0" * 40)
        self.assertEqual(k["anh"], ["a.png"])
        self.assertIn(C["chen_anh"], k["chen"])

    def test_z7_ban_giai_chi_o_luot_va_cho_giu(self):
        """Bản giải nén không thành lô mới, không lên Drive, chỉ ở thư mục lượt và chỗ giữ của đúng tin (QĐ1111); sau 03 ngày chỉ còn chỗ
        giữ; xóa hẳn cuộc thì hết."""
        self.hoi("a.zip", zip_({"mot.txt": CHU, "hai.txt": "hai"}))
        self.assertEqual(([x[2] for x in self.b02()], len(self.b01()), len(self.gia.goi)), (["a.zip"], 1, 1))
        giai = [x for x in self.dl.rglob("*") if x.is_file() and ".n0" in x.name]
        with closing(ketnoi.mo("Bot", self.dl)) as cn:
            ht, tin = cn.execute("SELECT hoithoai_id, id FROM tinnhan WHERE vai = 'nguoi'").fetchone()
        giu = tepcuoc.cho(ht, tin, self.dl)
        self.assertEqual({x.parent for x in giai}, {self.luot, giu})
        self.assertGreaterEqual(len(giai), 2)
        self.assertEqual(self.tep_tam(), [])
        loidan.don_tam_luot(self.dl, time.time() + loidan.GIU_GIAY + 3_600)
        self.assertFalse(self.luot.exists())
        self.assertEqual({x.parent for x in self.dl.rglob("*") if x.is_file() and ".n0" in x.name}, {giu})
        tepcuoc.xoa_cuoc(ht, self.dl)
        self.assertEqual([x for x in self.dl.rglob("*") if x.is_file() and ".n0" in x.name], [])


if __name__ == "__main__":
    unittest.main()
