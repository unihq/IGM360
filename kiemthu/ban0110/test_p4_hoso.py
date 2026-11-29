"""Bài kiểm 0.11.0 phần P4 – hồ sơ: mức gửi AI 4.000, rút gọn có báo (T25; phiếu dựng PD13; Bổ sung QĐ614 (1)–(3), QĐ617).

Hồ sơ lưu đủ (không cắt lúc ghi); đầu tệp gọi / xưng / lúc đặt luôn gửi; phần tự do vượt 4.000 ký tự thì rút theo bậc
+ 01 dòng báo trong lời dặn; không chặn lượt. Chuông hồ sơ vượt mức (Bổ sung QĐ614 (4)): CHƯA làm ở phần này – xem báo cáo
P4 (thêm 01 loại chuông đổi bài đếm loại `ban0100/test_thongbao_loai.py`, cần tên loại ở ngăn Thông báo – chưa có chữ duyệt).
Dữ liệu tạm, 0 CLI, 0 mạng, 0 ghi `/dulieu` thật.
"""
import unittest

from maychu.dulieu import hoso
from maychu.hethong.mohinh import loidan, trochuyen
from kiemthu.ban0110.test_p3_xungho_loidan import NenDl

XUNGHO_MD = ("Người dùng muốn được gọi là «bạn», phần mềm xưng «tôi»; người dùng đổi cách xưng hô thì xưng theo"
             " cách mới và chèn khối ẩn xưng hô")


class KiemPD13(NenDl):
    def dat_tudo(self, tudo):
        """Ghi tệp hồ sơ có phần tự do rồi ghi xưng hô (ghi xưng hô phải giữ đủ phần tự do – không cắt lúc ghi)."""
        duong = hoso.duong_hoso(self.a18, self.dl)
        duong.parent.mkdir(parents=True, exist_ok=True)
        duong.write_text("---\ngoi: bạn\nxung: tôi\n---\n" + tudo, encoding="utf-8")
        hoso.ghi_xungho(self.a18, "anh", "em", self.dl)
        self.assertEqual(hoso.doc(self.a18, self.dl)["tudo"], tudo)          # (1) tệp giữ đủ
        return duong

    def test_pd13_hoso_4000(self):
        self.assertEqual(hoso.MUC_GUI, 4000)                                     # QĐ614: 01 hằng, số đã chốt
        dong99 = "ạ" * 99
        ca = {   # số ký tự phần tự do: (chữ, số ký tự gửi, số chưa gửi)
            3999: ("\n".join(["b" * 99] * 39 + ["c" * 99]), 3999, 0),
            4000: ("\n".join(["b" * 99] * 39 + ["c" * 100]), 4000, 0),
            4001: ("đ" * 4001, 101, 3901),                                       # bậc 1: còn 100 + "…"
            6039: ("\n".join(["e" * 150] * 40), 40 * 61 + 39, 6039 - 40 * 60 - 39),   # bậc 1 = 4.079 > 4.000 → bậc 2
            12000: ("\n".join([dong99] * 119 + [dong99 + "ạ"]), 64 * 61 + 63, 12000 - 64 * 60 - 63),   # bậc cuối: 64 dòng đầu
        }
        for n, (tudo, so_gui, con) in ca.items():
            with self.subTest(n=n):
                self.assertEqual(len(tudo), n)
                duong = self.dat_tudo(tudo)
                co = duong.stat().st_size
                g = hoso.phan_gui(hoso.doc(self.a18, self.dl))
                self.assertEqual((len(g["tudo"]), g["tong"], g["con"]), (so_gui, n, con))
                self.assertLessEqual(len(g["tudo"]), 4000)
                ld = loidan.nap_hoso(self.a18, self.dl)
                dau = ld.split("\n")[2:6]
                self.assertEqual(dau[:3], ["---", "goi: anh", "xung: em"])         # (2) đầu tệp luôn gửi
                self.assertTrue(dau[3].startswith("luc: 20"), dau[3])
                self.assertIn(g["tudo"], ld)
                bao = "Hồ sơ người dùng còn {} ký tự chưa gửi do vượt mức 4.000.".format(f"{con:,}".replace(",", "."))
                if con:
                    self.assertEqual(ld.split("\n")[-1], bao)                      # (3) 01 dòng báo, không cắt im lặng
                    self.assertEqual(ld.count("ký tự chưa gửi"), 1)
                else:
                    self.assertNotIn("chưa gửi", ld)
                    self.assertTrue(ld.endswith("\n" + tudo))
                self.assertEqual(duong.stat().st_size, co)                       # đọc / gửi không sửa tệp
                self.assertEqual(hoso.doc(self.a18, self.dl)["tudo"], tudo)
        self.assertEqual(hoso.phan_gui("đ" * 4001)["tudo"], "đ" * 100 + "…")
        self.assertEqual(hoso.phan_gui(None), {"tudo": "", "tong": 0, "con": 0})

    def test_pd13_bac_cuoi_giu_dong_dau(self):
        tudo = "\n".join(f"Dòng {i:03d} " + "x" * 90 for i in range(200))
        g = hoso.phan_gui(tudo)
        ra = g["tudo"].split("\n")
        self.assertEqual(ra[0][:9], "Dòng 000 ")
        self.assertTrue(all(d.endswith("…") and len(d) == 61 for d in ra))
        self.assertEqual([d[:8] for d in ra], [f"Dòng {i:03d}" for i in range(len(ra))])   # giữ dòng đầu, đúng thứ tự

    def test_pd13_lop_hai_trong_loi_dan(self):
        self.assertEqual(loidan.nap_hoso(None, self.dl), "")                    # không rõ người: không có lớp (2)
        md = loidan.nap_hoso(self.a18, self.dl).split("\n")                      # chưa có tệp → mặc định bạn / tôi
        self.assertEqual(md[0], XUNGHO_MD)
        self.assertEqual(md[2:], ["---", "goi: bạn", "xung: tôi", "---"])
        self.assertFalse(hoso.duong_hoso(self.a18, self.dl).exists())           # đọc không tạo tệp
        hoso.ghi_xungho(self.a18, "anh", "em", self.dl)
        a = loidan.ghep("trochuyen", self.a18, self.dl)
        b = loidan.ghep("trochuyen", self.a18, self.dl)
        self.assertEqual(a["codinh"].encode("utf-8"), b["codinh"].encode("utf-8"))   # giữ từng byte giữa 02 lượt (QĐ617)
        self.assertTrue(a["codinh"].startswith("Người dùng muốn được gọi là «anh», phần mềm xưng «em»;"))
        self.assertNotIn(a["dong"], a["codinh"])
        # khuôn khối ẩn dặn AI khớp đúng bộ tách khối của máy chủ (PD08, F04)
        khoi = loidan.CHU_HOSO["khoi"]
        mau = khoi[khoi.index("<!--"):].replace('"goi": "…"', '"goi": "chị"').replace('"xung": "…"', '"xung": "em"')
        chu, moi = trochuyen._tach_khoi_xungho("Dạ.\n" + mau)
        self.assertEqual((chu, moi), ("Dạ.", {"goi": "chị", "xung": "em"}))

    def test_pd13_khong_chan_luot(self):
        self.dat_tudo("x" * 50000)
        ld = loidan.ghep("trochuyen", self.a18, self.dl)                         # lượt vẫn có lời dặn, không lỗi
        self.assertIn("Hồ sơ người dùng còn 49.900 ký tự chưa gửi do vượt mức 4.000.", ld["codinh"])


if __name__ == "__main__":
    unittest.main()
