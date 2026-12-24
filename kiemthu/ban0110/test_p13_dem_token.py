"""Bài kiểm 0.11.0 P13 T3-07 [DL] phần (7b) + khóa API (b) (QĐ725 (5); CDA PTD-23 mục 2 cách (7), mục 10 (7); QA Q2-31).

(7b) 0 cột: mỗi lần gọi AI trả thêm 03 số token vào `token_vao` = {moi (vào mới), ghi_dem (ghi đệm), doc_dem (đọc đệm)}
ở cả 04 đường – Claude (`usage` của dòng `result` stream-json), Codex exec (`turn.completed` `cached_input_tokens`),
Codex app-server (`tokenUsage.total.cachedInputTokens`), khóa API (Anthropic `cache_creation_input_tokens` /
`cache_read_input_tokens`; OpenAI `prompt_tokens_details.cached_tokens` + `cache_write_tokens`). G04 `luong_vao` giữ cách
cộng gộp cũ (không đổi nghĩa cột), lược đồ G04 không thêm cột.
Khóa API (b): G04 `sotien` áp hệ số giá đệm theo mô hình (`congai.HE_SO_DEM`) – có đọc đệm thì nhỏ hơn tính như không đệm.
CLI giả (`_chay`, app-server giả `as_gia_p13.py`), API giả `httpx.MockTransport` – 0 gọi thật, 0 khóa thật.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import httpx

from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, dangnhap_goi
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_pd8b_khoa_api import NenPD8b

DAY = Path(__file__).resolve().parent
PY = [sys.executable, "-X", "utf8"]
COT_G04 = ["id", "luc", "nguon_ai_id", "mohinh_id", "viecnen_id", "congsu_id", "kynang_id", "luong_vao", "luong_ra",
           "sotien", "sotien_thamkhao", "tien_ma", "ketqua", "thoigian_ms", "mohinh_thucchay", "lydo"]


def dong_ra(*ds) -> str:
    return "\n".join(json.dumps(x) for x in ds)


class NenDem(NenGoi):
    def setUp(self):
        super().setUp()
        self.ra_claude = {"input_tokens": 120, "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 45000,
                          "output_tokens": 80}
        self.ra_codex = [{"input_tokens": 9000, "cached_input_tokens": 7000, "output_tokens": 10,
                          "reasoning_output_tokens": 2}]

    def chay(self, lenh, env, vao=None, giay=None):
        self.lenh.append(lenh)
        if "exec" in lenh:
            ds = [{"type": "item.completed", "item": {"type": "agent_message", "text": "ok"}}]
            ds += [{"type": "turn.completed", "usage": u} for u in self.ra_codex]
            return subprocess.CompletedProcess(lenh, 0, dong_ra(*ds), "")
        return subprocess.CompletedProcess(lenh, 0, dong_ra({"type": "result", "subtype": "success", "result": "ok",
                                                             "usage": self.ra_claude}), "")

    def g04(self):
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT luong_vao, luong_ra, sotien FROM nhatky_ai ORDER BY rowid").fetchall()
        finally:
            cn.close()


class KiemDemClaude(NenDem):
    def setUp(self):
        super().setUp()
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()

    def test_claude_03_so_g04_cong_gop(self):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            kq = congai.goi("Câu hỏi", loai_viec="dexuat")
        self.assertEqual(kq["chu"], "ok")
        self.assertEqual(kq["token_vao"], {"moi": 120, "ghi_dem": 3000, "doc_dem": 45000})
        self.assertEqual(self.g04()[-1][:2], (48120, 80))                      # G04 `luong_vao` cộng gộp 03 trường như cũ

    def test_claude_thieu_truong(self):
        self.ra_claude = {"input_tokens": 7, "output_tokens": 1}                # bản CLI không trả trường đệm → 0
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            kq = congai.goi("Câu hỏi", loai_viec="dexuat")
        self.assertEqual(kq["token_vao"], {"moi": 7, "ghi_dem": 0, "doc_dem": 0})
        self.assertEqual(self.g04()[-1][0], 7)

    def test_claude_hoan_cung_tach(self):
        """Đường kết cục hoãn (PD79) dùng cùng 01 hàm tách với đường thường."""
        u = {"input_tokens": 5, "cache_creation_input_tokens": 6, "cache_read_input_tokens": 7}
        self.assertEqual(congai.tach_token_claude(u), {"moi": 5, "ghi_dem": 6, "doc_dem": 7})
        self.assertEqual(congai.tach_token_claude(None), {"moi": 0, "ghi_dem": 0, "doc_dem": 0})


MOI_HOI, MOI_TRA = "MOI-CAUHOI-4K7", "MOI-TRALOI-8Z2"
LOGGER = "maychu.hethong.mohinh.congai"
DAU_LOG = "Token lượt AI"


class KiemNhatKyToken(NenDem):
    """(E) CPO C3c-CDA (2), CDA phiếu 23 mục 15 (1): mỗi lần gọi AI được → 01 dòng nhật ký máy chủ (INFO) mã G04 + 03 số
    token_vao; không chữ câu hỏi / câu trả lời / tên tệp."""

    def chay(self, lenh, env, vao=None, giay=None):
        r = super().chay(lenh, env, vao, giay)
        return subprocess.CompletedProcess(r.args, 0, r.stdout.replace('"ok"', '"' + MOI_TRA + '"'), "")

    def dong(self, cm):
        return [x for x in cm.records if x.getMessage().startswith(DAU_LOG)]

    def test_claude_01_dong(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay), self.assertLogs(LOGGER, "INFO") as cm:
            kq = congai.goi("Câu hỏi " + MOI_HOI + " tep_bimat.xlsx", loai_viec="dexuat")
        self.assertEqual(kq["chu"], MOI_TRA)
        ds = self.dong(cm)
        self.assertEqual(len(ds), 1)
        c = ds[0].getMessage()
        self.assertEqual(ds[0].levelname, "INFO")
        self.assertIn(kq["nhatky_ai_id"], c)
        for x in ("vào mới 120", "ghi đệm 3000", "đọc đệm 45000", "goi_claude_01"):
            self.assertIn(x, c)
        for x in (MOI_HOI, MOI_TRA, "tep_bimat"):
            self.assertNotIn(x, c)

    def test_codex_exec_01_dong_moi_luot(self):
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay), self.assertLogs(LOGGER, "INFO") as cm:
            a = congai.goi(MOI_HOI, loai_viec="dexuat")
            b = congai.goi(MOI_HOI, loai_viec="dexuat")
        ds = self.dong(cm)
        self.assertEqual(len(ds), 2)                                               # 01 dòng / lượt
        self.assertEqual([a["nhatky_ai_id"] in ds[0].getMessage(), b["nhatky_ai_id"] in ds[1].getMessage()], [True, True])
        self.assertIn("vào mới 2000, ghi đệm 0, đọc đệm 7000", ds[0].getMessage())
        self.assertFalse(any(MOI_HOI in x.getMessage() or MOI_TRA in x.getMessage() for x in cm.records))


class KiemDemCodexExec(NenDem):
    def setUp(self):
        super().setUp()
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        dm.danh_sach()

    def test_exec_03_so(self):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            kq = congai.goi("Câu hỏi", loai_viec="dexuat")
        self.assertEqual(kq["token_vao"], {"moi": 2000, "ghi_dem": 0, "doc_dem": 7000})   # đọc đệm là phần của vào
        self.assertEqual(self.g04()[-1][:2], (9000, 12))

    def test_exec_nhieu_dong_cong_don(self):
        self.ra_codex = [{"input_tokens": 100, "cached_input_tokens": 40, "output_tokens": 1},
                         {"input_tokens": 300, "cached_input_tokens": 200, "output_tokens": 1}]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            kq = congai.goi("Câu hỏi", loai_viec="dexuat")
        self.assertEqual(kq["token_vao"], {"moi": 160, "ghi_dem": 0, "doc_dem": 240})
        self.assertEqual(self.g04()[-1][0], 400)


class KiemDemAppServer(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.ghi = str(Path(self.tam.name) / "ghi.json")
        self.kb = str(Path(self.tam.name) / "kb.json")
        self.enterContext(mock.patch.object(dangnhap_goi, "_env", return_value=dict(os.environ)))
        self.enterContext(mock.patch.object(dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.enterContext(mock.patch.object(congai, "_doc_han_muc_codex", return_value={}))
        self.enterContext(mock.patch.object(congai, "_mohinh_codex", return_value=None))
        self.enterContext(mock.patch.object(congai, "_congcu_luot", return_value=None))

    def goi(self, total):
        Path(self.kb).write_text(json.dumps({"total": total}), encoding="utf-8")
        goc = congai._chay_as

        def chay(lenh, env, cau, mohinh, nghe, giay=congai.GIAY_TOIDA, giay_khoi_dau=congai.GIAY_KHOI_DAU_AS, congcu=None):
            return goc([*PY, str(DAY / "as_gia_p13.py"), self.kb, self.ghi], env, cau, mohinh, nghe, giay, giay_khoi_dau,
                       congcu=congcu)
        tok = congai._NGHE.set(congai.Nghe(lambda loai, **du: None))
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=chay):
                return congai._goi_chatgpt(1, "câu hỏi", "gpt-5")
        finally:
            congai._NGHE.reset(tok)

    def test_appserver_03_so(self):
        kq = self.goi({"inputTokens": 5000, "cachedInputTokens": 3500, "outputTokens": 7, "reasoningOutputTokens": 1})
        self.assertEqual(kq["chu"], "ok")
        self.assertEqual(kq["token_vao"], {"moi": 1500, "ghi_dem": 0, "doc_dem": 3500})
        self.assertEqual((kq["vao"], kq["ra"]), (5000, 8))                     # cách cộng cũ

    def test_appserver_khong_co_truong_dem(self):
        kq = self.goi({"inputTokens": 50, "outputTokens": 1})
        self.assertEqual(kq["token_vao"], {"moi": 50, "ghi_dem": 0, "doc_dem": 0})


class KiemDemKhoaApi(NenPD8b):
    def setUp(self):
        super().setUp()
        self.usage_a = {"input_tokens": 1000, "cache_read_input_tokens": 9000, "output_tokens": 200}
        self.usage_o = {"prompt_tokens": 10000, "completion_tokens": 100,
                        "prompt_tokens_details": {"cached_tokens": 8000, "cache_write_tokens": 1000}}

    def api(self, req):
        self.gui.append({"url": str(req.url), "than": json.loads(req.content)})
        if "anthropic" in str(req.url):
            return httpx.Response(200, json={"content": [{"type": "text", "text": "A"}], "usage": self.usage_a})
        return httpx.Response(200, json={"choices": [{"message": {"content": "O"}}], "usage": self.usage_o})

    def doi_mohinh(self, nid, ma):
        cn = ketnoi.mo("Viecnen")
        try:
            cn.execute("UPDATE mohinh_ai SET ma_mohinh = ? WHERE nguon_ai_id = ?", (ma, nid))
        finally:
            cn.close()

    def test_anthropic_doc_dem_re_hon(self):
        self.khoa()
        kq = congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(kq["token_vao"], {"moi": 1000, "ghi_dem": 0, "doc_dem": 9000})
        luong_vao, _, sotien = self.g04()[-1][1:4]
        self.assertEqual(luong_vao, 10000)                                     # tổng vào = cộng gộp 03 phần
        khong_dem = 10000 * 3 + 200 * 15                                       # giá mẫu 3 / 15 (khung ngày 06)
        self.assertEqual(sotien, 1000 * 3 + 9000 * 3 // 10 + 200 * 15)         # đọc đệm 0,1× (mô hình chưa có dòng riêng)
        self.assertLess(sotien, khong_dem)

    def test_anthropic_he_so_theo_mohinh(self):
        nid = self.khoa()
        self.doi_mohinh(nid, "claude-opus-5-5")                                # đọc đệm 0,05× (CDA SOAT-PD8b, tài liệu)
        congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(self.g04()[-1][3], 1000 * 3 + 9000 * 3 * 5 // 100 + 200 * 15)
        self.usage_a = {"input_tokens": 1000, "cache_creation_input_tokens": 2000, "output_tokens": 200}
        congai.goi("Câu 2", loai_viec="dexuat", client=self.client())
        self.assertEqual(self.g04()[-1][1], 3000)
        self.assertEqual(self.g04()[-1][3], 1000 * 3 + 2000 * 3 * 125 // 100 + 200 * 15)   # ghi đệm 1,25×

    def test_anthropic_khong_dem_giu_cong_thuc_cu(self):
        self.usage_a = {"input_tokens": 1000, "output_tokens": 200}
        self.khoa()
        kq = congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(kq["token_vao"], {"moi": 1000, "ghi_dem": 0, "doc_dem": 0})
        self.assertEqual(self.g04()[-1][1:4], (1000, 200, 6000))               # = bài PD8b (1000×3 + 200×15)

    def test_openai_gpt56_he_so(self):
        nid = self.khoa("khoa_openai_01")
        self.doi_mohinh(nid, "gpt-5.6")
        kq = congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(kq["token_vao"], {"moi": 1000, "ghi_dem": 1000, "doc_dem": 8000})
        self.assertEqual(self.g04()[-1][1], 10000)                             # `prompt_tokens` như cũ
        self.assertEqual(self.g04()[-1][3], 1000 * 3 + 1000 * 3 * 125 // 100 + 8000 * 3 // 10 + 100 * 15)
        self.assertLess(self.g04()[-1][3], 10000 * 3 + 100 * 15)

    def test_openai_doc_dem_005(self):
        nid = self.khoa("khoa_openai_01")
        self.doi_mohinh(nid, "gpt-6.2-astra")
        congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(self.g04()[-1][3], 1000 * 3 + 1000 * 3 * 125 // 100 + 8000 * 3 * 5 // 100 + 100 * 15)

    def test_openai_mohinh_chua_co_he_so(self):
        """Mô hình OpenAI chưa có hệ số trong bảng (trước GPT-5.6) → tính như không đệm (công thức cũ, an toàn cho trần tiền)."""
        self.khoa("khoa_openai_01")
        kq = congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(kq["token_vao"], {"moi": 1000, "ghi_dem": 1000, "doc_dem": 8000})
        self.assertEqual(self.g04()[-1][3], 10000 * 3 + 100 * 15)

    def test_openai_truong_cap_tren(self):
        """`cache_write_tokens` ở cấp `usage` (không nằm trong `prompt_tokens_details`) vẫn đọc được."""
        self.usage_o = {"prompt_tokens": 500, "completion_tokens": 1, "cache_write_tokens": 100,
                        "prompt_tokens_details": {"cached_tokens": 300}}
        self.khoa("khoa_openai_01")
        kq = congai.goi("Câu 1", loai_viec="dexuat", client=self.client())
        self.assertEqual(kq["token_vao"], {"moi": 100, "ghi_dem": 100, "doc_dem": 300})


class KiemKhongCotMoi(unittest.TestCase):
    def test_luocdo_g04_giu_nguyen(self):
        with tempfile.TemporaryDirectory() as t:
            from maychu.dulieu import khoitao
            khoitao.tao_het(Path(t))
            cn = ketnoi.mo("Nhatky", Path(t))
            try:
                cot = [r[1] for r in cn.execute("PRAGMA table_info(nhatky_ai)")]
            finally:
                cn.close()
        self.assertEqual(cot, COT_G04)
        from kiemthu.luocdo_moc import phienban_luocdo
        self.assertEqual(phienban_luocdo(self, "7c87300"), 5)   # lược đồ giữ bản 5 (0 cột, nhánh (7b)); QĐ905: đọc ở mốc 0.11.0

    def test_he_so_co_nguon(self):
        """Bảng hệ số có dòng mặc định từng hãng; mỗi hệ số là phần nghìn, số nguyên dương."""
        for ma, mh, ghi, doc in congai.HE_SO_DEM:
            self.assertIn(ma, ("khoa_anthropic", "khoa_openai"))
            self.assertTrue(isinstance(ghi, int) and isinstance(doc, int) and ghi > 0 and doc > 0, (ma, mh))
        self.assertEqual(congai.he_so_dem("khoa_anthropic_01", "mo-hinh-la"), (1250, 100))
        self.assertEqual(congai.he_so_dem("khoa_anthropic_01", "claude-sonnet-5-5"), (1250, 50))
        self.assertEqual(congai.he_so_dem("khoa_openai_02", "gpt-5.7-mini"), (1250, 100))
        self.assertEqual(congai.he_so_dem("khoa_openai_01", "gpt-4.1"), (1000, 1000))
        # N-C3c-1 (CDA SOAT-C3c-KQ phiếu 23 mục 15): 04 mô hình đọc đệm 0,05× – xét TRƯỚC luật "từ GPT-5.6"
        for mh in ("gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6.2-astra-2026-11-20"):
            self.assertEqual(congai.he_so_dem("khoa_openai_01", mh), (1250, 50), mh)
        for mh in ("gpt-5.6", "gpt-6.2", "gpt-6.1-mini"):
            self.assertEqual(congai.he_so_dem("khoa_openai_01", mh), (1250, 100), mh)
        self.assertEqual(congai.he_so_dem("khoa_anthropic_01", "gpt-6.2-astra"), (1250, 100))   # dòng OpenAI chỉ cho nguồn OpenAI


if __name__ == "__main__":
    unittest.main()
