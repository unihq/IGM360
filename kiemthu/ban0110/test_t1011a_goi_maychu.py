"""Bài kiểm 0.11.0 cụm ⑩ T10-11a – gọi giọng phía máy chủ: tiến trình app-server sống lâu theo nguồn + trạng thái
(QĐ446, QĐ449, QĐ693 (2), QĐ703 (a), QĐ776; CDA A1–A14; CPO T1011a-LYDO 07/12/2026: bản Codex tối thiểu 0.172.0;
CPO T1011a-CHUTAT, T1011a-CHUTAT-2 07/12/2026: `het_luot`, `chu_tat`, thông số P01 `goi_giong_live`, bỏ `chi_chu`).

Hợp đồng 02 đầu (QĐ738 (1)):
- GET /api/giong/goi/trangthai → 200 {"duoc_bat": bool, "nguon": "chatgpt_NN" | null, "ly_do": null | "chua_dang_nhap" |
  "nguon_khong_ho_tro" | "chu_tat" | "codex_cu" | "het_luot", "bao": bool} – đúng 04 khóa (khóa `bao` thêm ở 0.11.1 T10-12b,
  QĐ703 (a)); 401 khi chưa đăng nhập.
  Ví dụ: api('/api/giong/goi/trangthai') → {duoc_bat: true, nguon: "chatgpt_02", ly_do: null}.
- Tiến trình: `goi.lay_may(tk)` → 01 `codex app-server` / nguồn (CODEX_HOME theo nguồn); `goi.dung_het()` khi máy chủ dừng.
app-server giả `as_goi_gia.py` chạy bằng trình Python của bài kiểm – 0 CLI thật, 0 mạng.
"""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso, phienban
from maychu.hethong.giong import goi
from maychu.hethong.mohinh import dangnhap_goi as dg, nangcli

DAY = Path(__file__).resolve().parent
GOC = DAY.parents[1]
PY = [sys.executable, "-X", "utf8"]
H = {"X-IGM360": "1"}


class NenGoi(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dl"
        self.ghi = Path(self.tam.name) / "ghi"
        self.ghi.mkdir()
        bien = {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat", "IGM360_CODEX_CLI": "cli-khong-co",
                "IGM360_THUMUC_CHATGPT": str(Path(self.tam.name) / "codex"), "OPENAI_" + "API_KEY": "gia-" + "khong-that"}
        self.enterContext(mock.patch.dict(os.environ, bien))
        khoitao.tao_het(self.dl)
        self.ng = maso.tao()
        self.addCleanup(goi.dung_het)
        self.kb = "thuong"
        goc = goi._lenh
        self.enterContext(mock.patch.object(goi, "_lenh", side_effect=lambda cli: [*PY, str(DAY / "as_goi_gia.py"), self.kb,
                                                                                    str(self.ghi), *goc(cli)]))

    def tien_trinh(self) -> list:
        """Mỗi tiến trình giả đã chạy: [dòng đầu, các tin nhận]."""
        ra = []
        for f in sorted(self.ghi.glob("*.jsonl")):
            ds = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
            ra.append([ds[0], [d["nhan"] for d in ds[1:]]])
        return ra

    def cho(self, dk, giay=10):
        het = time.monotonic() + giay
        while time.monotonic() < het:
            if dk():
                return True
            time.sleep(0.05)
        return False

    def nguon(self, tk, dungchung=1, trangthai="dung"):
        ma = dg.ghi_nguon("chatgpt", tk, self.dl)
        if dungchung != 1 or trangthai != "dung":
            cn = ketnoi.mo("Viecnen", self.dl)
            try:
                phienban.sua(cn, "nguon_ai", ma, {"dungchung": dungchung, "trangthai": trangthai})
            finally:
                cn.close()


class KiemTienTrinh(NenGoi):
    def test_lenh_moi_truong_khoi_dong(self):   # A3, A4, A6; QĐ374: danh sách trắng, CODEX_HOME theo nguồn, tắt công cụ lệnh
        m = goi.lay_may(2)
        self.assertTrue(m.song)
        # 0.11.2: lay_may trả về ngay sau khi GHI 'initialized' vào ống; tiến trình giả ghi sổ sau khi ĐỌC → chờ sổ có đủ 02 tin
        # (đủ bộ Docker 5eca070 đỏ 01 lần IndexError vì đọc sổ sớm)
        self.assertTrue(self.cho(lambda: len(self.tien_trinh()) == 1 and len(self.tien_trinh()[0][1]) >= 2))
        (dau, nhan), = self.tien_trinh()
        self.assertEqual(dau["lenh"], ["cli-khong-co", "app-server", "--disable", "shell_tool", "--disable", "view_image"])
        self.assertNotIn("OPENAI_" + "API_KEY", dau["bien"])                    # A3: không mang biến ngoài danh sách trắng
        self.assertNotIn("IGM360_THUMUC_DULIEU", dau["bien"])
        self.assertEqual(Path(dau["codex_home"]), Path(self.tam.name) / "codex" / "taikhoan_02")   # A4
        self.assertNotEqual(Path(dau["cwd"]).resolve(), GOC.resolve())         # thư mục làm việc tạm
        self.assertEqual(nhan[0]["method"], "initialize")
        self.assertEqual(nhan[0]["params"]["capabilities"], {"experimentalApi": True})   # A6
        self.assertEqual(nhan[1], {"method": "initialized", "params": {}})
        self.assertNotIn("dynamicTools", json.dumps(nhan))

    def test_01_tien_trinh_moi_nguon(self):   # A11: 02 lời gọi cùng lúc → 01 tiến trình; 02 nguồn → 02 tiến trình
        rao = threading.Barrier(2)
        kq = []

        def chay():
            rao.wait()
            kq.append(goi.lay_may(2))
        ds = [threading.Thread(target=chay) for _ in range(2)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(30)
        self.assertEqual(len(kq), 2)
        self.assertIs(kq[0], kq[1])
        self.assertEqual(len(self.tien_trinh()), 1)
        self.assertIs(goi.lay_may(2), kq[0])                                   # lần sau dùng lại
        m3 = goi.lay_may(3)
        self.assertIsNot(m3, kq[0])
        nha = sorted(Path(d["codex_home"]).name for d, _ in self.tien_trinh())
        self.assertEqual(nha, ["taikhoan_02", "taikhoan_03"])

    def test_tu_choi_yeu_cau_duyet(self):   # A7 (QĐ446): yêu cầu app-server gửi lên → lỗi -32601, không có result
        self.kb = "duyet"
        goi.lay_may(2)
        self.assertTrue(self.cho(lambda: any(x.get("id") == 99 for _, n in self.tien_trinh() for x in n)))
        tra = [x for _, n in self.tien_trinh() for x in n if x.get("id") == 99]
        self.assertEqual(tra, [{"id": 99, "error": {"code": -32601, "message": "IGM360 không cấp quyền"}}])

    def test_thong_bao_theo_luong(self):   # T10-11b dùng: thông báo chia theo threadId
        self.kb = "thongbao"
        m = goi.lay_may(2)
        q = m.theo_doi("t9")
        self.assertEqual(m.hoi("phat", {"threadId": "t9"}, 10), {})
        tin = q.get(timeout=10)
        self.assertEqual((tin["method"], tin["params"]["threadId"]), ("thread/realtime/sdp", "t9"))
        time.sleep(0.3)
        self.assertTrue(q.empty())                                             # thông báo luồng khác không vào
        m.bo_theo_doi("t9")

    def test_chet_thi_mo_lai(self):   # A11: app-server chết giữa chừng → dọn, lần sau mở lại
        self.kb = "chet"
        m = goi.lay_may(2)
        self.assertTrue(self.cho(lambda: not m.song))
        q = m.theo_doi("t1")
        self.kb = "thuong"
        m2 = goi.lay_may(2)
        self.assertIsNot(m2, m)
        self.assertTrue(m2.song)
        self.assertIsNotNone(m.pr.poll())
        self.assertEqual(len(self.tien_trinh()), 2)
        with self.assertRaises(goi.LoiMay):
            m.hoi("x", {}, 1)
        del q

    def test_im_qua_gio(self):   # không trả initialize → LoiMay, tiến trình đã dừng, không giữ trong sổ
        self.kb = "im"
        with mock.patch.object(goi, "GIAY_KHOI_DAU", 1):
            with self.assertRaises(goi.LoiMay) as e:
                goi.lay_may(2)
        self.assertEqual(e.exception.ma, "khong_tra_loi")
        self.assertNotIn(2, goi._MAY)
        self.assertEqual(len(self.tien_trinh()), 1)

    def test_a12_stderr_bo_di(self):   # A12 (QĐ446): stderr app-server không đổ vào nhật ký máy chủ
        goc, ds = goi.subprocess.Popen, []

        def nghe(*a, **k):
            ds.append(k)
            return goc(*a, **k)
        with mock.patch.object(goi.subprocess, "Popen", side_effect=nghe):
            m = goi.lay_may(2)
        self.assertTrue(m.song)
        self.assertEqual(len(ds), 1)
        self.assertIs(ds[0].get("stderr"), goi.subprocess.DEVNULL)              # app-server giả in dấu vết ra stderr
        self.assertIsNone(m.pr.stderr)                                         # không giữ ống stderr để đọc

    def test_initialize_tra_loi(self):   # ngoài QĐ, không chặn: initialize trả lỗi → không coi là đã khởi động
        self.kb = "loi"
        with self.assertRaises(goi.LoiMay) as e:
            goi.lay_may(2)
        self.assertEqual(e.exception.ma, "tra_loi_loi")
        self.assertNotIn(2, goi._MAY)

    def test_dung_het(self):   # A11: máy chủ dừng → mọi app-server dừng (giết thật, không chờ tự thoát), sổ rỗng
        self.kb = "bam"
        a, b = goi.lay_may(2), goi.lay_may(3)
        t0 = time.monotonic()
        goi.dung_het()
        self.assertLess(time.monotonic() - t0, 30)
        self.assertEqual(goi._MAY, {})
        self.assertIsNotNone(a.pr.poll())
        self.assertIsNotNone(b.pr.poll())
        self.assertFalse(Path(a.tm).exists())

    def test_vongdoi_dung_het(self):   # A11: tắt máy chủ (vongdoi finally) dừng app-server
        from fastapi.testclient import TestClient
        from maychu import khoidong
        with mock.patch.dict(os.environ, {"IGM360_COOKIE_SECURE": "0"}):
            with TestClient(khoidong.app) as c:
                self.assertEqual(c.get("/suckhoe").status_code, 200)
                m = goi.lay_may(2)
                self.assertTrue(m.song)
        self.assertIsNotNone(m.pr.poll())
        self.assertEqual(goi._MAY, {})


class KiemTrangThai(NenGoi):
    def setUp(self):
        super().setUp()
        self.da_noi = {1: False}
        self.enterContext(mock.patch.object(dg, "trang_thai", side_effect=lambda g, tk, bo_nho=False: {
            "da_noi": self.da_noi.get(tk, False), "goi_dang_dung": None}))
        self.ban = "codex-cli 0.172.0"
        self.enterContext(mock.patch.object(nangcli, "ban_cli", side_effect=lambda g, thumuc=None: (self.ban, None)))
        self.popen = self.enterContext(mock.patch.object(goi.subprocess, "Popen", side_effect=AssertionError("mở app-server")))

    def tt(self, vaitro="chu"):
        r = goi.trang_thai({"nguoidung_id": self.ng, "vaitro": vaitro})
        # A10: đúng 04 khóa – khóa thứ 04 `bao` thêm ở 0.11.1 T10-12b theo QĐ703 (a) "câu báo gửi giọng ra nước ngoài hiện cho
        # người chưa có dòng F04 bật giọng" (CPO TRA-HOI-T1012b-BAO A); bài riêng ở kiemthu/ban0111/test_t1012b_goi_caidat.py
        self.assertEqual(set(r), {"duoc_bat", "nguon", "ly_do", "bao"})
        self.assertIn(r["ly_do"], (None, *goi.LY_DO))
        self.assertIs(r.pop("bao"), True)   # QĐ703 (a): các bài ở đây chưa có dòng F04 bắt đầu cuộc gọi
        return r

    def test_chua_dang_nhap(self):
        self.assertEqual(self.tt(), {"duoc_bat": False, "nguon": None, "ly_do": "chua_dang_nhap"})

    def test_nguon_theo_thu_tu_khong_ghim_01(self):   # A9 (QĐ703 (a)): tài khoản gói đầu tiên dùng được, không ghim 01
        self.nguon(1)
        self.nguon(2)
        self.da_noi.update({1: False, 2: True})
        self.assertEqual(self.tt(), {"duoc_bat": True, "nguon": "chatgpt_02", "ly_do": None})
        self.nguon(1, trangthai="ngung")
        self.da_noi[1] = True
        self.assertEqual(self.tt()["nguon"], "chatgpt_02")                     # dòng đã gỡ bỏ qua
        self.popen.assert_not_called()                                         # không mở app-server
        self.assertEqual(goi._MAY, {})

    def live(self, gt):
        from maychu.hethong.caidat import thongso
        thongso._ghi_gat(goi.TEN_P01, gt, self.ng, "kiểm", self.dl)

    def test_ai_duoc_bat(self):   # A8 (QĐ693 (2), QĐ703 (a), QĐ776; CPO T1011a-CHUTAT-2): Chủ bật cho cả nguồn dùng chung
        self.nguon(2)
        self.da_noi[2] = True
        bat = {"duoc_bat": True, "nguon": "chatgpt_02", "ly_do": None}
        for vaitro in ("chu", "nhanvien"):                                     # công tắc chưa có dòng = bật
            self.assertEqual(self.tt(vaitro), bat)
        self.assertEqual(goi.trang_thai(None), {**bat, "bao": True})   # QĐ703 (a): không có người → vẫn hiện câu báo
        self.assertNotIn("chi_chu", goi.LY_DO)                                 # CPO T1011a-CHUTAT-2: bỏ chi_chu
        self.nguon(2, dungchung=0)                                             # dùng riêng → GĐ 1 không
        self.assertEqual(self.tt("chu"), {"duoc_bat": False, "nguon": None, "ly_do": "nguon_khong_ho_tro"})
        self.live("tat")                                                        # dùng riêng: công tắc không xét
        self.assertEqual(self.tt("chu")["ly_do"], "nguon_khong_ho_tro")

    def test_chu_tat(self):   # QĐ776 "Chủ vẫn tắt được cho AI dùng chung"; CPO T1011a-CHUTAT-2: tắt → mọi người, kể cả Chủ
        self.nguon(2)
        self.da_noi[2] = True
        self.live("tat")
        for vaitro in ("chu", "nhanvien"):
            self.assertEqual(self.tt(vaitro), {"duoc_bat": False, "nguon": None, "ly_do": "chu_tat"})
        self.live("bat")
        self.assertTrue(self.tt("nhanvien")["duoc_bat"])
        self.live("la")                                                         # giá trị lạ → giữ mặc định bật
        self.assertTrue(self.tt("chu")["duoc_bat"])
        with mock.patch("maychu.hethong.caidat.thongso.doc_mot", side_effect=OSError("hong")):
            self.assertTrue(goi.live_bat(self.dl))                             # đọc lỗi → bật (QĐ776 bật mặc định)
        self.popen.assert_not_called()

    def test_p01_duong_rieng(self):   # CPO T1011a-CHUTAT: khuôn giong_doc – ẩn ở ngăn Thông số, đường sửa chung không đổi được
        from maychu.hethong.caidat import thongso
        self.assertIn(goi.TEN_P01, thongso.AN_O_THONGSO)
        self.assertIn(goi.TEN_P01, thongso.CHI_DUONG_RIENG)
        self.assertIn(goi.TEN_P01, {d[0] for d in thongso.DANHMUC})
        self.assertIn("loi", thongso.dat(goi.TEN_P01, "tat", "2030-01-01", nguoi=self.ng, thumuc=self.dl))
        self.assertIn("loi", thongso.gat(goi.TEN_P01, False, nguoi=self.ng, thumuc=self.dl))
        self.assertIsNone(thongso.doc_mot(goi.TEN_P01, None, self.dl))         # không khởi tạo dòng
        self.assertTrue(goi.live_bat(self.dl))

    def id_nguon(self, tk):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute("SELECT id FROM nguon_ai WHERE ma = ?", (dg.ma_nguon("chatgpt", tk),)).fetchone()[0]
        finally:
            cn.close()

    def test_het_luot(self):   # QĐ776; CPO T1011a-CHUTAT: 01 chỗ quyết chung với lượt trò chuyện, chuyển tài khoản kế tiếp
        from maychu.hethong.mohinh import congai
        self.nguon(2)
        self.nguon(3)
        self.da_noi.update({2: True, 3: True})
        het = set()
        self.enterContext(mock.patch.object(congai, "het_tai_khoan", side_effect=lambda i: 9e9 if i in het else 0))
        het.add(self.id_nguon(2))                                               # tài khoản đầu hết → tài khoản 03
        self.assertEqual(self.tt(), {"duoc_bat": True, "nguon": "chatgpt_03", "ly_do": None})
        het.add(self.id_nguon(3))                                               # hết cả → het_luot
        self.assertEqual(self.tt("nhanvien"), {"duoc_bat": False, "nguon": None, "ly_do": "het_luot"})
        het.clear()
        with mock.patch.object(congai, "_het_luc_dat_lai", side_effect=lambda d: d["id"] == self.id_nguon(2)):
            self.assertEqual(self.tt()["nguon"], "chatgpt_03")                 # số đo đầy cửa sổ cũng tính hết

    def test_ban_codex_so_theo_so(self):   # A9; CPO T1011a-LYDO (2): tối thiểu 0.172.0, so theo SỐ
        self.da_noi[1] = True                                                  # tài khoản 01 chưa có dòng G06 (cài máy)
        for ban, bat in (("codex-cli 0.172.0", True), ("0.180.1", True), ("1.0.0", True), ("codex-cli 0.99.0", False),
                         ("0.171.9", False), (None, False), ("khong ro", False)):
            with self.subTest(ban=ban):
                self.ban = ban
                r = self.tt()
                self.assertEqual(r["duoc_bat"], bat)
                self.assertEqual(r["ly_do"], None if bat else "codex_cu")
                self.assertEqual(r["nguon"], "chatgpt_01" if bat else None)

    def test_api(self):   # A10: qua can_dang_nhap; 401 khi chưa đăng nhập
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        c = TestClient(khoidong.app)
        khoidong.app.dependency_overrides.pop(api.can_dang_nhap, None)
        self.assertEqual(c.get("/api/giong/goi/trangthai").status_code, 401)
        self.nguon(2)
        self.da_noi[2] = True
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        for gt, vaitro, mong in (("bat", "nhanvien", {"duoc_bat": True, "nguon": "chatgpt_02", "ly_do": None, "bao": True}),   # bao: QĐ703 (a)
                                 ("tat", "chu", {"duoc_bat": False, "nguon": None, "ly_do": "chu_tat", "bao": True})):
            self.live(gt)
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda v=vaitro: {"nguoidung_id": self.ng, "vaitro": v}
            r = c.get("/api/giong/goi/trangthai", headers=H)
            self.assertEqual((r.status_code, r.json()), (200, mong))
        self.popen.assert_not_called()


class KiemMa(unittest.TestCase):
    def test_an_toan_trong_ma(self):   # A1 CSP giữ nguyên; A5 không đọc tệp đăng nhập Codex; A6 không khai công cụ; ghi nguồn
        m = (GOC / "maychu/hethong/giong/goi.py").read_text(encoding="utf-8")
        self.assertNotIn("auth.json", m)
        self.assertNotIn("dynamicTools", m)
        self.assertNotIn("os.environ.copy", m)
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, "
                      "tailieu/Songuongoc.md)", m)
        k = (GOC / "maychu/khoidong.py").read_text(encoding="utf-8")
        self.assertIn("res.headers[\"Content-Security-Policy\"] = (\"default-src 'self'; script-src 'self'; style-src 'self' "
                      "'unsafe-inline'; \"", k)
        self.assertNotIn("connect-src", k)
        self.assertNotIn("media-src", k)
        self.assertIn("giong_goi.dung_het()", k)


if __name__ == "__main__":
    unittest.main()
