"""Bài kiểm 0.11.0 P17 T8-04 – A26 hàng chờ gõ chen (PD62 "gõ chen khi AI đang trả lời → xếp hàng ở máy chủ theo cuộc… lượt
lỗi / dừng thì giữ, không tự chạy" – QĐ441, J05; CDA PTD-23 mục 46.4 + M3 A, M4 A, M5 A – CPO áp, Lịch sử 07:53; Tasklist_0110
dòng 231).

Hợp đồng 02 đầu (CDA mục 46.4):
- POST /api/trochuyen/{ma}/cho vào {noidung: str, tep_ids?: [str]} → 200 {cho_id, vitri}; 404 cuộc không của người gọi;
  409 {"ma": "hangcho_day"} (đủ 10); 400 {"ma": "noidung_rong"}; tệp không còn ở chỗ chờ → 400 (câu PD17 có sẵn).
- POST /api/trochuyen/cho/{cho_id}/huy → 200 {ok: true}; 404 khi không có / không của người gọi; 409 {"ma": "da_chay"}.
- GET /api/trochuyen/{ma} thêm `hang_cho: [{cho_id, noidung_rut, tep_so, trangthai ('cho' | 'dung'), ma_bao?}]` + `the_he`.
Luật: trong bộ nhớ theo cuộc, ≤ 10 mục, gắn `nguoidung_id`; mô hình / mức / nhanh đọc H07 lúc chạy; tự chạy câu "chờ" đầu sau
`xong`; ghi H08 khi lượt của mục mở (không ghi lúc xếp); F04 không ghi xếp / hủy; M3 A: 0 trần độ dài riêng; M4 A: không ghi
tệp (khởi động lại → hàng rỗng + `the_he` đổi).
04 điểm CDA PT-T804-KQ (PTD-23 mục 50, 50.1 – đều A): (1) lượt kết thúc bằng tin xin duyệt → giữ hàng tới khi chuỗi duyệt kết
thúc (lượt chạy tiếp xong / `duyet` trả `het_han`); (3) tệp đã dọn lúc tới lượt → câu đó "đã dừng" mã `mat_tep`, các câu "chờ"
sau nó "đã dừng" mã `dung`; (4) `xong` kèm `luot_tiep: {cho_id, luot_id}`, lượt kế đã vào sổ trước khi phát; (5) lượt bị dừng
/ lỗi → câu "chờ" chuyển "đã dừng" (mã `dung` / `loi`), không bao giờ tự chạy, vẫn tính trần 10, Hủy được.
0 CLI thật (`congai.goi` giả), 0 mạng, 0 ghi /dulieu thật.
"""
import importlib
import threading
import time
import unittest
from unittest import mock

from kiemthu.ban087.test_n0_luot import TL, Nen
from kiemthu.ban0110.test_p19_duyet_ghitep import NenP19
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, hangcho, luot, trochuyen

HDR = {"X-IGM360": "1"}


class NenT804(Nen):
    def setUp(self):
        super().setUp()
        hangcho.xoa_het()   # hàng chờ nằm trong bộ nhớ: mỗi bài bắt đầu sạch
        self.addCleanup(hangcho.xoa_het)
        self.mo = threading.Event()   # lượt đầu chờ tới khi bài cho chạy
        self.goi_ds = []              # (câu hỏi người dùng, mohinh_id) theo thứ tự gọi
        self.kieu = {}                # câu hỏi → "loi" | "dung" (lượt đó lỗi / bị dừng)

        def goi(cau, **k):
            n = congai._NGHE.get()
            hoi = k.get("cau_kn") or ""
            self.goi_ds.append((hoi, k.get("mohinh_id")))
            if hoi == self.cau_dau:
                while not self.mo.wait(0.02):
                    if n is not None and n.dung.is_set():
                        raise congai.DaDung()
            if self.kieu.get(hoi) == "loi":
                return {"loi": "Chưa có nguồn AI nào dùng được", "bo_qua": []}
            return dict(TL)
        self.enterContext(mock.patch.object(congai, "goi", side_effect=goi))
        self.cau_dau = "Câu 01"

    def api(self, ng=None):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": ng or self.ng, "phien_id": "p1",
                                                                        "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def bat_dau(self) -> tuple[str, str]:
        """Mở 01 lượt có người nghe, đứng chờ ở `congai.goi` tới khi `self.mo` bật."""
        kq = trochuyen.bat_luot(None, self.ng, self.cau_dau, self.dl)
        for _ in range(250):
            if self.goi_ds:
                break
            time.sleep(0.02)
        return kq["hoithoai_id"], kq["luot_id"]

    def cho(self, ht, noidung, ng=None, **than):
        return self.api(ng).post(f"/api/trochuyen/{ht}/cho", json={"noidung": noidung, **than}, headers=HDR)

    def cho_het(self, ht, giay=10):
        """Chờ tới khi cuộc không còn lượt chạy và hàng chờ không còn mục sẽ tự chạy."""
        han = time.monotonic() + giay
        while time.monotonic() < han:
            if luot.dang_chay_cua(ht) is None and not hangcho.co_the_chay(ht):
                time.sleep(0.05)
                if luot.dang_chay_cua(ht) is None:
                    return
            time.sleep(0.02)
        self.fail("hàng chờ chưa chạy xong")

    def hoi_h08(self, ht):
        return [t[2] for t in self.tin() if t[1] == "nguoi"]


class KiemHangChoBoNho(unittest.TestCase):
    """Mô-đun `hangcho` (không máy chủ): trần, chủ sở hữu, đã chạy, thế hệ."""

    def setUp(self):
        hangcho.xoa_het()
        self.addCleanup(hangcho.xoa_het)

    def test_tran_10_muc(self):
        ds = [hangcho.them("ht1", "ng1", f"Câu {i}") for i in range(1, 11)]
        self.assertEqual([x["vitri"] for x in ds], list(range(1, 11)))
        self.assertEqual(len({x["cho_id"] for x in ds}), 10)
        with self.assertRaises(hangcho.HangChoDay):
            hangcho.them("ht1", "ng1", "Câu 11")
        self.assertEqual(hangcho.them("ht2", "ng1", "Cuộc khác")["vitri"], 1)   # trần theo từng cuộc

    def test_noidung_rong(self):
        for x in ("", "   ", "\n\t", None):
            with self.assertRaises(hangcho.NoiDungRong):
                hangcho.them("ht1", "ng1", x)
        self.assertEqual(hangcho.ds("ht1"), [])

    def test_khong_tran_do_dai_rieng(self):   # M3 A: 0 trần riêng – câu dài vẫn xếp được, giữ đủ chữ để chạy
        dai = "x" * 50_000
        hangcho.them("ht1", "ng1", dai)
        self.assertEqual(hangcho.lay_dau("ht1")["noidung"], dai)

    def test_ds_rut_gon_va_so_tep(self):
        hangcho.them("ht1", "ng1", "  Thêm tỷ giá THB nữa nhé  ", ["a" * 64, "b" * 64])
        hangcho.them("ht1", "ng1", "y" * 5000)
        ds = hangcho.ds("ht1")
        self.assertEqual([set(x) for x in ds], [{"cho_id", "noidung_rut", "tep_so", "trangthai"}] * 2)
        self.assertEqual([x["trangthai"] for x in ds], ["cho", "cho"])
        self.assertEqual((ds[0]["noidung_rut"], ds[0]["tep_so"]), ("Thêm tỷ giá THB nữa nhé", 2))
        self.assertEqual((len(ds[1]["noidung_rut"]), ds[1]["tep_so"]), (hangcho.RUT, 0))

    def test_huy_chu_so_huu_va_da_chay(self):
        a = hangcho.them("ht1", "ng1", "Câu A")["cho_id"]
        b = hangcho.them("ht1", "ng1", "Câu B")["cho_id"]
        with self.assertRaises(LookupError):
            hangcho.huy(a, "ng2")                        # người khác → 404
        with self.assertRaises(LookupError):
            hangcho.huy("khong-co", "ng1")
        self.assertEqual(hangcho.huy(b, "ng1"), {"ok": True})
        with self.assertRaises(LookupError):
            hangcho.huy(b, "ng1")                        # đã hủy → không còn
        self.assertEqual(hangcho.lay_dau("ht1")["cho_id"], a)
        with self.assertRaises(hangcho.DaChay):
            hangcho.huy(a, "ng1")                        # đã bắt đầu chạy → 409
        with self.assertRaises(LookupError):
            hangcho.huy(a, "ng2")                        # đã chạy nhưng của người khác → vẫn 404 (không lộ)
        self.assertIsNone(hangcho.lay_dau("ht1"))

    def test_da_dung_bo_qua_khi_chay_va_tinh_tran(self):   # CDA 50.1 điểm 5
        a = hangcho.them("ht1", "ng1", "Câu A")["cho_id"]
        hangcho.them("ht1", "ng1", "Câu B")
        self.assertEqual(hangcho.dung_het("ht1", hangcho.BAO_DUNG), 2)
        self.assertFalse(hangcho.co_the_chay("ht1"))
        self.assertIsNone(hangcho.lay_dau("ht1"))                                   # câu "đã dừng" không bao giờ tự chạy
        c = hangcho.them("ht1", "ng1", "Câu C")["cho_id"]
        self.assertEqual([(x["trangthai"], x.get("ma_bao")) for x in hangcho.ds("ht1")],
                         [("dung", "dung"), ("dung", "dung"), ("cho", None)])
        self.assertEqual(hangcho.lay_dau("ht1")["cho_id"], c)                       # bỏ qua 02 câu "đã dừng"
        for i in range(8):
            hangcho.them("ht1", "ng1", f"Thêm {i}")
        with self.assertRaises(hangcho.HangChoDay):                                 # 02 "đã dừng" + 08 "chờ" = 10
            hangcho.them("ht1", "ng1", "Thêm 9")
        self.assertEqual(hangcho.huy(a, "ng1"), {"ok": True})                       # Hủy câu "đã dừng" (15b)

    def test_tra_lai_giu_cho_cu(self):
        hangcho.them("ht1", "ng1", "Câu A")
        hangcho.dung_het("ht1", hangcho.BAO_LOI)
        hangcho.them("ht1", "ng1", "Câu B")
        hangcho.them("ht1", "ng1", "Câu C")
        m = hangcho.lay_dau("ht1")
        hangcho.tra_lai_dau("ht1", m)
        self.assertEqual([x["noidung_rut"] for x in hangcho.ds("ht1")], ["Câu A", "Câu B", "Câu C"])
        m = hangcho.lay_dau("ht1")
        hangcho.tra_lai_dau("ht1", m, hangcho.BAO_MAT_TEP)
        self.assertEqual([x.get("ma_bao") for x in hangcho.ds("ht1")], ["loi", "mat_tep", None])
        hangcho.bo_cuoc("ht1")
        self.assertEqual(hangcho.ds("ht1"), [])

    def test_khoi_dong_lai_hang_rong_the_he_doi(self):   # M4 A: chỉ trong bộ nhớ
        hangcho.them("ht1", "ng1", "Câu A")
        cu = hangcho.THE_HE
        moi = importlib.reload(hangcho)
        self.assertEqual(moi.ds("ht1"), [])
        self.assertNotEqual(moi.THE_HE, cu)
        self.assertRegex(moi.THE_HE, r"^[0-9a-f]{16}$")


class KiemA26Duong(NenT804):
    def test_cho_404_400_409(self):
        ht, _ = self.bat_dau()
        self.assertEqual(self.cho(ht, "Câu", ng=maso.tao()).status_code, 404)              # cuộc của người khác
        self.assertEqual(self.cho("khong-co", "Câu").status_code, 404)
        r = self.cho(ht, "  ")
        self.assertEqual((r.status_code, r.json().get("ma")), (400, "noidung_rong"))
        r = self.cho(ht, "Câu", tep_ids=["a" * 64])                                         # tệp không còn ở chỗ chờ (PD17)
        self.assertEqual(r.status_code, 400)
        for i in range(10):
            r = self.cho(ht, f"Chen {i}")
            self.assertEqual((r.status_code, r.json()["vitri"]), (200, i + 1), r.text)
            self.assertEqual(set(r.json()), {"cho_id", "vitri"})
        r = self.cho(ht, "Chen 11")
        self.assertEqual((r.status_code, r.json().get("ma")), (409, "hangcho_day"))
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])                                  # xếp: 0 ghi H08
        for i in range(10):
            hangcho.huy(hangcho.ds(ht)[0]["cho_id"], self.ng)
        self.mo.set()
        self.cho_het(ht)

    def test_huy_200_404_409(self):
        ht, _ = self.bat_dau()
        a = self.cho(ht, "Câu A").json()["cho_id"]
        b = self.cho(ht, "Câu B").json()["cho_id"]
        self.assertEqual(self.api(maso.tao()).post(f"/api/trochuyen/cho/{a}/huy", headers=HDR).status_code, 404)
        c = self.api()   # sau: `api()` ghi đè người đăng nhập của cả ứng dụng
        self.assertEqual(c.post("/api/trochuyen/cho/khong-co/huy", headers=HDR).status_code, 404)
        r = c.post(f"/api/trochuyen/cho/{b}/huy", headers=HDR)
        self.assertEqual((r.status_code, r.json()), (200, {"ok": True}))
        self.mo.set()
        self.cho_het(ht)
        r = c.post(f"/api/trochuyen/cho/{a}/huy", headers=HDR)
        self.assertEqual((r.status_code, r.json().get("ma")), (409, "da_chay"))
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau, "Câu A"])                        # B đã hủy: không chạy

    def test_xem_tra_hang_cho_the_he(self):
        ht, _ = self.bat_dau()
        self.cho(ht, "Thêm tỷ giá THB nữa nhé")
        r = self.api().get(f"/api/trochuyen/{ht}", headers=HDR).json()
        self.assertEqual(r["the_he"], hangcho.THE_HE)
        self.assertEqual([(x["noidung_rut"], x["tep_so"], x["trangthai"]) for x in r["hang_cho"]],
                         [("Thêm tỷ giá THB nữa nhé", 0, "cho")])
        self.mo.set()
        self.cho_het(ht)
        self.assertEqual(self.api().get(f"/api/trochuyen/{ht}", headers=HDR).json()["hang_cho"], [])

    def test_f04_khong_ghi_xep_huy(self):
        ht, _ = self.bat_dau()
        a = self.cho(ht, "Câu A").json()["cho_id"]
        self.api().post(f"/api/trochuyen/cho/{a}/huy", headers=HDR)
        self.assertEqual(self.sql("Nhatky", "SELECT count(*) FROM nhatky_thaotac")[0][0], 0)
        self.mo.set()
        self.cho_het(ht)


class KiemTuChay(NenT804):
    def test_03_tin_cho_chay_dung_thu_tu(self):
        ht, l1 = self.bat_dau()
        ma = [self.cho(ht, f"Chen {i}").json()["cho_id"] for i in (1, 2, 3)]
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])                                  # ghi H08 khi lượt của mục mở
        self.mo.set()
        self.cho_het(ht)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau, "Chen 1", "Chen 2", "Chen 3"])
        self.assertEqual([h for h, _ in self.goi_ds], [self.cau_dau, "Chen 1", "Chen 2", "Chen 3"])
        xong = [e for e in luot.lay(l1, self.ng).su_kien if e["loai"] == "xong"]
        self.assertEqual(set(xong[0]["luot_tiep"]), {"cho_id", "luot_id"})                  # điểm (4) A
        self.assertEqual(xong[0]["luot_tiep"]["cho_id"], ma[0])
        self.assertIn(xong[0]["luot_tiep"]["luot_id"], [x[0] for x in self.g02()])
        self.assertEqual([x[3] for x in self.g02()], ["xong"] * 4)

    def test_moi_lan_chi_01_luot(self):   # tự chạy trong khóa cuộc: không bao giờ 02 lượt cùng lúc
        ht, _ = self.bat_dau()
        dem, toi_da = [0], [0]
        that = luot.vao_so

        def vao(lt):
            that(lt)
            with luot._KHOA:
                dem[0] = sum(1 for x in luot._DANG.values() if x.hoithoai_id == ht)
            toi_da[0] = max(toi_da[0], dem[0])
        with mock.patch.object(luot, "vao_so", side_effect=vao):
            for i in range(5):
                self.cho(ht, f"Chen {i}")
            self.mo.set()
            self.cho_het(ht)
        self.assertEqual(toi_da[0], 1)
        self.assertEqual(len(self.hoi_h08(ht)), 6)

    def test_mo_hinh_doc_h07_luc_chay(self):
        ht, _ = self.bat_dau()
        self.cho(ht, "Chen 1")
        self.sql("Bot", "UPDATE hoithoai SET mohinh_ghim = 'goi_claude|sonnet' WHERE id = ?", (ht,))   # đổi sau khi xếp
        self.mo.set()
        self.cho_het(ht)
        self.assertEqual(dict(self.goi_ds)["Chen 1"], "goi_claude|sonnet")

    def test_dung_luot_0_tin_cho_chay(self):
        ht, l1 = self.bat_dau()
        self.cho(ht, "Chen 1")
        self.cho(ht, "Chen 2")
        self.assertEqual(luot.dung(l1, self.ng), {"trangthai": "dung"})
        self.cho_xong(l1)
        time.sleep(0.3)
        self.assertIsNone(luot.dang_chay_cua(ht))
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])                                  # 0 tin chờ chạy
        self.assertEqual([h for h, _ in self.goi_ds], [self.cau_dau])
        self.assertEqual([(x["trangthai"], x["ma_bao"]) for x in hangcho.ds(ht)], [("dung", "dung")] * 2)   # giữ (PD62, 50 (5))

    def test_luot_loi_0_tin_cho_chay(self):
        self.kieu[self.cau_dau] = "loi"
        ht, l1 = self.bat_dau()
        self.cho(ht, "Chen 1")
        self.mo.set()
        self.cho_xong(l1)
        time.sleep(0.3)
        self.assertIsNone(luot.dang_chay_cua(ht))
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])
        self.assertEqual([(x["trangthai"], x["ma_bao"]) for x in hangcho.ds(ht)], [("dung", "loi")])   # giữ (PD62, 50 (5))

    def test_cho_khi_khong_con_luot_thi_chay_ngay(self):   # lượt vừa xong lúc trang gửi: câu không nằm im trong hàng
        ht, l1 = self.bat_dau()
        self.mo.set()
        self.cho_xong(l1)
        r = self.cho(ht, "Gửi muộn")
        self.assertEqual(r.status_code, 200, r.text)
        self.cho_het(ht)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau, "Gửi muộn"])

    def test_diem4_luot_ke_vao_so_truoc_xong(self):   # CDA 50.1 điểm 4: trang nhận `luot_tiep` thì lượt đó đã vào sổ
        thay = []
        that = luot.Luot.phat

        def phat(lt, loai, **du):
            if loai == "xong" and du.get("luot_tiep"):
                with luot._KHOA:
                    thay.append(du["luot_tiep"]["luot_id"] in luot._DANG or du["luot_tiep"]["luot_id"] in luot._DA_XONG)
            return that(lt, loai, **du)
        ht, _ = self.bat_dau()
        self.cho(ht, "Chen 1")
        with mock.patch.object(luot.Luot, "phat", autospec=True, side_effect=phat):
            self.mo.set()
            self.cho_het(ht)
        self.assertEqual(thay, [True])

    def test_diem3_tep_da_don_luc_toi_luot(self):   # CDA 50 (3), 50.1 điểm 3: không chạy câm, không mất chữ
        mat = [False]
        that = trochuyen._tep_cho

        def tep_cho(ng, tep, thumuc=None):
            if tep and mat[0]:
                raise ValueError("tệp đã dọn")
            return [] if tep else that(ng, tep, thumuc)
        self.enterContext(mock.patch.object(trochuyen, "_tep_cho", side_effect=tep_cho))
        ht, _ = self.bat_dau()
        self.assertEqual(self.cho(ht, "Chen 1", tep_ids=["a" * 64]).status_code, 200)
        self.cho(ht, "Chen 2")
        mat[0] = True                                                                        # dọn tệp trước khi tới lượt
        self.mo.set()
        self.cho_het(ht)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau])                                  # 0 H08, 0 G02 cho câu lỗi
        self.assertEqual(len(self.g02()), 1)
        self.assertEqual([(x["noidung_rut"], x["trangthai"], x["ma_bao"]) for x in hangcho.ds(ht)],
                         [("Chen 1", "dung", "mat_tep"), ("Chen 2", "dung", "dung")])

    def test_diem5_sau_dung_cau_moi_chay_bo_qua_da_dung(self):
        ht, l1 = self.bat_dau()
        a = self.cho(ht, "Chen 1").json()["cho_id"]
        luot.dung(l1, self.ng)
        self.cho_xong(l1)
        time.sleep(0.2)
        r = self.cho(ht, "Câu mới")                                                          # máy rảnh: chạy ngay câu "chờ" đầu
        self.assertEqual((r.status_code, set(r.json()["luot_tiep"])), (200, {"cho_id", "luot_id"}), r.text)
        self.cho_het(ht)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau, "Câu mới"])                       # câu "đã dừng" không chạy
        self.assertEqual([(x["cho_id"], x["trangthai"]) for x in hangcho.ds(ht)], [(a, "dung")])
        self.assertEqual(self.api().post(f"/api/trochuyen/cho/{a}/huy", headers=HDR).json(), {"ok": True})
        self.assertEqual(hangcho.ds(ht), [])

    def test_cho_khi_cho_cap_nhat_409_khong_xep(self):   # QĐ347 H1: như gửi thẳng
        from maychu.hethong import capnhat
        ht, l1 = self.bat_dau()
        self.mo.set()
        self.cho_xong(l1)
        time.sleep(0.2)
        with mock.patch.object(capnhat, "dang_cho", return_value=True):
            r = self.cho(ht, "Câu")
        self.assertEqual((r.status_code, r.json().get("ma")), (409, "cho_capnhat"))
        self.assertEqual(hangcho.ds(ht), [])


class KiemDiem1XinDuyet(NenP19):
    """Điểm (1) A (CDA 50, 50.1 điểm 1): lượt kết thúc bằng tin xin duyệt → câu chờ giữ "chờ"; chạy khi chuỗi duyệt kết thúc."""

    def setUp(self):
        super().setUp()
        hangcho.xoa_het()
        self.addCleanup(hangcho.xoa_het)

    def xin_co_cho(self):
        hoan = self.hoan()

        def f(lenh, tm):   # câu gõ chen lúc lượt đang chạy
            with luot._KHOA:
                ht = next(iter(luot._DANG.values())).hoithoai_id
            hangcho.them(ht, self.ng, "Chen 1")
            return hoan(lenh, tm)
        self.kich.append(f)
        kq, lt = self.mo_luot()
        tl = lt.ket_qua["tra_loi"]
        self.assertEqual(tl["phu"]["loai"], "xin_duyet")
        xong = [e for e in lt.su_kien if e["loai"] == "xong"]
        self.assertNotIn("luot_tiep", xong[0])
        return kq["hoithoai_id"], tl

    def hoi(self, ht):
        return [t["noidung"] for t in self.tin(ht) if t["vai"] == "nguoi"]

    def cho_het(self, ht):
        for _ in range(500):
            if luot.dang_chay_cua(ht) is None and not hangcho.co_the_chay(ht):
                return
            time.sleep(0.02)
        self.fail("hàng chờ chưa chạy xong")

    def test_giu_cho_roi_chay_khi_het_han(self):
        ht, tl = self.xin_co_cho()
        self.assertEqual([x["trangthai"] for x in hangcho.ds(ht)], ["cho"])               # giữ, không tự chạy
        self.assertEqual(len(self.g02()), 1)
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE id = ?", (self.c1,))
        finally:
            cn.close()
        kq = trochuyen.duyet(tl["id"], self.ng, True, self.dl)
        self.assertEqual(kq["kq"], "het_han")
        self.assertEqual(set(kq["luot_tiep"]), {"cho_id", "luot_id"})                     # chạy hàng ở `het_han`
        self.cho_het(ht)
        self.assertEqual(self.hoi(ht), ["Tạo tệp báo cáo", "Chen 1"])

    def test_giu_cho_roi_chay_sau_luot_chay_tiep(self):
        ht, tl = self.xin_co_cho()
        self.kich.append(self.xong())
        kq = trochuyen.duyet(tl["id"], self.ng, True, self.dl)
        self.assertEqual(kq["kq"], "cho_phep")
        lt = luot.lay(kq["luot_id"], self.ng)
        lt.luong.join(30)
        xong = [e for e in lt.su_kien if e["loai"] == "xong"]
        self.assertEqual(xong[0]["luot_tiep"]["cho_id"] is not None, True)                 # lượt chạy tiếp xong → chạy hàng
        self.cho_het(ht)
        self.assertEqual(self.hoi(ht), ["Tạo tệp báo cáo", "Chen 1"])
        self.assertEqual(hangcho.ds(ht), [])


if __name__ == "__main__":
    unittest.main()
