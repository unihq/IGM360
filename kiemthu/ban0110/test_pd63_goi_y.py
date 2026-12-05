"""Bài kiểm 0.11.0 P17 T8-07 – PD63 gợi ý câu tiếp, phần máy chủ (A28; QĐ443 mặc định tắt; CDA PTD-23 mục 46.5 + M6 A; bảng 6).

Tiêu chí Tasklist T8-07: tắt → 0 lượt AI, A28 409 `goiy_tat`; "KHONG" → rỗng; 161 ký tự → rỗng; nhật ký 0 chữ người dùng.
Hợp đồng A28: {hoithoai_id, dang_go ≤ 500} → {goiy: [≤ 05]}; 401 / 404 / 409 `goiy_tat` / 409 `dang_chay`. Máy chủ tự đọc 06 tin
cuối H08 sau kiểm chủ (M6 A); 01 lượt `viecnen_chung`, mức thấp nhất (`muc_thap`), không công cụ, `fastMode:false`; hết hạn mức →
rỗng. Công tắc P01 `goiy_cautiep` chưa có dòng = tắt, chỉ đổi qua đường riêng, F04 01 dòng / lần đổi.
0 bảng, 0 cột. Không gọi CLI AI thật (congai.goi / congai._chay giả).
"""
import json
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

from maychu.hethong.caidat import thongso
from maychu.hethong.mohinh import congai, dangnhap_goi, goiy
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap, co
from kiemthu.ban0110.test_pd64_tra_loi_nhanh import NenClaude

DAY = Path(__file__).resolve().parent
H = {"X-IGM360": "1"}
CHU_NGUOI = "Câu hỏi riêng tư 7319 của người dùng"


class KiemLamSach(unittest.TestCase):
    def test_khong_va_qua_dai(self):
        for x in ("KHONG", "Không.", "khong", "", "   ", None):
            self.assertEqual(goiy.sach(x), "", x)
        self.assertEqual(goiy.sach("a" * 160), "a" * 160)
        self.assertEqual(goiy.sach("a" * 161), "")                                          # 161 ký tự → rỗng
        self.assertEqual(goiy.sach(" ".join(["từ"] * 24)), " ".join(["từ"] * 24))
        self.assertEqual(goiy.sach(" ".join(["từ"] * 25)), "")                              # > 24 từ → rỗng

    def test_bo_loi_dan_ngoac_gach_dai(self):
        self.assertEqual(goiy.sach('Gợi ý: "ok làm tiếp đi"'), "ok làm tiếp đi")
        self.assertEqual(goiy.sach("ok — làm luôn\ndòng hai"), "ok, làm luôn")
        self.assertEqual(goiy.sach("```\nxem báo cáo tuần\n```"), "xem báo cáo tuần")

    def test_doan_not(self):
        self.assertEqual(goiy.not_cau("Em sửa kỹ năng này luôn", "em sua"), "Em sửa kỹ năng này luôn")
        self.assertEqual(goiy.not_cau("Câu khác hẳn", "em sua"), "")                         # không nối tiếp chữ đang gõ
        self.assertEqual(goiy.not_cau("em sua", "em sua"), "")                               # không thêm gì
        self.assertEqual(goiy.not_cau("em sua " + "x " * 19, "em sua "), "")                # phần thêm > 18 từ
        self.assertEqual(goiy.chu_go("a"), "")                                              # < 02 chữ
        self.assertEqual(goiy.chu_go("a\nb"), "")                                           # nhiều dòng
        self.assertEqual(goiy.chu_go("x" * 201), "")
        self.assertEqual(goiy.chu_go("em  sua "), "em sua ")                                # giữ 01 dấu cách cuối

    def test_khung_06_tin_cuoi(self):
        tin = [("nguoi" if i % 2 else "ai", f"tin {i}") for i in range(10)]
        k = goiy.khung(tin)
        self.assertEqual([x["chu"] for x in k], [f"tin {i}" for i in range(4, 10)])
        k = goiy.khung([("ai", "đầu " + "x" * 3000 + " cuối")])
        self.assertTrue(k[0]["chu"].startswith("...") and k[0]["chu"].endswith("cuối"))   # tin AI giữ phần cuối
        self.assertEqual(len(k[0]["chu"]), 3 + goiy.CAT_AI)


class NenApi(unittest.TestCase):
    def setUp(self):
        from kiemthu.ban087.test_n0_luot import Nen, TL
        self.nen = Nen("setUp")
        self.nen.setUp()
        self.addCleanup(self.nen.doCleanups)
        self.goi = []
        self.tra = {"chu": "ok làm tiếp đi"}
        with mock.patch.object(congai, "goi", side_effect=lambda cau, **k: TL):
            r = self.api().post("/api/trochuyen", json={"noidung": CHU_NGUOI, "nen": True}, headers=H)
            self.assertEqual(r.status_code, 200, r.text)
            self.ht = r.json()["hoithoai_id"]
            self.nen.cho_xong(r.json()["luot_id"])
        p = mock.patch.object(congai, "goi", side_effect=self._goi)
        p.start()
        self.addCleanup(p.stop)

    def _goi(self, cau, **k):
        self.goi.append((cau, k))
        return dict(self.tra)

    def api(self, ng=None):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": ng or self.nen.ng, "phien_id": "p1",
                                                                        "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def bat(self, b=True):
        r = self.api().post("/api/trochuyen/goiy/congtac", json={"bat": b}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def hoi(self, **k):
        return self.api(k.pop("ng", None)).post("/api/trochuyen/goiy", json={"hoithoai_id": self.ht, **k}, headers=H)


class KiemCongTac(NenApi):
    def test_chua_co_dong_la_tat_0_luot_ai(self):
        self.assertEqual(self.api().get("/api/trochuyen/goiy/congtac", headers=H).json(), {"bat": False})
        r = self.hoi()
        self.assertEqual((r.status_code, r.json().get("ma")), (409, "goiy_tat"))
        self.assertEqual(self.goi, [])                                                      # tắt → 0 lượt AI

    def test_bat_tat_f04_01_dong_moi_lan_doi(self):
        self.assertEqual(self.bat(True), {"bat": True})
        self.assertEqual(self.bat(True), {"bat": True})                                    # không đổi → 0 dòng
        self.assertEqual(self.api().get("/api/trochuyen/goiy/congtac", headers=H).json(), {"bat": True})
        self.bat(False)
        self.assertEqual([f[0] for f in self.nen.f04("goi_y_cau_tiep")], ["bật gợi ý câu tiếp theo", "tắt gợi ý câu tiếp theo"])
        r = self.api().post("/api/trochuyen/goiy/congtac", json={"bat": "1"}, headers=H)
        self.assertEqual(r.status_code, 422)

    def test_duong_rieng(self):
        self.assertIn("goiy_cautiep", thongso.CHI_DUONG_RIENG)
        self.assertIn("goiy_cautiep", thongso.AN_O_THONGSO)                                # không hiện ở ngăn Thông số
        self.assertIn("loi", thongso.gat("goiy_cautiep", True, "hethong"))                 # đường gạt chung từ chối
        self.assertEqual(thongso.THEO_TEN["goiy_cautiep"][5], "0")


class KiemA28(NenApi):
    def setUp(self):
        super().setUp()
        self.bat(True)

    def test_goi_y_mot_luot_viec_nen_muc_thap(self):
        r = self.hoi()
        self.assertEqual((r.status_code, r.json()), (200, {"goiy": ["ok làm tiếp đi"]}))
        self.assertEqual(len(self.goi), 1)
        cau, k = self.goi[0]
        self.assertEqual((k.get("loai_viec"), k.get("bo_kynang"), k.get("muc_thap")), ("viecnen_chung", True, True))
        self.assertIn("[NGƯỜI DÙNG]: " + CHU_NGUOI, cau)                                   # máy chủ tự đọc H08 (M6 A)
        self.assertIn("[TRỢ LÝ]: Trả lời đủ", cau)
        self.assertNotIn("nhanh", k)

    def test_khong_va_161_ky_tu_rong(self):
        for chu in ("KHONG", "x" * 161, ""):
            self.tra = {"chu": chu}
            self.assertEqual(self.hoi().json(), {"goiy": []}, chu)

    def test_het_han_muc_rong_khong_loi(self):
        self.tra = {"loi": "Hết hạn mức", "bo_qua": [{"lydo": "hết hạn mức tuần"}]}
        r = self.hoi()
        self.assertEqual((r.status_code, r.json()), (200, {"goiy": []}))

    def test_nguoi_khac_va_cuoc_khong_co_404(self):
        self.assertEqual(self.hoi(ng="nguoi-khac").status_code, 404)
        r = self.api().post("/api/trochuyen/goiy", json={"hoithoai_id": "khong-co"}, headers=H)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(self.api().post("/api/trochuyen/goiy", json={}, headers=H).status_code, 404)
        self.assertEqual(self.goi, [])

    def test_cuoc_da_xoa_404(self):
        # CDA SOAT-T807-KQ NÊN (1), CPO tự áp 05/12: cuộc ở mục "Đã xóa" → 404 như N-T804-1 (`_cua_dung`), 0 lượt AI
        from maychu.dulieu import ketnoi
        cn = ketnoi.mo("Bot", self.nen.dl)
        try:
            cn.execute("UPDATE hoithoai SET trangthai = 'daxoa' WHERE id = ?", (self.ht,))
            cn.commit()
        finally:
            cn.close()
        self.assertEqual(self.hoi().status_code, 404)
        with self.assertRaises(LookupError):
            goiy._doc_tin(self.ht, self.nen.ng, self.nen.dl)
        self.assertEqual(self.goi, [])

    def test_dang_chay_409(self):
        with goiy._KHOA_CHUNG:
            goiy._DANG.add(self.ht)
        try:
            r = self.hoi()
        finally:
            goiy._DANG.discard(self.ht)
        self.assertEqual((r.status_code, r.json().get("ma")), (409, "dang_chay"))
        self.assertEqual(self.goi, [])
        self.assertEqual(self.hoi().status_code, 200)                                       # xong lượt trước thì hỏi được

    def test_01_luot_cung_luc_moi_cuoc(self):
        vao, cho = threading.Event(), threading.Event()

        def cham(cau, **k):
            vao.set()
            cho.wait(10)
            return {"chu": "ok"}
        kq = {}
        with mock.patch.object(congai, "goi", side_effect=cham):
            t = threading.Thread(target=lambda: kq.update(a=goiy.goi_y(self.ht, self.nen.ng)))
            t.start()
            self.assertTrue(vao.wait(10))
            with self.assertRaises(goiy.DangChay):
                goiy.goi_y(self.ht, self.nen.ng)
            cho.set()
            t.join(10)
        self.assertEqual(kq["a"], {"goiy": ["ok"]})

    def test_dang_go_doan_not(self):
        self.tra = {"chu": "Xem báo cáo tuần này luôn"}
        r = self.hoi(dang_go="xem bao cao")
        self.assertEqual(r.json(), {"goiy": ["Xem báo cáo tuần này luôn"]})
        self.assertIn("<da_go>\nxem bao cao\n</da_go>", self.goi[-1][0])
        n = len(self.goi)
        for x in ("a", "x" * 500):
            self.assertEqual(self.hoi(dang_go=x).json(), {"goiy": []}, x)                  # < 02 chữ / > 200 → rỗng
        for x in ("x" * 501, 12, ["x"]):
            r = self.hoi(dang_go=x)
            self.assertEqual((r.status_code, r.json().get("ma")), (400, "dang_go_sai"), x)  # RA-T807-2: > 500 → 400
        self.assertEqual(len(self.goi), n)                                                  # sai / quá dài → 0 lượt AI

    def test_06_tin_chi_nguoi_ai_da_xong(self):
        """RA-T807-2 (CPO 19:16): 06 tin cuối chỉ lấy tin `nguoi` / `ai` đã xong, chỉ nội dung – bỏ tin hệ thống, xin duyệt,
        lỗi, tin AI dừng dở; không tệp."""
        self.nen.sql("Bot", "UPDATE tinnhan SET tep_json = ? WHERE vai = 'nguoi'",
                     (json.dumps([{"ma_tep": "t1", "ten": "baocao_8801.xlsx", "co": 1}]),))
        them = [("hethong", "Lỗi nguồn AI 8802", "loi"), ("hethong", "Xin duyệt ghi tệp 8803", "xong"),
                ("ai", "Lỗi 8804", "loi"), ("ai", "Phần dở 8805", "dung")]
        for i, (vai, nd, tt) in enumerate(them):
            self.nen.sql("Bot", "INSERT INTO tinnhan (id, hoithoai_id, vai, noidung, luc, trangthai) VALUES (?, ?, ?, ?, ?, ?)",
                         (f"tin-them-{i}", self.ht, vai, nd, f"2099-01-01T00:00:0{i}+07:00", tt))
        r = self.hoi()
        self.assertEqual((r.status_code, r.json()), (200, {"goiy": ["ok làm tiếp đi"]}))   # tin cuối đã xong là của AI
        cau = self.goi[-1][0]
        self.assertIn("[TRỢ LÝ]: Trả lời đủ", cau)
        for so in ("8801", "8802", "8803", "8804", "8805"):
            self.assertNotIn(so, cau, so)
        self.assertEqual([v for v, _ in goiy._doc_tin(self.ht, self.nen.ng, self.nen.dl)], ["nguoi", "ai"])

    def test_tin_ai_cuoi_dung_do_khong_doan(self):
        """Lượt cuối bị Dừng (AI `dung`) → tin cuối đã xong là của người dùng → không đoán, 0 lượt AI."""
        self.nen.sql("Bot", "UPDATE tinnhan SET trangthai = 'dung' WHERE vai = 'ai'")
        self.assertEqual(self.hoi().json(), {"goiy": []})
        self.assertEqual(self.goi, [])

    def test_tin_cuoi_la_nguoi_khong_doan(self):
        self.nen.sql("Bot", "UPDATE tinnhan SET noidung = '' WHERE vai = 'ai'")
        self.assertEqual(self.hoi().json(), {"goiy": []})
        self.assertEqual(self.goi, [])

    def test_nhat_ky_khong_chua_chu_nguoi_dung(self):
        self.hoi()
        self.hoi(dang_go="xem bao cao")
        for ten in ("Nhatky", "Dulieu_Chinh"):
            cn_bang = self.nen.sql(ten, "SELECT name FROM sqlite_master WHERE type = 'table'")
            for (b,) in cn_bang:
                for dong in self.nen.sql(ten, f"SELECT * FROM {b}"):
                    s = json.dumps(dong, ensure_ascii=False, default=str)
                    self.assertNotIn("7319", s, b)                                         # chữ người dùng không vào nhật ký
                    self.assertNotIn("ok làm tiếp đi", s, b)                               # chữ gợi ý không ghi vào đâu


class KiemMucThapClaude(NenClaude):
    def test_viec_nen_goi_y_effort_low_khong_cong_cu(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu", loai_viec="viecnen_chung", bo_kynang=True, muc_thap=True)
            congai.goi("Câu", loai_viec="viecnen_chung", bo_kynang=True)
        a, b = self.lenh[-2], self.lenh[-1]
        self.assertEqual(co(a, "--effort"), "low")                                          # mức thấp nhất (bảng 6)
        self.assertEqual((co(a, "--tools"), co(a, "--max-turns")), ("", "1"))
        self.assertEqual(json.loads(co(a, "--settings")), {"fastMode": False})
        self.assertNotIn("--effort", b)                                                    # việc nền khác giữ cách cũ


class KiemCodexGoiY(NenGoi):
    """RA-T807-1 cách B (CPO 19:16; CDA RA-T807-B; QĐ443 "01 lượt không công cụ", QĐ374 (a), (c)): lượt gợi ý Codex đi
    app-server KHÔNG người nghe – `thread/start` `config` {"web_search": "disabled"} + `ephemeral` true, `sandbox` read-only,
    `approvalPolicy` never, 0 `dynamicTools`, 0 `serviceTier`; `turn/start` `effort` = mức thấp nhất mô hình báo (mô hình
    lấy từ phản hồi `thread/start` khi gói dùng mô hình mặc định của CLI); lệnh `--disable shell_tool` / `view_image`, không
    `-c`. App-server lỗi → lượt lỗi (gợi ý rỗng), KHÔNG rơi về `codex exec` (exec còn tra web Cached). App-server giả, 0 CLI thật."""

    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        self.muc_mh([{"effort": "none"}, {"effort": "minimal"}, {"effort": "low"}, {"effort": "high"}], slug="gpt-gia")
        self.ghi, self.kb = str(self.g / "ghi_as.json"), str(self.g / "kb_as.json")
        Path(self.kb).write_text(json.dumps({"total": {"inputTokens": 1, "outputTokens": 1}}), encoding="utf-8")
        self.enterContext(mock.patch.object(dangnhap_goi, "_env", return_value=dict(os.environ)))
        self.enterContext(mock.patch.object(dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.enterContext(mock.patch.object(congai, "_doc_han_muc_codex", return_value={}))
        self.enterContext(mock.patch.object(congai, "_mohinh_codex", return_value=None))
        self.lenh_as = []

    def muc_mh(self, muc_ds, slug):
        (self.g / "codex").mkdir(parents=True, exist_ok=True)
        (self.g / "codex" / "models_cache.json").write_text(json.dumps({"models": [
            {"slug": slug, "visibility": "list", "priority": 1, "supported_reasoning_levels": muc_ds}]}), encoding="utf-8")
        dm._NHO.clear()
        dm.danh_sach()

    def chay_as(self, loi=False):
        goc = congai._chay_as

        def chay(lenh, env, cau, mohinh, nghe, giay=congai.GIAY_TOIDA, giay_khoi_dau=congai.GIAY_KHOI_DAU_AS, congcu=None):
            self.lenh_as.append((list(lenh), congcu, nghe))
            if loi:
                raise congai._CanExec("initialize: không trả lời")
            return goc([sys.executable, "-X", "utf8", str(DAY / "as_gia_p13.py"), self.kb, self.ghi], env, cau, mohinh,
                       nghe, giay, giay_khoi_dau, congcu=congcu)
        return chay

    def goi_nen(self, loi=False, **k):
        with mock.patch.object(congai, "_chay_as", side_effect=self.chay_as(loi)), \
                mock.patch.object(congai, "_chay", side_effect=self.chay):
            return congai.goi("Câu", loai_viec="viecnen_chung", bo_kynang=True, **k)

    def ghi_as(self):
        return json.loads(Path(self.ghi).read_text(encoding="utf-8"))

    def test_app_server_tat_web_ephemeral_muc_thap_nhat(self):
        kq = self.goi_nen(muc_thap=True)
        self.assertEqual(kq.get("chu"), "ok", kq)
        self.assertEqual(self.lenh, [])                                                     # 0 lần `codex exec`
        lenh, congcu, nghe = self.lenh_as[-1]
        self.assertEqual(lenh, ["cli-khong-co", "app-server", "--disable", "shell_tool", "--disable", "view_image"])
        self.assertNotIn("-c", lenh)                                                        # QĐ374, ban088/test_bm16d
        self.assertIsNone(congcu)                                                           # 0 công cụ IGM360
        self.assertEqual(nghe.chu, ["ok"])                                                  # người nghe câm (0 trang nhận)
        ts = self.ghi_as()["thread_start"]
        self.assertEqual(ts.get("config"), {"web_search": "disabled"})
        self.assertIs(ts.get("ephemeral"), True)
        self.assertEqual((ts.get("sandbox"), ts.get("approvalPolicy")), ("read-only", "never"))
        for khoa in ("dynamicTools", "serviceTier"):
            self.assertNotIn(khoa, ts, khoa)
        self.assertEqual(self.ghi_as()["turn_start"].get("effort"), "minimal")             # thấp nhất, bỏ "none" (QĐ441)

    def test_app_server_loi_khong_roi_ve_exec(self):
        kq = self.goi_nen(loi=True, muc_thap=True)
        self.assertIn("loi", kq)
        self.assertEqual(len(self.lenh_as), 1)
        self.assertEqual(self.lenh, [])                                                     # KHÔNG chạy `codex exec`
        with mock.patch.object(congai, "goi", return_value=kq):
            self.assertIsNone(goiy._hoi_ai("Câu"))                                          # → gợi ý rỗng

    def test_viec_nen_khac_giu_exec(self):
        kq = self.goi_nen()
        self.assertEqual(kq.get("chu"), "ok", kq)
        self.assertEqual(self.lenh_as, [])                                                  # việc nền khác: như cũ
        self.assertIn("exec", self.lenh[-1])
        self.assertNotIn("-c", self.lenh[-1])


if __name__ == "__main__":
    unittest.main()
