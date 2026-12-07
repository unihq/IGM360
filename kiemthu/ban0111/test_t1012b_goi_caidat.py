"""Bài kiểm 0.11.1 cụm ⑩ T10-12b – phía máy chủ: công tắc "Cách gọi" (P01 `goi_giong_live`) và giọng khi gọi (P01 `giong_goi`)
(QĐ693 (2), QĐ694 (1) G03, QĐ776 "Chủ vẫn tắt được cho AI dùng chung"; CPO TRA-HOI-T1012b (1) A, TRA-KQ-GIONG-T1012b).

Hợp đồng 02 đầu (QĐ738 (1)):
- GET /api/giong/goi/congtac → 200 {"bat": true | false} (chưa có dòng / giá trị lạ → true). Mọi vai trò đã đăng nhập.
- POST /api/giong/goi/congtac {"bat": bool} → 200 {"bat": bool}. Chỉ Chủ: vai trò khác 403 {"ma": "chi_chu"} (kiểm trước khi
  đọc thân); thân sai → 400 {"ma": "sai_than"}. F04 `giong` / `goi_live` 01 dòng khi giá trị đổi.
  Ví dụ: api('/giong/goi/congtac', {bat: false}).
- GET /api/giong/goi/giong → 200 {"giong": "marin" | null, "ds": ["juniper", …]} – ds lấy từ app-server
  `thread/realtime/listVoices` (danh sách v3); chưa có nguồn / app-server lỗi → ds = [], không mở app-server khi chưa có nguồn.
- POST /api/giong/goi/giong {"giong": "<mã>" | "" | null} → 200 {"giong": "<mã>" | null}. "" / null = Mặc định (QĐ186). Chỉ Chủ
  (403 chi_chu); mã không có trong ds → 400 {"ma": "sai_giong"}; thân sai → 400 sai_than. F04 `giong` / `doi_giong_goi` khi đổi.
- GET /api/giong/goi/trangthai thêm khóa thứ 04 `bao` (QĐ703 (a) "câu báo gửi giọng ra nước ngoài hiện cho người chưa có dòng
  F04 bật giọng"; CPO TRA-HOI-T1012b-BAO A; CDA phiếu 23 mục 136 K1–K9): true = người của phiên chưa có dòng F04 `giong` / `goi`
  "bắt đầu cuộc gọi giọng…"; false → trang bấm Gọi vào thẳng. Chỉ SELECT; đọc lỗi → true. Ví dụ: {..., "bao": false}.
- Bắt đầu cuộc gọi: đã chọn giọng → `thread/realtime/start` mang `voice` (realtime.rs 391, core_rtc.rs 2073); Mặc định → không
  gửi khóa `voice`.
app-server giả `as_live_gia.py` – 0 CLI thật, 0 mạng.
"""
import json
import unittest
from unittest import mock

from maychu.dulieu import ketnoi
from maychu.hethong.caidat import thongso
from maychu.hethong.giong import goi
from maychu.hethong.mohinh import dangnhap_goi as dg

from kiemthu.ban0111.test_t1011b_goi_batay import H, OFFER, NenLive

V3 = ["juniper", "maple", "cove", "marin", "aube"]   # danh sách app-server giả trả (as_live_gia.py)


class NenCaiDat(NenLive):
    def f04(self, lenhcon):
        return self.sql("SELECT thamso_tomtat, nguoi_id FROM nhatky_thaotac WHERE congcu = 'giong' AND lenhcon = ?",
                        (lenhcon,), tep="Nhatky")


class KiemCongTac(NenCaiDat):
    def test_mac_dinh_bat(self):   # QĐ776: chưa có dòng → bật
        self.assertEqual(goi.doc_congtac(self.dl), {"bat": True})

    def test_chu_tat_va_bat_lai(self):   # tắt → trạng thái chu_tat cho mọi người (QĐ693 (2)); bật lại → bật được
        kq = goi.dat_congtac(False, self.ng, self.dl)
        self.assertEqual((kq["bat"], kq["doi"]), (False, True))
        self.assertEqual(thongso.doc_mot("goi_giong_live", None, self.dl), "tat")
        self.assertEqual(goi.trang_thai(self.p(), self.dl)["ly_do"], "chu_tat")
        self.assertEqual(goi.trang_thai(self.p(self.ng2), self.dl)["ly_do"], "chu_tat")
        self.assertFalse(goi.dat_congtac(False, self.ng, self.dl)["doi"])          # giữ nguyên → không đổi
        self.assertTrue(goi.dat_congtac(True, self.ng, self.dl)["doi"])
        self.assertTrue(goi.trang_thai(self.p(), self.dl)["duoc_bat"])

    def test_than_sai(self):
        for gt in (None, 1, "tat", "false", [], {}):
            with self.subTest(gt=gt):
                with self.assertRaises(goi.LoiGoi) as e:
                    goi.dat_congtac(gt, self.ng, self.dl)
                self.assertEqual((e.exception.ma, e.exception.http), ("sai_than", 400))
        self.assertIsNone(thongso.doc_mot("goi_giong_live", None, self.dl))

    def test_ngoai_duong_rieng(self):   # chỉ đổi qua đường riêng; không hiện ở ngăn Thông số
        self.assertIn("goi_giong_live", thongso.CHI_DUONG_RIENG)
        self.assertIn("goi_giong_live", thongso.AN_O_THONGSO)


class KiemGiong(NenCaiDat):
    def test_ds_tu_app_server(self):   # listVoices v3; chưa chọn → null (Mặc định)
        kq = goi.doc_giong(self.dl)
        self.assertEqual(kq, {"giong": None, "ds": V3})
        self.assertIn("thread/realtime/listVoices", [x.get("method") for x in self.nhan()])

    def test_chua_co_nguon_khong_mo_app_server(self):
        with mock.patch.object(dg, "trang_thai", side_effect=lambda g, tk, bo_nho=False: {"da_noi": False, "goi_dang_dung": None}):
            self.assertEqual(goi.doc_giong(self.dl), {"giong": None, "ds": []})
        self.assertEqual(self.nhan(), [])

    def test_app_server_loi_ds_rong(self):
        self.kb = "loi_giong"
        self.assertEqual(goi.doc_giong(self.dl)["ds"], [])

    def test_ds_loc_ma_la(self):   # mã lạ từ app-server bị bỏ (chỉ chữ thường a-z, 0-9, _)
        self.kb = "giong_la"
        self.assertEqual(goi.doc_giong(self.dl)["ds"], ["marin"])

    def test_dat_giong(self):
        kq = goi.dat_giong("marin", self.ng, self.dl)
        self.assertEqual((kq["giong"], kq["doi"]), ("marin", True))
        self.assertEqual(goi.doc_giong(self.dl)["giong"], "marin")
        self.assertFalse(goi.dat_giong("marin", self.ng, self.dl)["doi"])
        self.assertIsNone(goi.dat_giong("", self.ng, self.dl)["giong"])              # "" → Mặc định
        self.assertIsNone(goi.doc_giong(self.dl)["giong"])
        self.assertIsNone(goi.dat_giong(None, self.ng, self.dl)["giong"])

    def test_dat_giong_sai(self):
        for gt in ("khong_co", "MARIN", "marin ", 5, [], {"a": 1}):
            with self.subTest(gt=gt):
                with self.assertRaises(goi.LoiGoi) as e:
                    goi.dat_giong(gt, self.ng, self.dl)
                self.assertEqual(e.exception.http, 400)
                self.assertIn(e.exception.ma, ("sai_giong", "sai_than"))
        self.assertIsNone(thongso.doc_mot("giong_goi", None, self.dl))

    def test_giong_luu_ma_la_coi_nhu_mac_dinh(self):   # P01 hỏng / mã lạ → không gửi voice
        thongso._ghi_gat("giong_goi", "<script>", self.ng, "thử", self.dl)
        self.assertIsNone(goi.doc_giong(self.dl)["giong"])

    def test_goi_gui_voice(self):   # đã chọn → realtime/start mang voice; Mặc định → không có khóa voice
        self.goi_()
        bd = [x for x in self.nhan() if x.get("method") == "thread/realtime/start"]
        self.assertNotIn("voice", bd[-1]["params"])
        goi.xoa_so()
        goi.dat_giong("marin", self.ng, self.dl)
        kq = self.goi_()
        bd = [x for x in self.nhan() if x.get("method") == "thread/realtime/start"]
        self.assertEqual(bd[-1]["params"]["voice"], "marin")
        goi.ket_thuc(kq["cuoc_id"], self.ng, self.dl)


class KiemApiCaiDat(NenCaiDat):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.api = api
        self.app = khoidong.app
        self.c = TestClient(khoidong.app)
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        self.vao(self.ng, "chu")

    def vao(self, ng, vt):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": ng, "vaitro": vt}

    def test_chua_dang_nhap_401(self):
        self.app.dependency_overrides.pop(self.api.can_dang_nhap, None)
        for pt, u in (("get", "/api/giong/goi/congtac"), ("post", "/api/giong/goi/congtac"), ("get", "/api/giong/goi/giong"),
                      ("post", "/api/giong/goi/giong")):
            with self.subTest(u=u, pt=pt):
                r = getattr(self.c, pt)(u, headers=H, **({"json": {}} if pt == "post" else {}))
                self.assertEqual(r.status_code, 401)

    def test_congtac(self):
        self.assertEqual(self.c.get("/api/giong/goi/congtac").json(), {"bat": True})
        r = self.c.post("/api/giong/goi/congtac", json={"bat": False}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"bat": False}))
        self.assertEqual(self.c.get("/api/giong/goi/congtac").json(), {"bat": False})
        self.c.post("/api/giong/goi/congtac", json={"bat": False}, headers=H)
        f = self.f04("goi_live")
        self.assertEqual(len(f), 1)                                                  # 01 dòng / lần đổi
        self.assertEqual(f[0][1], self.ng)
        r = self.c.post("/api/giong/goi/congtac", json={"bat": "tat"}, headers=H)
        self.assertEqual((r.status_code, r.json()["ma"]), (400, "sai_than"))
        r = self.c.post("/api/giong/goi/congtac", content=b"{khong", headers=H)
        self.assertEqual(r.status_code, 400)

    def test_congtac_chi_chu(self):   # 403 trước khi đọc thân; GET mọi vai trò
        self.vao(self.ng2, "nhanvien")
        r = self.c.post("/api/giong/goi/congtac", json={"bat": False}, headers=H)
        self.assertEqual((r.status_code, r.json()["ma"]), (403, "chi_chu"))
        self.assertEqual(self.c.post("/api/giong/goi/congtac", content=b"{khong", headers=H).status_code, 403)
        self.assertEqual(self.c.get("/api/giong/goi/congtac").json(), {"bat": True})
        self.assertEqual(self.f04("goi_live"), [])

    def test_giong(self):
        self.assertEqual(self.c.get("/api/giong/goi/giong").json(), {"giong": None, "ds": V3})
        r = self.c.post("/api/giong/goi/giong", json={"giong": "cove"}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"giong": "cove"}))
        self.assertEqual(len(self.f04("doi_giong_goi")), 1)
        self.assertIn("cove", self.f04("doi_giong_goi")[0][0])
        r = self.c.post("/api/giong/goi/giong", json={"giong": "khong_co"}, headers=H)
        self.assertEqual((r.status_code, r.json()["ma"]), (400, "sai_giong"))
        r = self.c.post("/api/giong/goi/giong", json={"giong": ""}, headers=H)
        self.assertEqual(r.json(), {"giong": None})
        r = self.c.post("/api/giong/goi/giong", content=b"[1]", headers=H)
        self.assertEqual((r.status_code, r.json()["ma"]), (400, "sai_than"))
        r = self.c.post("/api/giong/goi/giong", content=b"{" + b" " * 2048, headers=H)
        self.assertEqual(r.status_code, 400)

    def test_giong_chi_chu(self):
        self.vao(self.ng2, "nhanvien")
        self.assertEqual(self.c.get("/api/giong/goi/giong").status_code, 200)
        r = self.c.post("/api/giong/goi/giong", json={"giong": "cove"}, headers=H)
        self.assertEqual((r.status_code, r.json()["ma"]), (403, "chi_chu"))
        self.assertIsNone(thongso.doc_mot("giong_goi", None, self.dl))


class KiemBao(NenCaiDat):   # QĐ703 (a); CDA phiếu 23 mục 136 K1–K9
    def bao(self, ng=None):
        return goi.trang_thai(self.p(ng), self.dl)["bao"]

    def test_04_khoa(self):   # K6
        self.assertEqual(set(goi.trang_thai(self.p(), self.dl)), {"duoc_bat", "nguon", "ly_do", "bao"})

    def test_chua_co_dong(self):   # K3: người chưa có dòng → true; dòng giọng khác (kết thúc, đổi giọng) không tính
        self.assertIs(self.bao(), True)
        from maychu.hethong.nhatky import ghi
        ghi("giong", "goi", "kết thúc cuộc gọi giọng (02 phút)", nguoi_id=self.ng, thumuc=self.dl)
        ghi("giong", "doi_giong_goi", "bắt đầu cuộc gọi giọng (giả)", nguoi_id=self.ng, thumuc=self.dl)
        ghi("thongso", "goi", "bắt đầu cuộc gọi giọng (giả)", nguoi_id=self.ng, thumuc=self.dl)
        self.assertIs(self.bao(), True)

    def test_co_dong_sau_khi_goi(self):   # K7: bắt đầu cuộc gọi thật (app-server giả) → dòng F04 → false; người khác vẫn true (K2)
        self.assertIs(self.bao(), True)
        self.goi_()
        self.assertEqual(len(self.sql("SELECT 1 FROM nhatky_thaotac WHERE congcu = 'giong' AND lenhcon = 'goi' AND nguoi_id = ?"
                                      " AND thamso_tomtat LIKE 'bắt đầu cuộc gọi giọng%'", (self.ng,), tep="Nhatky")), 1)
        self.assertIs(self.bao(), False)
        self.assertIs(self.bao(self.ng2), True)

    def test_nguoi_khac_co_dong(self):   # K2, K8: dòng của người khác không làm đổi của mình
        from maychu.hethong.nhatky import ghi
        ghi("giong", "goi", "bắt đầu cuộc gọi giọng (nguồn chatgpt_02)", nguoi_id=self.ng2, thumuc=self.dl)
        self.assertIs(self.bao(), True)
        self.assertIs(self.bao(self.ng2), False)
        self.assertIs(goi.can_bao(None, self.dl), True)

    def test_nho_da_co_chi_khi_false(self):   # K5 (CPO DINHCHINH-LUUY-BAO): nhớ khi thấy CÓ dòng; true thì đọc lại mỗi lần
        from maychu.hethong.nhatky import ghi
        dem = []
        goc = ketnoi.mo
        dem_mo = mock.patch.object(goi.ketnoi, "mo", side_effect=lambda ten, tm=None: dem.append(ten) or goc(ten, tm))
        with dem_mo:
            self.assertIs(goi.can_bao(self.ng, self.dl), True)
            self.assertIs(goi.can_bao(self.ng, self.dl), True)
            self.assertEqual(dem, ["Nhatky", "Nhatky"])                      # true → đọc lại
        ghi("giong", "goi", "bắt đầu cuộc gọi giọng (nguồn chatgpt_02)", nguoi_id=self.ng, thumuc=self.dl)
        with dem_mo:
            self.assertIs(goi.can_bao(self.ng, self.dl), False)
            self.assertIs(goi.can_bao(self.ng, self.dl), False)
            self.assertEqual(dem, ["Nhatky"] * 3)                             # false → nhớ, 0 lần đọc thêm
            self.assertIs(goi.can_bao(self.ng2, self.dl), True)              # nhớ theo người

    def test_doc_loi_van_bao(self):   # K4 (QĐ446): đọc F04 lỗi → true
        with mock.patch.object(goi.ketnoi, "mo", side_effect=OSError("hong")):
            self.assertIs(goi.can_bao(self.ng, self.dl), True)

    def test_chi_select(self):   # K1: hàm chỉ đọc
        import inspect
        chu = inspect.getsource(goi.can_bao)
        self.assertIn("SELECT 1 FROM nhatky_thaotac WHERE nguoi_id = ?", chu)
        for x in ("INSERT", "UPDATE", "DELETE", "commit", "ghi("):
            self.assertNotIn(x, chu)


class KiemMa(unittest.TestCase):
    def test_p01_noi_bo(self):   # giong_goi: nhãn nội bộ, chỉ đổi qua đường riêng, không khởi tạo dòng
        self.assertIn("giong_goi", thongso.AN_O_THONGSO)
        self.assertIn("giong_goi", thongso.CHI_DUONG_RIENG)
        d = thongso.THEO_TEN["giong_goi"]
        self.assertIsNone(d[5])

    def test_khong_ghi_cung_ten_giong(self):   # danh sách giọng lấy từ app-server, mã máy chủ không có bảng giọng riêng
        from pathlib import Path
        chu = (Path(goi.__file__)).read_text(encoding="utf-8")
        self.assertNotIn("juniper", chu)
        self.assertNotIn("marin", chu)


if __name__ == "__main__":
    unittest.main()
