"""Bài kiểm 0.11.0 P19 – cổng duyệt AI ghi tệp, phần MÁY CHỦ (QĐ707, QĐ709, QĐ710 cách A; PTD-22 mục 1, 4.1–4.7b, 5.3, 6;
phiếu dựng PD76–PD84 (phần máy chủ), PD86, PD99; K1–K3, C1, C4, C6; QA S6, S7).

CLI giả: thay `congai._chay` / `_chay_dan` bằng hàm in dòng stream-json theo kịch bản (dòng `result` `tool_deferred` như
`Thuthat_IGM360/ketqua/defer_e7b` – subtype 'success', `result` ''); CLI giả KHÔNG chạy móc nên tự ghi `.dang_cho` như móc.
Móc `moc_duyet.py` thật chạy bằng `subprocess` `sys.executable -I` với JSON giả. 0 CLI thật, 0 mạng, 0 ghi `/dulieu`."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap, co
from maychu.dulieu import ketnoi, maso
from maychu.hethong import capnhat
from maychu.hethong.mohinh import congai, loidan, luot, moc_duyet, nangcli, phien_cli, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

BAN = "2.1.331"
GOC = Path(__file__).resolve().parents[2]
# Chữ cột A (TAM P19-CHU, `Danhsach_Chu_Tam_0110.md` mục 1f) – chép nguyên văn
R04 = ("IGM360: mỗi lượt chỉ chờ duyệt 01 lần ghi tệp; lần gọi này bị từ chối – hãy dừng, chờ người dùng duyệt lần đang chờ"
       " rồi mới gọi tiếp.")
R05 = ("IGM360 không cho phép thao tác này: ngoài thư mục của lượt hoặc vùng cấm; người dùng cũng không duyệt được. Hãy làm"
       " cách khác hoặc báo người dùng.")
R06 = ("Người dùng đã từ chối: không tạo / sửa tệp {tên tệp}. Hãy trả lời tiếp bằng dữ liệu đang có, không gọi lại công cụ"
       " này cho cùng việc.")
R07 = ("Ghi tệp, sửa tệp cần người dùng duyệt từng lần: mỗi lượt chỉ gọi 01 lần, chờ duyệt rồi mới gọi tiếp; chỉ ghi trong"
       " thư mục của lượt.")
R08 = "Trang HTML phải tự chứa mã, kiểu và ảnh (ảnh dạng data:); không tải gì từ mạng."
R10 = "Tệp không còn trên máy chủ"   # QĐ1112
R13 = "Yêu cầu này đã được xử lý hoặc cuộc đang trả lời. Tải lại cuộc để xem trạng thái mới."
CSP_53 = ("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:;"
          " font-src data:; media-src data: blob:; connect-src 'none'; form-action 'none'; frame-src 'none'; worker-src 'none';"
          " base-uri 'none'; frame-ancestors 'self'")
CSP_K3 = "sandbox; default-src 'none'; img-src data:; style-src 'unsafe-inline'"
H = {"X-IGM360": "1"}
U = {"input_tokens": 1, "output_tokens": 1}


def lien_ket(dich: Path, p: Path, thu_muc: bool = False) -> bool:
    try:
        p.symlink_to(dich, target_is_directory=thu_muc)
        return True
    except (OSError, NotImplementedError):
        return False


def chay_moc(dau: Path, luot_dir: Path, v) -> dict | None:
    """Chạy móc thật như CLI: `sys.executable -I moc_duyet.py <dấu> <lượt>`, JSON vào stdin."""
    vao = v if isinstance(v, str) else json.dumps(v)
    r = subprocess.run([sys.executable, "-I", str(congai.MOC_DUYET), str(dau), str(luot_dir)], input=vao.encode("utf-8"),
                       capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert all(b < 128 for b in r.stdout), r.stdout   # (6) ASCII
    return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None


class NenP19(NenGoi):
    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))
        with luot._KHOA:
            luot._DANG.clear()
            luot._DA_XONG.clear()
        self.c1 = self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()
        self.ng = maso.tao()
        self.kich, self.cwd, self.env = [], [], []
        self.ban_that = congai._ban_claude
        self.ban = self.enterContext(mock.patch.object(congai, "_ban_claude", return_value=BAN))
        nangcli.ghi_ket_qua_defer(BAN, {"dat": True}, self.dl)   # PD99: bản đang dùng đã đạt E1–E8
        self.enterContext(mock.patch.object(congai, "_chay", side_effect=self.chay_p19))
        self.enterContext(mock.patch.object(congai, "_chay_dan", side_effect=lambda l, e, v, g, n, m: self.chay_p19(l, e, v, g)))

    def chay_p19(self, lenh, env, vao=None, giay=None):
        self.lenh.append(lenh)
        self.vao.append(vao)
        self.env.append(env)
        tm = congai._THUMUC_LUOT.get()
        self.cwd.append(tm)
        if congai.CO_LOIDAN_CLAUDE in lenh:
            p = Path(lenh[lenh.index(congai.CO_LOIDAN_CLAUDE) + 1])
            self.tep.append((p, p.exists() and p.read_text(encoding="utf-8")))
        if "exec" in lenh:
            dong = [{"type": "item.completed", "item": {"type": "agent_message", "text": "ok"}},
                    {"type": "turn.completed", "usage": U}]
        else:
            f = self.kich.pop(0) if self.kich else None
            dong = f(lenh, tm) if f else [{"type": "result", "subtype": "success", "result": "ok", "usage": U}]
        return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x, ensure_ascii=False) for x in dong), "")

    # ---- kịch bản CLI giả
    def hoan(self, ten_tep="bao_cao.csv", tid="toolu_01", phien="phien-01", chu="", ten="Write", ghi=None):
        def f(lenh, tm):
            loidan.tao_thumuc(Path(tm))   # như `congai._cho_lam` khi CLI chạy
            if ghi:
                ghi(Path(tm))
            dd = loidan.tao_thumuc(loidan.thumuc_duyet(Path(tm).name, self.dl))
            (dd / ".dang_cho").write_text(tid, encoding="utf-8")   # móc tạo-độc-quyền (CLI giả không chạy móc)
            return [{"type": "system", "subtype": "init", "session_id": phien, "model": "claude-gia"},
                    {"type": "result", "subtype": "success", "is_error": False, "result": chu, "stop_reason": "tool_deferred",
                     "session_id": phien, "usage": U,
                     "deferred_tool_use": {"id": tid, "name": ten, "input": {"file_path": str(Path(tm) / ten_tep),
                                                                              "content": "x"}}}]
        return f

    def xong(self, chu="ok", ghi=None):
        def f(lenh, tm):
            loidan.tao_thumuc(Path(tm))
            if ghi:
                ghi(Path(tm))
            return [{"type": "result", "subtype": "success", "result": chu, "usage": U}]
        return f

    def mo_luot(self, cau="Tạo tệp báo cáo", ht=None, mohinh_id=None):
        kq = trochuyen.bat_luot(ht, self.ng, cau, self.dl, nghe=False, mohinh_id=mohinh_id)
        lt = luot.lay(kq["luot_id"], self.ng)
        lt.luong.join(30)
        return kq, lt

    def duyet(self, tin_id, cho=True):
        kq = trochuyen.duyet(tin_id, self.ng, cho, self.dl)
        if kq["luot_id"]:
            luot.lay(kq["luot_id"], self.ng).luong.join(30)
        return kq

    def sql(self, ten, cau, ts=()):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def tin(self, ht):
        return trochuyen.xem(ht, self.ng, self.dl)["tinnhan"]

    def f04(self, lenhcon):
        return self.sql("Nhatky", "SELECT congcu, ketqua, thamso_tomtat FROM nhatky_thaotac WHERE lenhcon = ? ORDER BY rowid",
                        (lenhcon,))

    def g02(self):
        return self.sql("Viecnen", "SELECT id, trangthai, ketqua_json FROM viecnen WHERE loai = 'trochuyen' ORDER BY rowid")

    def h14(self):
        return self.sql("Viecnen", "SELECT doituong_loai, doituong_id, nguon_ai_id, loai, ma_phien, gan_luc, dong_luc"
                                   " FROM phien_cli ORDER BY rowid")

    def xin(self, **k):
        """01 lượt dừng chờ duyệt → (cuộc, tin xin duyệt, mã lượt gốc)."""
        self.kich.append(self.hoan(**k))
        kq, lt = self.mo_luot()
        tl = lt.ket_qua["tra_loi"]
        self.assertEqual(tl["phu"]["loai"], "xin_duyet")
        return kq["hoithoai_id"], tl, lt.id


# ---------------- PD76 + PD99 ----------------
class KiemPD76(NenP19):
    def test_pd76_co_r1(self):
        ma = maso.tao()
        congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=ma)
        l = self.lenh[-1]
        self.assertEqual(co(l, "--tools"), "Read,Grep,Glob,Write,Edit,WebSearch,WebFetch")
        self.assertEqual(co(l, "--allowedTools"), "Read,Grep,Glob,WebSearch,WebFetch")      # R1: 0 Write, Edit
        self.assertEqual(co(l, "--permission-prompts"), "none")
        cam = co(l, "--disallowedTools").split(",")
        self.assertEqual(sorted(cam), sorted(["Bash", "PowerShell", "MultiEdit", "NotebookEdit"]))
        self.assertIn("--strict-mcp-config", l)

    def test_pd76_khong_thumuc_giu_cam(self):
        """C6 (bắt buộc): lượt trò chuyện KHÔNG có thư mục lượt → cờ như cũ, 0 Write / Edit, 0 khóa `hooks`."""
        congai.goi("tỷ giá MYR tuần này", loai_viec="trochuyen")
        l = self.lenh[-1]
        self.assertEqual(co(l, "--tools"), "Read,Grep,Glob,WebSearch,WebFetch")
        self.assertEqual(co(l, "--disallowedTools"), congai.CONGCU_CAM)
        self.assertNotIn("--permission-prompts", l)
        self.assertNotIn("hooks", json.loads(Path(co(l, "--settings")).read_text(encoding="utf-8")))

    def test_pd76_luot_khac_khong_congcu(self):
        for kw in ({"loai_viec": "dexuat"}, {"chi_nguon_id": self.c1}, {}):
            congai.goi("x", **kw)
            l = self.lenh[-1]
            self.assertEqual(co(l, "--tools"), "", kw)
            self.assertNotIn("--permission-prompts", l)
        congai._goi_claude(1, "x", None, cli="/khong/co/claude")                          # kiểm bản CLI mới
        self.assertEqual(co(self.lenh[-1], "--tools"), "")
        self.assertNotIn("--permission-prompts", self.lenh[-1])

    def test_pd76_codex_khong_duyet(self):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE id = ?", (self.c1,))
        finally:
            cn.close()
        self.nguon("goi_chatgpt_01", "goi", 2, "openai")
        kq, lt = self.mo_luot()
        l = self.lenh[-1]
        self.assertIn("exec", l)
        i = l.index("--disable")
        self.assertEqual(l[i:i + 4], congai.CODEX_TAT_LENH)
        self.assertEqual(lt.ket_qua["tra_loi"]["vai"], "ai")
        self.assertFalse([t for t in self.tin(kq["hoithoai_id"]) if (t["phu"] or {}).get("loai") == "xin_duyet"])

    def test_pd99_tools_theo_ket_qua(self):
        ma = maso.tao()
        for kq, co_ghi in (({"dat": True}, True), ({"dat": False}, False), (None, False)):
            d = nangcli.doc_trangthai(self.dl)
            d[nangcli.KHOA_DEFER] = {BAN: kq} if kq else {}
            nangcli.ghi_trangthai(d, self.dl)
            congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=ma)
            self.assertEqual("Write" in co(self.lenh[-1], "--tools").split(","), co_ghi, kq)
            self.assertEqual("hooks" in json.loads(Path(co(self.lenh[-1], "--settings")).read_text(encoding="utf-8")),
                             co_ghi, kq)
        self.ban.reset_mock()
        nangcli.ghi_trangthai({}, self.dl)
        self.assertFalse(congai.ghi_tep_bat(self.dl))
        self.ban.assert_not_called()                                                       # chưa bản nào đạt: 0 lần hỏi bản
        nangcli.ghi_ket_qua_defer("2.1.400", {"dat": True}, self.dl)
        self.assertFalse(congai.ghi_tep_bat(self.dl))                                      # bản khác đạt, bản đang dùng chưa có

    def test_pd99_ban_tam_dung(self):
        self.ban.side_effect = lambda: self.ban_that()   # số bản thật theo `nangcli` (không CLI thật: bản trong gói giả)
        os.environ.pop("IGM360_CLAUDE_CLI", None)
        with mock.patch.object(nangcli, "ban_trong_goi", return_value=BAN):
            d = {"claude": {"dang": "2.1.400"}, nangcli.KHOA_DEFER: {BAN: {"dat": True}}}
            nangcli.ghi_trangthai(d, self.dl)
            self.assertFalse(congai.ghi_tep_bat(self.dl))                                  # dùng 2.1.400 – chưa có kết quả
            nangcli.ghi_trangthai({**d, "tam_dung": True}, self.dl)                          # QĐ264: xét bản trong gói
            self.assertTrue(congai.ghi_tep_bat(self.dl))
        with mock.patch.dict(os.environ, {"IGM360_CLAUDE_CLI": str(self.g / "khong_co")}):
            self.assertIsNone(congai._ban_claude())                                        # biến môi trường: tệp không có

    def test_pd99_ban_goi_chay_khi_khoidong(self):
        with mock.patch.object(nangcli, "thu_defer_duoc", return_value=True), \
                mock.patch.object(nangcli, "ban_trong_goi", return_value="2.1.500") as ban, \
                mock.patch.object(nangcli, "chay_defer") as nen:
            t = nangcli.chay_defer_khi_khoidong(self.dl)                                    # nền: hỏi bản trong luồng nền
            t.join(30)
            nen.assert_called_once_with("2.1.500", "claude", self.dl)
            nangcli.ghi_ket_qua_defer("2.1.500", {"dat": False}, self.dl)
            nangcli.chay_defer_khi_khoidong(self.dl, nen=False)
            nen.assert_called_once()                                                       # có kết quả: 0 lần chạy lại
            nen.side_effect = RuntimeError("lỗi")
            nangcli.ghi_trangthai({}, self.dl)
            self.assertIsNone(nangcli.chay_defer_khi_khoidong(self.dl, nen=False))          # lỗi không chặn khởi động
            ban.side_effect = AssertionError("không chặn")
            with mock.patch.object(nangcli.threading, "Thread") as th:                     # khởi động không chờ `--version`
                nangcli.chay_defer_khi_khoidong(self.dl)
            th.return_value.start.assert_called_once()
        with mock.patch.object(nangcli, "ban_trong_goi", side_effect=AssertionError("không hỏi bản khi lịch tắt")):
            self.assertIsNone(nangcli.chay_defer_khi_khoidong(self.dl))                     # IGM360_LICH=tat
        from fastapi.testclient import TestClient
        from maychu import khoidong
        with mock.patch.object(nangcli, "chay_defer_khi_khoidong", side_effect=RuntimeError("x")) as k:
            with TestClient(khoidong.app) as c:
                self.assertEqual(c.get("/suckhoe").status_code, 200)                       # lỗi không chặn khởi động
        k.assert_called_once()


# ---------------- PD77 ----------------
class KiemPD77(NenP19):
    def test_pd77_caidat_ghitep(self):
        ma = maso.tao()
        congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=ma)
        cd = json.loads(Path(co(self.lenh[-1], "--settings")).read_text(encoding="utf-8"))
        q = cd["permissions"]
        self.assertIs(q["blockWritesOutsideWorkingDirectories"], True)
        self.assertIs(q["blockReadsOutsideWorkingDirectories"], True)
        self.assertEqual(sum(1 for x in q["deny"] if x.startswith("Read(") and x.endswith("tam_luot/_duyet/**)")), 1)
        self.assertEqual(sum(1 for x in q["deny"] if x.startswith("Edit(") and x.endswith("tam_luot/_duyet/**)")), 1)
        for x in q["deny"]:                                                                # Edit(...) song song
            if x.startswith("Read("):
                self.assertIn("Edit(" + x[5:], q["deny"])
        moc = cd["hooks"]["PreToolUse"][0]
        self.assertEqual(moc["matcher"], "Write|Edit")
        phan = shlex.split(moc["hooks"][0]["command"])
        self.assertEqual(phan[:2], [sys.executable, "-I"])
        self.assertTrue(Path(phan[2]).is_file())
        self.assertEqual(Path(phan[2]).name, "moc_duyet.py")
        self.assertEqual(Path(phan[3]), self.dl / "tam_luot" / "_duyet" / ma)
        self.assertEqual(Path(phan[4]), self.dl / "tam_luot" / ma)
        self.assertTrue(Path(phan[3]).is_dir())
        if os.name != "nt":
            self.assertEqual(Path(phan[3]).stat().st_mode & 0o777, 0o700)
        nangcli.ghi_trangthai({}, self.dl)                                                 # lượt không có Write / Edit
        congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=ma)
        cd = json.loads(Path(co(self.lenh[-1], "--settings")).read_text(encoding="utf-8"))
        self.assertNotIn("hooks", cd)
        self.assertNotIn("blockWritesOutsideWorkingDirectories", cd["permissions"])
        self.assertEqual(sum(1 for x in cd["permissions"]["deny"] if x.endswith("tam_luot/_duyet/**)")), 1)   # cố định

    def test_pd77_don_duyet(self):
        tl = self.dl / "tam_luot" / "_duyet"
        cu, moi = tl / "LUOTCU", tl / "LUOTMOI"
        bay = time.time()
        for d, gio in ((cu, 72 * 3600 + 60), (moi, 71 * 3600)):
            d.mkdir(parents=True)
            (d / ".dang_cho").write_text("toolu_x", encoding="utf-8")
            for p in (d / ".dang_cho", d):
                os.utime(p, (bay - gio, bay - gio))
        loidan.don_tam_luot(self.dl, bay)
        self.assertFalse(cu.exists())
        self.assertTrue(moi.exists())
        self.assertTrue(tl.is_dir())                                                       # `_duyet/` không bị xóa như lượt
        os.utime(moi / ".dang_cho", (bay - 80 * 3600,) * 2)
        os.utime(moi, (bay - 80 * 3600,) * 2)
        with mock.patch.object(Path, "unlink", side_effect=PermissionError("giữ")), \
                mock.patch.object(Path, "rmdir", side_effect=PermissionError("giữ")):
            loidan.don_tam_luot(self.dl, bay)                                              # G03: không ném lỗi

    def test_pd77_duong_co_dau_cach(self):
        """S6 QA, C1: đường có dấu cách và `'` → `shlex.split` đúng 05 phần; chuỗi `command` chạy được móc thật → `defer`."""
        dl = self.g / ("du lieu 'thu\"" if os.name != "nt" else "du lieu 'thu")
        luot_dir = loidan.tao_thumuc(loidan.thumuc_luot("LUOTCACH", dl))
        cd = json.loads(Path(congai._caidat_claude(luot_dir, ghi_tep=True)).read_text(encoding="utf-8"))
        lenh = cd["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        phan = shlex.split(lenh)
        self.assertEqual(len(phan), 5)
        self.assertEqual(phan, [sys.executable, "-I", str(congai.MOC_DUYET), str(dl / "tam_luot" / "_duyet" / "LUOTCACH"),
                                str(luot_dir)])
        v = {"tool_name": "Write", "tool_use_id": "toolu_c1", "tool_input": {"file_path": str(luot_dir / "a.csv"), "content": "x"}}
        r = subprocess.run(lenh if os.name != "nt" else phan, shell=os.name != "nt", input=json.dumps(v).encode(),
                           capture_output=True, timeout=60)
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"], "defer", r.stderr)


# ---------------- PD78 ----------------
class KiemPD78(NenP19):
    def setUp(self):
        super().setUp()
        self.luot_dir = loidan.tao_thumuc(loidan.thumuc_luot("LUOTMOC", self.dl))
        self.dau = loidan.tao_thumuc(loidan.thumuc_duyet("LUOTMOC", self.dl))

    def v(self, tid, ten="Write", tep="a.csv", **them):
        return {"tool_name": ten, "tool_use_id": tid, "tool_input": {"file_path": str(self.luot_dir / tep), "content": "x", **them},
                "cwd": str(self.luot_dir), "hook_event_name": "PreToolUse"}

    def qd(self, v):
        r = chay_moc(self.dau, self.luot_dir, v)
        return r and r["permissionDecision"], r and r.get("permissionDecisionReason")

    def test_pd78_moc_ba_nhanh(self):
        self.assertEqual(chay_moc(self.dau, self.luot_dir, self.v("toolu_r", ten="Read")), None)   # R5: 0 quyết định
        self.assertEqual(self.qd(self.v("toolu_01")), ("defer", None))
        self.assertEqual(loidan.doc_dang_cho(self.dau), "toolu_01")
        self.assertEqual(self.qd(self.v("toolu_02", tep="b.csv")), ("deny", R04))                 # E7a
        self.assertEqual(loidan.doc_dang_cho(self.dau), "toolu_01")
        self.assertEqual(self.qd(self.v("toolu_01")), ("defer", None))                            # chạy lại chưa duyệt (D3)
        v = self.v("toolu_01")
        loidan.ghi_dau(self.dau, "toolu_01", "0" * 64)                                            # dấu sai băm (E3)
        self.assertEqual(self.qd(v)[0], "defer")
        loidan.ghi_dau(self.dau, "toolu_01", moc_duyet.bam("Write", {**v["tool_input"], "content": "y"}))   # khác 01 byte
        self.assertEqual(self.qd(v)[0], "defer")
        loidan.ghi_dau(self.dau, "toolu_01", moc_duyet.bam("Write", v["tool_input"]))
        self.assertEqual(self.qd(v)[0], "allow")
        self.assertFalse((self.dau / "toolu_01").exists())
        self.assertIsNone(loidan.doc_dang_cho(self.dau))
        self.assertEqual(self.qd(self.v("toolu_03")), ("defer", None))
        loidan.ghi_tuchoi(self.dau, "toolu_03", "LOI-TU-CHOI")
        self.assertEqual(self.qd(self.v("toolu_03")), ("deny", "LOI-TU-CHOI"))
        self.assertFalse((self.dau / "toolu_03.tuchoi").exists())
        self.assertIsNone(loidan.doc_dang_cho(self.dau))
        nk = [json.loads(x) for x in (self.dau / "moc.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted(set().union(*nk)), ["qd", "tool_name", "tool_use_id"])          # (5) 0 tham số
        self.assertNotIn('"x"', (self.dau / "moc.jsonl").read_text(encoding="utf-8"))

    def test_pd78_vung_khong_bao_gio(self):
        ngoai = self.dl / "ngoai.csv"
        ca = [{**self.v("toolu_a"), "tool_input": {"file_path": str(ngoai), "content": "x"}},
              {**self.v("toolu_b"), "tool_input": {"file_path": str(self.luot_dir / ".." / "x.csv"), "content": "x"}},
              self.v("toolu_c", tep="_kynang/a.md"),
              {**self.v("toolu_d"), "tool_input": {"file_path": str(self.dau / "x"), "content": "x"}},
              {**self.v("toolu_e"), "tool_input": {"file_path": str(self.dl / "tam_luot" / "_loidan" / "x"), "content": "x"}},
              {**self.v("toolu_f"), "tool_input": {"file_path": str(self.dl / "tam_luot" / "_cho" / "x"), "content": "x"}},
              {**self.v("toolu_g"), "tool_input": {"file_path": "x.csv", "content": "x"}, "cwd": "khong_tuyet_doi"},
              {**self.v("toolu_h"), "tool_input": {"content": "x"}},
              {**self.v("toolu/../i")}]
        if lien_ket(self.dl, self.luot_dir / "lk", True):
            ca.append(self.v("toolu_j", tep="lk/x.csv"))                                      # liên kết mềm ra ngoài
        for v in ca:
            self.assertEqual(self.qd(v), ("deny", R05), v)
        self.assertEqual(self.qd("{json hỏng"), ("deny", R05))
        self.assertIsNone(loidan.doc_dang_cho(self.dau))                                      # 0 `.dang_cho`
        r = subprocess.run([sys.executable, "-I", str(congai.MOC_DUYET)], input=json.dumps(self.v("toolu_k")).encode(),
                           capture_output=True, timeout=60)                                   # thiếu đối số
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_pd78_khong_chan_theo_duoi(self):
        """QĐ709 (1): mọi đuôi trong thư mục lượt vào nhóm "hỏi" – 0 `deny` theo đuôi."""
        for i, ten in enumerate(("bao_cao.csv", "BAO_CAO.CSV", "trang.html", "BAO_CAO.HTML", "a.csv.html", "chay.sh", "ghichu")):
            loidan.xoa_dang_cho(self.dau)
            self.assertEqual(self.qd(self.v(f"toolu_{i}", tep=ten))[0], "defer", ten)

    def test_pd78_tieu_mot_lan(self):
        v = self.v("toolu_01")
        self.qd(v)
        loidan.ghi_dau(self.dau, "toolu_01", moc_duyet.bam("Write", v["tool_input"]))
        self.assertEqual(self.qd(v)[0], "allow")
        self.assertEqual(self.qd(v)[0], "defer")                                              # dấu đã tiêu

    def test_pd78_dau_ra_ascii(self):
        loidan.ghi_tuchoi(self.dau, "toolu_01", R06.replace("{tên tệp}", "báo_cáo.csv"))
        self.qd(self.v("toolu_02"))                                                           # .dang_cho = 02
        r = subprocess.run([sys.executable, "-I", str(congai.MOC_DUYET), str(self.dau), str(self.luot_dir)],
                           input=json.dumps(self.v("toolu_01")).encode(), capture_output=True, timeout=60)
        self.assertTrue(all(b < 128 for b in r.stdout))
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"],
                         R06.replace("{tên tệp}", "báo_cáo.csv"))


# ---------------- PD79 ----------------
class KiemPD79(NenP19):
    def test_pd79_ket_cuc_hoan(self):
        self.nguon("goi_chatgpt_01", "goi", 2, "openai")
        ma = maso.tao()
        self.kich.append(self.hoan())
        kq = congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=ma)
        self.assertEqual(sorted(kq["cho_duyet"]), ["ma_phien", "ten", "thamso", "tool_use_id"])
        self.assertEqual((kq["cho_duyet"]["tool_use_id"], kq["cho_duyet"]["ten"], kq["cho_duyet"]["ma_phien"]),
                         ("toolu_01", "Write", "phien-01"))
        self.assertEqual(len(self.lenh), 1)                                                   # không thử nguồn sau
        self.assertEqual(self.sql("Nhatky", "SELECT ketqua, lydo FROM nhatky_ai"), [("xong", "cho_duyet:Write")])

    def test_pd79_thanh_cong_khong_doi(self):
        kq = congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=maso.tao())
        self.assertEqual(kq["chu"], "ok")
        self.assertIsNone(kq["cho_duyet"])
        self.assertEqual(self.sql("Nhatky", "SELECT ketqua, lydo FROM nhatky_ai"), [("xong", None)])


# ---------------- PD80 ----------------
class KiemPD80(NenP19):
    def test_pd80_tin_xin_duyet(self):
        gia = "sk-ant-" + "oat01-" + "Ab" * 12
        ht, tl, goc = self.xin(ten_tep=f"bao_{gia}.csv", chu="Em sẽ tạo tệp. ")
        phu = tl["phu"]
        self.assertEqual(sorted(phu), ["canh_bao_nguon", "canh_bao_tep", "dau", "loai", "luot_goc", "ten_congcu", "tomtat"])
        self.assertEqual((phu["ten_congcu"], phu["luot_goc"], phu["canh_bao_tep"], phu["canh_bao_nguon"]),
                         ("Write", goc, None, False))
        self.assertTrue(len(phu["tomtat"]) <= 300 and "/" not in phu["tomtat"] and "\\" not in phu["tomtat"])
        self.assertNotIn(gia, phu["tomtat"])                                                  # qua `che`
        tho = json.dumps(self.sql("Bot", "SELECT phu_json FROM tinnhan"), ensure_ascii=False)
        for k in ("ma_phien", "session_id", "tool_use_id", "phien-01", "toolu_01"):
            self.assertNotIn(k, tho)
        self.assertEqual((tl["vai"], tl["trangthai"]), ("hethong", "dung"))
        ds = self.tin(ht)
        self.assertEqual([(t["vai"], t["trangthai"]) for t in ds], [("nguoi", None), ("ai", "dung"), ("hethong", "dung")])
        self.assertEqual(ds[1]["noidung"], "Em sẽ tạo tệp. ")
        self.assertEqual(self.f04("xin_duyet"), [("trochuyen", "bichan", f"Write@{ht}")])
        self.assertEqual([r[1] for r in self.g02()], ["xong"])

    def test_pd80_h14_khuon(self):
        ht, tl, goc = self.xin()
        r = self.h14()
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0][:5], ("hoithoai", ht, self.c1, "claude", "phien-01"))
        self.assertTrue(r[0][5])
        self.assertIsNone(r[0][6])

    def test_pd80_canh_bao_duoi(self):
        for ten, gt in (("bao_cao.csv", None), ("trang.html", "trang_web"), ("BAO_CAO.HTML", "trang_web"),
                        ("a.csv.html", "trang_web"), ("hinh.svg", "trang_web"), ("chay.sh", "tep_lenh"),
                        ("bao.tar.sh", "tep_lenh"), ("trang.xhtml", "tep_lenh"), ("ghichu", None)):
            self.assertEqual(trochuyen.canh_bao_tep(ten), gt, ten)
        self.assertEqual(len(trochuyen.DUOI_CANH_BAO), 14)
        ht, tl, _ = self.xin(ten_tep="Trang.HTM")
        self.assertEqual(tl["phu"]["canh_bao_tep"], "trang_web")

    def test_pd80_codex_khong_xin_duyet(self):
        KiemPD76.test_pd76_codex_khong_duyet(self)


# ---------------- PD81 ----------------
class KiemPD81(NenP19):
    def test_pd81_chay_tiep_cho_phep(self):
        ht, tl, goc = self.xin()
        n = len(self.lenh)
        self.kich.append(self.xong(ghi=lambda tm: (tm / "bao_cao.csv").write_text("a,b", encoding="utf-8")))
        kq = self.duyet(tl["id"])
        self.assertEqual(kq["kq"], "cho_phep")
        l = self.lenh[n]
        self.assertEqual(co(l, "--resume"), "phien-01")
        self.assertEqual(Path(self.cwd[n]), self.dl / "tam_luot" / goc)                        # thư mục lượt GỐC
        self.assertIn("--settings", l)
        self.assertIn(congai.CO_LOIDAN_CLAUDE, l)
        self.assertEqual(self.vao[n], "")                                                     # D2: không gửi câu
        g = self.g02()
        self.assertEqual(len({r[0] for r in g}), 2)
        self.assertEqual(json.loads(g[1][2])["luot_goc"], goc)
        dau = self.dl / "tam_luot" / "_duyet" / goc / "toolu_01"
        self.assertEqual(dau.read_text(encoding="utf-8"), tl["phu"]["dau"])
        if os.name != "nt":
            self.assertEqual(dau.stat().st_mode & 0o777, 0o600)
        ds = self.tin(ht)
        self.assertEqual(ds[-2]["phu"], {"loai": "ket_duyet", "dau": tl["phu"]["dau"], "kq": "cho_phep"})
        self.assertEqual((ds[-1]["vai"], ds[-1]["tep"]), ("ai", [{"ten": "bao_cao.csv", "co": 3, "con": True, "xem": False,
                                                                  "qua_lon": False}]))
        self.assertEqual(self.f04("duyet"), [("trochuyen", "dat", f"bao_cao.csv@{ht}")])
        self.assertIsNotNone(self.h14()[0][6])

    def test_pd81_chi_nguon_h14(self):
        c2 = self.nguon("goi_claude_02", "goi", 2, "anthropic")
        congai.ghi_het_tai_khoan(self.c1, time.time() + 3600)                                 # lượt đầu chạy nguồn 02
        ht, tl, goc = self.xin()
        self.assertEqual(self.h14()[0][2], c2)
        congai._HET_TK.clear()                                                                 # nguồn 01 dùng lại được
        goi_thu = []
        that = congai._thu
        with mock.patch.object(congai, "_thu", side_effect=lambda d, *a, **k: goi_thu.append(d["id"]) or that(d, *a, **k)):
            self.kich.append(lambda lenh, tm: [{"type": "result", "subtype": "error_during_execution", "is_error": True,
                                                "usage": U}])
            kq = self.duyet(tl["id"])
        self.assertEqual(goi_thu, [c2])                                                       # nguồn đó lỗi: 0 nguồn khác
        self.assertEqual(self.tin(ht)[-1]["vai"], "hethong")

    def test_pd81_het_hanmuc_giu_cho(self):
        ht, tl, goc = self.xin()
        congai.ghi_het_tai_khoan(self.c1, time.time() + 3600)
        so = len(self.tin(ht))
        with self.assertRaises(trochuyen.LoiDuyet) as cm:
            trochuyen.duyet(tl["id"], self.ng, True, self.dl)
        self.assertEqual((cm.exception.http, cm.exception.ma), (409, "cho_hanmuc"))
        self.assertTrue(cm.exception.den)
        self.assertEqual(len(self.tin(ht)), so)                                               # 0 tin mới
        self.assertIsNone(self.h14()[0][6])

    def test_pd81_da_go_het_han(self):
        ht, tl, goc = self.xin()
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE id = ?", (self.c1,))
        finally:
            cn.close()
        n = len(self.lenh)
        kq = self.duyet(tl["id"])
        self.assertEqual((kq["kq"], kq["luot_id"]), ("het_han", None))
        self.assertEqual(self.tin(ht)[-1]["phu"]["kq"], "het_han")
        self.assertIsNotNone(self.h14()[0][6])
        self.assertEqual(len(self.lenh), n)                                                   # không chạy

    def test_pd81_thumuc_da_don(self):
        ht, tl, goc = self.xin()
        shutil.rmtree(self.dl / "tam_luot" / goc)
        self.assertEqual(self.duyet(tl["id"])["kq"], "het_han")

    def test_pd81_tu_choi(self):
        ht, tl, goc = self.xin()
        n = len(self.lenh)
        kq = self.duyet(tl["id"], cho=False)
        self.assertEqual(kq["kq"], "tu_choi")
        tc = self.dl / "tam_luot" / "_duyet" / goc / "toolu_01.tuchoi"
        self.assertEqual(tc.read_text(encoding="utf-8"), R06.replace("{tên tệp}", "bao_cao.csv"))
        self.assertEqual(co(self.lenh[n], "--resume"), "phien-01")                               # lượt vẫn chạy tiếp
        self.assertEqual(self.f04("tuchoi"), [("trochuyen", "dat", f"bao_cao.csv@{ht}")])

    def test_pd81_bam_hai_lan(self):
        ht, tl, goc = self.xin()
        self.kich.append(self.xong())
        ra, loi = [], []

        def bam():
            try:
                ra.append(trochuyen.duyet(tl["id"], self.ng, True, self.dl))
            except trochuyen.LoiDuyet as e:
                loi.append((e.http, e.ma))
        t = [threading.Thread(target=bam) for _ in range(2)]
        for x in t:
            x.start()
        for x in t:
            x.join(30)
        self.assertEqual(len(ra), 1)
        self.assertEqual([x[0] for x in loi], [409])
        luot.lay(ra[0]["luot_id"], self.ng).luong.join(30)
        self.assertEqual(len(self.g02()), 2)
        self.assertEqual(sum(1 for t in self.tin(ht) if (t["phu"] or {}).get("loai") == "ket_duyet"), 1)

    def test_pd81_tin_moi_bo_cho(self):
        ht, tl, goc = self.xin()
        n = len(self.lenh)
        self.mo_luot("Thôi, làm việc khác", ht)
        ket = [t for t in self.tin(ht) if (t["phu"] or {}).get("loai") == "ket_duyet"]
        self.assertEqual([t["phu"]["kq"] for t in ket], ["bo_qua"])
        self.assertIsNone(loidan.doc_dang_cho(loidan.thumuc_duyet(goc, self.dl)))
        self.assertIsNotNone(self.h14()[0][6])
        self.assertNotIn("--resume", self.lenh[n])
        with self.assertRaises(trochuyen.LoiDuyet) as cm:
            trochuyen.duyet(tl["id"], self.ng, True, self.dl)
        self.assertEqual(cm.exception.http, 409)

    def test_pd81_h08_chi_ghi_them(self):
        bad = []
        for p in (GOC / "maychu").rglob("*.py"):
            if re.search(r"UPDATE\s+tinnhan\b", p.read_text(encoding="utf-8"), re.I):
                bad.append(p.name)
        self.assertEqual(bad, [])
        so = []
        ht, tl, goc = self.xin()
        so.append(self.sql("Bot", "SELECT count(*) FROM tinnhan")[0][0])
        self.kich.append(self.xong())
        self.duyet(tl["id"])
        so.append(self.sql("Bot", "SELECT count(*) FROM tinnhan")[0][0])
        self.assertLess(so[0], so[1])

    def test_pd81_dong_luc_mot_chieu(self):
        ht, tl, goc = self.xin()
        h = phien_cli.mo_cua(ht, self.dl)
        self.assertTrue(phien_cli.dong(h["id"], self.dl))
        luc = self.h14()[0][6]
        time.sleep(0.01)
        self.assertFalse(phien_cli.dong(h["id"], self.dl))
        self.assertEqual(self.h14()[0][6], luc)

    def test_pd81_k1_loi_buoc3(self):
        ht, tl, goc = self.xin()
        self.kich.append(self.xong())
        n = len(self.lenh)
        with mock.patch.object(phien_cli, "dong", side_effect=RuntimeError("giả lỗi bước 3")):
            self.duyet(tl["id"])
            with self.assertRaises(trochuyen.LoiDuyet) as cm:
                trochuyen.duyet(tl["id"], self.ng, True, self.dl)
        self.assertEqual(cm.exception.http, 409)
        self.assertEqual(len(self.g02()), 2)                                                  # đúng 01 lượt chạy tiếp
        self.assertEqual(len(self.lenh) - n, 1)

    def test_pd81_k2_settings_thumuc_goc(self):
        ht, tl, goc = self.xin()
        loidan.tao_thumuc(loidan.thumuc_luot("LUOTKHAC", self.dl))
        n = len(self.lenh)
        self.kich.append(self.xong())
        self.duyet(tl["id"])
        cd = json.loads(Path(co(self.lenh[n], "--settings")).read_text(encoding="utf-8"))
        g = (self.dl / "tam_luot" / goc).as_posix()
        for x in cd["permissions"]["deny"]:
            s = x.split("(", 1)[1].rstrip(")").rstrip("*").rstrip("/")
            self.assertFalse(s.endswith("tam_luot/" + goc), x)
            self.assertFalse(s.endswith("tam_luot"), x)
        self.assertTrue(any("LUOTKHAC" in x for x in cd["permissions"]["deny"]))
        self.assertEqual(Path(shlex.split(cd["hooks"]["PreToolUse"][0]["hooks"][0]["command"])[4]).as_posix(), g)
        self.assertEqual(Path(self.cwd[n]).as_posix(), g)

    def test_pd81_hoan_lan_hai(self):
        """S7 QA: cho phép lần 01 → lượt chạy tiếp gọi Write thứ 02 → tin xin duyệt MỚI, 01 dòng H14 mới; cho phép lần 02 →
        tin AI có cả 02 tệp."""
        ht, tl, goc = self.xin()
        self.kich.append(self.hoan(ten_tep="trang.html", tid="toolu_02", phien="phien-01",
                                   ghi=lambda tm: (tm / "bao_cao.csv").write_text("a", encoding="utf-8")))
        self.duyet(tl["id"])
        tl2 = [t for t in self.tin(ht) if (t["phu"] or {}).get("loai") == "xin_duyet"][-1]
        self.assertNotEqual(tl2["phu"]["dau"], tl["phu"]["dau"])
        self.assertEqual(tl2["phu"]["luot_goc"], goc)
        self.assertEqual(len(self.h14()), 2)
        self.assertFalse((self.dl / "tam_luot" / "_duyet" / goc / "toolu_02").exists())
        self.assertEqual(loidan.doc_dang_cho(loidan.thumuc_duyet(goc, self.dl)), "toolu_02")
        self.kich.append(self.xong(ghi=lambda tm: (tm / "trang.html").write_text("<p>x</p>", encoding="utf-8")))
        self.duyet(tl2["id"])
        ai = self.tin(ht)[-1]
        self.assertEqual([(t["ten"], t["xem"]) for t in ai["tep"]], [("bao_cao.csv", False), ("trang.html", True)])
        tho = json.loads(self.sql("Bot", "SELECT tep_json FROM tinnhan WHERE id = ?", (ai["id"],))[0][0])
        self.assertEqual([sorted(x) for x in tho], [["bam", "co", "ten"]] * 2)


# ---------------- PD82, PD83, PD84 (máy chủ) – A35, A36, A37 ----------------
class NenApi(NenP19):
    def khach(self, ng: str | None = "_"):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides.clear()
        if ng:
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng if ng == "_" else ng,
                                                                           "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def tin_ai(self, tep: dict, ng=None) -> tuple[str, str, Path]:
        """01 cuộc + 01 tin AI có `tep_json` (tên tương đối + cỡ + băm) trỏ thư mục lượt gốc."""
        ht, goc = maso.tao(), maso.tao()
        d = loidan.tao_thumuc(loidan.thumuc_luot(goc, self.dl))
        for ten, than in tep.items():
            (d / ten).parent.mkdir(parents=True, exist_ok=True)
            (d / ten).write_bytes(than)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, 'x', 'dung', '2026-11-29', '2026-11-29')", (ht, ng or self.ng))
            t = trochuyen._ghi_tin(cn, ht, "ai", "ok", trangthai="xong", phu={"luot_goc": goc},
                                   tep=[{"ten": k, "co": len(v), "bam": "0" * 64} for k, v in tep.items()])
        finally:
            cn.close()
        return t["id"], ht, d


class KiemPD82(NenApi):
    def test_pd82_api_duyet(self):
        ht, tl, goc = self.xin()
        u = f"/api/trochuyen/tin/{tl['id']}/duyet"
        c = self.khach(None)
        self.assertEqual(c.post(u, json={"cho_phep": True}).status_code, 403)                  # thiếu đầu báo
        self.assertEqual(c.post(u, json={"cho_phep": True}, headers=H).status_code, 401)
        c = self.khach(maso.tao())
        self.assertEqual(c.post(u, json={"cho_phep": True}, headers=H).status_code, 404)       # cuộc người khác
        c = self.khach()
        hoi = self.tin(ht)[0]["id"]
        self.assertEqual(c.post(f"/api/trochuyen/tin/{hoi}/duyet", json={"cho_phep": True}, headers=H).status_code, 404)
        self.kich.append(self.xong())
        r = c.post(u, json={"cho_phep": True}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(sorted(r.json()), ["hoithoai_id", "kq", "luot_id", "tin"])
        for k in ("ma_phien", "session_id", "phien-01"):
            self.assertNotIn(k, r.text)
        luot.lay(r.json()["luot_id"], self.ng).luong.join(30)
        r = c.post(u, json={"cho_phep": True}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"ma": "da_xong", "chu": R13}))
        for t in c.get(f"/api/trochuyen/{ht}", headers=H).json()["tinnhan"]:
            self.assertNotIn("ma_phien", json.dumps(t))

    def test_pd82_cho_hanmuc(self):
        ht, tl, goc = self.xin()
        congai.ghi_het_tai_khoan(self.c1, time.time() + 3600)
        r = self.khach().post(f"/api/trochuyen/tin/{tl['id']}/duyet", json={"cho_phep": True}, headers=H)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["detail"]["ma"], "cho_hanmuc")
        self.assertTrue(r.json()["detail"]["den"])


class KiemPD83(NenApi):
    def test_pd83_tai_tep(self):
        tin, ht, d = self.tin_ai({"trang.html": b"<script>x</script>", "chay.sh": b"ls", "bao_cao.csv": b"a,b"})
        c = self.khach()
        for so, than in ((0, b"<script>x</script>"), (1, b"ls"), (2, b"a,b")):
            r = c.get(f"/api/trochuyen/tin/{tin}/tep/{so}")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.content, than)
            self.assertTrue(r.headers["content-disposition"].startswith("attachment; filename*=UTF-8''"))
            self.assertEqual(r.headers["content-type"], "application/octet-stream")
            self.assertEqual(r.headers["x-content-type-options"], "nosniff")
            self.assertEqual(r.headers["content-security-policy"], "sandbox")
            self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(self.khach(None).get(f"/api/trochuyen/tin/{tin}/tep/0").status_code, 401)

    def test_pd83_tep_ngoai_luot(self):
        tin, ht, d = self.tin_ai({"a.csv": b"x"})
        khac, _, _ = self.tin_ai({"b.csv": b"y"}, ng=maso.tao())
        c = self.khach()
        for u in (f"/api/trochuyen/tin/{tin}/tep/1", f"/api/trochuyen/tin/{tin}/tep/-1", f"/api/trochuyen/tin/{khac}/tep/0",
                  f"/api/trochuyen/tin/{maso.tao()}/tep/0"):
            self.assertEqual(c.get(u).status_code, 404, u)
        ngoai = self.g / "ngoai.csv"
        ngoai.write_bytes(b"BI-MAT")
        t2, _, d2 = self.tin_ai({})
        if not lien_ket(ngoai, d2 / "lk.csv"):
            self.skipTest("máy không tạo được liên kết mềm")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            t3 = trochuyen._ghi_tin(cn, _, "ai", "ok", phu={"luot_goc": d2.name}, tep=[{"ten": "lk.csv", "co": 6, "bam": "0"}])
        finally:
            cn.close()
        r = c.get(f"/api/trochuyen/tin/{t3['id']}/tep/0")
        self.assertEqual(r.status_code, 404)
        self.assertNotIn(b"BI-MAT", r.content)

    def test_pd83_ten_tep_la(self):
        from maychu.web import api
        dau = api.ten_tai_ve('bao "cao"\r\n\\x\x01.csv')
        self.assertTrue(dau.startswith("attachment; filename*=UTF-8''"))
        for k in ("\r", "\n", '"', "\\", "\x01", " "):
            self.assertNotIn(k, dau.split("''", 1)[1])
        tin, ht, d = self.tin_ai({"báo cáo tháng.csv": b"x"})
        r = self.khach().get(f"/api/trochuyen/tin/{tin}/tep/0")
        self.assertEqual(r.headers["content-disposition"],
                         "attachment; filename*=UTF-8''b%C3%A1o%20c%C3%A1o%20th%C3%A1ng.csv")

    def test_pd83_tep_da_don(self):
        tin, ht, d = self.tin_ai({"a.csv": b"x", "b.csv": b"y"})
        (d / "a.csv").unlink()
        c = self.khach()
        r = c.get(f"/api/trochuyen/tin/{tin}/tep/0")
        self.assertEqual((r.status_code, r.json()["detail"]), (404, {"ma": "da_don", "chu": R10}))
        self.assertEqual([t["con"] for t in self.tin(ht)[0]["tep"]], [False, True])        # R10 ở chip
        shutil.rmtree(d)
        self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/tep/1").json()["detail"]["ma"], "da_don")

    def test_pd83_f04(self):
        """T8 (CDA SOAT-P19-MAYCHU Đ3): A36 ghi `trochuyen` / `tai_ve` (không dùng `tai_tep` – đã là "tải lên" của A04);
        tên tệp do AI đặt đi qua `che`."""
        gia = "sk-ant-" + "oat01-" + "Cd" * 12
        tin, ht, d = self.tin_ai({"a.csv": b"x", f"k_{gia}.csv": b"y"})
        c = self.khach()
        c.get(f"/api/trochuyen/tin/{tin}/tep/0")
        c.get(f"/api/trochuyen/tin/{tin}/tep/1")
        f = self.f04("tai_ve")
        self.assertEqual(f[0], ("trochuyen", "dat", f"a.csv@{ht}"))
        self.assertEqual(len(f), 2)
        self.assertNotIn(gia, f[1][2])
        self.assertTrue(f[1][2].endswith(f"@{ht}"))
        self.assertEqual(self.f04("tai_tep"), [])

    def test_pd83_resolve_moi_lan(self):
        tin, ht, d = self.tin_ai({"trang.html": b"<p>x</p>", "con/a.html": b"<p>y</p>"})
        c = self.khach()
        self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/xem/0").status_code, 200)
        ngoai = self.g / "ngoai"
        ngoai.mkdir()
        (ngoai / "trang.html").write_bytes(b"BI-MAT")
        (ngoai / "a.html").write_bytes(b"BI-MAT")
        (d / "trang.html").unlink()
        if not lien_ket(ngoai / "trang.html", d / "trang.html"):
            self.skipTest("máy không tạo được liên kết mềm")
        shutil.rmtree(d / "con")
        lien_ket(ngoai, d / "con", True)
        for u in ("tep/0", "xem/0", "tep/1", "xem/1"):
            r = c.get(f"/api/trochuyen/tin/{tin}/{u}")
            self.assertEqual(r.status_code, 404, u)
            self.assertNotIn(b"BI-MAT", r.content)


class KiemPD84MayChu(NenApi):
    def test_pd84_dau_phan_hoi_5_3(self):
        """(m) – đầu phản hồi A37 đo trên phản hồi thật (TestClient đi qua lớp giữa `dau_bao_ve`)."""
        tin, ht, d = self.tin_ai({"trang.html": b"<p>x</p>", "hinh.svg": b"<svg><script>x</script></svg>",
                                  "trang2.htm": b"<p>y</p>"})
        c = self.khach()
        for so in (0, 2):
            r = c.get(f"/api/trochuyen/tin/{tin}/xem/{so}")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers["content-type"], "text/html; charset=utf-8")
            self.assertEqual(r.headers["content-security-policy"], CSP_53)
            self.assertEqual(r.headers["x-frame-options"], "SAMEORIGIN")
            self.assertEqual(r.headers["x-content-type-options"], "nosniff")
            self.assertEqual(r.headers["cache-control"], "no-store")
            self.assertEqual(r.headers["referrer-policy"], "no-referrer")
        r = c.get(f"/api/trochuyen/tin/{tin}/xem/1")                                         # (n) K3 – .svg
        self.assertEqual(r.headers["content-type"], "image/svg+xml")
        self.assertEqual(r.headers["content-security-policy"], CSP_K3)
        self.assertNotIn("allow-scripts", r.headers["content-security-policy"])
        self.assertEqual((r.headers["x-content-type-options"], r.headers["cache-control"]), ("nosniff", "no-store"))
        g = c.get("/suckhoe")                                                                 # đường khác giữ đầu chung
        self.assertEqual(g.headers["x-frame-options"], "DENY")
        self.assertIn("frame-ancestors 'none'", g.headers["content-security-policy"])
        self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/tep/0").headers["x-frame-options"], "DENY")

    def test_pd84_chi_html(self):
        tin, ht, d = self.tin_ai({"a.py": b"x", "b.sh": b"x", "c.js": b"x", "d.xhtml": b"x", "e.csv": b"x"})
        c = self.khach()
        for so in range(5):
            self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/xem/{so}").status_code, 404, so)
            self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/tep/{so}").status_code, 200, so)   # vẫn tải về được

    def test_pd84_tran_5mb(self):
        nam = 5 * 1024 * 1024
        tin, ht, d = self.tin_ai({"a.html": b"x" * nam, "b.html": b"x" * (nam + 1)})
        c = self.khach()
        t0 = time.monotonic()
        self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/xem/0").status_code, 200)
        print(f"\n[PD84 bằng chứng] A37 5 MB: {time.monotonic() - t0:.3f} giây (TestClient, máy làm mã)")
        r = c.get(f"/api/trochuyen/tin/{tin}/xem/1")
        self.assertEqual(r.status_code, 413)
        self.assertEqual(r.json()["detail"], {"ma": "qua_lon", "chu": "Trang web · 5 MB · lớn hơn 5 MB, chỉ tải về"})
        self.assertEqual(c.get(f"/api/trochuyen/tin/{tin}/tep/1").status_code, 200)
        self.assertEqual([t["qua_lon"] for t in self.tin(ht)[0]["tep"]], [False, True])

    def test_pd84_f04_xem(self):
        tin, ht, d = self.tin_ai({"a.html": b"<p>x</p>"})
        c = self.khach()
        c.get(f"/api/trochuyen/tin/{tin}/xem/0")
        c.get(f"/api/trochuyen/tin/{tin}/xem/0")
        self.assertEqual(self.f04("xem_tep"), [("trochuyen", "dat", f"a.html@{ht}")] * 2)

    def test_pd84_khong_xem_cuoc_khac(self):
        """(p) S3 QA – phần máy chủ: tin của cuộc người khác → 404."""
        khac, _, _ = self.tin_ai({"a.html": b"<p>x</p>"}, ng=maso.tao())
        self.assertEqual(self.khach().get(f"/api/trochuyen/tin/{khac}/xem/0").status_code, 404)


# ---------------- PD86 (lời dặn) ----------------
class KiemPD86LoiDan(NenP19):
    def test_pd86_loidan_hai_cau(self):
        """CDA SOAT-P19-MAYCHU Đ1: 01 quyết định `ghi_tep` (tính 01 lần ở `_goi_claude_ld`) cho cả cờ và câu dặn – R07 + R08
        nối CUỐI phần cố định chỉ khi lượt có Write / Edit; `loidan.ghep` / `nap_rieng` như HEAD (0 R07, R08)."""
        for loai in ("trochuyen", "dexuat"):
            self.assertNotIn(R07, loidan.ghep(loai, None, self.dl)["codinh"])
            self.assertEqual(loidan.nap_rieng(loai, self.dl), "")
        dem = []
        that = congai.ghi_tep_bat
        with mock.patch.object(congai, "ghi_tep_bat", side_effect=lambda *a: dem.append(1) or that(*a)):
            for _ in range(2):
                congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=maso.tao())
                self.assertIn("Write", co(self.lenh[-1], "--tools").split(","))
        self.assertEqual(len(dem), 2)                                                         # 01 lần / lượt
        self.assertEqual(self.tep[-1][1], self.tep[-2][1])                                    # giống từng byte (PD10)
        self.assertTrue(self.tep[-1][1].endswith("\n\n" + R07 + "\n" + R08), self.tep[-1][1][-300:])
        self.assertTrue(self.tep[-1][1].startswith("# Bộ quy tắc chung"))
        nangcli.ghi_trangthai({}, self.dl)                                                    # PD99 chưa đạt: không câu
        congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=maso.tao())
        self.assertNotIn(R07, self.tep[-1][1])
        self.assertNotIn("Write", co(self.lenh[-1], "--tools").split(","))

    def test_pd86_dan_theo_ghitep(self):
        """Đ1: lượt Codex và lượt Claude không có thư mục lượt → phần cố định 0 R07 / R08 (dù bản Claude đã đạt bộ thử)."""
        congai.goi("tỷ giá MYR", loai_viec="trochuyen")                                       # Claude không thư mục lượt
        self.assertNotIn(R07, self.tep[-1][1])
        self.assertNotIn(R08, self.tep[-1][1])
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cn.execute("UPDATE nguon_ai SET trangthai = 'ngung' WHERE id = ?", (self.c1,))
        finally:
            cn.close()
        self.nguon("goi_chatgpt_01", "goi", 2, "openai")
        congai.goi("Tạo tệp", loai_viec="trochuyen", ma_luot=maso.tao())                     # Codex
        self.assertIn("exec", self.lenh[-1])
        self.assertIn("Bộ quy tắc chung", self.vao[-1])
        self.assertNotIn(R07, self.vao[-1])
        self.assertNotIn(R08, self.vao[-1])


# ---------------- CDA SOAT-P19-MAYCHU Đ2, N1 ----------------
class KiemSoatP19(NenP19):
    def test_d2_mohinh_goc_opus(self):
        """Đ2: lượt gốc ghim `opus` → lượt chạy tiếp `--model opus` (tệp máy chủ `_duyet/<lượt gốc>/mohinh.txt`, 600, không
        vào `phu`)."""
        self.assertIsNotNone(dm.dong_cua(self.c1, "opus", self.dl))
        self.kich.append(self.hoan())
        kq, lt = self.mo_luot(mohinh_id="goi_claude|opus")
        self.assertEqual(co(self.lenh[-1], "--model"), "opus")
        tl = lt.ket_qua["tra_loi"]
        tep = self.dl / "tam_luot" / "_duyet" / lt.id / "mohinh.txt"
        self.assertEqual(tep.read_text(encoding="utf-8"), "opus")
        if os.name != "nt":
            self.assertEqual(tep.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("opus", json.dumps(tl["phu"]))
        n = len(self.lenh)
        self.kich.append(self.xong())
        self.duyet(tl["id"])
        self.assertEqual(len(self.lenh) - n, 1)
        self.assertEqual((co(self.lenh[n], "--model"), co(self.lenh[n], "--resume")), ("opus", "phien-01"))
        self.assertEqual(self.tin(kq["hoithoai_id"])[-1]["vai"], "ai")

    def test_d2_het_hanmuc_bo_model(self):
        """Đ2 + QĐ183: mô hình của lượt gốc hết hạn mức → chạy lại CÙNG nguồn, CÙNG phiên, KHÔNG `--model`; 0 nguồn khác."""
        c2 = self.nguon("goi_claude_02", "goi", 2, "anthropic")
        dm.danh_sach()
        self.kich.append(self.hoan())
        kq, lt = self.mo_luot(mohinh_id="goi_claude|opus")
        tl = lt.ket_qua["tra_loi"]
        n = len(self.lenh)
        het = {"type": "rate_limit_event", "rate_limit_info": {"status": "rejected", "rateLimitType": "seven_day_opus",
                                                               "resetsAt": time.time() + 3600}}
        self.kich.append(lambda lenh, tm: [het, {"type": "result", "subtype": "error_during_execution", "is_error": True,
                                                 "result": "usage limit", "usage": U}])
        self.kich.append(self.xong())
        goi_thu = []
        that = congai._thu
        with mock.patch.object(congai, "_thu", side_effect=lambda d, *a, **k: goi_thu.append(d["id"]) or that(d, *a, **k)):
            self.duyet(tl["id"])
        self.assertEqual(len(self.lenh) - n, 2)
        self.assertEqual(co(self.lenh[n], "--model"), "opus")
        self.assertNotIn("--model", self.lenh[n + 1])
        self.assertEqual([co(x, "--resume") for x in self.lenh[n:]], ["phien-01", "phien-01"])
        self.assertEqual(goi_thu, [self.c1, self.c1])                                         # cùng nguồn, không sang c2
        self.assertNotIn(c2, goi_thu)
        self.assertEqual(self.tin(kq["hoithoai_id"])[-1]["vai"], "ai")

    def test_n1_bam_dung_luc_gui_tin(self):
        """N1 (CDA ghi nhận, CTO làm): bấm Cho phép đúng lúc cuộc vừa có lượt khác (`mo_g02` thấy lượt đang chạy) → ghi thêm
        01 tin kết quả 'bo_qua' cùng `dau` (R8), xóa tệp dấu, 0 F04 'duyet', 0 lượt chạy tiếp; trả 409."""
        ht, tl, goc = self.xin()
        n = len(self.lenh)
        with mock.patch.object(luot, "mo_g02", return_value="LUOTKHAC"):
            with self.assertRaises(trochuyen.LoiDuyet) as cm:
                trochuyen.duyet(tl["id"], self.ng, True, self.dl)
        self.assertEqual((cm.exception.http, cm.exception.ma), (409, "dang_tra_loi"))
        ket = [t["phu"]["kq"] for t in self.tin(ht) if (t["phu"] or {}).get("loai") == "ket_duyet"]
        self.assertEqual(ket, ["cho_phep", "bo_qua"])                                         # tin sau cùng = bỏ qua
        dd = self.dl / "tam_luot" / "_duyet" / goc
        self.assertFalse((dd / "toolu_01").exists())
        self.assertIsNone(loidan.doc_dang_cho(dd))
        self.assertEqual(loidan.doc_da_cho(dd), [])
        self.assertEqual(self.f04("duyet"), [])
        self.assertEqual(len(self.lenh), n)
        self.assertEqual(len(self.g02()), 1)


if __name__ == "__main__":
    unittest.main()
