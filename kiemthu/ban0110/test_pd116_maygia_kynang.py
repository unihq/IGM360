"""Bài kiểm 0.11.0 P21 – T4-09 (PD116; QĐ681 (3); D3, D4; CPO Q27-DAT): máy AI giả trả khối kỹ năng qua đường THẬT của từng nguồn.

- Claude `stream-json` (`_chay` giả – đường đọc `_goi_claude_chay` thật, lượt `trochuyen.gui` thật): khối trong `result` → 01 đề xuất;
  khối viết TRƯỚC 01 `tool_use`, `result` không có khối → vẫn 01 đề xuất, H08 = `result` đã cắt (D3).
- Codex app-server (máy giả `as_gia_p22.py`): khối trong `agentMessage` → bóc được → 01 đề xuất.
- Q27-DAT: người dùng xin nâng cấp kỹ năng X đang có – máy giả đọc phần cố định Claude nhận (`--append-system-prompt-file`) và CHỈ
  trả khối khi K19 đứng TRƯỚC Q27; khối soạn từ bản đang dùng, KHÔNG làm các bước của X → đề xuất loại nâng cấp.
0 CLI thật, 0 AI thật, 0 mạng, dữ liệu tạm.
"""
import json
import subprocess
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13
from kiemthu.ban0110.khung_p7 import tep_kynang
from kiemthu.ban0110.test_p22_congcu_kynang import M0, NenP22, goi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, kynang, loidan, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

DAU = "Bước riêng-maygia-zq3"


def khoi(ma="kiem-hang-ton", than=None) -> str:
    return "````igm360-kynang\n" + tep_kynang(ma=ma, ten="Kiểm hàng tồn", than=than or f"# Kiểm hàng tồn\n\n{DAU}.\n") + "````"


def dong_claude(chu_truoc: str | None, ket: str) -> str:
    d = []
    if chu_truoc is not None:
        d.append({"type": "assistant", "message": {"content": [{"type": "text", "text": chu_truoc},
                                                              {"type": "tool_use", "name": "Read", "input": {}}]}})
    d.append({"type": "assistant", "message": {"content": [{"type": "text", "text": ket}]}})
    d.append({"type": "result", "subtype": "success", "result": ket, "usage": {"input_tokens": 1, "output_tokens": 1}})
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in d)


class NenMayGia(NenP13):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon_claude()
        dm.danh_sach()
        self.codinh = []

    def chay_claude(self, ra):
        def chay(lenh, env, vao=None, giay=None):
            if congai.CO_LOIDAN_CLAUDE in lenh:   # máy giả đọc phần cố định thật Claude nhận
                p = Path(lenh[lenh.index(congai.CO_LOIDAN_CLAUDE) + 1])
                self.codinh.append(p.read_text(encoding="utf-8") if p.exists() else "")
            return subprocess.CompletedProcess(lenh, 0, ra(self.codinh[-1] if self.codinh else ""), "")
        return mock.patch.object(congai, "_chay", side_effect=chay)

    def h08(self, ht):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return [(r[0], r[1], json.loads(r[2]) if r[2] else None) for r in cn.execute(
                "SELECT vai, noidung, phu_json FROM tinnhan WHERE hoithoai_id = ? ORDER BY rowid", (ht,))]
        finally:
            cn.close()

    def tep_dx(self) -> list:
        p = kynang.thumuc_dx_kynang(self.dl)
        return sorted(p.iterdir()) if p.exists() else []


class KiemPD116Claude(NenMayGia):
    def test_pd116_maygia_kynang_claude_result(self):
        with self.chay_claude(lambda cd: dong_claude(None, "Em soạn xong.\n" + khoi())):
            kq = trochuyen.gui(None, self.ng, "Tạo kỹ năng kiểm hàng tồn", self.dl)
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual([x[0] for x in ds], ["nguoi", "ai", "hethong"])
        self.assertEqual(ds[1][1], "Em soạn xong.")
        self.assertEqual((ds[2][2]["loai"], ds[2][2]["kieu_dx"]), ("de_xuat_kynang", "moi"))
        self.assertEqual(len(self.tep_dx()), 1)

    def test_pd116_maygia_kynang_claude_truoc_tool_use(self):
        with self.chay_claude(lambda cd: dong_claude("Em soạn:\n" + khoi(), "Đã đọc xong, thẻ ở dưới.")):
            kq = trochuyen.gui(None, self.ng, "Tạo kỹ năng kiểm hàng tồn", self.dl)
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual(ds[1][1], "Đã đọc xong, thẻ ở dưới.")                          # H08 = `result`
        self.assertNotIn(DAU, "".join(x[1] or "" for x in ds))
        self.assertEqual(len(self.tep_dx()), 1)                                          # vẫn 01 đề xuất (D3)

    def test_pd116_maygia_kynang_q27_nang_cap(self):
        # kỹ năng X đang có, khớp câu hỏi (Q27); máy giả trả khối CHỈ khi K19 đứng trước Q27, soạn từ bản đang dùng
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="kiem-hang-ton", ten="Kiểm hàng tồn",
                                                          than="# Kiểm hàng tồn\n\n1. Bước của kỹ năng X.\n").encode(), self.ng, self.dl))

        def ra(cd):
            k19, q27 = cd.find(loidan.CHU_DAN_KYNANG), cd.find(kynang.CHU_AI["ds_dau"])
            if not (0 <= k19 < q27):
                return dong_claude(None, "Làm theo các bước của kỹ năng X.")             # sai thứ tự → máy giả "chạy X" (bài hỏng)
            goc = kynang.tep_dang_dung("kiem-hang-ton", self.dl)[1].decode("utf-8")
            return dong_claude(None, "Đã soạn bản nâng cấp từ bản đang dùng.\n````igm360-kynang\n" + goc.rstrip("\n")
                               + "\n2. So với cùng kỳ.\n````")
        with self.chay_claude(ra):
            kq = trochuyen.gui(None, self.ng, "Nâng cấp kỹ năng kiểm hàng tồn: thêm bước so với cùng kỳ", self.dl)
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual(ds[1][1], "Đã soạn bản nâng cấp từ bản đang dùng.")
        self.assertEqual(ds[2][2]["kieu_dx"], "nangcap")
        cd = self.codinh[-1]
        self.assertLess(cd.index(loidan.CHU_DAN_KYNANG), cd.index(kynang.CHU_AI["ds_dau"]))
        d = kynang.doc_dx_kynang(ds[2][2]["ma_dx"], self.dl)
        self.assertEqual(d["phienban_goc"], 1)
        self.assertIn("2. So với cùng kỳ.", d["chu"])


class KiemPD116Codex(NenP22):
    def test_pd116_maygia_kynang_codex_app_server(self):
        kq, _n, _cs = self.luot("Tạo kỹ năng", {"buoc": [goi(1, M0), {"loai": "chu", "text": "Em soạn:\n" + khoi()},
                                                         {"loai": "het"}]})
        con, k, bao, _ = trochuyen._boc_kynang(kq["chu"], kq.get("chu_du"))
        self.assertIsNone(bao)
        self.assertNotIn(DAU, con)
        dx = kynang.de_xuat_tu_trochuyen(k, self.nguoi, "HT01", "TIN01", None, self.dl)
        self.assertTrue(dx["ma_dx"])
        self.assertEqual(dx["so_loi"], 0)
