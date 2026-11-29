"""Bài kiểm 0.11.0 P12 – điều kiện CDA SOAT-P12-KQ (phiếu 18 mục 15.10) trước khi đẩy.

- E2: A43 xét trần theo LOẠI của bản ĐÃ SỬA (máy đặt kieu / Chủ chọn kieu): thân kỹ năng, phụ lục, quy tắc học > 12.000 · lõi
  phần gửi > mức chặn · cả tệp > 02 × mức chặn → lỗi như dừng sớm (có "Cách sửa:", 0 nút sửa, 0 mục tách), KHÔNG ghi tệp
  `_dexuat_sua/` (DocTaiLen đọc tiếp tới 02 × mức chặn khi kieu thiếu / lạ – CDA đồng ý kèm E2).
- E3: A45 lưu phụ lục trước, bộ quy tắc chung CUỐI; 01 tệp lưu lỗi → dừng, lõi giữ bản cũ (băm không đổi), trả `da_luu`.
0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm (không /dulieu).
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import CO_GIT
from kiemthu.ban0110.khung_p12 import CO_NODE, H, NenP12, bo_kieu, chay_kn, js_json, tep_kynang, tep_loi_dai
from maychu.dulieu import bonao
from maychu.hethong.mohinh import kynang, quytac

THAN_20K = "# Thân dài\n\n" + ("Bước làm dài của kỹ năng. " * 800)[:20000] + "\n"


class NenPD40b(NenP12):
    def setUp(self):
        super().setUp()
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="phan-tich-thu").encode(), self.ng, self.dl))

    def so_tep_dx(self) -> int:
        d = self.thu_muc_dx()
        return len(list(d.iterdir())) if d.exists() else 0

    def kiem_tu_choi(self, kq: dict, ma_loi: str) -> None:
        self.assertIn("loi", kq, kq)
        self.assertNotIn("ma_dx", kq)
        self.assertIn(ma_loi, [x["ma_loi"] for x in kq["loi"]])
        for x in kq["loi"]:
            if x["ma_loi"] in ("than_dai", "loi_vuot_chan", "tep_vuot_tran"):
                self.assertTrue(x.get("cach_sua"), x)                                 # có "Cách sửa:"
                self.assertIsNone(x.get("sua"), x)                                    # 0 nút sửa
        self.assertFalse(kq.get("tach"))                                              # 0 mục tách
        self.assertEqual(self.so_tep_dx(), 0)                                         # KHÔNG ghi tệp đề xuất


class KiemE2TranSauSua(NenPD40b):
    def test_e2_ky_nang_thieu_kieu_than_20000(self):
        """Mã đã có → máy tự đặt kieu kynang; mã mới + Chủ chọn kieu kynang: thân 20.000 > 12.000 → 422, 0 tệp."""
        for ma, kieu in (("phan-tich-thu", None), ("ke-hoach-moi", "kynang")):
            with self.subTest(ma=ma):
                chu = bo_kieu(tep_kynang(ma=ma, than=THAN_20K))
                self.kiem_tu_choi(kynang.tao_de_xuat(chu.encode(), self.ng, kieu=kieu, thumuc=self.dl), "than_dai")
        c = self.khach()
        r = c.post("/api/kynang/de_xuat?kieu=kynang", content=bo_kieu(tep_kynang(ma="ke-hoach-moi", than=THAN_20K)).encode(),
                   headers=H)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertIn("than_dai", [x["ma_loi"] for x in r.json()["detail"]["loi"]])
        self.assertEqual(self.so_tep_dx(), 0)

    def test_e2_loi_kieu_la_gui_60000(self):
        """Lõi "kieu" gần đúng (máy sửa thành quytac_chung) – phần gửi 60.000 > 50.000 → 422 loi_vuot_chan, 0 tệp, 0 tách."""
        chu = tep_loi_dai(60000).replace("kieu: quytac_chung", "kieu: quytac-chung")
        self.assertLess(len(chu), quytac.HE_SO_TRAN_TEP * quytac.muc_chan(self.dl))   # trong trần đọc 02 × mức chặn
        self.kiem_tu_choi(kynang.tao_de_xuat(chu.encode(), self.ng, thumuc=self.dl), "loi_vuot_chan")
        c = self.khach()
        for q in ("", "?tach=3"):
            with self.subTest(q=q):
                r = c.post("/api/kynang/de_xuat" + q, content=chu.encode(), headers=H)
                self.assertEqual(r.status_code, 422, r.text)
                ct = r.json()["detail"]
                self.assertIn("loi_vuot_chan", [x["ma_loi"] for x in ct["loi"]])
                self.assertFalse(ct.get("tach"))
                self.assertEqual(self.so_tep_dx(), 0)

    def test_e2_chu_chon_kieu_quytac_chung(self):
        """Lõi thiếu kieu, Chủ chọn kieu = quytac_chung – phần gửi 60.000 → như trên."""
        chu = bo_kieu(tep_loi_dai(60000))
        self.kiem_tu_choi(kynang.tao_de_xuat(chu.encode(), self.ng, kieu="quytac_chung", thumuc=self.dl), "loi_vuot_chan")
        r = self.khach().post("/api/kynang/de_xuat?kieu=quytac_chung", content=chu.encode(), headers=H)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual(self.so_tep_dx(), 0)

    def test_e2_trong_tran_van_tao_de_xuat(self):
        """Đối chứng: thân 11.000 (dưới 12.000) thiếu kieu, mã đã có → vẫn có bản đề xuất (01 tệp)."""
        than = "# Thân\n\n" + "x" * 11000 + "\n"
        kq = kynang.tao_de_xuat(bo_kieu(tep_kynang(ma="phan-tich-thu", than=than)).encode(), self.ng, thumuc=self.dl)
        self.assertIn("ma_dx", kq, kq)
        self.assertEqual(self.so_tep_dx(), 1)


class KiemE3ThuTuLuu(NenPD40b):
    def setUp(self):
        super().setUp()
        self.loi9 = tep_loi_dai(9000)
        self.assertNotIn("loi", kynang.tai_len(self.loi9.encode(), self.ng, self.dl))   # bản lõi cũ đang dùng
        self.p_loi = quytac.goc(self.dl) / bonao.TEP_LOI
        self.bam_cu = self.p_loi.read_bytes()

    def tao_tach(self, tach: list) -> str:
        """Bản đề xuất tách phụ lục; phụ lục tách ra thiếu mota / khinao (QĐ623) → điền như Chủ / AI viết lại để Duyệt được."""
        kq = kynang.tao_de_xuat(self.loi9.encode(), self.ng, tach=tach, thumuc=self.dl)
        self.assertIn("ma_dx", kq, kq)
        d = quytac.doc_de_xuat(kq["ma_dx"], self.dl)
        for x in d["tep"]:
            if x["kieu"] == "phuluc":
                x["moi"] = quytac.dat_truong(quytac.dat_truong(x["moi"], "mota", "Phụ lục tách thử."), "khinao",
                                             "Hành động – tra · Đối tượng – số liệu · Cách làm – đọc bảng")
        quytac.ghi_de_xuat(d, self.dl)
        self.assertTrue(quytac.xem_truoc(quytac.doc_de_xuat(kq["ma_dx"], self.dl), kynang.ma_dang_co(self.dl),
                                         kynang.ma_chuan_dang_co(self.dl), 50000)["duyet_duoc"])
        return kq["ma_dx"]

    def test_e3_phu_luc_loi_loi_giu_ban_cu(self):
        """Tách Phần 3, Phần 4 → bản đề xuất lõi + phụ lục; tệp lưu thứ 02 lỗi → dừng, lõi giữ bản cũ, `da_luu` = tệp đã lưu."""
        ma_dx = self.tao_tach([3, 4])
        kieu = [x["kieu"] for x in quytac.doc_de_xuat(ma_dx, self.dl)["tep"]]
        self.assertEqual(kieu[0], "quytac_chung")                                     # bản đề xuất ghi lõi trước…
        self.assertGreaterEqual(len(kieu), 2)
        that, goi = kynang.tai_len, []

        def gia(du_lieu, *a, **k):
            goi.append(quytac.doc_dau_tep(quytac.chuan_chu(du_lieu))["truong"]["kieu"][0])
            if len(goi) == 2:
                return {"loi": [{"dong": "Thân", "ma_loi": "gia_loi", "chu": "lỗi giả tệp thứ 02", "cach_sua": "x"}]}
            return that(du_lieu, *a, **k)

        with mock.patch.object(kynang, "tai_len", side_effect=gia):
            r = kynang.duyet_de_xuat(ma_dx, self.ng, self.dl)
        self.assertEqual(goi[0], "phuluc")                                            # …nhưng lưu phụ lục trước
        self.assertNotIn("quytac_chung", goi[:-1] if len(goi) > 1 else goi)
        self.assertIn("loi", r)
        self.assertEqual([x["kieu"] for x in r["da_luu"]], ["phuluc"])
        self.assertEqual(self.p_loi.read_bytes(), self.bam_cu)                        # lõi không bị cắt mục khỏi AI

    def test_e3_thu_tu_luu_khi_dat(self):
        """Lưu đủ: phụ lục trước, lõi cuối; A45 trả đủ tệp."""
        ma_dx = self.tao_tach([3])
        that, goi = kynang.tai_len, []

        def ghi(du_lieu, *a, **k):
            goi.append(quytac.doc_dau_tep(quytac.chuan_chu(du_lieu))["truong"]["kieu"][0])
            return that(du_lieu, *a, **k)

        with mock.patch.object(kynang, "tai_len", side_effect=ghi):
            r = kynang.duyet_de_xuat(ma_dx, self.ng, self.dl)
        self.assertNotIn("loi", r, r)
        self.assertEqual(goi, ["phuluc", "quytac_chung"])
        self.assertNotEqual(self.p_loi.read_bytes(), self.bam_cu)

    def test_e3b_tai_lai_khong_sinh_phu_luc_trung(self):
        """E3b (CDA 15.11 cách (a), CPO E3b-QD): dừng sau 01 phụ lục → tải lại lõi + tách lại cùng mục → duyệt: số phụ lục đang
        dùng = số mục tách, 0 mã "-2" cùng thân; phụ lục đã lưu dùng lại đúng mã, không tạo bản mới."""
        that, goi = kynang.tai_len, []

        def gia(du_lieu, *a, **k):
            goi.append(1)
            if len(goi) == 2:
                return {"loi": [{"dong": "Thân", "ma_loi": "gia_loi", "chu": "lỗi giả", "cach_sua": "x"}]}
            return that(du_lieu, *a, **k)

        with mock.patch.object(kynang, "tai_len", side_effect=gia):
            r = kynang.duyet_de_xuat(self.tao_tach([3, 4]), self.ng, self.dl)
        self.assertEqual(len(r["da_luu"]), 1)
        ma_cu = r["da_luu"][0]["ma"]
        self.assertEqual(self.p_loi.read_bytes(), self.bam_cu)
        ma_dx = self.tao_tach([3, 4])                                                 # tải lại tệp lõi cũ, tách lại cùng mục
        dx = quytac.doc_de_xuat(ma_dx, self.dl)
        pl = [x for x in dx["tep"] if x["kieu"] == "phuluc"]
        self.assertIn(ma_cu, [x["ma"] for x in pl])                                   # dùng lại đúng mã đã lưu
        r = kynang.duyet_de_xuat(ma_dx, self.ng, self.dl)
        self.assertNotIn("loi", r, r)
        dung = [t for t in quytac.ds_tep(self.dl) if t["kieu"] == "phuluc" and not t["ngung"]]
        self.assertEqual(len(dung), 2, [t["ma"] for t in dung])                       # = số mục tách
        self.assertFalse([t["ma"] for t in dung if t["ma"].endswith("-2")])
        than = [quytac.doc_dau_tep(quytac.chuan_chu(t["duong"].read_bytes()))["than"] for t in dung]
        self.assertEqual(len(set(than)), 2)                                           # 0 phụ lục trùng thân
        cu = next(x for x in r["tep"] if x["ma"] == ma_cu)
        self.assertEqual(cu["ban"], r["tep"][0]["ban"] if r["tep"][0]["ma"] == ma_cu else cu["ban"])
        self.assertEqual(len(quytac.cac_ban(next(t for t in dung if t["ma"] == ma_cu)["khoa"], self.dl)), 1)   # không tạo bản mới

    def test_e3_api_tra_da_luu(self):
        """A45 422 mang `da_luu` khi dừng giữa chừng."""
        ma_dx = self.tao_tach([3, 4])
        that, goi = kynang.tai_len, []

        def gia(du_lieu, *a, **k):
            goi.append(1)
            if len(goi) == 2:
                return {"loi": [{"dong": "Thân", "ma_loi": "gia_loi", "chu": "lỗi giả", "cach_sua": "x"}]}
            return that(du_lieu, *a, **k)

        with mock.patch.object(kynang, "tai_len", side_effect=gia):
            r = self.khach().post(f"/api/kynang/de_xuat/{ma_dx}/duyet", headers=H)
        self.assertEqual(r.status_code, 422, r.text)
        self.assertEqual([x["kieu"] for x in r.json()["detail"]["da_luu"]], ["phuluc"])
        self.assertEqual(self.p_loi.read_bytes(), self.bam_cu)


PL05_DAU = "Đã tải lên {so} phụ lục trước khi dừng:"   # CDO CHU-E3-KQ cột A (mục 1j) – TẠM (QĐ648)
PL05 = ("{ds}. Bộ quy tắc chung giữ bản đang dùng, chưa tách mục nào – AI không thiếu quy tắc. Sửa lỗi trên rồi tải tệp lên lại"
        " – máy dùng lại phụ lục đã tải, không tạo thêm phụ lục trùng.")


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemE3GiaoDien(unittest.TestCase):
    DX = {"ma_dx": "01J0000000000000000000000A", "het_han": "2026-11-30T03:00:00+07:00", "than_giu": True, "duyet_duoc": True,
          "da_sua": ["tach"], "tep": [{"so": 0, "kieu": "quytac_chung", "ma": "QT-THU-01", "ten": "Bộ quy tắc", "hang": [], "loi": []}]}

    def ve(self, dd) -> str:
        return chay_kn("KN.dx = " + js_json(self.DX) + "; KN.dxDung = " + js_json(dd) + ";"
                       " console.log(JSON.stringify(knKhoiTruocSau(KN.dx)));")

    def test_e3_pl05_duoi_dong_loi_tren_hang_nut(self):
        dd = {"ma_dx": self.DX["ma_dx"], "loi": [{"dong": "Thân", "ma_loi": "than_dai", "chu": "Thân · Dài quá", "cach_sua": "Rút thân."}],
              "da_luu": [{"kieu": "phuluc", "ma": "pl-a", "ten": "Số liệu thử", "ban": 1}, {"kieu": "phuluc", "ma": "pl-b", "ten": "Giá", "ban": 3}]}
        h = self.ve(dd)
        ds = "Phụ lục: Số liệu thử – bản 01, Phụ lục: Giá – bản 03"
        self.assertIn("<b>" + PL05_DAU.replace("{so}", "02") + "</b> " + PL05.replace("{ds}", ds), h)   # {so}, bản: 02 chữ số
        i_loi, i_pl, i_nut = h.index("Dài quá"), h.index("kn-pl05"), h.index("data-kn-duyet")
        self.assertLess(i_loi, i_pl)                                                   # dưới dòng lỗi
        self.assertLess(i_pl, i_nut)                                                   # trên hàng nút
        self.assertIn("lucide-info", h[h.rindex("<", 0, i_pl):i_nut])                  # icon info (như K18)

    def test_e3_khong_luu_phu_luc_khong_hien_pl05(self):
        h = self.ve({"ma_dx": self.DX["ma_dx"], "loi": [{"dong": 3, "ma_loi": "x", "chu": "Dòng 3 · lỗi", "cach_sua": "y"}], "da_luu": []})
        self.assertNotIn("kn-pl05", h)
        self.assertIn("lỗi", h)
        h = self.ve({"ma_dx": "01JKHAC0000000000000000000", "loi": [], "da_luu": [{"kieu": "phuluc", "ma": "a", "ten": "A", "ban": 1}]})
        self.assertNotIn("kn-pl05", h)                                                 # dòng của bản đề xuất khác: không hiện


if __name__ == "__main__":
    unittest.main()
