"""T1210-16 (QĐ1119, QĐ1120, QĐ1126): nhãn tệp trong cuộc trò chuyện hỏng thì chuông báo chủ cuộc, mỗi tệp 01 lần; gửi lại tệp, xóa cuộc
thì tự hết. Nhãn hỏng không làm ngừng dọn, không làm kẹt "Xóa vĩnh viễn"."""
import json
import re
import shutil
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from kiemthu.ban01210.test_t121015_tep_cuoc import A, B, KiemTepAi, Nen
from maychu.dulieu import ketnoi
from maychu.hethong import antoan
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import loidan, tepcuoc, trochuyen

NB = "\xa0"
PHU = "Cuộc “{}”. Gửi lại tệp vào cuộc này. Không cần nữa thì xóa cuộc."
PHU_AI = "Cuộc “{}”. Nhờ AI tạo lại trong cuộc này. Không cần nữa thì xóa cuộc."


class Chung:
    def ghi(self, cau, ts=(), ten="Bot"):
        with closing(ketnoi.mo(ten, self.dl)) as cn:
            cn.execute(cau, ts)

    def doc_ds(self, cau, ts=(), ten="Bot"):
        with closing(ketnoi.mo(ten, self.dl)) as cn:
            return cn.execute(cau, ts).fetchall()

    def chu(self, ht):
        return self.doc_ds("SELECT nguoidung_id, tieude FROM hoithoai WHERE id = ?", (ht,))[0]

    def tin_tep(self, ht, vai="nguoi"):
        return [r[0] for r in self.doc_ds("SELECT id FROM tinnhan WHERE hoithoai_id = ? AND vai = ? AND tep_json IS NOT NULL ORDER BY luc, rowid", (ht, vai))]

    def hong(self, tin, **k):
        """Sửa nhãn: khóa của tệp đầu (`ma_tep`, `ten`), hoặc `ca` = cả danh sách."""
        if "ca" in k:
            self.ghi("UPDATE tinnhan SET tep_json = ? WHERE id = ?", (k["ca"], tin))
        for x, v in k.items():
            if x != "ca":
                self.ghi(f"UPDATE tinnhan SET tep_json = json_set(tep_json, '$[0].{x}', ?) WHERE id = ?", (v, tin))

    def vong(self, n=3):
        for _ in range(n):
            kq = tepcuoc.dong_bo(self.dl)
        return kq

    def bao(self, nguoi):
        return [x for x in thongbao.danh_sach(nguoi, self.dl)["ds"] if x["loai"] == "tep_hong"]

    def dong(self):
        return [r[0] for r in self.doc_ds("SELECT trangthai FROM canhbao WHERE khoa_chongtrung LIKE 'tep_hong:%' ORDER BY rowid", ten="Dulieu_Chinh")]


class KiemNguoiGui(Chung, Nen):
    def mot(self, ten="Bao_cao_thang_11.xlsx.csv", than=A, ht=None):
        ht = self.gui("Doanh thu tháng 11", [self.tai(ten, than)], ht)[0]["hoithoai_id"]
        return ht, self.tin_tep(ht)[-1], *self.chu(ht)

    def test_ma_tep_hong(self):
        for v in ("hong", None, 5):
            with self.subTest(v):
                ht, tin, ng, ten = self.mot()
                n = len(self.bao(ng))
                self.assertEqual((self.vong(1)["loi"], len(self.bao(ng))), (0, n))
                self.hong(tin, ma_tep=v)
                self.vong()
                x = next(x for x in self.bao(ng) if x["cuoc"] == ht)
                self.assertEqual((len(self.bao(ng)), x["chu"], x["phu"]), (n + 1, "Không mở được tệp “Bao_cao_thang_11.xlsx.csv”", PHU.format(ten)))
                self.assertEqual((x["muc"], x["icon"], x["di"], x["noi"], x["moi"]), ("xem", "file-x", "08", "Trò chuyện AI", True))

    def test_dong_bao_sai_khoa_thi_bo_qua(self):
        """01 dòng báo sai dạng khóa không làm hỏng cả chuông, không làm ngừng báo tệp khác."""
        ht, tin, ng, _ = self.mot()
        self.hong(tin, ma_tep="hong")
        self.vong(1)
        cot = [r[1] for r in self.doc_ds("PRAGMA table_info(canhbao)", ten="Dulieu_Chinh")]
        for i, k in enumerate(("tep_hong:abc", "tep_hong:", "tep_hong:a:b:c")):
            chon = ", ".join({"id": f"'SAI{i}'", "khoa_chongtrung": f"'{k}'"}.get(c, c) for c in cot)
            self.ghi(f"INSERT INTO canhbao ({', '.join(cot)}) SELECT {chon} FROM canhbao WHERE khoa_chongtrung LIKE 'tep_hong:%:0'", ten="Dulieu_Chinh")
        self.assertEqual([x["cuoc"] for x in self.bao(ng)], [ht])
        ht2, tin2, _, _ = self.mot("khac.csv", B)
        self.hong(tin2, ma_tep="hong")
        self.vong()
        self.assertEqual({x["cuoc"] for x in self.bao(ng)}, {ht, ht2})

    def test_ba_tep_hong_hai(self):
        ht = self.gui("Xem", [self.tai("a.csv", A), self.tai("b.csv", B), self.tai("c.csv", b"x,y\n1,2\n")])[0]["hoithoai_id"]
        tin, ng = self.tin_tep(ht)[0], self.chu(ht)[0]
        self.ghi("UPDATE tinnhan SET tep_json = json_set(tep_json, '$[0].ma_tep', 'x', '$[2].ma_tep', 'y') WHERE id = ?", (tin,))
        self.vong()
        self.assertEqual(sorted(x["chu"] for x in self.bao(ng)), ["Không mở được tệp “a.csv”", "Không mở được tệp “c.csv”"])

    def test_khong_biet_ten(self):
        """Danh sách hỏng, sai dạng, trống, thiếu tên: 01 báo nêu giờ, ngày gửi. Tệp gửi trước lúc báo không tính, gửi sau thì hết."""
        for ca in ("{hong", "[]", "", '{"ten": "a.csv"}', "5", '[{"ma_tep": "%s"}]' % ("a" * 64), "[7]", '[{"ten": 3}]'):
            with self.subTest(ca):
                ht, tin, ng, ten = self.mot()
                self.mot("khac.csv", B, ht)
                self.ghi("UPDATE tinnhan SET luc = '2026-12-26T09:15:00+07:00' WHERE id = ?", (tin,))
                self.hong(tin, ca=ca)
                self.vong()
                ds = [x for x in self.bao(ng) if x["cuoc"] == ht]
                self.assertEqual([(x["chu"], x["phu"]) for x in ds], [(f"Không mở được tệp trong tin gửi 09:15{NB}ngày{NB}26/12/2026", PHU.format(ten))])
                self.mot("moi.csv", b"p,q\n3,4\n", ht)
                self.assertEqual([x for x in self.bao(ng) if x["cuoc"] == ht], [])
                n = len(self.dong())
                self.vong()
                self.assertEqual((set(self.dong()), len(self.dong())), ({"dadong"}, n))

    def test_gui_lai_dung_ten(self):
        ht, tin, ng, _ = self.mot("a.csv")
        self.hong(tin, ma_tep="hong")
        self.vong()
        self.mot("khac.csv", B, ht)
        self.vong(1)
        self.assertEqual(len(self.bao(ng)), 1)
        self.mot("a.csv", A, ht)
        self.assertEqual(self.bao(ng), [])                       # hết ngay lúc mở chuông, không chờ vòng giờ
        self.vong()
        self.hong(self.tin_tep(ht)[-1], ten="doi.csv")           # đã đóng thì không báo lại
        self.vong()
        self.assertEqual((self.bao(ng), self.dong()), ([], ["dadong"]))

    def test_du_lieu_lanh_khong_bao(self):
        """Nhãn lành, tệp đã hết hạn hoặc ổ đang bận: 0 báo."""
        ht, _, ng, _ = self.mot()
        self.vong()
        with mock.patch.object(tepcuoc, "dat", side_effect=PermissionError("bận")):
            self.vong()
        shutil.rmtree(self.dl / "tep_cuoc" / ht)
        self.don()
        self.vong()
        self.assertEqual((self.bao(ng), self.dong()), ([], []))

    def test_xoa_cuoc_lay_lai_tua_lai(self):
        ht, tin, ng, _ = self.mot()
        self.hong(tin, ma_tep="hong")
        self.vong()
        trochuyen.doi_trangthai(ht, ng, "xoa", self.dl)
        self.assertEqual(self.bao(ng), [])
        self.vong()
        trochuyen.doi_trangthai(ht, ng, "khoi_phuc", self.dl)
        self.vong()
        self.assertEqual((self.bao(ng), self.dong()), ([], ["dadong"]))
        ht2, tin2, _, _ = self.mot()
        self.hong(tin2, ca="{")
        self.vong()
        self.assertEqual(len(self.bao(ng)), 1)
        trochuyen.tua_lai(tin2, ng, self.dl)
        self.assertEqual(self.bao(ng), [])
        self.vong()
        self.assertEqual(self.dong(), ["dadong"] * 2)

    def test_cho_kiem_khong_mo_khong_dong(self):
        ht, tin, ng, _ = self.mot()
        self.hong(tin, ma_tep="hong")
        with mock.patch.object(antoan, "dang_cho_kiem", return_value=True):
            self.vong()
        self.assertEqual(self.dong(), [])
        self.vong()
        self.mot("Bao_cao_thang_11.xlsx.csv", A, ht)
        with mock.patch.object(antoan, "dang_cho_kiem", return_value=True):
            self.vong()
        self.assertEqual(self.dong(), ["moi"])

    def test_chi_chu_cuoc_thay(self):
        ht, tin, ng, _ = self.mot()
        self.hong(tin, ma_tep="hong")
        self.vong()
        self.assertEqual((thongbao.danh_sach(ng, self.dl)["so_moi"], len(self.bao(ng))), (1, 1))
        khac = thongbao.danh_sach("NGUOI-KHAC", self.dl)
        self.assertEqual((khac["ds"], khac["so_moi"]), ([], 0))
        self.assertIsNone(thongbao.doc_1(self.bao(ng)[0]["id"], "NGUOI-KHAC", self.dl))
        self.assertTrue(thongbao.doc_1(self.bao(ng)[0]["id"], ng, self.dl)["ok"])
        self.assertEqual(self.c.get("/api/trochuyen/" + self.bao(ng)[0]["cuoc"]).status_code, 200)     # bấm vào mở đúng cuộc
        thongso.dat_loai_tat("tep_hong", False, "hethong", self.dl)
        self.assertEqual((self.bao(ng)[0]["tat"], thongbao.danh_sach(ng, self.dl)["so_moi"]), (True, 0))

    def test_viec_nen_hong_van_don(self):
        """01 dòng việc nền có kết quả hỏng: vẫn giữ bù, vẫn dọn."""
        ht, _, _, _ = self.mot()
        shutil.rmtree(self.dl / "tep_cuoc" / ht)
        self.ghi("UPDATE viecnen SET ketqua_json = '{hong'", ten="Viecnen")
        la = self.dl / "tep_cuoc" / ("K" * 20) / ("T" * 20)
        la.mkdir(parents=True)
        self.assertEqual(tepcuoc.dong_bo(self.dl), {"giu": 1, "xoa": 1, "loi": 0})

    def test_ten_luot_hong_van_xoa_vinh_vien(self):
        ht, tin, _, _ = self.mot()
        (self.dl / "tep_cuoc" / ht / "_luot" / "hong hong").touch()
        la = self.dl / "tep_cuoc" / ht / ("T" * 20)
        la.mkdir()
        self.assertEqual(tepcuoc.dong_bo(self.dl)["xoa"], 1)     # vẫn dọn tin sót cùng cuộc
        self.assertEqual(self.xoa(ht), {"xoa_vinh_vien": True})
        self.assertFalse((self.dl / "tep_cuoc" / ht).exists())

    def test_loi_khi_bao_van_don(self):
        self.mot()
        la = self.dl / "tep_cuoc" / ("K" * 20) / ("T" * 20)
        la.mkdir(parents=True)
        with mock.patch.object(tepcuoc, "con_hong", side_effect=OSError("bận")):
            self.assertEqual(tepcuoc.dong_bo(self.dl)["xoa"], 1)


class KiemAiTao(Chung, KiemTepAi):
    def mat(self, ht, tin, luot="../hong"):
        shutil.rmtree(self.dl / "tep_cuoc" / ht)
        self.ghi("UPDATE tinnhan SET phu_json = json_set(phu_json, '$.luot_goc', ?) WHERE id = ?", (luot, tin))

    def test_ma_luot_hong(self):
        ht, tin = self.tao(A, ten="Tong_hop.csv")
        ng, ten = self.chu(ht)
        self.vong()
        self.assertEqual(self.bao(ng), [])
        self.ghi("UPDATE tinnhan SET phu_json = json_set(phu_json, '$.luot_goc', '../hong') WHERE id = ?", (tin,))
        self.vong()
        self.assertEqual(self.bao(ng), [], "tệp đã cất thì vẫn mở được")
        self.mat(ht, tin)
        with mock.patch.object(tepcuoc, "_da_cat", side_effect=PermissionError("bận")):
            self.vong()
        self.assertEqual(self.dong(), [], "ổ bận thì chưa rõ, không báo")
        self.vong()
        self.assertEqual([(x["chu"], x["phu"], x["cuoc"]) for x in self.bao(ng)], [("Không mở được tệp AI tạo “Tong_hop.csv”", PHU_AI.format(ten), ht)])
        self.tao(B, ht, ten="Tong_hop.csv")
        self.vong()
        self.assertEqual((self.bao(ng), self.dong()), ([], ["dadong"]))

    def test_mat_ca_ten(self):
        """Tệp AI tạo mất tên, mất cả danh sách: dòng đậm nêu giờ gửi, dòng dưới nhờ AI tạo lại (QĐ1126)."""
        for ca in ('[{"ten": 3}]', "{hong"):
            with self.subTest(ca):
                ht, tin = self.tao(A)
                ng, ten = self.chu(ht)
                self.ghi("UPDATE tinnhan SET luc = '2026-12-26T09:15:00+07:00' WHERE id = ?", (tin,))
                self.hong(tin, ca=ca)
                self.vong()
                self.assertEqual([(x["chu"], x["phu"]) for x in self.bao(ng) if x["cuoc"] == ht],
                                 [(f"Không mở được tệp trong tin gửi 09:15{NB}ngày{NB}26/12/2026", PHU_AI.format(ten))])

    def test_mat_ca_ten_ai_tao_lai_thi_het(self):
        """Tin AI mất tên: tệp lành AI tạo sau lúc báo thì hết, tạo trước lúc báo không tính. Tin người gửi mất tên vẫn chờ người gửi."""
        ht, tin = self.tao(A)
        ng = self.chu(ht)[0]
        self.tao(B, ht, ten="truoc.csv")
        self.hong(tin, ca="{hong")
        self.vong()
        self.assertEqual(len(self.bao(ng)), 1, "tệp AI tạo trước lúc báo không tính")
        self.tao(b"p,q\n3,4\n", ht, ten="lam_lai.csv")
        self.assertEqual(self.bao(ng), [])
        self.vong()
        self.assertEqual(self.dong(), ["dadong"])
        gui = self.doc_ds("SELECT id FROM tinnhan WHERE hoithoai_id = ? AND vai = 'nguoi' ORDER BY rowid DESC", (ht,))[0][0]
        self.hong(gui, ca="{hong")
        self.vong()
        self.tao(b"r,s\n5,6\n", ht, ten="khac.csv")
        self.vong()
        self.assertEqual((len(self.bao(ng)), self.dong()), (1, ["dadong", "moi"]), "tin người gửi vẫn chờ người gửi")

    def test_phu_hong_ten_hong(self):
        ht, tin = self.tao(A)
        ng = self.chu(ht)[0]
        self.hong(tin, ten="../bao_cao.csv")
        self.vong()
        self.assertEqual([x["chu"] for x in self.bao(ng)], ["Không mở được tệp AI tạo “bao_cao.csv”"])


for _t in [t for t in dir(KiemTepAi) if t.startswith("test")]:      # chỉ mượn cách dựng, không chạy lại bài của lớp nền
    setattr(KiemAiTao, _t, None)


class KiemGiaoDien(unittest.TestCase):
    def test_ten_loai_va_ngat_dong(self):
        js = (Path(__file__).resolve().parents[2] / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        self.assertIn("tep_hong: 'Tệp không mở được'", js)
        self.assertRegex(js, r"ngatTb = \(x, h\) => x\.loai === 'tep_hong' \? h\.replace\(/_/g, '_<wbr>'\)")


del Nen, KiemTepAi
if __name__ == "__main__":
    unittest.main()
