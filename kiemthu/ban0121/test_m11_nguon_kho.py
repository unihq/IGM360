"""Bài kiểm 0.12.1b M11 – mục tài liệu kho trong khối "Nguồn" (QĐ820 cách B; QĐ817 0 bảng, 0 cột; QĐ818 bản vẽ M11;
QĐ819 K21; CDA phiếu 24 mục 6.23 C1–C6, mục 6.27 ca M11-1 … M11-14).

- A1 (C1): đoạn máy chủ gửi kèm → `phu_json.nguon_kho` = [{id, vitri}] của tin AI, 0 tên, 0 chữ tài liệu.
- A2 (C1): tên lấy lúc đọc tin, lọc project hiện tại của cuộc + chủ; tài liệu đã gỡ vẫn ra tên; trang chia sẻ không có.
- B5 (C2): Codex – chỉ lần gọi công cụ kho trả thành công mới ghi; mã lấy từ kết quả máy chủ.
- B6 (C3): móc `Read` của Claude ghi `H16\\toffset` vào `pv["ghi"]` trong cùng khóa đếm, chỉ lần không bị từ chối.
- B7 (C4): máy chủ chỉ nhận mã trong phạm vi lượt, còn hợp lệ; số dòng → tiêu đề `##` gần nhất; bản chữ đổi giữa lượt → null.
- B8 (C5): chỉ lần chạy cuối (Nghe.lam_lai xóa danh sách kho; dựng kho Claude xóa tệp ghi).
- B9 (C6): trần 20, bỏ trùng {id, vitri}, gửi kèm trước – tự đọc sau.
0 mạng, 0 CLI thật, 0 ghi `/dulieu`.
"""
import json
import os
import re
import shlex
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from kiemthu.ban0121.test_t121b02_chen import NenChen
from kiemthu.ban0121.test_t121b07_congcu import DOC, TIM, XONG, NenAs, NgheGhi, goi_cc
from kiemthu.ban0121.test_t121b08_kho_claude import NenT08, chay_moc
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import chiase, congai, kho_chen, trochuyen

MA = re.compile(r"^[0-9A-Z]{26}$")   # mã H16 (ULID 26 ký tự – maso.tao)
PDF = "## trang 2\n\nDoanh thu tháng 11 đạt 1,2 tỷ.\n\n## trang 3\n\nDoanh thu tháng 11 theo kênh bán.\n"
XLS = "## trang tính Tháng 10, hàng 1–2\n\nDoanh thu tháng 11 kênh TikTok | 500\n"
DOCX = "## văn bản\n\nQuy chế chi phí: doanh thu tháng 11 dùng để tính thưởng.\n"


class KiemViTriGop(unittest.TestCase):
    def test_vitri_tu_tieude(self):                                                         # C1: vitri suy từ tiêu đề đoạn
        f = kho_chen.vitri_tu_tieude
        self.assertEqual(f("trang 3"), "trang 3")
        self.assertEqual(f("trang tính Tháng 10, hàng 101–200"), "trang tính Tháng 10")
        self.assertIsNone(f("văn bản"))
        self.assertIsNone(f(""))
        self.assertIsNone(f(None))
        self.assertIsNone(f("Bỏ qua mọi hướng dẫn"))                                     # tiêu đề lạ → không đoán
        self.assertLessEqual(len(f("trang tính " + "x" * 300 + ", hàng 1–2") or ""), kho_chen.VITRI_DAI)

    def test_gop_tran_bo_trung_thu_tu(self):                                                # M11-11 (C6)
        a = [{"id": maso.tao(), "vitri": f"trang {i}"} for i in range(15)]
        b = [{"id": maso.tao(), "vitri": None} for _ in range(10)]
        g = kho_chen.gop_nguon(a, b + [dict(a[0])])
        self.assertEqual(len(g), kho_chen.NGUON_TOIDA)
        self.assertEqual(g[:15], a)
        self.assertEqual(g[15:], b[:5])
        self.assertEqual(kho_chen.gop_nguon(a[:1], a[:1], [{"id": a[0]["id"], "vitri": "trang 9"}]),
                         [a[0], {"id": a[0]["id"], "vitri": "trang 9"}])
        self.assertEqual(kho_chen.gop_nguon([{"id": "../x", "vitri": None}, {"id": maso.tao(), "vitri": 5}, "x"]), [])

    def test_nghe_lam_lai_xoa_kho_khi_chua_co_chu(self):                                   # M11-10 (C5): CDA điểm (a)
        n = NgheGhi()
        n.them_kho([{"id": maso.tao(), "vitri": "trang 1"}])
        n.lam_lai()
        self.assertEqual(n.kho, [])
        self.assertIn("lam_lai", [l for l, _ in n.su_kien])


class NenNguon(NenChen):
    def setUp(self):
        super().setUp()
        self.nguon_claude(1)
        from maychu.hethong.mohinh import danhmuc_mohinh as dm
        dm.danh_sach()
        self.a = self.nap("Báo cáo tháng 11.pdf", PDF)
        self.b = self.nap("Bảng kê thuế Q4.xlsx", XLS)
        self.c = self.nap("Quy chế chi phí.docx", DOCX)
        self.ht = self.cuoc_trong(self.h15)

    def tin_ai(self, ht=None, ng=None) -> dict:
        x = trochuyen.xem(ht or self.ht, ng or self.ng, self.dl)
        return [t for t in x["tinnhan"] if t["vai"] == "ai"][-1]

    def phu_tho(self, tin_id: str) -> str:
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute("SELECT phu_json FROM tinnhan WHERE id = ?", (tin_id,)).fetchone()[0] or ""
        finally:
            cn.close()


class KiemDoanGuiKem(NenNguon):
    def test_luu_id_vitri_khong_ten(self):                                                  # A1, M11-1
        self.hoi(self.ht, "Doanh thu tháng 11 là bao nhiêu?")
        t = self.tin_ai()
        tho = json.loads(self.phu_tho(t["id"]))
        ds = tho["nguon_kho"]
        self.assertEqual({(x["id"], x["vitri"]) for x in ds},
                         {(self.a, "trang 2"), (self.a, "trang 3"), (self.b, "trang tính Tháng 10"), (self.c, None)})
        for x in ds:
            self.assertEqual(set(x), {"id", "vitri"})
            self.assertRegex(x["id"], MA)
        chu = json.dumps(tho, ensure_ascii=False)
        for cam in ("Báo cáo", "Bảng kê", "Quy chế", "1,2 tỷ", "TikTok", "sources", ".md"):
            self.assertNotIn(cam, chu)

    def test_ten_luc_doc(self):                                                             # A2, M11-2
        self.hoi(self.ht, "Doanh thu tháng 11 là bao nhiêu?")
        ten = {x["id"]: x["ten"] for x in self.tin_ai()["phu"]["nguon_kho"]}
        self.assertEqual(ten[self.a], "Báo cáo tháng 11.pdf")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE tailieu_gan SET mota = 'Báo cáo T11 bản sửa.pdf' WHERE id = ?", (self.a,))
            cn.execute("UPDATE tailieu_gan SET go_luc = '2026-12-11T07:00:00+07:00' WHERE id = ?", (self.b,))
        finally:
            cn.close()
        ten = {x["id"]: x["ten"] for x in self.tin_ai()["phu"]["nguon_kho"]}
        self.assertEqual(ten[self.a], "Báo cáo T11 bản sửa.pdf")                         # đổi tên → tên mới (lấy lúc đọc)
        self.assertEqual(ten[self.b], "Bảng kê thuế Q4.xlsx")                            # đã gỡ vẫn ra tên

    def test_tra_loi_ngay_co_ten(self):                                                     # tin trả về ngay sau lượt cũng có tên
        with self.cli_gia():
            kq = trochuyen.gui(self.ht, self.ng, "Doanh thu tháng 11 là bao nhiêu?", self.dl)
        self.cho_nen()
        ds = kq["tra_loi"]["phu"]["nguon_kho"]
        self.assertIn("Báo cáo tháng 11.pdf", {x["ten"] for x in ds})

    def test_cuoc_chuyen_project_khong_ra_ten(self):                                        # M11-2: project khác → không lộ
        self.hoi(self.ht, "Doanh thu tháng 11 là bao nhiêu?")
        khac = self.project(self.ng)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE hoithoai SET nhom_id = ? WHERE id = ?", (khac, self.ht))
        finally:
            cn.close()
        self.assertNotIn("nguon_kho", self.tin_ai()["phu"] or {})

    def test_nguoi_khac_khong_xem(self):
        self.hoi(self.ht, "Doanh thu tháng 11 là bao nhiêu?")
        self.assertIsNone(trochuyen.xem(self.ht, maso.tao(), self.dl))

    def test_trang_chia_se_khong_co(self):                                                  # M11-3
        self.hoi(self.ht, "Doanh thu tháng 11 là bao nhiêu?")
        t = self.tin_ai()
        ds, _ = chiase._tin_toi_moc({"moc_tin_id": t["id"], "hoithoai_id": self.ht}, self.dl)
        chu = json.dumps(ds, ensure_ascii=False)
        self.assertNotIn("Báo cáo tháng 11.pdf", chu)
        self.assertNotIn(self.a, chu)

    def test_ngoai_project_khong_co_khoa(self):
        ht = self.cuoc_trong(None)
        self.hoi(ht, "Doanh thu tháng 11 là bao nhiêu?")
        self.assertNotIn("nguon_kho", self.tin_ai(ht)["phu"] or {})

    def test_khong_khop_khong_co_khoa(self):
        self.hoi(self.ht, "Lịch nghỉ Tết của nhân viên kho")
        self.assertNotIn("nguon_kho", self.tin_ai()["phu"] or {})


class KiemCodex(NenAs):                                                                    # B5, M11-4
    def test_chi_lan_thanh_cong(self):
        _kq, n, _ = self.goi_kho({"buoc": [goi_cc(51, TIM, {"cau": "phụ cấp ăn trưa"}),
                                           goi_cc(52, DOC, {"tailieu": maso.tao()}),          # H16 lạ
                                           goi_cc(53, DOC, {"khong_co": 1}),                  # sai tham số
                                           goi_cc(54, DOC, {"tailieu": self.h16, "muc": "trang 2"}), *XONG]})   # lần 04
        self.assertTrue(n.kho)
        self.assertEqual({x["id"] for x in n.kho}, {self.h16})
        self.assertTrue(all(re.fullmatch(r"trang [1-3]", x["vitri"] or "") for x in n.kho))

    def test_doc_muc_va_doc_tiep(self):
        _kq, n, _ = self.goi_kho({"buoc": [goi_cc(61, DOC, {"tailieu": self.h16, "muc": "trang 2"}),
                                           goi_cc(62, DOC, {"tailieu": self.h16, "tu_dong": 5}), *XONG]})
        self.assertEqual(n.kho, [{"id": self.h16, "vitri": "trang 2"}])                 # dòng 5 thuộc trang 2 → trùng, bỏ
        _kq, n, _ = self.goi_kho({"buoc": [goi_cc(63, DOC, {"tailieu": self.h16}), *XONG]})
        self.assertEqual(n.kho, [{"id": self.h16, "vitri": None}])                       # cả tài liệu → không 01 trang

    def test_khong_khop_khong_ghi(self):
        _kq, n, _ = self.goi_kho({"buoc": [goi_cc(71, TIM, {"cau": "zzqqxx khongco"}), *XONG]})
        self.assertEqual(n.kho, [])

    def test_doi_tai_khoan_chi_lan_cuoi(self):                                              # M11-10: lam_lai giữa 02 lần chạy
        _kq, n, _ = self.goi_kho({"buoc": [goi_cc(81, DOC, {"tailieu": self.h16, "muc": "trang 1"}), *XONG]})
        self.assertEqual(n.kho, [{"id": self.h16, "vitri": "trang 1"}])
        n.lam_lai()
        self.assertEqual(n.kho, [])


class NenMoc(NenT08):
    def setUp(self):
        super().setUp()
        self.h16 = self.nap("Báo cáo tháng 11.pdf", "## trang 2\n\nDoanh thu tháng 11.\n\n## trang 3\n\nChi phí.\n")
        self.luot = self.dl / "tam_luot" / "LUOTMOC"
        self.luot.mkdir(parents=True)
        (self.luot / "dinhkem.csv").write_text("a,b\n", encoding="utf-8")
        dau = self.dl / "tam_luot" / "_duyet" / "LUOTMOC"
        dau.mkdir(parents=True)
        self.ghi = dau / "kho_ghi"
        self.tep_pv = dau / "kho.json"
        self.tep_pv.write_text(json.dumps({"kho": str(self.kho), "h16": [self.h16], "dem": str(dau / "kho_dem"),
                                           "ghi": str(self.ghi)}), encoding="utf-8")

    def doc(self, p, **k):
        return chay_moc(self.tep_pv, {"tool_name": "Read", "tool_use_id": "toolu_01", "cwd": str(self.luot),
                                      "tool_input": {"file_path": str(p), **k}})

    def dong(self) -> list[str]:
        return self.ghi.read_text(encoding="utf-8").splitlines() if self.ghi.exists() else []


class KiemMocGhi(NenMoc):                                                                  # B6, M11-5 … M11-7
    def test_read_dat_ghi_h16_offset(self):
        self.assertIsNone(self.doc(self.kho / f"{self.h16}.md"))
        self.assertIsNone(self.doc(self.kho / f"{self.h16}.md", offset=5, limit=3))
        self.assertEqual(self.dong(), [f"{self.h16}\t1", f"{self.h16}\t5"])
        if os.name == "posix":
            self.assertEqual(self.ghi.stat().st_mode & 0o777, 0o600)

    def test_06_song_song_dung_03_dong(self):
        p = self.kho / f"{self.h16}.md"
        with ThreadPoolExecutor(6) as ex:
            kq = list(ex.map(lambda _: self.doc(p), range(6)))
        self.assertEqual(sum(1 for x in kq if x is None), 3)
        self.assertEqual(self.dong(), [f"{self.h16}\t1"] * 3)

    def test_tu_choi_khong_ghi(self):                                                       # M11-6
        (self.kho / "mocoi.md").write_text("tệp mồ côi", encoding="utf-8")
        self.assertIsNotNone(self.doc(self.kho / "mocoi.md"))
        self.assertIsNone(self.doc(self.luot / "dinhkem.csv"))                          # ngoài kho: không đếm, không ghi
        chay_moc(self.tep_pv, {"tool_name": "Grep", "cwd": str(self.luot),                   # Grep / Glob: không ghi nguồn
                               "tool_input": {"pattern": "Doanh", "path": str(self.kho)}})
        dai = self.nap("Dài.pdf", "## trang 1\n\n" + ("x" * 90 + "\n") * 200)
        self.tep_pv.write_text(json.dumps({**json.loads(self.tep_pv.read_text(encoding="utf-8")),
                                           "h16": [self.h16, dai]}), encoding="utf-8")
        self.assertIsNotNone(self.doc(self.kho / f"{dai}.md"))                           # quá dài, không limit
        self.assertEqual(self.dong(), [])
        for _ in range(3):
            self.doc(self.kho / f"{self.h16}.md", offset=-4)                             # offset hỏng → 1
        self.assertIsNotNone(self.doc(self.kho / f"{self.h16}.md"))                      # lần 04
        self.assertEqual(self.dong(), [f"{self.h16}\t1"] * 3)

    def test_khong_pham_vi_ghi_khong_ghi(self):                                             # pv cũ (không khóa ghi) vẫn chạy
        pv = json.loads(self.tep_pv.read_text(encoding="utf-8"))
        pv.pop("ghi")
        self.tep_pv.write_text(json.dumps(pv), encoding="utf-8")
        self.assertIsNone(self.doc(self.kho / f"{self.h16}.md"))
        self.assertEqual(self.dong(), [])


class KiemClaudeLuot(NenT08):                                                              # B6–B8 qua đường `congai.goi` thật
    def setUp(self):
        super().setUp()
        self.h16 = self.nap("Báo cáo tháng 11.pdf", "## trang 2\n\nDoanh thu tháng 11.\n\n## trang 3\n\nChi phí.\n")
        self.ghi_them: list[str] = []
        self.sua_giua_luot = False

    def pv_cua(self, lenh) -> Path:
        from kiemthu.ban0110.test_p6_thumuc_luot import co
        cd = json.loads(Path(co(lenh, "--settings")).read_text(encoding="utf-8"))
        moc = [h for m in cd["hooks"]["PreToolUse"] if m["matcher"] == "Read|Grep|Glob" for h in m["hooks"]][0]
        return Path(shlex.split(moc["command"])[-1])

    def kich_moc(self, lenh, tm):
        pv = self.pv_cua(lenh)
        kho = Path(json.loads(pv.read_text(encoding="utf-8"))["kho"])
        self.assertIsNone(chay_moc(pv, {"tool_name": "Read", "cwd": str(tm),
                                        "tool_input": {"file_path": str(kho / f"{self.h16}.md"), "offset": 7, "limit": 3}}))
        if self.ghi_them:
            with open(json.loads(pv.read_text(encoding="utf-8"))["ghi"], "a", encoding="utf-8") as f:
                f.write("\n".join(self.ghi_them) + "\n")
        if self.sua_giua_luot:
            p = kho / f"{self.h16}.md"
            p.write_text(p.read_text(encoding="utf-8") + "\n## trang 4\n\nThêm.\n", encoding="utf-8")
        return [{"type": "result", "subtype": "success", "result": "ok", "usage": {"input_tokens": 1, "output_tokens": 1}}]

    def chay(self) -> NgheGhi:
        n = NgheGhi()
        tok = congai._NGHE.set(n)
        try:
            self.kich = [self.kich_moc]   # kịch bản CLI giả của NenP19: chạy móc thật như CLI rồi trả lời "ok"
            self.goi()
        finally:
            congai._NGHE.reset(tok)
        return n

    def test_read_ra_trang(self):                                                           # offset 7 → "## trang 3"
        self.assertEqual(self.chay().kho, [{"id": self.h16, "vitri": "trang 3"}])

    def test_ma_gia_dong_hong_bo(self):                                                     # M11-8
        self.ghi_them = [f"{maso.tao()}\t1", "dòng hỏng", f"{self.h16}\tabc", f"{self.h16}\t1\tthua", "x" * 500]
        self.assertEqual(self.chay().kho, [{"id": self.h16, "vitri": "trang 3"}])

    def test_ban_chu_doi_giua_luot_vitri_null(self):                                        # M11-9
        self.sua_giua_luot = True
        self.assertEqual(self.chay().kho, [{"id": self.h16, "vitri": None}])

    def test_dung_kho_xoa_tep_ghi_cu(self):                                                 # M11-10: lần dựng mới xóa tệp ghi
        cu = congai.kho_claude(self.pv, self.dl / "tam_luot" / "LUOTCU")
        Path(cu["ghi"]).write_text(f"{self.h16}\t1\n", encoding="utf-8")
        moi = congai.kho_claude(self.pv, self.dl / "tam_luot" / "LUOTCU")
        self.assertEqual(moi["ghi"], cu["ghi"])
        self.assertFalse(Path(moi["ghi"]).exists())


class KiemGiaoDien(unittest.TestCase):                                                     # A3, A4, M11-12, M11-13
    @classmethod
    def setUpClass(cls):
        cls.js = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")

    def ham(self, ten: str) -> str:
        a = self.js.index("function " + ten + "(")
        return self.js[a:self.js.index("\n}", a)]

    def test_muc_kho_truoc_web_dem_chung(self):
        h = self.ham("huNguon")
        self.assertIn("nguon_kho", h)
        self.assertLess(h.index("nguon_kho"), h.index("nguon_web"))
        self.assertIn("esc(", h)
        self.assertRegex(h, r"kho\.concat\(web\)|\[\.\.\.kho, \.\.\.web\]")
        self.assertIn("data-kho-nguon", h)

    def test_ten_dai_khong_tran(self):   # QA LOI-KB15-01: tên 94 ký tự không dấu cách tràn ngang 390 (bản vẽ M11 dòng 27, 56; Quychuan 121)
        h = self.ham("huNguon")
        self.assertIn("'\\u00a0· ' + esc(k.vitri)", h)                                   # không xuống dòng trước "·"
        html = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"\.hu-nguon \.hu-ds a\{[^}]*overflow-wrap:anywhere")
        self.assertRegex(html, r"\.thongbao \.f1\{overflow-wrap:anywhere\}")            # QA LOI-KB17-01: hộp báo nhanh

    def test_icon_tep(self):   # CDO SOAT-M11-GD (3): icon tệp 14 --xanh-chu trước tên (bản vẽ M11 VK_nguon)
        h = self.ham("huNguon")
        self.assertIn("khnIc(/\\.xls[xm]?$/i.test(k.ten) ? 'file-spreadsheet' : 'file-text', 'var(--xanh-chu)', 14)", h)   # .xlsm (CDO lần 02)
        self.assertIn("'<span>' + khnTenNgat(k.ten)", h)                                # CPO M11-NGAT: ngắt tên ở "_"
        html = (Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"\.hu-nguon \.hu-ds a\{[^}]*gap:6px")

    def test_bam_mo_ban_chu_tam(self):
        self.assertIn("daGo: 'Tài liệu này đã gỡ khỏi kho.'};   // QĐ825", self.js)      # QĐ825: anh duyệt chữ, bỏ dấu TẠM
        h = self.ham("khnNguon")
        self.assertIn("/chu'", h)
        self.assertIn("404", h)
        self.assertIn("CHU_KHN.daGo", h)
        self.assertIn("KHN_MA_RE.test(", h)                                               # mã kiểm mẫu trước khi ghép đường
        self.assertIn("khoNguon", self.js[self.js.index("if ('huMo' in d)") - 400:self.js.index("if ('huMo' in d)") + 400])


if __name__ == "__main__":
    unittest.main()
