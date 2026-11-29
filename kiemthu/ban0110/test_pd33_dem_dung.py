"""Bài kiểm 0.11.0 P8 – PD33 (CDA-S1, SOAT-PD-0110c-CDA): đếm lần dùng kỹ năng – nguồn duy nhất F04; mỗi lượt, mỗi kỹ năng
dùng → 01 dòng `kynang` / `dung` / `<ma>@<phienban>`, `nguoi_id` trống (`nguoi_loai` NULL). Cách D: Claude `Read`
`_kynang/<ma>.md` có kết quả (dòng `tool_use` + `tool_result` của stream-json); cách A: máy chủ chèn kỹ năng. CLI giả."""
import os
import subprocess
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import tep_kynang
from kiemthu.ban0110.khung_p8 import MAU, dong_ket, dong_read, than
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, kynang
from maychu.hethong.mohinh import danhmuc_mohinh as dm


class NenP8Goi(NenGoi):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("CLAUDE_CONFIG_DIR", None)   # G14
        self.nguoi = maso.tao()
        for ma, ten, mota, khinao in MAU:
            self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma=ma, ten=ten, mota=mota, khinao=khinao, than=than(ma)).encode(),
                                                   self.nguoi, self.dl))
        self.ra = []   # dòng stream-json lần gọi tới

    def chay(self, lenh, env, vao=None, giay=None):
        self.lenh.append(lenh)
        self.vao.append(vao)
        if "exec" in lenh:
            return super().chay(lenh, env, vao, giay)
        return subprocess.CompletedProcess(lenh, 0, "\n".join(self.ra + [dong_ket()]), "")

    def f04_dung(self) -> list[tuple]:
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT thamso_tomtat, nguoi_id, nguoi_loai FROM nhatky_thaotac WHERE congcu = 'kynang'"
                              " AND lenhcon = 'dung' ORDER BY rowid").fetchall()
        finally:
            cn.close()


class KiemPD33(NenP8Goi):
    def test_pd33_dem_dung(self):
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        ma = maso.tao()
        luot = self.dl / "tam_luot" / ma
        kynang.chep_vao_luot(luot, self.dl)
        a, b = MAU[0][0], MAU[1][0]
        # Read a × 02 (đường tuyệt đối, đường tương đối) + b × 01 → 02 dòng (a: 01, b: 01)
        self.ra = (dong_read("t1", str(luot / "_kynang" / f"{a}.md")) + dong_read("t2", f"_kynang/{a}.md")
                   + dong_read("t3", f"_kynang\\{b}.md"))
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            self.assertEqual(congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=ma)["chu"], "ok")
        self.assertEqual(self.f04_dung(), [(f"{a}@1", None, None), (f"{b}@1", None, None)])
        # Read lỗi / không có kết quả / tệp ngoài `_kynang/` → 0 dòng
        self.ra = (dong_read("t4", f"_kynang/{a}.md", ok=False) + dong_read("t5", f"_kynang/{b}.md", co_ket_qua=False)
                   + dong_read("t6", "dinhkem.md"))
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=ma)
        self.assertEqual(len(self.f04_dung()), 2)
        # màn đọc (câu SQL CDA đã xác nhận): a 01, b 01; G13 `so_lan_dung` không đổi
        dem = kynang.dem_dung(self.dl)
        self.assertEqual({k: v[1] for k, v in dem.items()}, {a: 1, b: 1})
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            self.assertEqual({r[0] for r in cn.execute("SELECT so_lan_dung FROM kynang")}, {None})
            # tua lại (PD59 xóa hẳn H08) không chạm F04 → số đếm A11 giữ nguyên
        finally:
            cn.close()
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("DELETE FROM tinnhan")
        finally:
            cn.close()
        self.assertEqual(kynang.chi_tiet(a, self.dl)["so_lan_dung"], 1)

    def test_pd33_cach_a_mot_dong(self):
        """Cách A: máy chủ chèn 01 kỹ năng vào câu gửi Codex → 01 dòng F04; lượt lỗi → 0 dòng."""
        self.nguon("goi_chatgpt_01", "goi", 1, "openai")
        dm.danh_sach()
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Viết quy trình hoàn hủy đơn hàng", loai_viec="dexuat")
        self.assertEqual(self.f04_dung(), [(f"{MAU[1][0]}@1", None, None)])
        with mock.patch.object(congai, "_chay", side_effect=subprocess.TimeoutExpired("x", 1)):
            congai.goi("Viết quy trình hoàn hủy đơn hàng", loai_viec="dexuat")
        self.assertEqual(len(self.f04_dung()), 1)
        with mock.patch.object(congai, "_chay", side_effect=self.chay):   # Gọi thử (PD12): không chọn, không đếm
            congai.goi("Viết quy trình hoàn hủy đơn hàng", chi_nguon_id=self.id_nguon())
        self.assertEqual(len(self.f04_dung()), 1)
        self.assertNotIn("Thân kỹ năng", self.vao[-1])

    def id_nguon(self):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return cn.execute("SELECT id FROM nguon_ai WHERE ma = 'goi_chatgpt_01'").fetchone()[0]
        finally:
            cn.close()

    def test_pd33_doc_read(self):
        ra = "\n".join(dong_read("x1", "/d/tam_luot/l/_kynang/a-b.md") + dong_read("x2", "/d/_kynang/a-b.md")
                       + ["không phải json", '{"type": "assistant"}']
                       + dong_read("x3", "/d/_kynang/C.md") + dong_read("x4", "/d/_kynang/c.md.bak"))
        self.assertEqual(kynang.doc_read_claude(ra), ["a-b"])
        self.assertEqual(kynang.ghi_dung([{"ma": "a", "phienban": 2}, {"ma": "a", "phienban": 2}, {"ma": "x@y"}], self.dl), 1)


if __name__ == "__main__":
    unittest.main()
