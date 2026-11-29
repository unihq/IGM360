"""Bài kiểm 0.11.0 P9 – PD35 (QĐ700 câu tin; QĐ708; PD86 danh sách được cấp; CDA HOI-PD35-KQ phiếu 22 mục 7): máy chủ
dừng lượt khi Claude gọi công cụ ngoài {Read, Grep, Glob, WebSearch, WebFetch, Write, Edit}.
- G04 01 dòng `ketqua` 'loi' + `lydo` 'congcu_la:<tên>'; F04 01 dòng `congai` / `chan_congcu` / 'bichan', `lydo_chan` cùng
  chuỗi, `thamso_tomtat` '<tên>@<mã G04>'; 0 tham số công cụ ở G04 / F04 / chuông.
- KHÔNG chuyển nguồn kế (CDA (1b)) – cả có người nghe (đi đường Dừng, phân biệt bấm Dừng của người dùng: 'huy') và
  không người nghe (lỗi lượt, không lấy chữ trả lời).
- Chuông cách C: khóa `congcu_la:<tên>:<mã G04>:` qua `bao_su_kien`; lần chặn mới cùng công cụ đóng dòng cũ
  ("lần chặn mới"), mở dòng mới (tính Mới sau "Đọc hết"); nguồn 'hoithoai' + mã cuộc / 'viecnen' + mã G02.
CLI giả (tiến trình Python in dòng stream-json), 0 CLI thật, 0 mạng."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from maychu.dulieu import ketnoi, maso
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import congai
from maychu.hethong.mohinh import danhmuc_mohinh as dm

CAU = "Đã dừng 01 lượt AI: AI gọi công cụ {ten} ngoài danh sách được cấp."   # QĐ700 nguyên văn
THAMSO_GIA = "THAMSO-" + "rieng-7731"   # tham số công cụ giả – không được lọt vào G04 / F04 / chuông


def dong_cong_cu(ten: str) -> str:
    """Dòng `stream_event` mở khối `tool_use` (lượt có người nghe, cờ `--include-partial-messages`)."""
    return json.dumps({"type": "stream_event", "event": {"type": "content_block_start", "index": 0,
                                                         "content_block": {"type": "tool_use", "id": "t1", "name": ten,
                                                                           "input": {"command": THAMSO_GIA}}}})


def dong_assistant(ten: str) -> str:
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": ten,
                                                                       "input": {"command": THAMSO_GIA}}]}})


KET = json.dumps({"type": "result", "subtype": "success", "result": "chữ trả lời",
                  "usage": {"input_tokens": 1, "output_tokens": 1}})


class NenPD35(NenGoi):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("CLAUDE_CONFIG_DIR", None)   # G14
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        self.nguon("goi_chatgpt_01", "goi", 2, "openai")   # nguồn kế – không được gọi khi lượt bị chặn
        dm.danh_sach()
        self.ra = []

    def chay(self, lenh, env, vao=None, giay=None):
        self.lenh.append(lenh)
        if "exec" in lenh:
            return super().chay(lenh, env, vao, giay)
        return subprocess.CompletedProcess(lenh, 0, "\n".join(self.ra + [KET]), "")

    def sql(self, ten, cau, ts=()):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def f04_chan(self) -> list[tuple]:
        return self.sql("Nhatky", "SELECT congcu, lenhcon, ketqua, lydo_chan, thamso_tomtat FROM nhatky_thaotac"
                                  " WHERE lenhcon = 'chan_congcu' ORDER BY rowid")

    def g04(self) -> list[tuple]:
        return self.sql("Nhatky", "SELECT id, ketqua, lydo FROM nhatky_ai ORDER BY rowid")

    def chuong(self) -> list[dict]:
        return [x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "congcu_la"]

    def d03(self) -> list[tuple]:
        return self.sql("Dulieu_Chinh", "SELECT khoa_chongtrung, trangthai, lydo_dong, bang_nguon, dong_nguon_id FROM canhbao"
                                        " WHERE khoa_chongtrung LIKE 'congcu_la:%' ORDER BY tao_luc, rowid")

    def goi_nghe(self, dong: list[str], ngu: float = 20.0, **k):
        """Lượt có người nghe: CLI giả in `dong` rồi nghỉ `ngu` giây (chưa ngắt thì in dòng kết quả)."""
        with tempfile.TemporaryDirectory() as t:
            tep = Path(t) / "cli_gia.py"
            tep.write_text("import sys, time\n" + "".join(f"print({x!r}, flush=True)\n" for x in dong)
                           + f"time.sleep({ngu})\nprint({KET!r}, flush=True)\n", encoding="utf-8")
            that = congai.subprocess.Popen

            def popen(lenh, *a, **kw):
                self.lenh.append(lenh)
                return that([sys.executable, "-X", "utf8", str(tep)], *a, **kw)
            nghe = congai.Nghe()
            tok = congai._NGHE.set(nghe)
            try:
                with mock.patch.object(congai.subprocess, "Popen", side_effect=popen):
                    t0 = time.monotonic()
                    try:
                        kq = congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=maso.tao(), **k)
                    except congai.DaDung as e:
                        kq = e
                    return kq, nghe, time.monotonic() - t0
            finally:
                congai._NGHE.reset(tok)

    def khong_lo_tham_so(self):
        cho = json.dumps([self.g04(), self.f04_chan(), self.d03(), self.chuong()], ensure_ascii=False)
        self.assertNotIn(THAMSO_GIA, cho)


class KiemPD35(NenPD35):
    def test_pd35_congcu_la(self):
        # (a) có người nghe: tool_use Bash → dừng ngay (không chờ CLI giả nghỉ 20 giây), 0 nguồn kế
        kq, nghe, giay = self.goi_nghe([dong_cong_cu("Bash")], hoithoai_id="HT01")
        self.assertIsInstance(kq, congai.ChanCongCu)
        self.assertEqual((kq.ten, str(kq)), ("Bash", CAU.format(ten="Bash")))
        self.assertTrue(nghe.dung.is_set())
        self.assertLess(giay, 15)
        self.assertEqual(len(self.lenh), 1)                                   # không gọi nguồn kế (ChatGPT)
        g = self.g04()
        self.assertEqual([x[1:] for x in g], [("loi", "congcu_la:Bash")])
        self.assertEqual(self.f04_chan(), [("congai", "chan_congcu", "bichan", "congcu_la:Bash", f"Bash@{g[0][0]}")])
        self.assertEqual([(x["chu"], x["muc"], x["icon"], x["di"]) for x in self.chuong()],
                         [("Đã dừng 01 lượt AI: AI gọi công cụ Bash ngoài danh sách được cấp.", "do", "ban", "08")])   # QĐ718 F05-15: lượt trong cuộc → màn 08 (trước: TẠM "10")
        self.assertEqual(self.d03(), [(f"congcu_la:Bash:{g[0][0]}:", "moi", None, "hoithoai", "HT01")])
        # (b) không người nghe: lỗi lượt, không lấy chữ trả lời, 0 nguồn kế; nguồn chuông việc nền
        self.lenh.clear()
        self.ra = [dong_assistant("Bash")]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            r = congai.goi("Câu hỏi", loai_viec="dexuat", viecnen_id="VN01")
        self.assertEqual((r["loi"], r["chan_congcu"]), (CAU.format(ten="Bash"), "Bash"))
        self.assertNotIn("chữ trả lời", json.dumps(r, ensure_ascii=False))
        self.assertEqual(len(self.lenh), 1)
        self.assertNotIn("exec", self.lenh[0])
        g = self.g04()
        self.assertEqual([x[1:] for x in g], [("loi", "congcu_la:Bash")] * 2)    # đúng 01 dòng / lượt
        self.assertEqual(len(self.f04_chan()), 2)
        d = self.d03()   # lần chặn mới cùng công cụ: dòng cũ đóng "lần chặn mới", 01 dòng mới
        self.assertEqual([x[1:3] for x in d], [("dadong", "lần chặn mới"), ("moi", None)])
        self.assertEqual(d[1][3:], ("viecnen", "VN01"))
        self.assertEqual(len(self.chuong()), 1)
        self.khong_lo_tham_so()

    def test_pd35_sau_doc_het_tinh_moi(self):
        self.ra = [dong_assistant("Bash")]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu hỏi", loai_viec="dexuat")
            time.sleep(0.02)   # tin tạo CÙNG mili giây với mốc "Đọc hết" tính là mới (`thongbao._moi`, QA lượt 04 (b)) – tách mili giây
            thongso.dat_moc_doc("hethong", self.dl)                            # bấm "Đọc hết"
            self.assertEqual(thongbao.danh_sach(None, self.dl)["so_moi"], 0)
            time.sleep(1.1)
            congai.goi("Câu hỏi", loai_viec="dexuat")
        c = self.chuong()
        self.assertEqual((len(c), c[0]["moi"]), (1, True))                       # dòng mới tính Mới, số chuông 01
        self.assertEqual(thongbao.danh_sach(None, self.dl)["so_moi"], 1)
        self.ra = [dong_assistant("PowerShell")]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi("Câu hỏi", loai_viec="dexuat")
        self.assertEqual(len(self.chuong()), 2)                                  # 02 công cụ khác nhau → 02 dòng

    def test_pd35_ten_la_lam_sach(self):
        ten = "Ba:sh/" + "x" * 100 + "<b>"
        self.ra = [dong_assistant(ten)]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            r = congai.goi("Câu hỏi", loai_viec="dexuat")
        sach = ("Bash" + "x" * 100)[:64]
        self.assertEqual(r["chan_congcu"], sach)
        self.assertEqual(self.g04()[0][2], "congcu_la:" + sach)
        k = self.d03()[0][0]
        self.assertEqual(k.split(":")[:2], ["congcu_la", sach])                  # khóa tách đúng
        self.assertEqual(self.chuong()[0]["chu"], CAU.format(ten=sach))
        self.assertEqual(congai.ten_sach(""), "khong_ro")

    def test_pd35_read_chay_tiep(self):
        kq, nghe, _ = self.goi_nghe([dong_cong_cu("Read")], ngu=0)
        self.assertEqual(kq["chu"], "chữ trả lời")
        self.assertFalse(nghe.dung.is_set())
        self.ra = [dong_assistant("Read"), dong_assistant("Grep"), dong_assistant("WebSearch")]
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            self.assertEqual(congai.goi("Câu hỏi", loai_viec="dexuat")["chu"], "chữ trả lời")
        self.assertEqual((self.f04_chan(), self.chuong()), ([], []))
        self.assertEqual({x[1] for x in self.g04()}, {"xong"})

    def test_pd35_tro_chuyen_dung_kem_ly_do(self):
        """Lượt trò chuyện có người nghe bị chặn: đi đường Dừng (tin `dung`), G02 'hong' kèm câu QĐ700 (CDA SOAT-P9-MA-KQ
        C2: 'huy' chỉ khi người dùng bấm Dừng), KHÔNG ghi F04
        "dừng lượt" của người dùng; trang nhận `ly_do`."""
        from maychu.hethong import capnhat
        from maychu.hethong.mohinh import luot, trochuyen
        ng = maso.tao()
        with mock.patch.object(trochuyen.congai, "goi", side_effect=congai.ChanCongCu("Bash")), \
                mock.patch.object(capnhat, "dang_cho", return_value=False):
            kq = trochuyen.bat_luot(None, ng, "Câu hỏi", self.dl, nghe=True)
            lt = luot.lay(kq["luot_id"], ng)
            lt.luong.join(30)
        self.assertEqual(self.sql("Viecnen", "SELECT trangthai, loi FROM viecnen WHERE id = ?", (kq["luot_id"],)),
                         [("hong", CAU.format(ten="Bash"))])
        self.assertEqual(self.sql("Nhatky", "SELECT count(*) FROM nhatky_thaotac WHERE lenhcon = 'dung_luot'")[0][0], 0)
        self.assertEqual(lt.ket_qua["tra_loi"]["trangthai"], "dung")

    def test_pd35_duong_gui_dong_bo(self):
        """CDA SOAT-P9-MA-KQ C1: đường đồng bộ `trochuyen.gui` (POST /trochuyen không `nen`, không người nghe) → `goi` trả
        {loi, chan_congcu}: G02 'hong' + câu QĐ700 (không "không nguồn AI nào trả lời"); tin hệ thống CHỈ câu QĐ700 (không
        lặp "(Claude: …)", không "Mở mục Mô hình AI…")."""
        from maychu.hethong import capnhat
        from maychu.hethong.mohinh import trochuyen
        ng = maso.tao()
        cau = CAU.format(ten="Bash")
        tra = {"loi": cau, "bo_qua": [{"nguon": "Gói Claude · tài khoản 01", "lydo": cau}], "ghim_hong": None,
               "chan_congcu": "Bash"}
        with mock.patch.object(trochuyen.congai, "goi", return_value=tra),                 mock.patch.object(capnhat, "dang_cho", return_value=False):
            kq = trochuyen.gui(None, ng, "Câu hỏi", self.dl)
        self.assertEqual(self.sql("Viecnen", "SELECT trangthai, loi FROM viecnen WHERE loai = 'trochuyen'"),
                         [("hong", cau)])
        self.assertEqual((kq["tra_loi"]["vai"], kq["tra_loi"]["noidung"], kq["tra_loi"]["trangthai"]),
                         ("hethong", cau, "loi"))

    def test_pd35_dung_cua_nguoi_khong_bao(self):
        """Người bấm Dừng (không phải công cụ lạ) → DaDung thường, G04 `huy`, 0 F04 chặn, 0 chuông."""
        with tempfile.TemporaryDirectory() as t:
            tep = Path(t) / "cli_gia.py"
            tep.write_text("import time\ntime.sleep(20)\n", encoding="utf-8")
            that = congai.subprocess.Popen
            nghe = congai.Nghe()
            nghe.dung.set()
            tok = congai._NGHE.set(nghe)
            try:
                with mock.patch.object(congai.subprocess, "Popen",
                                       side_effect=lambda l, *a, **k: that([sys.executable, str(tep)], *a, **k)):
                    with self.assertRaises(congai.DaDung) as cm:
                        congai.goi("Câu hỏi", loai_viec="trochuyen", ma_luot=maso.tao())
            finally:
                congai._NGHE.reset(tok)
        self.assertNotIsInstance(cm.exception, congai.ChanCongCu)
        self.assertEqual(([x[1] for x in self.g04()], self.f04_chan(), self.chuong()), (["huy"], [], []))


if __name__ == "__main__":
    unittest.main()
