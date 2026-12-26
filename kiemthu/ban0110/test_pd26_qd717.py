"""Bài kiểm 0.11.0 P7 sửa theo QĐ717 (anh "B. Chặn 50.000"; CPO QD717, QD717-KC-CHOT, QD717-CHU-NHAN; CDA phiếu 18 mục 13):
lõi bộ quy tắc chung – PHẦN GỬI AI (`cat_phan_gui`) vượt mức chặn (thông số, mặc định 50.000) → không nhận; cả tệp vượt
02 × mức chặn → không nhận, câu riêng. K-c1 đếm phần gửi tăng dần = đúng `len(cat_phan_gui)`; K-c2 / K-c3 dừng đọc sớm,
không giữ / không ghi phần còn lại; K-c4 mức đọc MỖI lần tải, lạ / ≤ 0 → 50.000. Chữ Q22–Q26 cột A (TẠM) ghim từng ký tự.
"""
import tracemalloc
import unittest
from datetime import date, timedelta
from unittest import mock

from kiemthu.ban0110.khung_p7 import NenP7, tep_loi
from kiemthu.ban0110.test_pd26_doc_khoi import doc_khoi
from maychu.dulieu import bonao
from maychu.hethong.caidat import thongso
from maychu.hethong.mohinh import kynang, quytac

H = {"X-IGM360": "1"}
Q = {   # Danhsach_Chu_Tam_0110.md mục 1h – cột A (CDO), nguyên văn
    "Q22": "Báo khi bộ quy tắc chung dài quá",
    "Q23": "Không nhận bộ quy tắc chung dài quá",
    "Q24": "Thân · Phần gửi AI dài {so} ký tự, tối đa {toida}",
    "Q24_sua": "Tách mục dài sang phụ lục rồi tải lại. AI đọc phụ lục khi cần.",          # QĐ1091
    "Q25": "Cả tệp · Dài {so} ký tự, tối đa {toida}",
    "Q25_sua": "Rút {n} ký tự ở mục dài nhất: {mục} {số} ký tự.",
    "Q24_som": "Thân · Phần gửi AI dài quá {toida} ký tự",   # Q24-SOM, Q25-SOM cột A (CPO CHU-DUNGSOM-NHAN)
    "Q25_som": "Cả tệp · Dài quá {toida} ký tự",
    "Q25_som_sua": "Rút gọn mục Cách dùng, Lịch sử rồi tải lại. 02 mục này không gửi AI.",          # QĐ1091
    "Q26": "Mức báo ({canh} ký tự) đang lớn hơn mức không nhận ({chan} ký tự) nên sẽ không có cảnh báo trước khi tệp bị"
           " chặn. Nên đặt mức báo nhỏ hơn.",
}


def so(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def loi_gui(n_gui: int, lich_su: int = 0) -> str:
    """Tệp lõi có phần gửi đúng `n_gui` ký tự (tính bằng `cat_phan_gui`), Lịch sử dài `lich_su` ký tự (không gửi)."""
    td = "# BỘ QUY TẮC THỬ"
    dau = "## Phần 1. Mục 1\n\n"
    con = n_gui - len(td) - 2 - len(dau)
    chu = ("---\nkieu: quytac_chung\nma: QT-THU-01\nten: Bộ quy tắc thử\n---\n\n" + td + "\n\n## Cách dùng\n\nĐọc.\n\n"
           + dau + "ệ" * con + "\n\n## Lịch sử\n\n" + "l" * lich_su + "\n")
    assert len(quytac.cat_phan_gui(chu)) == n_gui
    return chu


class KiemQD717(unittest.TestCase):
    def test_chu_q22_q26_cot_a(self):
        self.assertEqual(thongso.CHU_QUYTAC_TAM, Q)
        d = {x[0]: x for x in thongso.DANHMUC}
        self.assertEqual(d["quytac_chung_muc_canhbao"][2:6], (Q["Q22"], "so", "ký tự", "8000"))
        self.assertEqual(d["quytac_chung_muc_chan"][2:6], (Q["Q23"], "so", "ký tự", "50000"))
        ten = [x[0] for x in thongso.DANHMUC]
        self.assertEqual(ten.index("quytac_chung_muc_chan"), ten.index("quytac_chung_muc_canhbao") + 1)   # ngay dưới

    def test_kc1_dem_tang_dan_dung_cat_phan_gui(self):
        mau = [tep_loi(), loi_gui(5_000, 300),
               tep_loi().replace("# BỘ QUY TẮC THỬ\n", "") + "\n# Tiêu đề sau cùng\n",          # tiêu đề nằm sau phần gửi
               tep_loi(than_phan=["## Phần 1. A\n\nx  \n\n\n", "## Phần 2. B\n# không phải mục\n  \n"], lich_su=False),
               tep_loi().replace("## Phần 1.", "## Mục 1."),                                      # thiếu mốc → 0
               tep_loi(lich_su=False) + "   \n\n"]
        for chu in mau:
            for co in (1, 3, 7, 4096):
                d = quytac.DocTaiLen()
                b = chu.replace("\n", "\r\n").encode()
                for i in range(0, len(b), co):
                    self.assertIsNone(d.them(b[i:i + co]))
                self.assertEqual(d.xong(), {"chu": chu})
                self.assertEqual(d.dem_gui(), len(quytac.cat_phan_gui(chu)), (co, chu[-60:]))

    def test_kc2_50000_nhan_50001_khong(self):
        a, b = loi_gui(50_000), loi_gui(50_001)
        self.assertEqual(quytac.kiem_khuon(a, None, 50_000), [])
        self.assertEqual(doc_khoi(a.encode(), 4096)[0], {"chu": a})
        self.assertEqual(quytac.kiem_khuon(b, None, 50_000), [{
            "dong": "Thân", "ma_loi": "loi_vuot_chan", "chu": "Thân · Phần gửi AI dài 50.001 ký tự, tối đa 50.000",
            "cach_sua": Q["Q24_sua"]}])
        kq, da = doc_khoi(b.encode(), 4096)                                                # dừng sớm
        self.assertEqual(kq["loi"], [{"dong": "Thân", "ma_loi": "loi_vuot_chan",
                                      "chu": "Thân · Phần gửi AI dài quá 50.000 ký tự",   # Q24-SOM (CPO CHU-DUNGSOM-NHAN)
                                      "cach_sua": Q["Q24_sua"]}])
        self.assertTrue(kq["dung_som"])

    def test_kc3_ca_tep_vuot_tran(self):
        chu = loi_gui(1_000, 120_000)                                                      # phần gửi nhỏ, Lịch sử dài
        self.assertGreater(len(chu), 100_000)
        loi = quytac.kiem_khuon(chu, None, 50_000)
        self.assertEqual([(x["dong"], x["ma_loi"]) for x in loi], [("Cả tệp", "tep_vuot_tran")])
        self.assertEqual(loi[0]["chu"], f"Cả tệp · Dài {so(len(chu))} ký tự, tối đa 100.000")
        dai_ls = len("## Lịch sử") + 2 + 120_000 + 1                                     # mục tính cả dòng tên mục
        self.assertEqual(loi[0]["cach_sua"], f"Rút {so(len(chu) - 100_000)} ký tự ở mục dài nhất: Lịch sử {so(dai_ls)} ký tự.")
        kq, _ = doc_khoi(chu.encode(), 4096)
        self.assertEqual(kq["loi"][0]["chu"], "Cả tệp · Dài quá 100.000 ký tự")   # Q25-SOM
        self.assertEqual(kq["loi"][0]["cach_sua"], "Rút gọn mục Cách dùng, Lịch sử rồi tải lại. 02 mục này không gửi AI.")          # QĐ1091
        # khối đầu tệp không đóng: cũng dừng ở trần cả tệp
        kq, _ = doc_khoi(("---\nkieu: kynang\n" + "x: y\n" * 30_000).encode(), 4096)
        self.assertEqual(kq["loi"][0]["ma_loi"], "tep_vuot_tran")

    def test_kc2_kc3_tep_rat_lon_dung_som_bo_nho(self):
        """Lõi ~300 MB sinh bằng luồng (phần gửi dài mãi / Lịch sử dài mãi) → dừng sớm, đỉnh bộ nhớ không theo cỡ tệp."""
        dau = loi_gui(1_000).split("## Lịch sử")[0]
        for dong_lap, ma in (("ệ" * 21_845 + "a", "loi_vuot_chan"), (None, "tep_vuot_tran")):
            khoi_dau = (dau if dong_lap else dau + "## Lịch sử\n\n").encode()
            khoi = (dong_lap or "l" * 65_535 + "\n").encode()
            tong = 300 * 1024 * 1024 // len(khoi)
            tracemalloc.start()
            try:
                d, so_khoi, kq = quytac.DocTaiLen(), 0, None
                for k in [khoi_dau] + [None] * tong:
                    so_khoi += 1
                    kq = d.them(k if k is not None else khoi)
                    if kq is not None:
                        break
                _, dinh = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            self.assertEqual(kq["loi"][0]["ma_loi"], ma)
            self.assertLess(so_khoi, 10)
            self.assertLess(dinh, 3 * 1024 * 1024)

    def test_kc4_muc_la_ve_mac_dinh(self):
        for gt in ("0", "-5", "abc", None, "1e400"):
            with mock.patch.object(thongso, "doc_mot", return_value=gt):
                self.assertEqual(quytac.muc_chan(), 50_000, gt)
                self.assertEqual(quytac.muc_canh_bao(), 8_000, gt)
        self.assertEqual(quytac.DocTaiLen(0).muc_chan, 50_000)


class KiemDungSomKhongLapSo(unittest.TestCase):
    """CPO CHU-DUNGSOM-NHAN (CDO mục 1h Q24-SOM, Q25-SOM, K-SOM): dừng đọc sớm thì câu ghi "dài quá {toida}" – số mức chỉ
    xuất hiện 01 lần (bản đầu 88da34a ghép "hơn <mức>" vào {so} → "dài hơn 50.000 ký tự, tối đa 50.000")."""

    def test_cau_dung_som_khong_lap_so(self):
        from maychu.hethong.mohinh import quytac
        for d, so in ((quytac.loi_vuot_chan(None, 50000), "50.000"), (quytac.loi_vuot_tran(None, 100000), "100.000")):
            self.assertEqual(d["chu"].count(so), 1, d["chu"])
            self.assertNotIn("tối đa", d["chu"])
            self.assertTrue(d["cach_sua"])
        k = quytac.CHU_KHUON_TAM["than_dai_som"].format(toida="12.000")
        self.assertEqual((k.count("12.000"), "tối đa" in k), (1, False))
        d = quytac.loi_vuot_chan("51.234", 50000)   # đọc hết (có số thật) → vẫn câu Q24 cột A
        self.assertEqual(d["chu"], "Thân · Phần gửi AI dài 51.234 ký tự, tối đa 50.000")


class KiemQD717Thongso(NenP7):
    def doi(self, ten: str, gt: str) -> None:
        mai = (date.fromisoformat(thongso._hom_nay()) + timedelta(days=1)).isoformat()
        self.assertEqual(thongso.dat(ten, gt, mai, nguoi=self.ng, thumuc=self.dl), {"ok": True})
        self.enterContext(mock.patch.object(thongso, "_hom_nay", return_value=mai))

    def test_doi_muc_chan_20000_luat_theo_muc_moi(self):
        self.can_git()
        chu = loi_gui(25_000)
        self.assertNotIn("loi", kynang.tai_len(chu.encode(), self.ng, self.dl))           # 25.000 < 50.000: nhận
        self.doi(quytac.TEN_MUC_CHAN, "20000")
        self.assertEqual(quytac.muc_chan(self.dl), 20_000)
        kq = kynang.tai_len(loi_gui(25_001).encode(), self.ng, self.dl)
        self.assertEqual(kq["loi"][0]["chu"], "Thân · Phần gửi AI dài 25.001 ký tự, tối đa 20.000")
        c = self.khach("chu")
        r = c.post("/api/kynang/tai_len", content=loi_gui(20_001).encode(), headers=H)
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["detail"]["loi"][0]["chu"], "Thân · Phần gửi AI dài quá 20.000 ký tự")   # Q24-SOM
        self.assertEqual(r.json()["detail"]["loi"][0]["cach_sua"], Q["Q24_sua"])
        self.assertEqual(r.json()["detail"]["loi"][0]["ma_loi"], "loi_vuot_chan")             # giao diện gắn nút "Tách ra phụ lục"
        self.assertEqual((self.dl / "bonao" / bonao.TEP_LOI).read_text(encoding="utf-8"), chu)  # bản đang dùng giữ nguyên

    def test_q26_nhac_khi_muc_bao_lon_hon_muc_chan(self):
        c = self.khach("chu")
        self.assertIsNone(quytac.nhac_muc(self.dl))
        self.assertNotIn("nhac_quytac", c.get("/api/thongso").json())
        mai = (date.fromisoformat(thongso._hom_nay()) + timedelta(days=1)).isoformat()
        r = c.post(f"/api/thongso/{quytac.TEN_MUC_CHAN}", json={"giatri": "6000", "hieuluc_tu": mai}, headers=H)
        self.assertEqual(r.status_code, 200)                                                # không chặn lưu
        self.enterContext(mock.patch.object(thongso, "_hom_nay", return_value=mai))
        nhac = "Mức báo (8.000 ký tự) đang lớn hơn mức không nhận (6.000 ký tự) nên sẽ không có cảnh báo trước khi tệp bị chặn. Nên đặt mức báo nhỏ hơn."
        self.assertEqual(quytac.nhac_muc(self.dl), nhac)
        self.assertEqual(c.get("/api/thongso").json()["nhac_quytac"], nhac)
        ds = {x["ten"]: x for x in c.get("/api/thongso").json()["thongso"]}
        self.assertEqual((ds[quytac.TEN_MUC]["nhan"], ds[quytac.TEN_MUC_CHAN]["nhan"]), (Q["Q22"], Q["Q23"]))

    def test_q26_nhac_ngay_khi_luu_gia_tri_sap_ap_dung(self):
        """L-P8-2 phần sau (CPO SUALOI-P8-HOI-TL chọn A, 29/11): hộp Sửa mặc định ngày áp dụng là ngày mai – dòng nhắc Q26
        phải hiện NGAY sau khi lưu (mục đích Q26 là báo lúc người dùng đặt mức), số trong câu là số sắp áp dụng."""
        c = self.khach("chu")
        mai = (date.fromisoformat(thongso._hom_nay()) + timedelta(days=1)).isoformat()
        r = c.post(f"/api/thongso/{quytac.TEN_MUC_CHAN}", json={"giatri": "6000", "hieuluc_tu": mai}, headers=H)
        nhac = "Mức báo (8.000 ký tự) đang lớn hơn mức không nhận (6.000 ký tự) nên sẽ không có cảnh báo trước khi tệp bị chặn. Nên đặt mức báo nhỏ hơn."
        self.assertEqual((r.status_code, r.json().get("nhac_quytac")), (200, nhac))           # đầu ra POST – chưa tới ngày áp dụng
        self.assertEqual(c.get("/api/thongso").json().get("nhac_quytac"), nhac)                # tải lại màn hôm nay vẫn hiện
        self.assertEqual(quytac.nhac_muc(self.dl), nhac)
        # đặt tiếp mức chặn từ ngày kia lớn hơn mức báo (luật P01: ngày áp dụng sau dòng mới nhất) → hết nhắc
        kia = (date.fromisoformat(mai) + timedelta(days=1)).isoformat()
        r = c.post(f"/api/thongso/{quytac.TEN_MUC_CHAN}", json={"giatri": "60000", "hieuluc_tu": kia}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("nhac_quytac", r.json())
        self.assertIsNone(quytac.nhac_muc(self.dl))

    def test_doi_muc_bao_chuong_theo_muc_moi(self):
        self.can_git()
        from maychu.hethong.giamsat import thongbao
        chu = loi_gui(9_000)
        self.assertNotIn("loi", kynang.tai_len(chu.encode(), self.ng, self.dl))
        self.assertEqual([x["chu"] for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "quytac_chung_vuot"],
                         ["Bộ quy tắc chung dài 9.000 ký tự, vượt mức 8.000 đã đặt."])
        self.doi(quytac.TEN_MUC, "9500")
        thongbao.quet_quytac(self.dl)
        self.assertEqual([x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "quytac_chung_vuot"], [])
        self.assertEqual(kynang.danh_sach(self.dl)["muc_canhbao"], 9_500)                   # bộ đếm màn 27 theo mức mới


if __name__ == "__main__":
    unittest.main()
