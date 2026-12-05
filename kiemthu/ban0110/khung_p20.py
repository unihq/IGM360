"""Khung dùng chung bài kiểm 0.11.0 P20 phần máy chủ (PD88–PD96; QĐ705, QĐ706, QĐ160; PTD-22 mục 2, 4.2, 4.5).
Dữ liệu tạm (khung `ban075/test_y31.Nen`), cổng AI giả (`_goi_claude`, `_goi_chatgpt`), 0 CLI thật, 0 mạng."""
from unittest import mock

from kiemthu.ban075.test_y31 import Nen
from maychu.dulieu import ketnoi, maso, phienban
from maychu.hethong.mohinh import congai
from maychu.hethong.mohinh import danhmuc_mohinh as dm
from maychu.hethong.mohinh import nangcli


class NenP20(Nen):
    def setUp(self):
        self.enterContext(mock.patch.object(nangcli, "ban_trong_goi", return_value=None))   # SUA-MOC-AI (CPO cách A): móc GOI_AI_THAT – không chạy `claude --version` thật (nangcli.ban_trong_goi gọi tên trần); đặt trước mọi lần dm.danh_sach
        super().setUp()
        self.dl = self.g / "dulieu"
        self.ng = maso.tao()
        self.c1 = self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.g1 = self.nguon("goi_chatgpt_01", "goi", 2, "openai")
        dm.danh_sach()
        self.goi = []

        def claude(tk, cau, mohinh, cli=None):
            self.goi.append(("claude", tk, mohinh))
            return {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None, "tien_ma": "USD", "hanmuc": {},
                    "mohinh_bao": None}

        def chatgpt(tk, cau, mohinh, cli=None):
            self.goi.append(("chatgpt", tk, mohinh))
            return {"chu": "ok", "vao": 1, "ra": 1, "sotien": None, "sotien_thamkhao": None, "tien_ma": "USD", "hanmuc": {},
                    "mohinh_bao": None}
        for v in (mock.patch.object(congai, "_goi_claude", side_effect=claude),
                  mock.patch.object(congai, "_goi_chatgpt", side_effect=chatgpt)):
            v.start()
            self.addCleanup(v.stop)

    def g06(self) -> list[tuple]:
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute("SELECT ma, uutien, trangthai FROM nguon_ai ORDER BY ma").fetchall()
        finally:
            cn.close()

    def go(self, nid: str) -> None:
        """Gỡ 01 nguồn (như nút Gỡ: `trangthai` 'ngung')."""
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            phienban.sua(cn, "nguon_ai", nid, {"trangthai": "ngung"})
        finally:
            cn.close()

    def f04(self, lenhcon: str) -> list[tuple]:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT congcu, thamso_tomtat, nguoi_id FROM nhatky_thaotac WHERE lenhcon = ? ORDER BY rowid",
                              (lenhcon,)).fetchall()
        finally:
            cn.close()
