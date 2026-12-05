"""Bài kiểm 0.11.0 P18 T9-01 – PD66: J03 lượt trò chuyện rỗng hỏi lại 01 lần cùng luồng / phiên, mọi nguồn rỗng báo câu QĐ568 (11);
J10 mở bộ chọn mô hình → gói ChatGPT đọc lại `models_cache.json` trên đĩa (0 lượt mạng).

Căn cứ: QĐ557 J03, J10; QĐ433 (làm như mã tham khảo 0.642.2: main.py 3502 câu nhắc, 22245–22262 Codex cùng luồng, 22831 Claude
`--resume`); chữ CHU_TC '11' (QĐ568 (11)); Tasklist_0110 T9-01 (M8: exec không mã phiên → chạy lại 01 lần câu gốc + câu nhắc).
Tiêu chí: rỗng 01 lần rồi có chữ → 01 nguồn, 02 lần gọi, lần 02 cùng mã luồng / phiên; rỗng 02 lần → nguồn kế; mọi nguồn rỗng →
chữ (11) đúng nguyên văn; hạn mức / lỗi khác → 0 lần hỏi lại; lượt gợi ý T8-07, việc nền → 0 lần hỏi lại; F04 ghi lượt hỏi lại;
`moi=1` → đọc lại tệp, 0 lượt mạng, gói Claude / khóa API giữ nhịp 24 giờ.
0 CLI thật (`_chay`, `_chay_dan` giả; app-server giả `as_gia_pd66.py`), 0 mạng, 0 ghi /dulieu thật.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, dangnhap_goi
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap
from kiemthu.ban0110.test_pd64_tra_loi_nhanh import cache_codex

DAY = Path(__file__).resolve().parent
H = {"X-IGM360": "1"}


def dong(*o) -> str:
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in o)


def claude_ra(chu: str, phien: str | None = "phien-1", loi: bool = False) -> str:
    init = {"type": "system", "subtype": "init", "model": "claude-gia", **({"session_id": phien} if phien else {})}
    kq = ({"type": "result", "subtype": "error_during_execution", "is_error": True, "errors": ["hỏng"]} if loi else
          {"type": "result", "subtype": "success", "is_error": False, "result": chu, "usage": {"input_tokens": 3, "output_tokens": 1},
           "total_cost_usd": 0.0})
    return dong(init, kq)


def exec_ra(chu: str, luong: str | None = "luong-ex") -> str:
    o = ([{"type": "thread.started", "thread_id": luong}] if luong else []) \
        + ([{"type": "item.completed", "item": {"type": "agent_message", "text": chu}}] if chu else []) \
        + [{"type": "turn.completed", "usage": {"input_tokens": 4, "output_tokens": 1}}]
    return dong(*o)


def f04_hoi_lai(dl) -> list:
    cn = ketnoi.mo("Nhatky", dl)
    try:
        return [tuple(r) for r in cn.execute("SELECT congcu, thamso_tomtat, ketqua FROM nhatky_thaotac WHERE lenhcon = ?",
                                             (congai.F04_HOI_LAI["lenhcon"],))]
    finally:
        cn.close()


class NenRong(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.enterContext(mock.patch.object(dm, "_ban_claude", return_value="2.1.331"))
        self.ra = []            # đầu ra lần lượt của _chay_dan / _chay giả
        self.lenh_goi, self.vao_goi = [], []

    def gia(self, lenh, env, vao=None, *a):
        self.lenh_goi.append(list(lenh))
        self.vao_goi.append(vao)
        return subprocess.CompletedProcess(lenh, 0, self.ra.pop(0) if self.ra else "", "")

    def chay_tc(self, ham, *ts, nghe=True):
        """01 lượt trò chuyện (có người nghe – N0) hoặc việc nền (không người nghe)."""
        t1 = congai._TRA_WEB.set(True)
        t2 = congai._NGHE.set(congai.Nghe() if nghe else None)
        try:
            with mock.patch.object(congai, "_chay_dan", side_effect=lambda l, e, c, *a: self.gia(l, e, c)), \
                    mock.patch.object(congai, "_chay", side_effect=lambda l, e, vao=None, giay=None: self.gia(l, e, vao)):
                return ham(*ts)
        finally:
            congai._NGHE.reset(t2)
            congai._TRA_WEB.reset(t1)


class KiemJ03Claude(NenRong):
    def test_rong_01_lan_roi_co_chu_cung_phien(self):
        self.ra = [claude_ra(""), claude_ra("ok")]
        kq = self.chay_tc(congai._goi_claude, 1, "Câu hỏi", "claude-opus-5-5")
        self.assertEqual(kq["chu"], "ok")
        self.assertEqual(len(self.lenh_goi), 2)                                             # 02 lần gọi, 01 nguồn
        l2 = self.lenh_goi[1]
        self.assertEqual(l2[l2.index("--resume") + 1], "phien-1")                           # cùng phiên
        self.assertEqual(self.vao_goi[1], congai.CAU_NHAC_RONG)                            # chỉ gửi câu nhắc
        self.assertEqual(kq["vao"], 6)                                                     # cộng token cả 02 lần
        self.assertEqual(kq["hoi_lai"], 1)                                                 # `_thu` ghi F04 sau G04

    def test_rong_02_lan_la_luot_rong(self):
        self.ra = [claude_ra(""), claude_ra("  ")]
        with self.assertRaises(congai.LuotRong) as e:
            self.chay_tc(congai._goi_claude, 1, "Câu hỏi", "claude-opus-5-5")
        self.assertEqual((e.exception.hang, e.exception.mohinh), ("Claude", "claude-gia"))
        self.assertEqual(len(self.lenh_goi), 2)                                             # không hỏi lại lần 02

    def test_khong_ma_phien_chay_lai_cau_goc_kem_cau_nhac(self):
        self.ra = [claude_ra("", phien=None), claude_ra("ok", phien=None)]
        kq = self.chay_tc(congai._goi_claude, 1, "Câu hỏi", "claude-opus-5-5")
        self.assertEqual(kq["chu"], "ok")
        self.assertNotIn("--resume", self.lenh_goi[1])
        self.assertTrue(self.vao_goi[1].startswith(self.vao_goi[0]))                        # M8: câu gốc + câu nhắc
        self.assertTrue(self.vao_goi[1].endswith(congai.CAU_NHAC_RONG))

    def test_loi_khac_khong_hoi_lai(self):
        self.ra = [claude_ra("", loi=True)]
        with self.assertRaises(congai.LoiAI):
            self.chay_tc(congai._goi_claude, 1, "Câu hỏi", "claude-opus-5-5")
        self.assertEqual(len(self.lenh_goi), 1)

    def test_viec_nen_khong_hoi_lai(self):
        self.ra = [claude_ra("")]
        kq = self.chay_tc(congai._goi_claude, 1, "Câu hỏi", "claude-opus-5-5", nghe=False)
        self.assertEqual((kq["chu"], len(self.lenh_goi)), ("", 1))                           # cách cũ: không hỏi lại
        self.assertNotIn("hoi_lai", kq)

    def test_goi_thu_ban_cli_khong_hoi_lai(self):
        self.ra = [claude_ra("")]
        kq = self.chay_tc(congai._goi_claude, 1, "Câu hỏi", "claude-opus-5-5", "cli-gia")    # CDA (a): Gọi thử / kiểm bản CLI
        self.assertEqual((kq["chu"], len(self.lenh_goi)), ("", 1))

    def test_chay_tiep_p19_khong_hoi_lai(self):
        self.ra = [claude_ra("")]                                                         # CDA (c), (f): giữ cách cũ
        kq = self.chay_tc(congai._goi_claude_chay, ["claude", "-p", "--resume", "phien-h14"], 1, "", "claude-opus-5-5", None,
                          False, False, False)
        self.assertEqual((kq["chu"], len(self.lenh_goi)), ("", 1))
        src = Path(congai.__file__).read_text(encoding="utf-8")
        self.assertIn("kq = _goi_claude_chay(lenh, taikhoan, cau, mohinh, cli, ghi_tep, hoi_lai=not tiep)", src)

    def test_hoan_cho_duyet_khong_hoi_lai(self):
        init = {"type": "system", "subtype": "init", "model": "claude-gia", "session_id": "phien-1"}
        kq_ra = {"type": "result", "subtype": "success", "is_error": False, "result": "", "stop_reason": "tool_deferred",
                 "deferred_tool_use": {"id": "tu-1", "name": "Write", "input": {}}, "usage": {"input_tokens": 1}}
        self.ra = [dong(init, kq_ra)]
        with tempfile.TemporaryDirectory() as t:                                           # CDA (b): lượt hoãn chờ duyệt
            luot = Path(t) / "luot" / "l1"
            luot.mkdir(parents=True)
            tok = congai._THUMUC_LUOT.set(str(luot))
            try:
                kq = self.chay_tc(congai._goi_claude_chay, ["claude", "-p"], 1, "Câu hỏi", "claude-opus-5-5", None, True)
            finally:
                congai._THUMUC_LUOT.reset(tok)
        self.assertEqual((kq["cho_duyet"]["ma_phien"], len(self.lenh_goi)), ("phien-1", 1))


class KiemJ03Codex(NenRong):
    def setUp(self):
        super().setUp()
        cache_codex(self.g / "codex")
        self.ghi, self.kb = str(self.g / "ghi_as.json"), str(self.g / "kb_as.json")
        self.enterContext(mock.patch.object(dangnhap_goi, "_env", return_value=dict(os.environ)))
        self.enterContext(mock.patch.object(dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.enterContext(mock.patch.object(congai, "_doc_han_muc_codex", return_value={}))
        self.enterContext(mock.patch.object(congai, "_mohinh_codex", return_value=None))
        self.enterContext(mock.patch.object(congai, "_congcu_luot", return_value=None))

    def kich(self, kb):
        Path(self.kb).write_text(json.dumps(kb), encoding="utf-8")

    def luot(self, kb, nen=False):
        self.kich(kb)
        goc = congai._chay_as

        def chay(lenh, env, cau, mohinh, nghe, *a, **k):
            return goc([sys.executable, "-X", "utf8", str(DAY / "as_gia_pd66.py"), self.kb, self.ghi], env, cau, mohinh, nghe, *a, **k)
        t1 = congai._NGHE.set(None if nen else congai.Nghe())
        t2 = congai._AS_NEN.set({} if nen else None)
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=chay):
                return congai._goi_chatgpt(1, "Câu hỏi", "gpt-a")
        finally:
            congai._AS_NEN.reset(t2)
            congai._NGHE.reset(t1)

    def turn(self):
        return json.loads(Path(self.ghi).read_text(encoding="utf-8"))["turn_start"]

    def test_app_server_rong_01_lan_hoi_lai_cung_luong(self):
        kq = self.luot({"rong": 1})
        self.assertEqual(kq["chu"], "ok")
        t = self.turn()
        self.assertEqual(len(t), 2)
        self.assertEqual({x["threadId"] for x in t}, {"luong-pd66"})                        # cùng luồng
        self.assertEqual(t[1]["input"], [{"type": "text", "text": congai.CAU_NHAC_RONG}])
        self.assertEqual(kq["hoi_lai"], 1)

    def test_kiem_app_server_goi_thu_khong_hoi_lai(self):
        self.kich({"rong": 1})                                                             # CDA (a): Gọi thử bản CLI
        goc = congai._chay_as

        def chay(lenh, env, cau, mohinh, nghe, *a, **k):
            return goc([sys.executable, "-X", "utf8", str(DAY / "as_gia_pd66.py"), self.kb, self.ghi], env, cau, mohinh, nghe, *a, **k)
        with mock.patch.object(congai, "_chay_as", side_effect=chay):
            with self.assertRaises(RuntimeError) as e:
                congai.kiem_app_server(1, "Câu ngắn", "cli-gia")
        self.assertNotIsInstance(e.exception, congai.LuotRong)
        self.assertEqual(len(self.turn()), 1)

    def test_app_server_rong_02_lan_la_luot_rong(self):
        with self.assertRaises(congai.LuotRong) as e:
            self.luot({"rong": 2})
        self.assertEqual((e.exception.hang, e.exception.mohinh), ("ChatGPT", "gpt-gia"))
        self.assertEqual(len(self.turn()), 2)

    def test_app_server_luot_hong_khong_hoi_lai(self):
        with self.assertRaises(RuntimeError) as e:
            self.luot({"loi": True})
        self.assertNotIsInstance(e.exception, congai.LuotRong)
        self.assertEqual(len(self.turn()), 1)

    def test_luot_goi_y_t807_khong_hoi_lai(self):
        with self.assertRaises(RuntimeError) as e:
            self.luot({"rong": 1}, nen=True)                                               # QĐ443: 01 lượt, không hỏi lại
        self.assertNotIsInstance(e.exception, congai.LuotRong)
        self.assertEqual(len(self.turn()), 1)

    def chay_exec(self):
        t1 = congai._NGHE.set(congai.Nghe())
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=congai._CanExec("chưa chạy được")), \
                    mock.patch.object(congai, "_chay_dan", side_effect=lambda l, e, c, *a: self.gia(l, e, c)):
                return congai._goi_chatgpt(1, "Câu hỏi", "gpt-a")
        finally:
            congai._NGHE.reset(t1)

    def test_exec_rong_co_ma_luong_resume(self):
        self.ra = [exec_ra(""), exec_ra("ok", luong=None)]
        kq = self.chay_exec()
        self.assertEqual(kq["chu"], "ok")
        l1, l2 = self.lenh_goi
        self.assertEqual(l2[-3:], ["resume", "luong-ex", "-"])                              # cùng phiên exec
        self.assertEqual(l2[:-3], l1[:-1])                                                  # giữ đủ cờ QĐ374, không `-c`
        self.assertNotIn("-c", l2)
        dau = l2[:l2.index("resume")]                                                      # CDA (d): cờ đặt trước `resume`
        self.assertIn(["--sandbox", "read-only"], [dau[i:i + 2] for i in range(len(dau) - 1)])   # thread/resume chỉ gửi sandbox khi ghi rõ
        self.assertEqual(dau[2:2 + len(congai.CODEX_TAT_LENH)], congai.CODEX_TAT_LENH)      # tắt shell_tool / view_image
        self.assertNotIn("--ephemeral", l2)                                                # resume cần phiên đã lưu
        self.assertEqual(self.vao_goi[1], congai.CAU_NHAC_RONG)
        self.assertEqual(kq["hoi_lai"], 1)                                                 # CDA SOAT-T901: `_thu` ghi F04 'dat'

    def test_exec_rong_khong_ma_luong_chay_lai_cau_goc(self):
        self.ra = [exec_ra("", luong=None), exec_ra("ok", luong=None)]
        kq = self.chay_exec()
        self.assertEqual((kq["chu"], kq["hoi_lai"]), ("ok", 1))
        self.assertEqual(self.lenh_goi[1], self.lenh_goi[0])
        self.assertTrue(self.vao_goi[1].startswith(self.vao_goi[0]) and self.vao_goi[1].endswith(congai.CAU_NHAC_RONG))

    def test_exec_co_chu_ngay_khong_co_co_hoi_lai(self):
        self.ra = [exec_ra("ok")]
        self.assertNotIn("hoi_lai", self.chay_exec())

    def test_exec_qua_goi_rong_roi_co_chu_f04_dat(self):
        """CDA SOAT-T901 (phiếu 23 mục 66): đường exec qua `congai.goi` – rỗng → hỏi lại có chữ → F04 'dat' đúng 01 dòng."""
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        self.ra = [exec_ra(""), exec_ra("ok")]
        t = congai._NGHE.set(congai.Nghe())
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=congai._CanExec("chưa chạy được")),                     mock.patch.object(congai, "_chay_dan", side_effect=lambda l, e, c, *a: self.gia(l, e, c)):
                kq = congai.goi("Câu hỏi", loai_viec="trochuyen")
        finally:
            congai._NGHE.reset(t)
        self.assertEqual(kq.get("chu"), "ok", kq)
        f = f04_hoi_lai(self.dl)
        self.assertEqual([(c, k) for c, _, k in f], [("congai", "dat")])
        self.assertTrue(f[0][1].endswith("@" + str(kq["nhatky_ai_id"])))

    def test_exec_rong_02_lan(self):
        self.ra = [exec_ra(""), exec_ra("")]
        with self.assertRaises(congai.LuotRong):
            self.chay_exec()
        self.assertEqual(len(self.lenh_goi), 2)


class KiemJ03MoiNguon(NenRong):
    """Qua `congai.goi` (vòng nguồn `_goi_trong`): 02 tài khoản Claude."""

    def goi(self):
        t = congai._NGHE.set(congai.Nghe())
        try:
            with mock.patch.object(congai, "_chay_dan", side_effect=lambda l, e, c, *a: self.gia(l, e, c)):
                return congai.goi("Câu hỏi", loai_viec="trochuyen")
        finally:
            congai._NGHE.reset(t)

    def test_moi_nguon_rong_bao_chu_11(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.nguon("goi_claude_02", "goi", 2, "anthropic")
        self.ra = [claude_ra("")] * 4
        kq = self.goi()
        self.assertEqual(len(self.lenh_goi), 4)                                             # 02 nguồn × (01 + 01 hỏi lại)
        self.assertTrue(kq.get("rong"))
        self.assertEqual(kq["loi"], congai.CHU_RONG.format(hang="Claude", mohinh="Gia"))           # CPO NÊN 2: tên hiển thị, không mã

    def test_chu_11_khong_ro_mo_hinh_bo_ngoac(self):
        """CPO NÊN 2: không rõ mô hình → bỏ cả " ({mô hình})", không hiện "()"; câu QĐ568 (11) giữ nguyên phần còn lại."""
        chu = congai.chu_rong({"hang": "ChatGPT", "mohinh": None})
        self.assertNotIn("()", chu)
        self.assertEqual(chu, congai.CHU_RONG.replace(" ({mohinh})", "").format(hang="ChatGPT"))
        self.assertEqual(congai.chu_rong({"hang": "ChatGPT", "mohinh": "gpt-5-codex"}),
                         congai.CHU_RONG.format(hang="ChatGPT", mohinh="GPT-5 Codex"))

    def test_rong_roi_nguon_ke_co_chu(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.nguon("goi_claude_02", "goi", 2, "anthropic")
        self.ra = [claude_ra(""), claude_ra(""), claude_ra("ok")]
        kq = self.goi()
        self.assertEqual((kq["chu"], kq["nguon"]), ("ok", "Tên lưu goi_claude_02"))

    def test_f04_nguon_mohinh_ma_g04_khong_chu(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.nguon("goi_claude_02", "goi", 2, "anthropic")
        self.ra = [claude_ra(""), claude_ra(""), claude_ra(""), claude_ra("ok")]           # nguồn 01 rỗng 02 lần; nguồn 02 hỏi lại có chữ
        kq = self.goi()
        self.assertEqual(kq["chu"], "ok")
        f = f04_hoi_lai(self.dl)                                                           # CDA (e): nguồn / mô hình / mã G04
        self.assertEqual([(c, k) for c, _, k in f], [("congai", "loi"), ("congai", "dat")])
        self.assertRegex(f[0][1], r"^Tên lưu goi_claude_01 \(Gia\)@\S+$")                     # CPO (QA C9): tên hiển thị như câu (11)
        self.assertEqual(f[1][1], "Tên lưu goi_claude_02 (Gia)@" + str(kq["nhatky_ai_id"]))
        self.assertTrue(all("Câu hỏi" not in x[1] and "ok" not in x[1] for x in f))

    def test_f04_khong_ro_mo_hinh_bo_ngoac(self):
        """CPO (QA LUOTA-C9-T901-MC ghi nhận): không rõ mô hình (Claude không có dòng system/init – M8) → F04 bỏ cả " (…)",
        không ghi "()" – cùng luật câu (11) NÊN 2."""
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        chi_kq = lambda chu: dong({"type": "result", "subtype": "success", "is_error": False, "result": chu,   # noqa: E731
                                   "usage": {"input_tokens": 3, "output_tokens": 1}, "total_cost_usd": 0.0})
        self.ra = [chi_kq(""), chi_kq("ok")]
        kq = self.goi()
        self.assertEqual(kq.get("chu"), "ok", kq)
        f = f04_hoi_lai(self.dl)
        self.assertEqual(f, [("congai", "Tên lưu goi_claude_01@" + str(kq["nhatky_ai_id"]), "dat")])

    def test_rong_va_loi_khac_giu_cau_chung(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.nguon("goi_claude_02", "goi", 2, "anthropic")
        self.ra = [claude_ra(""), claude_ra(""), claude_ra("", loi=True)]
        kq = self.goi()
        self.assertFalse(kq.get("rong"))
        self.assertEqual(kq["loi"], "Mọi nguồn AI đều chưa dùng được")

    def test_chu_11_trung_bang_chu_giao_dien(self):
        js = kn_node.doc("app.js")
        chu = json.loads(re.search(r"\n  '11': (\[\"\{Hãng\}[^\n]*\]),", js).group(1))[0]
        self.assertEqual(congai.CHU_RONG.format(hang="{Hãng}", mohinh="{mô hình}"), chu)

    def test_tra_loi_ghi_dung_cau_khong_noi_ly_do(self):
        from maychu.hethong.mohinh import trochuyen
        src = Path(trochuyen.__file__).read_text(encoding="utf-8")
        i = src.index("def _tra_loi(")
        self.assertIn("if kq.get(\"rong\"):", src[i:i + 2500])                               # như qua_dai: đúng câu (11)


class KiemJ10(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.enterContext(mock.patch.object(dm, "_ban_claude", return_value="2.1.331"))
        self.goc = self.g / "codex"
        self.ghi_cache(["gpt-a"])
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        self.nguon("goi_claude_01", "goi", 2, "anthropic")
        self.dem_nap = []   # mã nguồn mỗi lần nạp G08 (đọc danh mục gói / hỏi hãng)
        goc_nap = dm.nap
        self.enterContext(mock.patch.object(dm, "nap", side_effect=lambda d, *a, **k: self.dem_nap.append(d["ma"]) or goc_nap(d, *a, **k)))
        self.enterContext(mock.patch.object(dm, "_ds_khoa", side_effect=AssertionError("không gọi mạng")))

    def ghi_cache(self, ds):
        self.goc.mkdir(parents=True, exist_ok=True)
        (self.goc / "models_cache.json").write_text(json.dumps({"models": [{"slug": s} for s in ds]}), encoding="utf-8")

    def ma(self, kq):
        return {m["ma"] for g in kq["nhom"] for m in g["mohinh"] if g["nhom"] == "goi_chatgpt"}

    def test_moi_doc_lai_goi_chatgpt(self):
        self.assertEqual(self.ma(dm.danh_sach()), {"gpt-a"})
        self.dem_nap.clear()
        self.ghi_cache(["gpt-a", "gpt-b"])
        self.assertEqual(self.ma(dm.danh_sach()), {"gpt-a"})                                # chưa mở bộ chọn: nhớ 24 giờ
        self.assertEqual(self.ma(dm.danh_sach(moi=True)), {"gpt-a", "gpt-b"})               # mở bộ chọn: đọc lại tệp
        self.assertEqual(self.dem_nap, ["goi_chatgpt_01"])                                 # gói Claude giữ nhịp 24 giờ

    def test_moi_nap_trong_khoa(self):
        """CPO NÊN 1 (SOAT-T901, CDA phiếu 23 mục 66): 02 lần mở bộ chọn cùng lúc không INSERT trùng G08 → nạp J10 trong `_KHOA`."""
        khoa = []
        goc = dm.nap
        with mock.patch.object(dm, "nap", side_effect=lambda d, *a, **k: khoa.append((d["ma"], dm._KHOA.locked())) or goc(d, *a, **k)):
            dm.danh_sach(moi=True)
        self.assertIn(("goi_chatgpt_01", True), khoa)
        self.assertFalse(dm._KHOA.locked())

    def test_api_that_moi_1(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": "n1", "phien_id": "p1",
                                                                        "het_luc": "2026-12-29T10:00:00+07:00"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        c = TestClient(khoidong.app)
        a = c.get("/api/mohinh/danhsach", headers=H)
        self.assertEqual(a.status_code, 200, a.text)
        self.ghi_cache(["gpt-a", "gpt-c"])
        self.assertEqual(self.ma(c.get("/api/mohinh/danhsach?moi=0", headers=H).json()), {"gpt-a"})   # khác "1" = cách cũ
        b = c.get("/api/mohinh/danhsach?moi=1", headers=H)
        self.assertEqual(b.status_code, 200, b.text)
        self.assertEqual(set(b.json()), set(a.json()))                                     # cùng dạng trả như cũ
        self.assertEqual(self.ma(b.json()), {"gpt-a", "gpt-c"})


@unittest.skipUnless(kn_node.CO_NODE, "cần node")
class KiemJ10GiaoDien(unittest.TestCase):
    def test_napdsmh_moi_gui_tham_so(self):
        js = kn_node.doc("app.js")
        i = js.index("async function napDsMh(")
        ham = js[i:js.index("\n// Ghim tạm", i)]
        ma = ("let luotDs = 0; const D = {dsmh: null}; const GOI = []; const api = async u => { GOI.push(u); return {nhom: []}; };\n"
              + ham + "\n(async () => { await napDsMh(true); await napDsMh(); process.stdout.write(JSON.stringify(GOI)); })();")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "k.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), ["/mohinh/danhsach?moi=1", "/mohinh/danhsach"])

    def test_ten_mh_hien_trung_tenmh_giao_dien(self):
        """CPO NÊN 2 (SOAT-T901): tên mô hình trong câu (11) = tên giao diện `tenMh(..., ngan)` (QĐ178, QĐ179, QĐ181, Y31b S2)."""
        js = kn_node.doc("app.js")
        i = js.index("const chuHoa = ")
        ham = js[i:js.index("\nconst moHinhDong", i)]
        ca = [("Claude", "claude-opus-5-5"), ("Claude", "claude-sonnet-4-5-20250929"), ("Claude", "claude-gia"), ("Claude", "opus"),
              ("ChatGPT", "gpt-5-codex"), ("ChatGPT", "gpt-4.1"), ("ChatGPT", "o3"), ("ChatGPT", "gpt-6.2-astra"),
              ("Claude", "anthropic/claude-3.5-haiku")]
        ma = ("const NB = ' '; const D = {dsmh: null}; const timNguon = () => null; const tenNguon = n => n.ten;\n" + ham
              + "\nprocess.stdout.write(JSON.stringify(" + json.dumps(ca) + ".map(([h, m]) => tenMh(m, null, {ten: h}, true))));")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "k.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([congai.ten_mh_hien(m, h) for h, m in ca], json.loads(r.stdout))

    def test_mo_bo_chon_goi_moi(self):
        js = kn_node.doc("app.js")
        self.assertIn("if (MH.noi && await napDsMh(true)) veLaiMh(); return; }", js)        # nút mô hình dưới ô nhập
        self.assertIn("if (ma === 'model') { if (!chu) { MH.noi = 'chat'; MH.tim = ''; MH.mo = null; veNutMh(); if (await napDsMh(true)) veLaiMh(); return; }", js)
        self.assertIn("if (d.doimd) { await napDsMh(true);", js)                            # hộp "Đổi" màn 13


if __name__ == "__main__":
    unittest.main()
