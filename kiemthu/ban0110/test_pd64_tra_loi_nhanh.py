"""Bài kiểm 0.11.0 P17 T8-06 – PD64 Trả lời nhanh (QĐ453, QĐ457; chữ QĐ568 (1)–(4); CDA phiếu 23 mục 46.3, 46.3a, 55;
CPO làm rõ R6-1, R6-2, R6-4, R6-5 A, R6-6; HC-P17-8 A).

Máy chủ:
- Bảng hỗ trợ (R6-1): Claude theo mã mô hình THẬT sau khi đổi bí danh = {claude-fable-5-2, claude-opus-5-5, claude-opus-5}
  (code.claude.com/docs/en/fast-mode.md dòng 15, 19 – Opus 4.8 bị API từ chối); Codex (R6-6): `service_tiers[].id ==
  "priority"` trong `models_cache.json`. GET /mohinh/danhsach: mỗi mô hình có khóa `nhanh` (bool) – công tắc ẩn khi false.
- Claude (F10, R6-2, R6-4): `--settings` LUÔN có `fastMode` rõ (bật = true chỉ khi cuộc bật + mô hình hỗ trợ); việc nền
  `fastMode:false` dựng trong `_caidat_claude`, nhẹ (chuỗi JSON, 0 ghi tệp, 0 quét thư mục), 0 biến môi trường mới.
  Dòng `system`/`notification` "Out of usage credits" (fast-mode.md dòng 251–255) → `tocdo` "chuan", KHÔNG chạy lần 02.
- Codex app-server (46.3a, R6-6): `thread/start.serviceTier` "fast" (cuộc bật + mô hình có "priority") / "default" (mọi lượt
  trò chuyện khác); phản hồi `serviceTier` khác "priority"/"fast" (config_types.rs `from_request_value`) → `tocdo` "chuan".
  `codex exec` (dự phòng K7, việc nền – R6-5 A): KHÔNG `-c`; lượt bật nhanh rơi xuống exec → `tocdo` "chuan".
- `tocdo` vào H08 `phu_json` lúc INSERT tin AI: "nhanh" · "chuan" (bật mà không chạy nhanh) · vắng (tắt).
- Cuộc mới: tin đầu mang `nhanh` (như `muc` T8-03) → H07 cùng lúc INSERT + F04 `tra_loi_nhanh`.
0 bảng, 0 cột. 0 CLI thật (`_chay` giả, app-server giả `as_gia_pd64.py`), 0 mạng, 0 ghi /dulieu thật.
"""
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import maso
from maychu.hethong.mohinh import congai, dangnhap_goi, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap, co

DAY = Path(__file__).resolve().parent
HET_TD = {"type": "system", "subtype": "notification", "text": "Fast mode disabled · Out of usage credits"}


def cache_codex(goc: Path) -> None:
    goc.mkdir(parents=True, exist_ok=True)
    (goc / "models_cache.json").write_text(json.dumps({"models": [
        {"slug": "gpt-a", "service_tiers": [{"id": "priority", "name": "Fast"}]},
        {"slug": "gpt-b", "service_tiers": [{"id": "flex", "name": "Flex"}]},
        {"slug": "gpt-c"},
        {"slug": "gpt-d", "service_tiers": "priority"},
        {"slug": "gpt-e", "service_tiers": [{"id": "fast"}]}]}), encoding="utf-8")


class KiemBangHoTro(NenGoi):
    def test_r6_1_claude_theo_ma_that(self):
        self.assertEqual(dm.NHANH_CLAUDE, frozenset({"claude-fable-5-2", "claude-opus-5-5", "claude-opus-5"}))
        ca = [(("claude-opus-5-5", None), True), (("claude-fable-5-2[1m]", None), True), (("claude-opus-5", None), True),
              (("opus", "2.1.331"), True), (("opus", "2.1.219"), True), (("opus", "2.1.200"), False),   # bí danh → opus-4-8
              (("claude-opus-4-8", "2.1.331"), False), (("sonnet", "2.1.331"), False), (("opus", None), False),
              ((None, "2.1.331"), False), (("fable", "2.1.321"), True), (("fable", "2.1.300"), False)]
        for (ma, ban), mong in ca:
            self.assertIs(dm.nhanh_claude_mh(ma, ban), mong, (ma, ban))

    def test_r6_6_codex_priority(self):
        cache_codex(self.g / "codex")
        kq = {s: dm.nhanh_codex(1, s) for s in ("gpt-a", "gpt-b", "gpt-c", "gpt-d", "gpt-e", "khong-co", None)}
        self.assertEqual(kq, {"gpt-a": True, "gpt-b": False, "gpt-c": False, "gpt-d": False, "gpt-e": False,
                              "khong-co": False, None: False})
        (self.g / "codex" / "models_cache.json").write_text("{hỏng", encoding="utf-8")
        self.assertIs(dm.nhanh_codex(1, "gpt-a"), False)

    def test_danh_sach_co_khoa_nhanh(self):
        self.assertIs(dm._nhanh_mh("goi_claude", {}, "opus", {"ban": "2.1.331"}), True)
        self.assertIs(dm._nhanh_mh("goi_claude", {}, "claude-opus-4-8", {"ban": "2.1.331"}), False)
        self.assertIs(dm._nhanh_mh("khoa_api", {"ma": "khoa_anthropic_01"}, "claude-opus-5-5", {}), False)   # 0 nguồn khóa API
        cache_codex(self.g / "codex")
        nho = {}
        with mock.patch.object(dm, "_goi_cua", return_value=("chatgpt", 1)):
            self.assertEqual([dm._nhanh_mh("goi_chatgpt", {}, s, nho) for s in ("gpt-a", "gpt-b")], [True, False])
        self.assertIn(("nhanh", 1), nho)                                                    # đọc tệp 01 lần / tài khoản
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        with mock.patch.object(dm, "_ban_claude", return_value="2.1.331"):
            ds = dm.danh_sach()
        mh = [m for g in ds["nhom"] for m in g["mohinh"]]
        self.assertTrue(mh)
        self.assertTrue(all(isinstance(m.get("nhanh"), bool) for m in mh), mh)
        self.assertEqual({m["ma"]: m["nhanh"] for m in mh if m["ma"] in ("opus", "sonnet")}, {"opus": True, "sonnet": False})


class NenClaude(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.caidat, self.them = [], []
        self.enterContext(mock.patch.object(dm, "_ban_claude", return_value="2.1.331"))

    def chay(self, lenh, env, vao=None, giay=None):
        self.lenh.append(list(lenh))
        if "--settings" in lenh:
            v = co(lenh, "--settings")
            self.caidat.append(json.loads(v) if v.lstrip().startswith("{") else json.loads(Path(v).read_text(encoding="utf-8")))
        dong = [*self.them, {"type": "result", "subtype": "success", "result": "ok", "usage": {"input_tokens": 1, "output_tokens": 1}}]
        return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x, ensure_ascii=False) for x in dong), "")

    def claude_tc(self, nhanh, mohinh="claude-opus-5-5"):
        """01 lượt trò chuyện Claude (đường tra web, không thư mục lượt) với cờ Trả lời nhanh của cuộc."""
        t1, t2 = congai._TRA_WEB.set(True), congai._NHANH.set(nhanh)
        try:
            with mock.patch.object(congai, "_chay", side_effect=self.chay):
                return congai._goi_claude(1, "x", mohinh)
        finally:
            congai._NHANH.reset(t2)
            congai._TRA_WEB.reset(t1)


class KiemClaude(NenClaude):
    def test_tat_ep_ro_false(self):
        kq = self.claude_tc(False)
        self.assertIs(self.caidat[-1]["fastMode"], False)                                 # QĐ457: tắt thì ép rõ chuẩn
        self.assertIsNone(kq.get("tocdo"))
        self.assertIn("permissions", self.caidat[-1])                                     # F10: 01 JSON gộp quyền + tốc độ

    def test_bat_mo_hinh_ho_tro(self):
        kq = self.claude_tc(True)
        self.assertIs(self.caidat[-1]["fastMode"], True)
        self.assertEqual(kq["tocdo"], "nhanh")

    def test_bat_bi_danh_theo_ban(self):
        self.claude_tc(True, "opus")
        self.assertIs(self.caidat[-1]["fastMode"], True)                                  # opus → opus-5-5 ở bản 2.1.331

    def test_r6_4_het_tin_dung_khong_chay_lai(self):
        self.them = [HET_TD]
        kq = self.claude_tc(True)
        self.assertEqual(kq["tocdo"], "chuan")
        self.assertEqual(len(self.lenh), 1)                                               # CLI đã tự chạy lại – IGM360 không chạy lần 02

    def test_dong_thong_bao_khac_giu_nhanh(self):
        self.them = [{"type": "system", "subtype": "notification", "text": "Context compacted"}]
        self.assertEqual(self.claude_tc(True)["tocdo"], "nhanh")

    def test_bat_mo_hinh_khong_ho_tro(self):
        for mh in ("claude-opus-4-8", "claude-sonnet-5-5", None):
            kq = self.claude_tc(True, mh)
            self.assertIs(self.caidat[-1]["fastMode"], False, mh)                         # 4.8: API từ chối → không gửi true
            self.assertEqual(kq["tocdo"], "chuan", mh)

    def test_r6_2_viec_nen_false_nhe(self):
        dl = self.dl / "tam_luot" / "_loidan"
        truoc = sorted(dl.iterdir()) if dl.exists() else []
        with mock.patch.object(congai, "_chay", side_effect=self.chay), \
                mock.patch.object(congai, "_thumuc_dangnhap", side_effect=AssertionError("quét thư mục")):
            kq = congai._goi_claude(1, "x", "claude-opus-5-5")
        l = self.lenh[-1]
        self.assertEqual(json.loads(co(l, "--settings")), {"fastMode": False})           # chuỗi JSON, không đường tệp
        self.assertEqual(co(l, "--tools"), "")                                            # QĐ374 (c) giữ
        self.assertEqual(co(l, "--max-turns"), "1")
        self.assertEqual(sorted(dl.iterdir()) if dl.exists() else [], truoc)              # 0 tệp settings mới
        self.assertIsNone(kq.get("tocdo"))

    def test_viec_nen_khong_nhan_nhanh_qua_goi(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            kq = congai.goi("Câu", loai_viec="trichvanban", nhanh=True)
        self.assertEqual(kq.get("chu"), "ok", kq)
        self.assertEqual(json.loads(co(self.lenh[-1], "--settings")), {"fastMode": False})   # QĐ453: không cho việc nền
        self.assertNotIn("tocdo", kq)

    def test_moi_lenh_claude_co_fastmode(self):
        """F10: mọi đường Claude (trò chuyện có / không thư mục lượt, ghi tệp, việc nền) gửi `fastMode` rõ."""
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=maso.tao())
            congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=maso.tao(), nhanh=True)
            congai.goi("Câu", loai_viec="dexuat")
        self.assertEqual(len(self.caidat), 3)
        self.assertTrue(all(isinstance(c.get("fastMode"), bool) for c in self.caidat), self.caidat)
        self.assertIs(self.caidat[2]["fastMode"], False)


class KiemGoiMangTocDo(NenGoi):
    TL = {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "tien_ma": "USD", "hanmuc": {}, "mohinh_bao": None}

    def goi(self, nhanh, tocdo, loai_viec="trochuyen"):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        nhan = []

        def gia(tk, cau, mh, cli=None):
            nhan.append(congai._NHANH.get())
            return {**self.TL, **({"tocdo": tocdo} if tocdo else {})}
        with mock.patch.object(congai, "_goi_claude", side_effect=gia):
            kq = congai.goi("Câu", loai_viec=loai_viec, ma_luot=maso.tao() if loai_viec == "trochuyen" else None, nhanh=nhanh)
        return kq, nhan

    def test_mang_tocdo_nguon(self):
        kq, nhan = self.goi(True, "nhanh")
        self.assertEqual((kq["tocdo"], nhan), ("nhanh", [True]))

    def test_bat_nguon_khong_bao_thi_chuan(self):
        kq, _ = self.goi(True, None)                                                       # nguồn không chạy nhanh (khóa API…)
        self.assertEqual(kq["tocdo"], "chuan")

    def test_tat_khong_co_tocdo(self):
        kq, nhan = self.goi(False, None)
        self.assertNotIn("tocdo", kq)
        self.assertEqual(nhan, [False])

    def test_viec_nen_bo_nhanh(self):
        kq, nhan = self.goi(True, None, loai_viec="dexuat")
        self.assertEqual(nhan, [None])                                                     # None = đường việc nền
        self.assertNotIn("tocdo", kq)


class KiemCodex(NenGoi):
    """Codex app-server qua `as_gia_pd64.py`; `exec` qua `_chay` giả."""

    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        cache_codex(self.g / "codex")
        self.ghi, self.kb = str(self.g / "ghi_as.json"), str(self.g / "kb_as.json")
        self.kich({"tra": "theo"})
        self.enterContext(mock.patch.object(dangnhap_goi, "_env", return_value=dict(os.environ)))
        self.enterContext(mock.patch.object(dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.enterContext(mock.patch.object(congai, "_doc_han_muc_codex", return_value={}))
        self.enterContext(mock.patch.object(congai, "_mohinh_codex", return_value=None))
        self.enterContext(mock.patch.object(congai, "_congcu_luot", return_value=None))
        self.lenh_as = []

    def kich(self, kb):
        Path(self.kb).write_text(json.dumps(kb), encoding="utf-8")

    def chay_as(self):
        goc = congai._chay_as

        def chay(lenh, env, cau, mohinh, nghe, giay=congai.GIAY_TOIDA, giay_khoi_dau=congai.GIAY_KHOI_DAU_AS, congcu=None):
            self.lenh_as.append(list(lenh))
            return goc([sys.executable, "-X", "utf8", str(DAY / "as_gia_pd64.py"), self.kb, self.ghi], env, cau, mohinh,
                       nghe, giay, giay_khoi_dau, congcu=congcu)
        return chay

    def luot(self, nhanh, mohinh="gpt-a", chay_as=None):
        t1, t2 = congai._NGHE.set(congai.Nghe(lambda loai, **du: None)), congai._NHANH.set(nhanh)
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=chay_as or self.chay_as()), \
                    mock.patch.object(congai, "_chay", side_effect=self.chay),                     mock.patch.object(congai, "_chay_dan", side_effect=lambda l, e, c, *a: self.chay(l, e, vao=c)):
                kq = congai._goi_chatgpt(1, "x", mohinh)
        finally:
            congai._NHANH.reset(t2)
            congai._NGHE.reset(t1)
        self.assertEqual(kq.get("chu"), "ok", kq)
        return kq

    def ts(self):
        return json.loads(Path(self.ghi).read_text(encoding="utf-8"))["thread_start"]

    def test_tat_gui_default(self):
        kq = self.luot(False)
        self.assertEqual(self.ts()["serviceTier"], "default")                             # QĐ457: ép rõ chuẩn, không null
        self.assertIsNone(kq.get("tocdo"))
        self.assertNotIn("-c", self.lenh_as[-1])

    def test_bat_ho_tro(self):
        kq = self.luot(True)
        self.assertEqual(self.ts()["serviceTier"], "fast")
        self.assertEqual(kq["tocdo"], "nhanh")
        self.assertNotIn("serviceTier", json.loads(Path(self.ghi).read_text(encoding="utf-8"))["turn_start"])

    def test_bat_phan_hoi_fast_cung_la_nhanh(self):
        self.kich({"tra": "fast"})
        self.assertEqual(self.luot(True)["tocdo"], "nhanh")

    def test_bat_khong_ho_tro(self):
        for mh in ("gpt-b", "gpt-c", "gpt-e", None):
            kq = self.luot(True, mh)
            self.assertEqual(self.ts()["serviceTier"], "default", mh)                     # R6-6: không "priority" → không gửi fast
            self.assertEqual(kq["tocdo"], "chuan", mh)

    def test_bat_hang_khong_ap(self):
        for kb in ({"tra": "rong"}, {"tra": "flex"}, {"tra": "ultrafast"}):
            self.kich(kb)
            self.assertEqual(self.luot(True)["tocdo"], "chuan", kb)                        # 46.3a (4): đối chiếu phản hồi

    def test_khong_gui_ultrafast_flex(self):
        for nh in (True, False):
            self.luot(nh)
            self.assertIn(self.ts()["serviceTier"], ("fast", "default"))

    def test_du_phong_exec_khong_c(self):
        def hong(*a, **k):
            raise congai._CanExec("thread/start: không trả lời")
        kq = self.luot(True, chay_as=hong)
        self.assertEqual(kq["tocdo"], "chuan")                                             # R6-5 A: exec chạy tốc độ thường
        l = self.lenh[-1]
        self.assertEqual(l[1], "exec")
        self.assertNotIn("-c", l)                                                          # test_bm16d 84 giữ
        self.assertFalse(any("service_tier" in str(x) for x in l))
        kq = self.luot(False, chay_as=hong)
        self.assertIsNone(kq.get("tocdo"))

    def test_ngoai_luot_tro_chuyen_khong_doi(self):
        """Gọi app-server ngoài lượt trò chuyện (kiểm bản CLI mới K1a–K1e, ca PD124) → không thêm `serviceTier`."""
        with mock.patch.object(congai, "_chay_as", side_effect=self.chay_as()):
            congai._chay_as(["x", "app-server"], dict(os.environ), "câu", None, congai.Nghe(lambda loai, **du: None))
        self.assertNotIn("serviceTier", self.ts())


class KiemTroChuyen(unittest.TestCase):
    """`trochuyen`: cờ cuộc (H07) → `congai.goi(nhanh=…)`; `tocdo` → H08 `phu_json`; cuộc mới mang `nhanh` cùng lúc INSERT."""

    def setUp(self):
        from kiemthu.ban087.test_n0_luot import Nen
        self.nen = Nen("setUp")
        self.nen.setUp()
        self.addCleanup(self.nen.tearDown) if hasattr(self.nen, "tearDown") else None
        self.addCleanup(self.nen.doCleanups)
        self.nhan, self.tocdo = [], None

        def goi(cau, **k):
            from kiemthu.ban087.test_n0_luot import TL
            self.nhan.append(k.get("nhanh"))
            return {**TL, **({"tocdo": self.tocdo} if self.tocdo else {})}
        p = mock.patch.object(congai, "goi", side_effect=goi)
        p.start()
        self.addCleanup(p.stop)

    def chay(self, ht, noidung, **k):
        kq = trochuyen.bat_luot(ht, self.nen.ng, noidung, self.nen.dl, **k)
        self.nen.cho_xong(kq["luot_id"])
        return kq["hoithoai_id"]

    def phu_ai(self):
        return [json.loads(t[5]) if t[5] else None for t in self.nen.tin() if t[1] == "ai"]

    def test_cuoc_bat_nhanh_truyen_goi_ghi_tocdo(self):
        ht = self.chay(None, "Câu 01")
        trochuyen.dat_tuychon(ht, self.nen.ng, {"nhanh": True}, self.nen.dl)
        self.tocdo = "nhanh"
        self.chay(ht, "Câu 02")
        self.tocdo = "chuan"
        self.chay(ht, "Câu 03")
        trochuyen.dat_tuychon(ht, self.nen.ng, {"nhanh": False}, self.nen.dl)
        self.tocdo = None
        self.chay(ht, "Câu 04")
        self.assertEqual(self.nhan, [False, True, True, False])
        self.assertEqual([(p or {}).get("tocdo") for p in self.phu_ai()], [None, "nhanh", "chuan", None])

    def test_cuoc_moi_mang_nhanh(self):
        ht = self.chay(None, "Câu 01", nhanh=True)
        self.assertEqual(self.nhan, [True])
        self.assertIs(trochuyen.xem(ht, self.nen.ng, self.nen.dl, gioihan=1)["tuychon"]["nhanh"], True)
        ht2 = self.chay(None, "Câu 01")
        self.assertIs(trochuyen.xem(ht2, self.nen.ng, self.nen.dl, gioihan=1)["tuychon"]["nhanh"], False)   # cuộc mới luôn tắt

    def test_cuoc_moi_nhanh_sai_kieu_400(self):
        for v in ("true", 1, None):
            with self.assertRaises(trochuyen.TuyChonSai) as e:
                trochuyen.bat_luot(None, self.nen.ng, "Câu", self.nen.dl, nhanh=v)
            self.assertEqual(e.exception.ma, "khoa_khong_hop_le")
        self.assertEqual(self.nen.tin(), [])                                               # 400 trước mọi ghi


class KiemApi(unittest.TestCase):
    def setUp(self):
        from kiemthu.ban087.test_n0_luot import Nen
        self.nen = Nen("setUp")
        self.nen.setUp()
        self.addCleanup(self.nen.doCleanups)
        p = mock.patch.object(congai, "goi", side_effect=lambda cau, **k: __import__(
            "kiemthu.ban087.test_n0_luot", fromlist=["TL"]).TL)
        p.start()
        self.addCleanup(p.stop)

    def api(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.nen.ng, "phien_id": "p1",
                                                                        "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def test_tin_dau_nhanh_va_f04(self):
        r = self.api().post("/api/trochuyen", json={"noidung": "Câu 01", "nen": True, "nhanh": True}, headers={"X-IGM360": "1"})
        self.assertEqual(r.status_code, 200, r.text)
        ht = r.json()["hoithoai_id"]
        self.nen.cho_xong(r.json()["luot_id"])
        x = self.api().get(f"/api/trochuyen/{ht}?gioihan=1", headers={"X-IGM360": "1"}).json()
        self.assertIs(x["tuychon"]["nhanh"], True)
        self.assertEqual([f[0] for f in self.nen.f04("tra_loi_nhanh")], [f"bật trả lời nhanh@{ht}"])
        r = self.api().post("/api/trochuyen", json={"noidung": "Câu", "nen": True, "nhanh": "true"}, headers={"X-IGM360": "1"})
        self.assertEqual(r.status_code, 422)                                               # chỉ nhận true / false


class KiemNguonMa(unittest.TestCase):
    def test_01_ham_dung_fastmode(self):
        import inspect
        src = inspect.getsource(congai)
        self.assertEqual(src.count('"fastMode"'), 2, "fastMode chỉ dựng trong _caidat_claude")   # F10: 01 hàm
        self.assertEqual(inspect.getsource(congai._caidat_claude).count('"fastMode"'), 2)
        self.assertNotIn("service_tier=", src)                                            # R6-5 A: không -c service_tier
        self.assertNotIn("ultrafast", src.replace("# ", ""))
        self.assertNotIn("CLAUDE_CODE_DISABLE_FAST_MODE", src)                            # R6-2: 0 biến môi trường

    def test_khong_vong_chay_lai(self):
        import inspect
        self.assertNotIn("_NHANH.set(False)", inspect.getsource(congai._goi_claude_chay))   # R6-4: Claude không chạy lần 02


# ---------------- Trang (node, DOM giả) ----------------
from kiemthu.ban0110.test_pd62_t803_hangduoi import NEN_TRANG, doc_js, khoi   # noqa: E402
from kiemthu.ban0110.test_p20_thutu_nguon import CO_NODE, NODE                 # noqa: E402
import tempfile                                                                # noqa: E402

CHU = {"loi": "Chưa lưu được tùy chọn của cuộc này. {Gọi} thử lại.",
       "giua": "Bật giữa cuộc: lượt đầu tính tín dụng cho cả nội dung đã trò chuyện."}
CLAUDE = {"g": {"nhom": "goi_claude", "nguon_id": "n1"}, "m": {"nhanh": True, "muc": ["low", "high"], "muc_macdinh": "low"}}
CODEX = {"g": {"nhom": "goi_chatgpt", "nguon_id": "n2"}, "m": {"nhanh": True, "muc": ["low", "high"], "muc_macdinh": "low"}}


def chay_nh(kich: str, d: dict | None = None, api: str = "return null;", an: bool = False, chon=None) -> dict:
    """Khối <HANGDUOI> (gồm <NHANH>) + CHU_TC, CHU_G1, ghimMay của app.js thật; DOM, api(), document giả."""
    js = doc_js().replace("\r\n", "\n")
    ma = (NEN_TRANG.replace("__D__", json.dumps(d or {"htId": "h1"})).replace("__API__", api).replace("__SR__", "undefined")
          .replace("const icoMau = () => '<svg></svg>'; const ICON = new Proxy({}, {get: () => '<svg></svg>'});",
                   "const icoMau = (s, m, c) => '<i ico=\"' + s + '\" mau=\"' + m + '\" co=\"' + c + '\"></i>';"
                   " const ICON = new Proxy({}, {get: (o, k) => k});")
          + "El.prototype.insertAdjacentHTML = function () {};\n"
          + "const document = {hidden: " + json.dumps(an) + ", NGHE: {}, addEventListener(k, f) { this.NGHE[k] = f; },"
            " querySelector() { return null; }, getElementById() { return null; }};\n"
          + "const NB = '\\u00a0'; const cum = x => String(x); const hai = n => String(n).padStart(2, '0'); const innerWidth = 1440;\n"
          + "const dangChonChat = () => (" + json.dumps(chon or CLAUDE) + ");\n"
          + js[js.index("const CHU_TC = {"):js.index("const CHU_G3 = {")] + "\n"
          + khoi(js, "function ghimMay(ht, tc) {", "async function ghimGui(ht, k, baoLoi) {") + "\n"
          + khoi(js, "// <HANGDUOI>", "// </HANGDUOI>") + "\n"
          "(async () => { const kq = await (" + kich + ");"
          " console.log(JSON.stringify({kq, bao: BAO, goi: GOI, D})); })()"
          ".catch(e => { console.error(e.stack); process.exit(3); });\n")
    with tempfile.TemporaryDirectory() as tm:
        f = Path(tm) / "t.js"
        f.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemTrang(unittest.TestCase):
    def test_hang_cong_tac_claude_giua_cuoc(self):
        h = chay_nh("nhanhHang(dangChonChat())", d={"htId": "h1", "tcNhanh": {"h1": True}, "tin": [{"id": 1}]})["kq"]
        for x in ('class="muc-nhanh"', '<i ico="zap" mau="var(--xem)" co="16">', "<b>Trả lời nhanh</b>",
                  "Tính thêm tín dụng ngoài gói", CHU["giua"], 'data-nhanh role="switch" aria-checked="true"', " checked>"):
            self.assertIn(x, h)

    def test_hang_chatgpt_va_cuoc_moi(self):
        h = chay_nh("nhanhHang(dangChonChat())", d={"htId": "h1", "tin": [{"id": 1}]}, chon=CODEX)["kq"]
        self.assertIn("Tốn hạn mức gói nhiều hơn", h)
        self.assertNotIn(CHU["giua"], h)                                                 # P17-23 chỉ Claude
        self.assertIn('aria-checked="false"', h)
        h = chay_nh("nhanhHang(dangChonChat())", d={"htId": None, "tin": []})["kq"]
        self.assertNotIn(CHU["giua"], h)                                                 # cuộc chưa có tin

    def test_06_3_an_khi_mo_hinh_khong_ho_tro(self):
        x = {"nac": ["low", "high"], "md": "low", "tenNg": "", **CLAUDE}
        self.assertIn("data-nhanh", chay_nh("mucHop(" + json.dumps(x) + ")")["kq"])
        x["m"] = {**x["m"], "nhanh": False}
        self.assertNotIn("data-nhanh", chay_nh("mucHop(" + json.dumps(x) + ")")["kq"])

    def test_06_5_chip_co_zap_khi_bat(self):
        o = chay_nh("(veHangDuoi(), $('#muc-chat').innerHTML)", d={"htId": "h1", "tcNhanh": {"h1": True}, "tcMuc": {}, "dsmh": {}})
        self.assertIn('<i ico="zap" mau="var(--xem)" co="14"></i>Thấp', o["kq"])
        self.assertIn("Trả lời nhanh", o["kq"].split(">")[0])                              # nhãn đọc của chip
        o = chay_nh("(veHangDuoi(), $('#muc-chat').innerHTML)", d={"htId": "h1", "tcNhanh": {"h1": False}, "tcMuc": {}, "dsmh": {}})
        self.assertNotIn('ico="zap"', o["kq"])
        o = chay_nh("(veHangDuoi(), $('#muc-chat').innerHTML)", d={"htId": "h1", "tcNhanh": {"h1": True}, "tcMuc": {}, "dsmh": {}},
                    chon={**CLAUDE, "m": {**CLAUDE["m"], "nhanh": False}})
        self.assertNotIn('ico="zap"', o["kq"])                                            # mô hình không có: không dấu

    def test_chon_cuoc_da_co_goi_a27(self):
        o = chay_nh("nhanhChon(true)", d={"htId": "h1", "tcNhanh": {}},
                    api="return {tuychon: {mohinh_id: null, muc: null, nhanh: true}};")
        self.assertEqual((o["kq"], o["goi"], o["D"]["tcNhanh"]), (True, [["/trochuyen/h1/tuychon", {"nhanh": True}]], {"h1": True}))

    def test_chon_cuoc_moi_giu_trang_roi_gui_tin_dau(self):
        o = chay_nh("nhanhChon(true).then(k => [k, D.nhanhMoi, nhanhThem({noidung: 'a'}), nhanhThem({hoithoai_id: 'h1', noidung: 'a'})])",
                    d={"htId": None})
        self.assertEqual(o["kq"], [True, True, {"noidung": "a", "nhanh": True}, {"hoithoai_id": "h1", "noidung": "a"}])
        self.assertEqual(o["goi"], [])
        self.assertEqual(chay_nh("nhanhThem({noidung: 'a'})", d={"htId": None, "nhanhMoi": False})["kq"], {"noidung": "a"})

    def test_p17_22_loi_may_chu_giu_lua_chon_cu(self):
        o = chay_nh("nhanhChon(true)", d={"htId": "h1", "tcNhanh": {"h1": False}},
                    api="throw Object.assign(new Error('Internal'), {status: 500});")
        self.assertEqual((o["kq"], o["bao"], o["D"]["tcNhanh"]), (False, [[CHU["loi"], "loi"]], {"h1": False}))
        o = chay_nh("nhanhChon(true)", d={"htId": "h1", "tcNhanh": {"h1": False}},
                    api="throw Object.assign(new Error('Tùy chọn không hợp lệ'), {status: 400});")
        self.assertEqual(o["bao"], [["Tùy chọn không hợp lệ", "loi"]])

    def test_06_4_dong_duoi_cau_tra_loi(self):
        o = chay_nh("[nhanhTin({phu: {tocdo: 'chuan'}}), nhanhTin({phu: {tocdo: 'nhanh'}}), nhanhTin({phu: {}}), nhanhTin({})]")
        a, *con = o["kq"]
        self.assertIn('class="tn-meta tn-tocdo"', a)
        self.assertIn("Hãng chưa nhận Trả lời nhanh, đã chạy ở tốc độ thường.", a)
        self.assertEqual(con, ["", "", ""])

    def test_hc_p17_8_the_hien_lai_doc_lai(self):
        o = chay_nh("nhanhThe()", d={"htId": "h1", "tcNhanh": {"h1": False}, "tcMuc": {}, "dsmh": {}},
                    api="return {tuychon: {mohinh_id: 'goi_claude|opus', muc: 'high', nhanh: true}};")
        self.assertEqual(o["goi"], [["/trochuyen/h1?gioihan=1", None]])
        self.assertEqual((o["D"]["tcNhanh"], o["D"]["tcMuc"], o["D"]["tcGhim"]), ({"h1": True}, {"h1": "high"}, {"h1": "goi_claude|opus"}))
        self.assertEqual(chay_nh("nhanhThe()", d={"htId": "h1"}, an=True)["goi"], [])      # thẻ đang ẩn: không đọc
        self.assertEqual(chay_nh("nhanhThe()", d={"htId": None})["goi"], [])               # chưa mở cuộc
        o = chay_nh("nhanhThe()", d={"htId": "h1"}, api="throw Object.assign(new Error('x'), {status: 500});")
        self.assertEqual(o["bao"], [[CHU["loi"], "loi"]])

    def test_noi_vao_trang(self):
        js = doc_js().replace("\r\n", "\n")
        a = khoi(js, "async function api(duong, than) {", "  try {")
        self.assertIn("than = nhanhThem(than);", a)
        self.assertLess(a.index("nhanhThem"), a.index("nen: true"))
        self.assertIn("if (!ht0) { (D.tcNhanh = D.tcNhanh || {})[D.htId] = !!D.nhanhMoi; D.nhanhMoi = false; }", js)
        self.assertIn("D.mucMoi = null; D.nhanhMoi = false; HD.mo = null;", js)              # cuộc mới luôn tắt
        self.assertIn("(typeof nhanhTin === 'function' ? nhanhTin(x) : '')", khoi(js, "function tinHtml(x) {", "function veTin(ds, giu) {"))
        g = khoi(js, "function hdGan() {", "// </HANGDUOI>")
        self.assertIn("document.addEventListener('visibilitychange', nhanhThe);", g)
        self.assertIn("[data-nhanh]", g)
        h = (GD_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn(".muc-nhanh{display:flex;align-items:center;gap:8px;border-top:1px solid var(--ke);margin-top:10px;padding-top:10px}", h)


GD_DIR = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


if __name__ == "__main__":
    unittest.main()
