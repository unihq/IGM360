"""Bài kiểm 0.11.0 P21 – T4-01 [DL] (PD100; QĐ711 (1); D2, D3, D12; CDA phiếu 18 mục 16.1 (1), (3); QA C38 (1)).

- D2 (như CommonMark): mở ≥ 03 dấu huyền + nhãn `igm360-kynang`, đóng bằng dòng chỉ có dấu huyền, số dấu ≥ số dấu mở; lấy khối
  đầu; khối thứ 02 trở đi cắt + `bao` 'khoi_thu_hai' (+ `so_khoi`); thiếu dấu đóng → 0 đề xuất + `bao` 'thieu_dong'.
- D3: bóc trên chuỗi ghép MỌI khối chữ `assistant` của lượt (Claude: khóa `chu_du` của `goi`; Codex: chuỗi `agentMessage` đã
  nối, kể cả lượt có khai công cụ P13 / P22); chữ lưu H08 là `result` đã cắt khối – cắt TRƯỚC khi ghi H08 + chỉ mục tìm chữ.
- Dừng giữa chừng có khối dở → tin 'dung' 0 chuỗi khối, 0 tin báo, 0 tệp đề xuất.
CLI giả (`_goi_claude` / `_chay` / app-server giả `as_gia_p22.py`), 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import subprocess
import threading
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import TRA, NenP13
from kiemthu.ban0110.khung_p7 import tep_kynang
from kiemthu.ban0110.test_p22_congcu_kynang import M0, NenP22, goi
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap
from maychu.dulieu import ketnoi, maso, timchu
from maychu.hethong.mohinh import congai, loidan, lichsu, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

DAU = "Bước riêng-thân-zq7"   # chuỗi đánh dấu thân khối – dò trong H08, tìm chữ, lịch sử
THAN = tep_kynang(ma="soan-thu", ten="Soạn thử", than=f"# Soạn thử\n\n{DAU}.\n")


def boc(chu):
    return trochuyen._tach_khoi_kynang(chu)


def khoi(than=THAN, mo="````", dong="````"):
    return f"{mo}igm360-kynang\n{than}{dong}"


class KiemPD100Tach(unittest.TestCase):
    def test_pd100_boc_khoi_a_mot_khoi(self):
        chu = "Em đã soạn kỹ năng.\n\n" + khoi() + "\n\nAnh xem thẻ bên dưới."
        con, k, bao, so = boc(chu)
        self.assertEqual(k, THAN)                                                     # đúng từng ký tự
        self.assertNotIn("igm360-kynang", con)
        self.assertNotIn(DAU, con)
        self.assertIn("Em đã soạn kỹ năng.", con)
        self.assertIn("Anh xem thẻ bên dưới.", con)
        self.assertIsNone(bao)
        self.assertEqual(so, 1)

    def test_pd100_boc_khoi_b_khoi_ba_dau_ben_trong(self):
        than = tep_kynang(ma="co-ma", than="# Có mã\n\n```python\nprint(1)\n```\n\nBước 2.\n")
        con, k, bao, _ = boc("Mở đầu\n" + khoi(than))
        self.assertEqual(k, than)
        self.assertEqual(con, "Mở đầu")
        self.assertIsNone(bao)

    def test_pd100_boc_khoi_c_hai_khoi(self):
        than2 = tep_kynang(ma="khoi-hai", than="# Hai\n\nThân hai-zq8.\n")
        con, k, bao, so = boc("A\n" + khoi() + "\nB\n" + khoi(than2) + "\nC")
        self.assertEqual(k, THAN)                                                     # chỉ khối đầu thành đề xuất
        self.assertEqual(bao, "khoi_thu_hai")
        self.assertEqual(so, 2)
        self.assertNotIn("zq8", con)                                                  # khối 02 bị cắt khỏi tin
        self.assertNotIn(DAU, con)
        self.assertEqual([x for x in con.split("\n") if x.strip()], ["A", "B", "C"])

    def test_pd100_boc_khoi_c2_khoi_hai_ho(self):
        # CDA 16.1 (3): khối 01 đủ + khối 02 thiếu dấu đóng → 'khoi_thu_hai' (cắt tới hết chữ), không 'thieu_dong'
        con, k, bao, so = boc("A\n" + khoi() + "\nB\n````igm360-kynang\nđang dở-zq9")
        self.assertEqual((k, bao, so), (THAN, "khoi_thu_hai", 2))
        self.assertNotIn("zq9", con)
        self.assertEqual([x for x in con.split("\n") if x.strip()], ["A", "B"])

    def test_pd100_boc_khoi_d_thieu_dau_dong(self):
        con, k, bao, so = boc("Mở đầu\n````igm360-kynang\n" + THAN)
        self.assertIsNone(k)
        self.assertEqual(bao, "thieu_dong")
        self.assertNotIn(DAU, con)                                                    # chữ khối dở không vào H08
        self.assertEqual(con, "Mở đầu")

    def test_pd100_boc_khoi_g_so_dau(self):
        self.assertEqual(boc(khoi(mo="```", dong="```"))[1:3], (THAN, None))          # mở 03 + đóng 03 → nhận
        self.assertEqual(boc(khoi(mo="```", dong="`````"))[1:3], (THAN, None))        # đóng nhiều dấu hơn → nhận
        k = boc(khoi(mo="````", dong="```"))
        self.assertEqual(k[1:3], (None, "thieu_dong"))                                # mở 04 + đóng 03 → thiếu dấu đóng
        self.assertEqual(boc("``igm360-kynang\nx\n``")[1:], (None, None, 0))          # 02 dấu không phải khối
        self.assertEqual(boc("```python\nx\n```")[1:], (None, None, 0))               # nhãn khác không phải khối
        self.assertEqual(boc(khoi(mo="```` ", dong="````  "))[1], THAN)               # khoảng trắng cuối dòng

    def test_pd100_boc_khoi_crlf(self):
        # CDA N-C4a-1 (phiếu 18 mục 16.3): chữ AI xuống dòng CRLF / CR cuối dòng → vẫn bóc đủ khối, chữ còn lại 0 thân
        for chu in (("Em soạn:\n" + khoi() + "\nXong.").replace("\n", "\r\n"),
                    ("Em soạn:\n" + khoi(mo="```", dong="```")).replace("\n", "\r\n") + "\r\n"):
            con, k, bao, so = boc(chu)
            self.assertIsNotNone(k, repr(chu[:40]))
            self.assertIn(DAU, k)
            self.assertIsNone(bao)
            self.assertEqual(so, 1)
            self.assertNotIn(DAU, con)
            self.assertNotIn("igm360-kynang", con)
            self.assertTrue(con.startswith("Em soạn:"))
        con, k, bao, _ = boc(("A\n````igm360-kynang\n" + THAN).replace("\n", "\r\n"))   # CRLF + thiếu dấu đóng
        self.assertEqual((k, bao), (None, "thieu_dong"))
        self.assertNotIn(DAU, con)

    def test_pd100_boc_khoi_khong_khoi(self):
        for chu in ("", "Chào anh.", None):
            con, k, bao, so = boc(chu)
            self.assertEqual((con, k, bao, so), (chu, None, None, 0))


class KiemPD100Luot(NenP13):
    """Đường thật `trochuyen` → `congai.goi` → `_thu` → `_tra_loi`; chỉ `_goi_claude` giả."""

    def setUp(self):
        super().setUp()
        self.nguon_claude()
        dm.danh_sach()

    def h08(self, ht):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return [{"vai": r[0], "noidung": r[1], "trangthai": r[2], "phu": json.loads(r[3]) if r[3] else None}
                    for r in cn.execute("SELECT vai, noidung, trangthai, phu_json FROM tinnhan WHERE hoithoai_id = ?"
                                        " ORDER BY rowid", (ht,))]
        finally:
            cn.close()

    def tim(self, chu):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return timchu.tim(cn, chu)
        finally:
            cn.close()

    def chay(self, tra: dict):
        with self.cli_gia(claude=lambda *a, **k: {**TRA, **tra}):
            return trochuyen.gui(None, self.ng, "Tạo giúp kỹ năng soạn thử", self.dl)

    def test_pd100_boc_khoi_e_h08_tim_chu(self):
        kq = self.chay({"chu": "Em soạn xong.\n" + khoi()})
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual([x["vai"] for x in ds], ["nguoi", "ai", "hethong"])
        self.assertEqual(ds[1]["noidung"], "Em soạn xong.")
        for x in ds:
            self.assertNotIn(DAU, x["noidung"] or "")
        self.assertEqual(self.tim("zq7"), [])                                         # chỉ mục tìm chữ 0 kết quả
        self.assertEqual(self.tim("riêng"), [])
        self.assertEqual(ds[2]["noidung"], "")
        self.assertEqual(ds[2]["phu"]["loai"], "de_xuat_kynang")
        self.assertTrue(ds[2]["phu"]["ma_dx"])
        # gói lịch sử P13 (nguồn của câu gửi AI, bản tóm H07, `_lichsu/hoithoai.md`) chỉ có tin 'nguoi' / 'ai' đã cắt khối
        cn = ketnoi.mo("Bot", self.dl)
        try:
            ls = lichsu.doc_goi(cn, kq["hoithoai_id"])
        finally:
            cn.close()
        self.assertNotIn(DAU, json.dumps(ls, ensure_ascii=False))
        self.assertEqual({t["vai"] for t in ls["tin"]}, {"nguoi", "ai"})

    def test_pd100_boc_khoi_crlf_h08(self):
        # CDA N-C4a-1: lượt có chữ CRLF → H08, tìm chữ, gói lịch sử 0 chuỗi thân; vẫn 01 đề xuất
        kq = self.chay({"chu": ("Em soạn xong.\n" + khoi()).replace("\n", "\r\n")})
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual([x["vai"] for x in ds], ["nguoi", "ai", "hethong"])
        for x in ds:
            self.assertNotIn(DAU, x["noidung"] or "")
        self.assertEqual(self.tim("zq7"), [])
        self.assertTrue(ds[2]["phu"]["ma_dx"])
        self.assertEqual(ds[2]["phu"]["so_loi"], 0)

    def test_pd100_boc_khoi_h_khoi_truoc_tool_use(self):
        # D3: `result` không có khối, khối nằm ở tin `assistant` trước 01 `tool_use` → vẫn 01 đề xuất, H08 = `result`
        kq = self.chay({"chu": "Đã tra xong, thẻ ở dưới.", "chu_du": "Em soạn:\n" + khoi() + "\nĐã tra xong, thẻ ở dưới."})
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual(ds[1]["noidung"], "Đã tra xong, thẻ ở dưới.")
        self.assertEqual(ds[2]["phu"]["loai"], "de_xuat_kynang")
        self.assertEqual(len(list((self.dl / "tam_luot" / loidan.DEXUAT_KYNANG).iterdir())), 1)

    def test_pd100_boc_khoi_d_luot_thieu_dong(self):
        kq = self.chay({"chu": "Em soạn:\n````igm360-kynang\n" + THAN})
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual(ds[1]["noidung"], "Em soạn:")
        self.assertEqual(ds[2]["phu"], {"loai": "de_xuat_kynang", "bao": "thieu_dong", "so_loi": 0, "canh_bao": []})
        self.assertFalse((self.dl / "tam_luot" / loidan.DEXUAT_KYNANG).exists()
                         and any((self.dl / "tam_luot" / loidan.DEXUAT_KYNANG).iterdir()))

    def test_pd100_boc_khoi_luot_loi_khong_boc(self):
        def hong(*a, **k):
            raise RuntimeError("giả lỗi nguồn")
        with self.cli_gia(claude=hong):
            kq = trochuyen.gui(None, self.ng, "Tạo giúp kỹ năng", self.dl)
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual([x["vai"] for x in ds], ["nguoi", "hethong"])
        self.assertIsNone(ds[1]["phu"])

    def test_pd100_boc_khoi_f_dung_giua_chung(self):
        vao, cho = threading.Event(), threading.Event()

        def claude(*a, **k):
            n = congai._NGHE.get()
            n.them_chu("Em đang soạn:\n````igm360-kynang\n" + THAN[:40] + DAU)
            vao.set()
            cho.wait(10)
            raise congai.DaDung()
        with self.cli_gia(claude=claude):
            b = trochuyen.bat_luot(None, self.ng, "Tạo giúp kỹ năng", self.dl, nghe=True)
            vao.wait(10)
            from maychu.hethong.mohinh import luot
            lt = luot.lay(b["luot_id"], self.ng)
            cho.set()
            lt.luong.join(10)
        ds = self.h08(b["hoithoai_id"])
        self.assertEqual([x["vai"] for x in ds], ["nguoi", "ai"])
        self.assertEqual(ds[1]["trangthai"], "dung")
        self.assertNotIn(DAU, ds[1]["noidung"])
        self.assertNotIn("igm360-kynang", ds[1]["noidung"])
        self.assertEqual(ds[1]["noidung"], "Em đang soạn:")
        kn = self.dl / "tam_luot" / loidan.DEXUAT_KYNANG
        self.assertFalse(kn.exists() and any(kn.iterdir()))


class KiemPD100Claude(NenGoi):
    """D3 trên đường đọc THẬT của Claude (`_goi_claude_chay`, `_chay` giả): `chu_du` ghép mọi khối `text` của dòng
    `assistant` (bỏ tác tử con), `chu` vẫn là `result`."""

    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()

    def test_pd100_boc_khoi_h_claude_stdout(self):
        dong = [{"type": "assistant", "message": {"content": [{"type": "text", "text": "Em soạn:\n" + khoi()},
                                                              {"type": "tool_use", "name": "WebSearch", "input": {}}]}},
                {"type": "assistant", "parent_tool_use_id": "tc1", "message": {"content": [{"type": "text", "text": "con-zq5"}]}},
                {"type": "assistant", "message": {"content": [{"type": "text", "text": "Đã tra xong."}]}},
                {"type": "result", "subtype": "success", "result": "Đã tra xong.", "usage": {"input_tokens": 1, "output_tokens": 1}}]

        def chay(lenh, env, vao=None, giay=None):
            return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x, ensure_ascii=False) for x in dong), "")
        with mock.patch.object(congai, "_chay", side_effect=chay):
            kq = congai.goi("Tạo giúp kỹ năng", loai_viec="trochuyen", ma_luot=maso.tao())
        self.assertEqual(kq["chu"], "Đã tra xong.")
        self.assertIn(DAU, kq["chu_du"])
        self.assertNotIn("zq5", kq["chu_du"])                                          # tác tử con bỏ qua
        self.assertEqual(boc(kq["chu_du"])[1], THAN)
        self.assertEqual(boc(kq["chu_du"])[0], "Em soạn:\nĐã tra xong.")


class KiemPD100Codex(NenP22):
    """D3 Codex app-server: khối trải 02 tin `agentMessage` trong lượt có khai công cụ P22 (`igm360_doc_kynang`) → chuỗi đã nối
    vẫn bóc được khối."""

    def test_pd100_boc_khoi_codex_app_server(self):
        mo, than = khoi().split("\n", 1)                                               # tin 01: dòng mở; tin 02: thân + đóng
        kq, _n, _cs = self.luot("Nâng cấp kỹ năng", {"buoc": [goi(1, M0), {"loai": "chu", "text": "Em soạn:\n" + mo},
                                                               {"loai": "chu", "text": than}, {"loai": "het"}]})
        self.assertIsNotNone(self.tra(self.da_ghi(), 1))                              # đã gọi công cụ P22 trong lượt
        con, k, bao, _ = boc(kq.get("chu_du") or kq["chu"])
        self.assertIsNone(bao)
        self.assertEqual(k, THAN)
        self.assertEqual(con, "Em soạn:")
