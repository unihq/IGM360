"""Bài kiểm 0.11.0 P13 T3-04 [DL] (QĐ725 (3); CDA PTD-23 mục 3 chốt chặn (3), mục 10 (6); CTO A4).

- Tệp gốc `<thư mục lượt>/_lichsu/hoithoai.md`: quyền 600, nguyên văn ĐỦ mọi lượt trước câu hỏi, đánh số lượt (N12 dòng
  đầu, N13 nhãn lượt); chỉ tin của chính cuộc; cờ `lichsu.NEN_BAT` TẮT → không ghi tệp. Ghi lỗi → lượt đó không nén.
- Câu dặn ĐẦU khối lịch sử khi đã có bản tóm: Claude N16 (mở tệp bằng Read), Codex app-server N17 (gọi công cụ
  igm360_doc_lichsu); Codex exec / khóa API / chưa tóm → không câu dặn.
- Chặn ghi `_lichsu/`: móc `moc_duyet` (vùng cấm → `deny` R05, không hộp duyệt), luật `deny` `Edit(<lượt>/_lichsu/**)` +
  `Edit(<lượt>/_kynang/**)` trong `_caidat_claude` khi lượt được ghi tệp; `Read` giữ; `_tep_trong` bỏ `_lichsu/`.
- Dọn cùng thư mục lượt sau 03 ngày (`loidan.don_tam_luot`).
Chữ N12, N13, N16, N17: CDO Danhsach_Chu_Tam_0110 mục 1i-2 cột A, chép nguyên văn – TẠM P13-CHU (QĐ648).
Cả 02 trạng thái cờ (mock.patch). CLI giả (`_goi_claude`), 0 lượt AI thật, 0 mạng, 0 ghi `/dulieu`.
"""
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, ban_tom, goi_mau, hai_trang_thai
from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, lichsu, loidan, moc_duyet, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

TEP = "_lichsu/hoithoai.md"
N12 = "Nguyên văn cuộc trò chuyện – lượt 1–{cuoi}. Tệp chỉ để đọc."
N13 = "Lượt {so}"
N16 = ("Lượt 1–{n} đã tóm ở bản tóm bên dưới. Nguyên văn đủ mọi lượt ở tệp {tep} trong thư mục làm việc. Câu hỏi cần chi"
       " tiết không có trong bản tóm (số liệu, câu chữ đã thống nhất, tên tệp, mã) thì mở tệp bằng công cụ Read, đọc đúng"
       " lượt cần – không đoán.")
N17 = ("Lượt 1–{n} đã tóm ở bản tóm bên dưới. Câu hỏi cần chi tiết không có trong bản tóm (số liệu, câu chữ đã thống nhất,"
       " tên tệp, mã) thì gọi công cụ igm360_doc_lichsu để đọc nguyên văn đúng lượt cần – không đoán.")
R05 = ("IGM360 không cho phép thao tác này: ngoài thư mục của lượt hoặc vùng cấm; người dùng cũng không duyệt được. Hãy làm"
       " cách khác hoặc báo người dùng.")


def mong_tep(tin: list) -> str:
    """Khuôn tệp gốc: N12, dòng trống, mỗi lượt N13 rồi các dòng "Người dùng: …" / "Trợ lý: …" (VAI_CHU) cách 01 dòng trống."""
    nhom: dict[int, list] = {}
    for t in tin:
        nhom.setdefault(t["luot"], []).append(f"{trochuyen.VAI_CHU[t['vai']]}: {t['noidung']}")
    khoi = [N13.format(so=so) + "\n" + "\n\n".join(d) for so, d in nhom.items()]
    return N12.format(cuoi=tin[-1]["luot"]) + "\n\n" + "\n\n".join(khoi) + "\n"


def chay_moc(dau: Path, luot_dir: Path, v: dict) -> dict | None:
    r = subprocess.run([sys.executable, "-I", str(congai.MOC_DUYET), str(dau), str(luot_dir)],
                       input=json.dumps(v).encode("utf-8"), capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None


class KiemChu(unittest.TestCase):
    def test_chu_tam_n12_n17(self):
        self.assertEqual(lichsu.TEP_LICHSU, TEP)
        self.assertEqual((lichsu.CHU["N12"], lichsu.CHU["N13"], lichsu.CHU["N16"], lichsu.CHU["N17"]), (N12, N13, N16, N17))

    def test_cau_dan_dau_khoi(self):
        """Đã có bản tóm: N16 (Claude) / N17 (Codex có công cụ) đứng ĐẦU khối, trước N14; không công cụ → không câu dặn."""
        g = goi_mau(60, dai=300, tomtat=ban_tom(), den_luot=40)
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                cl = lichsu.dung_lichsu(g, "goi_claude", {"cua_so": 1_000_000}, True)
                cx = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 258_400}, True)
                ex = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 258_400}, False)
                kh = lichsu.dung_lichsu(g, "khoa_anthropic", {"cua_so": 1_000_000}, False)
                dau = "\n\nBản tóm lượt 1–40 của cuộc này:\n" + ban_tom()
                if bat:
                    self.assertTrue(cl["chu"].startswith(N16.format(n=40, tep=TEP) + dau), cl["chu"][:400])
                    self.assertTrue(cx["chu"].startswith(N17.format(n=40) + dau), cx["chu"][:400])
                    self.assertEqual((cl["tom_den_luot"], cx["tom_den_luot"]), (40, 40))
                for kq in ((ex, kh) if bat else (cl, cx, ex, kh)):
                    self.assertNotIn("đã tóm ở bản tóm", kq["chu"])
                    self.assertNotIn(ban_tom(), kq["chu"])
                    self.assertEqual(kq["tom_den_luot"], 0)
                chua = lichsu.dung_lichsu(goi_mau(8, dai=300), "goi_claude", {"cua_so": 1_000_000}, True)   # chưa tóm
                self.assertNotIn("đã tóm ở bản tóm", chua["chu"])


class KiemTepGoc(NenP13):
    def setUp(self):
        super().setUp()
        self.nguon_claude(1)
        dm.danh_sach()
        self.luot_tm = []

    def goi_claude(self, taikhoan, cau, mohinh, cli=None):
        if not self.la_cau_tom(cau):
            self.luot_tm.append(congai._THUMUC_LUOT.get())
        return super().goi_claude(taikhoan, cau, mohinh, cli)

    def gui(self, ht, hoi="Câu hỏi mới"):
        with self.cli_gia():
            kq = trochuyen.gui(ht, self.ng, hoi, self.dl)
        self.cho_nen()
        self.assertEqual(kq["tra_loi"]["noidung"], "ok")
        return Path(self.luot_tm[-1])

    def test_tep_du_moi_luot_600(self):
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                ht, tin = self.cuoc(8, dai=300)
                tm = self.gui(ht)
                p = tm / "_lichsu" / "hoithoai.md"
                if not bat:
                    self.assertFalse(p.exists())                                   # cờ TẮT: không tệp gốc
                    continue
                self.assertEqual(p.read_text(encoding="utf-8"), mong_tep(tin))     # nguyên văn, đủ 08 lượt, đánh số
                self.assertNotIn("Câu hỏi mới", p.read_text(encoding="utf-8"))   # câu đang hỏi nằm ở câu gửi
                if os.name != "nt":
                    self.assertEqual(p.stat().st_mode & 0o777, 0o600)
                    self.assertEqual(p.parent.stat().st_mode & 0o777, 0o700)
                tm = self.gui(ht, "Câu hỏi 02")                                   # lượt sau: tệp mới có cả lượt 09
                cn = ketnoi.mo("Bot", self.dl)
                try:
                    tin2 = lichsu.doc_goi(cn, ht)["tin"][:-2]                     # bỏ tin hỏi 02 + trả lời 02
                finally:
                    cn.close()
                self.assertEqual((tm / TEP).read_text(encoding="utf-8"), mong_tep(tin2))
                self.assertEqual(tin2[-1]["luot"], 9)

    def test_cuoc_tat_nen_khong_ghi(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, _ = self.cuoc(8, dai=300, tuychon={"nen": False})
            self.assertFalse((self.gui(ht) / TEP).exists())

    def test_cau_claude_co_cau_dan(self):
        """60 lượt: cờ BẬT → tóm đồng bộ trước lượt, câu gửi Claude mở đầu bằng N16 + N14 + bản tóm; tệp gốc có ĐỦ 60 lượt
        (cả phần đã tóm) ở đúng thư mục Claude chạy. Cờ TẮT → không câu dặn, không tệp."""
        for bat in hai_trang_thai():
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat):
                self.cau_claude.clear()
                ht, tin = self.cuoc(60)
                tm = self.gui(ht)
                cau = [c for c in self.cau_claude if not self.la_cau_tom(c)][-1]
                if bat:
                    self.assertTrue(cau.startswith(N16.format(n=54, tep=TEP) + "\n\nBản tóm lượt 1–54 của cuộc này:\n"
                                                   + ban_tom()), cau[:300])
                    self.assertEqual((tm / TEP).read_text(encoding="utf-8"), mong_tep(tin))
                else:
                    self.assertNotIn("đã tóm ở bản tóm", cau)
                    self.assertFalse((tm / TEP).exists())

    def test_khong_ghi_tin_cuoc_khac(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, tin = self.cuoc(4, dai=300)
            ht2, _ = self.cuoc(3, dai=300)
            cn = ketnoi.mo("Bot", self.dl)
            try:
                trochuyen._ghi_tin(cn, ht2, "nguoi", "‹cuoc-khac› chỉ thuộc cuộc thứ 02")
            finally:
                cn.close()
            chu = (self.gui(ht) / TEP).read_text(encoding="utf-8")
            self.assertNotIn("cuoc-khac", chu)
            self.assertEqual(chu, mong_tep(tin))

    def test_ghi_loi_khong_nen(self):
        """Không ghi được tệp gốc → lượt đó không nén (không câu dặn mở tệp không có, không tóm), lượt vẫn trả lời."""
        with mock.patch.object(lichsu, "NEN_BAT", True), \
                mock.patch.object(lichsu, "ghi_tep_goc", side_effect=OSError("đầy ổ")):
            ht, tin = self.cuoc(60)
            self.gui(ht)
            cau = [c for c in self.cau_claude if not self.la_cau_tom(c)][-1]
            self.assertNotIn("đã tóm ở bản tóm", cau)
            self.assertNotIn(ban_tom(), cau)
            self.assertEqual(self.cau_tom, [])

    def test_don_sau_03_ngay(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            ht, _ = self.cuoc(4, dai=300)
            tm = self.gui(ht)
            self.assertTrue((tm / TEP).is_file())
            loidan.don_tam_luot(self.dl, time.time() + 3600)
            self.assertTrue((tm / TEP).is_file())                                  # chưa quá 03 ngày
            loidan.don_tam_luot(self.dl, time.time() + 3 * 86400 + 3600)
            self.assertFalse(tm.exists())                                          # đi cùng thư mục lượt


class KiemChanGhi(NenP13):
    def setUp(self):
        super().setUp()
        self.luot_dir = loidan.tao_thumuc(loidan.thumuc_luot("LUOTLS", self.dl))
        self.dau = loidan.tao_thumuc(loidan.thumuc_duyet("LUOTLS", self.dl))
        lichsu.ghi_tep_goc(self.luot_dir, goi_mau(2, dai=100))

    def test_vung_cam_lichsu(self):
        l = str(self.luot_dir)
        for d in (str(self.luot_dir / TEP), TEP, "_lichsu", "_lichsu/khac.md", "_lichsu\\hoithoai.md", "_kynang/a.md"):
            self.assertTrue(moc_duyet.vung_cam(d, l, l), d)
        self.assertFalse(moc_duyet.vung_cam("bao_cao.csv", l, l))
        self.assertFalse(moc_duyet.vung_cam("_lichsu_khac/a.csv", l, l))           # chỉ đúng thư mục `_lichsu`

    def test_vung_rieng_tach_ca_hai_dau(self):
        """Lỗi GitHub run 46358014597 (Linux): "_lichsu" + xuyệt ngược + "hoithoai.md" là 01 tên tệp ở gốc thư mục lượt (xuyệt
        ngược không phải dấu thư mục trên Linux) nên lọt chặn ghi. Thành phần đầu (tách theo CẢ 02 dấu, như kiểm `..`) là
        `_lichsu` / `_kynang` → vùng riêng ở mọi hệ điều hành; tên chỉ bắt đầu bằng chữ đó thì không."""
        for r in (r"_lichsu\hoithoai.md", "_lichsu/hoithoai.md", "_lichsu", r"_kynang\a.md", "_kynang/a.md", r"_lichsu\x/y.md"):
            self.assertTrue(moc_duyet.vung_rieng(r), r)
        for r in (r"_lichsu_khac\a.md", "bao_cao.csv", "a/_lichsu/b.md", "_kynangx/a.md", ""):
            self.assertFalse(moc_duyet.vung_rieng(r), r)

    def test_moc_that_deny_r05_khong_hop_duyet(self):
        for i, (ten, duong) in enumerate((("Write", str(self.luot_dir / TEP)), ("Edit", str(self.luot_dir / TEP)),
                                          ("Write", TEP), ("Write", str(self.luot_dir / "_lichsu" / "moi.md")))):
            v = {"tool_name": ten, "tool_use_id": f"toolu_ls{i}", "cwd": str(self.luot_dir), "hook_event_name": "PreToolUse",
                 "tool_input": {"file_path": duong, "content": "sửa lịch sử"}}
            r = chay_moc(self.dau, self.luot_dir, v)
            self.assertEqual((r["permissionDecision"], r.get("permissionDecisionReason")), ("deny", R05), v)
        self.assertIsNone(loidan.doc_dang_cho(self.dau))                           # 0 hộp duyệt (không `.dang_cho`)
        self.assertEqual((self.luot_dir / TEP).read_text(encoding="utf-8"), lichsu.noi_dung_tep(goi_mau(2, dai=100)))

    def test_caidat_deny_edit(self):
        cd = json.loads(Path(congai._caidat_claude(self.luot_dir, ghi_tep=True)).read_text(encoding="utf-8"))
        cam = cd["permissions"]["deny"]
        for ten in ("_lichsu", "_kynang"):
            dung = [x for x in cam if x.endswith(f"/LUOTLS/{ten}/**)")]
            self.assertEqual(len(dung), 1, (ten, cam))
            self.assertTrue(dung[0].startswith("Edit(//"), dung)                   # chỉ chặn ghi – Read giữ
        self.assertFalse(any("_lichsu" in x and x.startswith("Read(") for x in cam))
        cd = json.loads(Path(congai._caidat_claude(self.luot_dir)).read_text(encoding="utf-8"))
        self.assertFalse(any("_lichsu" in x for x in cd["permissions"]["deny"]))  # lượt không ghi tệp: không cần

    def test_tep_trong_bo_lichsu(self):
        (self.luot_dir / "bao_cao.csv").write_text("a", encoding="utf-8")
        for rel in (TEP, "_lichsu\\hoithoai.md", "./_lichsu/hoithoai.md", "_lichsu"):
            self.assertIsNone(trochuyen._tep_trong(self.luot_dir, rel), rel)
        self.assertEqual(trochuyen._tep_trong(self.luot_dir, "bao_cao.csv"), (self.luot_dir / "bao_cao.csv").resolve())


if __name__ == "__main__":
    unittest.main()
