"""Bài kiểm 0.11.0 P13 T3-07 – PD44 (QĐ560 (3); QĐ441 thang theo nguồn; QA Q2-34): câu đơn giản dùng mức suy nghĩ thấp;
cuộc đã chọn mức thì GIỮ mức đó cho mọi câu.

"Câu đơn giản" (`loc_cau.cau_don_gian`, 0 lượt AI): cả câu chỉ là lời chào / cảm ơn (kèm từ xưng hô, từ đệm), ≤ 60 ký tự.
Claude: `--effort low` (nấc Thấp QĐ441). Codex app-server (đường trò chuyện có người nghe): `turn/start` mang `effort` =
mức thấp nhất mô hình báo trong `models_cache.json` (`supported_reasoning_levels`, bỏ "none"); mô hình không báo mức →
không gắn (giữ mặc định). Codex exec: không gắn (QĐ374 – lệnh Codex không dùng `-c`). Mức cuộc đã chọn: H07
`tuychon_ghim_json` khóa `muc_suynghi` (TẠM – chờ PD62 / CDA). Lượt không phải trò chuyện: không đổi.
CLI giả (`_chay`, app-server giả `as_gia_p13.py`), 0 gọi thật.
"""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, dangnhap_goi, loc_cau, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from kiemthu.ban0110.khung_p13 import NenP13
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap

DAY = Path(__file__).resolve().parent
PY = [sys.executable, "-X", "utf8"]
KHO = "phân tích giúp vì sao biên lợi nhuận tháng này giảm"


def muc(lenh):
    return lenh[lenh.index("--effort") + 1] if "--effort" in lenh else None


class KiemCauDonGian(unittest.TestCase):
    def test_don_gian(self):
        for c in ("chào bạn", "Xin chào", "cảm ơn em nhé", "chào anh ạ", "Cảm ơn nhiều!", "hello"):
            self.assertTrue(loc_cau.cau_don_gian(c), c)

    def test_khong_don_gian(self):
        for c in ("chào em, doanh thu hôm nay?", "ok", "ok làm đi", KHO, "giải thích VAT là gì", "",
                  "chào bạn " + "nhé " * 20):
            self.assertFalse(loc_cau.cau_don_gian(c), c)


class KiemPD44Claude(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()

    def goi(self, cau, loai_viec="trochuyen", **k):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi(cau, loai_viec=loai_viec, ma_luot=maso.tao() if loai_viec == "trochuyen" else None, **k)
        return self.lenh[-1]

    def test_pd44_cau_don_gian_muc_thap(self):
        self.assertEqual(muc(self.goi("chào bạn")), "low")

    def test_pd44_cau_kho_giu_mac_dinh(self):
        self.assertIsNone(muc(self.goi(KHO)))

    def test_pd44_xet_cau_hoi_moi(self):
        ls = "Các lượt trước của cuộc trò chuyện:\nNgười dùng: " + KHO + "\n\nCâu hỏi tiếp:\ncảm ơn em"
        self.assertEqual(muc(self.goi(ls, cau_kn="cảm ơn em")), "low")

    def test_pd44_cuoc_da_chon_muc_giu(self):
        self.assertEqual(muc(self.goi("chào bạn", muc_cuoc="high")), "high")    # câu đơn giản vẫn giữ mức đã chọn
        self.assertEqual(muc(self.goi(KHO, muc_cuoc="max")), "max")
        self.assertEqual(muc(self.goi("chào bạn", muc_cuoc="la-lung")), "low")  # mức lạ → bỏ qua, xét như chưa chọn

    def test_pd44_viec_khac_khong_doi(self):
        self.assertIsNone(muc(self.goi("chào bạn", loai_viec="dexuat")))
        self.assertIsNone(muc(self.goi("chào bạn", loai_viec="dexuat", muc_cuoc="high")))


class KiemPD44Codex(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        self.muc_mh([{"effort": "low"}, {"effort": "medium"}, {"effort": "high"}])
        self.ghi = str(self.g / "ghi_as.json")
        self.kb = str(self.g / "kb_as.json")
        Path(self.kb).write_text(json.dumps({"total": {"inputTokens": 1, "outputTokens": 1}}), encoding="utf-8")
        self.enterContext(mock.patch.object(dangnhap_goi, "_env", return_value=dict(os.environ)))
        self.enterContext(mock.patch.object(dangnhap_goi, "_cli", return_value="cli-khong-co"))
        self.enterContext(mock.patch.object(congai, "_doc_han_muc_codex", return_value={}))
        self.enterContext(mock.patch.object(congai, "_mohinh_codex", return_value=None))
        self.enterContext(mock.patch.object(congai, "_congcu_luot", return_value=None))

    def muc_mh(self, muc_ds, slug="gpt-mau"):
        (self.g / "codex").mkdir(parents=True, exist_ok=True)
        m = {"slug": slug, "visibility": "list", "priority": 1}
        if muc_ds is not None:
            m["supported_reasoning_levels"] = muc_ds
        (self.g / "codex" / "models_cache.json").write_text(json.dumps({"models": [m]}), encoding="utf-8")
        dm._NHO.clear()
        dm.danh_sach()

    def mh_id(self, slug="gpt-mau"):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute("SELECT id FROM mohinh_ai WHERE ma_mohinh = ?", (slug,)).fetchone()[0]
        finally:
            cn.close()

    def goi_as(self, cau, **k):
        goc = congai._chay_as

        def chay(lenh, env, cau, mohinh, nghe, giay=congai.GIAY_TOIDA, giay_khoi_dau=congai.GIAY_KHOI_DAU_AS, congcu=None):
            return goc([*PY, str(DAY / "as_gia_p13.py"), self.kb, self.ghi], env, cau, mohinh, nghe, giay, giay_khoi_dau,
                       congcu=congcu)
        tok = congai._NGHE.set(congai.Nghe(lambda loai, **du: None))
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=chay):
                kq = congai.goi(cau, loai_viec="trochuyen", ma_luot=maso.tao(), mohinh_id=self.mh_id(), **k)
        finally:
            congai._NGHE.reset(tok)
        self.assertEqual(kq.get("chu"), "ok", kq)
        return json.loads(Path(self.ghi).read_text(encoding="utf-8"))["turn_start"]

    def test_pd44_appserver_muc_thap_nhat_cua_mohinh(self):
        self.assertEqual(self.goi_as("chào bạn").get("effort"), "low")
        self.muc_mh([{"effort": "none"}, {"effort": "minimal"}, {"effort": "low"}])   # "none" = tắt suy nghĩ – bỏ (QĐ441)
        self.assertEqual(self.goi_as("chào bạn").get("effort"), "minimal")
        self.muc_mh(["medium", "high"])                                               # dạng chuỗi cũng đọc được
        self.assertEqual(self.goi_as("chào bạn").get("effort"), "medium")

    def test_pd44_appserver_cau_kho_khong_gan(self):
        self.assertNotIn("effort", self.goi_as(KHO))

    def test_pd44_appserver_mohinh_khong_bao_muc(self):
        self.muc_mh(None)
        self.assertNotIn("effort", self.goi_as("chào bạn"))

    def test_pd44_appserver_cuoc_da_chon(self):
        self.assertEqual(self.goi_as("chào bạn", muc_cuoc="high").get("effort"), "high")
        self.assertEqual(self.goi_as(KHO, muc_cuoc="medium").get("effort"), "medium")

    def test_pd44_exec_khong_dung_c(self):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("chào bạn", loai_viec="trochuyen", ma_luot=maso.tao(), mohinh_id=self.mh_id())
        l = self.lenh[-1]
        self.assertIn("exec", l)
        self.assertNotIn("-c", l)                                               # QĐ374: giữ như ban088/test_bm16d
        self.assertFalse(any("reasoning" in x for x in l))


class KiemPD44TroChuyen(NenP13):
    """`trochuyen` đọc mức cuộc đã chọn ở H07 `tuychon_ghim_json` khóa `muc_suynghi` (TẠM) rồi truyền `muc_cuoc`."""

    def setUp(self):
        super().setUp()
        self.nguon_claude()
        dm.danh_sach()

    def bat(self, tuychon):
        ht, _ = self.cuoc(1, tuychon=tuychon)
        nhan = []
        goc = congai.goi

        def goi(cau, **k):
            nhan.append(k)
            return goc(cau, **k)
        with self.cli_gia(), mock.patch.object(trochuyen.congai, "goi", side_effect=goi):
            trochuyen.gui(ht, self.ng, "chào bạn", self.dl)
        return nhan[-1]

    def test_pd44_doc_muc_cuoc(self):
        self.assertEqual(self.bat({"muc_suynghi": "high"}).get("muc_cuoc"), "high")
        self.assertIsNone(self.bat({"nen": True}).get("muc_cuoc"))
        self.assertIsNone(self.bat(None).get("muc_cuoc"))


if __name__ == "__main__":
    unittest.main()
