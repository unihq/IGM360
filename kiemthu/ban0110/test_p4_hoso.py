"""Bài kiểm 0.11.0 phần P4 – hồ sơ: mức gửi AI 4.000, rút gọn có báo (T25; phiếu dựng PD13; Bổ sung QĐ614 (1)–(3), QĐ617).

Hồ sơ lưu đủ (không cắt lúc ghi); đầu tệp gọi / xưng / lúc đặt luôn gửi; phần tự do vượt 4.000 ký tự thì rút theo bậc
+ 01 dòng báo trong lời dặn; không chặn lượt. Chuông hồ sơ vượt mức (Bổ sung QĐ614 (4); QĐ700 – chữ, mức, icon,
màn đích đã duyệt): khóa `hoso_vuot:<người>`, 01 dòng mở mỗi người, hết vượt thì đóng.
Dữ liệu tạm, 0 CLI, 0 mạng, 0 ghi `/dulieu` thật.
"""
import unittest
from unittest import mock

from maychu.dulieu import hoso
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import loidan, trochuyen
from kiemthu.ban0110.test_p3_xungho_loidan import NenDl

XUNGHO_MD = ("Người dùng muốn được gọi là «bạn», phần mềm xưng «tôi»; người dùng đổi cách xưng hô thì xưng theo"
             " cách mới và chèn khối ẩn xưng hô")
# CPO CHU-P4-CHOT (CDO chữ P4 mục 1c (1)) – ghim từng ký tự câu dặn khối ẩn (chữ gửi AI, QĐ617)
KHOI = 'Chỉ khi người dùng đổi cách xưng hô (xưng khác, hoặc bảo muốn được gọi khác), đặt 01 khối ẩn ở dòng cuối câu t'
KHOI += 'rả lời, đúng khuôn <!--IGM360_XUNGHO {"goi": "…", "xung": "…"}-->, trong đó goi là cách gọi người dùng, xung l'
KHOI += 'à cách phần mềm tự xưng, mỗi bên 01–02 tiếng chỉ chữ cái; không nhắc tới khối này trong câu trả lời.'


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
            # Đính chính Bổ sung QĐ614 (3) – B01-0110, CPO B01-0110-CHOT (cách A CDA): giữ phần đầu, cắt ở ký tự cuối còn vừa + "…"
            4001: ("đ" * 4001, 4000, 2),                                         # CDA đo: gửi 4.000, chưa gửi 2
            6039: ("\n".join(["e" * 150] * 40), 4000, 6039 - 3999),
            12000: ("\n".join([dong99] * 119 + [dong99 + "ạ"]), 4000, 8001),   # CDA đo: gửi 4.000, chưa gửi 8.001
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
        self.assertEqual(hoso.phan_gui("đ" * 4001)["tudo"], "đ" * 3999 + "…")
        self.assertEqual(hoso.phan_gui(None), {"tudo": "", "tong": 0, "con": 0})

    def test_pd13_giu_phan_dau(self):   # B01-0110 (thay test_pd13_bac_cuoi_giu_dong_dau – cách rút theo bậc đã bỏ)
        xen = "\n".join(("g" * 260) if i % 2 == 0 else ("h" * 20) for i in range(30))   # 15 × 260 + 15 × 20 xen kẽ
        self.assertEqual(len(xen), 4229)
        self.assertEqual((len(hoso.phan_gui(xen)["tudo"]), hoso.phan_gui(xen)["con"]), (4000, 230))   # CDA đo
        ca = [xen, "đ" * 4001, "\n".join(f"Dòng {i:03d} " + "x" * 90 for i in range(200)), "k" * 3997 + "  \n  " + "m" * 50]
        for goc in ca:
            with self.subTest(n=len(goc)):
                g = hoso.phan_gui(goc)
                self.assertLessEqual(len(g["tudo"]), 4000)                       # mọi ca ≤ 4.000
                self.assertTrue(g["tudo"].endswith("…"))
                dau = g["tudo"][:-1]
                self.assertTrue(goc.startswith(dau))                             # bỏ "…" là phần đầu bản gốc
                self.assertEqual(g["con"], len(goc) - len(dau))
                self.assertEqual(dau, goc[:3999].rstrip())                       # cắt ở ký tự cuối còn vừa, bỏ khoảng trắng cuối
                self.assertEqual(hoso.phan_gui(goc), g)                          # 02 lần gọi giống từng byte (QĐ617)
        self.assertFalse(hasattr(hoso, "BAC_RUT"))

    def test_pd13_lop_hai_trong_loi_dan(self):
        self.assertEqual(loidan.nap_hoso(None, self.dl), "")                    # không rõ người: không có lớp (2)
        md = loidan.nap_hoso(self.a18, self.dl).split("\n")                      # chưa có tệp → mặc định bạn / tôi
        self.assertEqual(md[0], XUNGHO_MD)
        self.assertEqual(md[1], KHOI)
        self.assertEqual(loidan.CHU_HOSO["khoi"], KHOI)
        self.assertEqual(len(KHOI), 320)
        self.assertEqual(md[2:], ["---", "goi: bạn", "xung: tôi", "---"])
        self.assertFalse(hoso.duong_hoso(self.a18, self.dl).exists())           # đọc không tạo tệp
        hoso.ghi_xungho(self.a18, "anh", "em", self.dl)
        a = loidan.ghep("trochuyen", self.a18, self.dl)
        b = loidan.ghep("trochuyen", self.a18, self.dl)
        self.assertEqual(a["codinh"].encode("utf-8"), b["codinh"].encode("utf-8"))   # giữ từng byte giữa 02 lượt (QĐ617)
        self.assertTrue(a["codinh"].startswith(loidan.CHU_DAN_TC + "\n\n" + "Người dùng muốn được gọi là «anh», phần mềm xưng «em»;"))   # QĐ711 PD111: + K19 trước hồ sơ; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
        self.assertNotIn(a["dong"], a["codinh"])
        # khuôn khối ẩn dặn AI khớp đúng bộ tách khối của máy chủ (PD08, F04)
        khoi = loidan.CHU_HOSO["khoi"]
        mau = khoi[khoi.index("<!--"):khoi.index("-->") + 3].replace('"goi": "…"', '"goi": "chị"').replace('"xung": "…"', '"xung": "em"')
        chu, moi = trochuyen._tach_khoi_xungho("Dạ.\n" + mau)
        self.assertEqual((chu, moi), ("Dạ.", {"goi": "chị", "xung": "em"}))

    def test_pd13_khong_chan_luot(self):
        self.dat_tudo("x" * 50000)
        ld = loidan.ghep("trochuyen", self.a18, self.dl)                         # lượt vẫn có lời dặn, không lỗi
        self.assertIn("Hồ sơ người dùng còn 46.001 ký tự chưa gửi do vượt mức 4.000.", ld["codinh"])   # B01-0110: 50.000 − 3.999

    def mo(self):
        return self.sql("Dulieu_Chinh", "SELECT trangthai, nguong, giatri, bang_nguon, dong_nguon_id FROM canhbao"
                        " WHERE khoa_chongtrung = ? ORDER BY tao_luc, rowid", (f"hoso_vuot:{self.a18}",))

    def test_pd13_chuong_vuot_muc(self):
        thongso.khoi_tao(self.dl)
        self.assertEqual(thongbao.LOAI["hoso_vuot"], ("xem", "user-round", "27", None, "Kỹ năng, quy tắc"))
        self.dat_tudo("ngắn")
        loidan.nap_hoso(self.a18, self.dl)
        self.assertEqual(self.mo(), [])                                           # chưa vượt: không mở dòng
        self.dat_tudo("x" * 5000)
        loidan.nap_hoso(self.a18, self.dl)
        self.assertEqual(self.mo(), [("moi", 4000, 5000, "nguoi", self.a18)])     # vượt: 01 dòng mở
        self.dat_tudo("x" * 6000)
        loidan.ghep("trochuyen", self.a18, self.dl)
        loidan.ghep("trochuyen", self.a18, self.dl)
        self.assertEqual(self.mo(), [("moi", 4000, 6000, "nguoi", self.a18)])     # vượt lần 02: chỉ cập nhật số
        ds = [x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "hoso_vuot"]
        self.assertEqual(len(ds), 1)
        self.assertEqual((ds[0]["muc"], ds[0]["icon"], ds[0]["di"], ds[0]["noi"]), ("xem", "user-round", "27", "Kỹ năng, quy tắc"))
        self.assertEqual(ds[0]["chu"], "Hồ sơ Người thử dài 6.000 ký tự, vượt mức gửi AI 4.000; phần vượt chưa gửi.")
        self.dat_tudo("y" * 4000)                                                 # đúng mức: hết vượt → đóng
        loidan.nap_hoso(self.a18, self.dl)
        self.assertEqual([r[0] for r in self.mo()], ["dadong"])
        self.assertEqual([x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "hoso_vuot"], [])
        self.dat_tudo("x" * 4001)                                                 # vượt lại: 01 dòng mở mới
        loidan.nap_hoso(self.a18, self.dl)
        self.assertEqual([r[0] for r in self.mo()], ["dadong", "moi"])

    def test_pd13_loi_chuong_khong_chan_luot(self):
        self.dat_tudo("x" * 5000)
        with mock.patch.object(thongbao, "bao_hoso", side_effect=RuntimeError("hỏng")), self.assertLogs("igm360.loidan", "WARNING"):
            ld = loidan.nap_hoso(self.a18, self.dl)
        self.assertTrue(ld.endswith("Hồ sơ người dùng còn 1.001 ký tự chưa gửi do vượt mức 4.000."))   # B01-0110: 5.000 − 3.999


if __name__ == "__main__":
    unittest.main()
