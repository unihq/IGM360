"""Bài kiểm 0.11.0 P11 – PD37 (task T2-02 [DL]; QĐ617, QĐ640 (22), QĐ720 (1), (2); CPO N-C2-1; CDA phiếu 18 mục 15.7
(1a), (1b); K-a): phụ lục bộ quy tắc chung tới AI như kỹ năng.

- (1a) Mã phụ lục = stem chuẩn hóa (chữ thường, `.` `_` → `-`, gộp `-`, bỏ `-` đầu / cuối, ≤ 64, khớp luật A3); 01 bảng
  tra chung (phụ lục đang dùng + kỹ năng G13); trùng mã / rỗng / dài quá → phụ lục không vào bảng + 01 dòng nhật ký máy chủ.
- (1b) Danh sách trong lời dặn: 01 trần chung K-a 40 mục / 8.000 ký tự, phụ lục đứng trước kỹ năng, mục vượt trần chỉ ghi mã.
- Claude: phụ lục chép vào `_kynang/<mã>.md`; Codex app-server: công cụ K23 trả thân phụ lục (bài hợp đồng đường thật:
  `kynang.tai_len` thật → lời dặn thật → app-server giả gọi với mã lấy từ lời dặn); việc nền / khóa API: chèn khi chắc.
- Khuôn: phụ lục có dòng "## Phần 2" / "## Phần 6" → từ chối tải (Phần 2, Phần 6 luôn ở lõi – QĐ617).
0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm (không /dulieu).
"""
import logging
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p7 import CO_GIT, tep_kynang, tep_loi
from kiemthu.ban0110.khung_p8 import MAU, NenP8, than
from kiemthu.ban0110.test_p22_congcu_kynang import K26, K30, K30_PL, XONG, NenP22, goi
from maychu.dulieu import bonao
from maychu.hethong.mohinh import congai, kynang, loidan, quytac

KHINAO = "Hành động – tra, áp dụng · Đối tượng – giá bán, khuyến mại, hoàn hủy · Cách làm – đọc từng điều"
TEN_PL = "Quy định bán hàng"
MOTA_PL = "Quy định giá bán, khuyến mại, hoàn hủy đơn trên sàn."
THAN_PL = "# Quy định bán hàng\n\nĐiều 1. Giá bán không thấp hơn giá vốn cộng phí sàn.\n"
CAU_LQ = "Quy định giá bán và khuyến mại trên sàn thế nào"        # câu liên quan phụ lục
CAU_KLQ = "Viết email chúc mừng sinh nhật đồng nghiệp"             # câu không liên quan (bài ca9 P22)


def tep_pl(ma, ten=TEN_PL, mota=MOTA_PL, khinao=KHINAO, than_pl=THAN_PL) -> str:
    return "\n".join(["---", "kieu: phuluc", f"ma: {ma}", f"ten: {ten}", f"mota: {mota}", f"khinao: {khinao}", "---",
                      ""]) + than_pl


def dong_pl(ma, ten=TEN_PL, mota=MOTA_PL) -> str:
    return f"- {ma} (Phụ lục: {ten}): {mota}"   # QĐ640 (22) "Phụ lục: {chủ đề}"


def dong_ds(codinh: str) -> list[str]:
    return [x for x in codinh.split("\n") if x.startswith("- ")]


class KiemPD37Khuon(NenP8):
    def test_pd37_phuluc_tu_choi_phan_2_6(self):
        """Phụ lục có dòng "## Phần 2" / "## Phần 6" → từ chối (ma_loi `phuluc_phan_loi`, đúng số dòng trong tệp); "## Phần
        3" vẫn nhận; kỹ năng có "## Phần 2" không thuộc luật này."""
        for muc in ("## Phần 2. Số liệu – chống bịa", "## Phần 6. An toàn", "  ## Phần 6"):
            chu = tep_pl("pl-loi", than_pl=f"# Phụ lục\n\nĐoạn đầu.\n\n{muc}\n\nNội dung.\n")
            loi = quytac.kiem_khuon(chu, {})
            self.assertEqual([(x["ma_loi"], x["dong"]) for x in loi], [("phuluc_phan_loi", 12)], muc)
            self.assertTrue(loi[0]["chu"])
            kq = kynang.tai_len(chu.encode(), self.ng, self.dl)
            self.assertEqual([x["ma_loi"] for x in kq.get("loi", [])], ["phuluc_phan_loi"], muc)
        self.assertFalse((self.dl / "bonao" / bonao.THUMUC_PHULUC / "pl-loi.md").exists())   # không ghi tệp
        self.assertEqual(quytac.kiem_khuon(tep_pl("pl-tot", than_pl="# A\n\n## Phần 3. Giá\n\nx\n### Phần 2 con\n"), {}), [])
        self.assertEqual(quytac.kiem_khuon(tep_kynang(than="# K\n\n## Phần 2. Bước\n\nx\n"), {}), [])


class KiemPD37Ma(NenP8):
    def tai(self, chu: str) -> dict:
        kq = kynang.tai_len(chu.encode(), self.ng, self.dl)
        self.assertFalse("loi" in kq or "loi_git" in kq, kq)
        return kq

    def test_pd37_ma_chuan_hoa(self):
        """(1a): chữ thường, `.` `_` → `-`, gộp `-` liền, bỏ `-` đầu / cuối, ≤ 64, khớp luật A3 `_RE_MA_CC`."""
        for goc, ma in (("Quy_Dinh.Ban-2", "quy-dinh-ban-2"), ("PL-THU-01", "pl-thu-01"), ("a._-b", "a-b"),
                        ("A__B..c", "a-b-c"), ("x-", "x"), ("pl", "pl"), ("a" * 64, "a" * 64)):
            self.assertEqual(kynang.ma_chuan_hoa(goc), ma, goc)
            self.assertIsNotNone(kynang.ma_cong_cu({"ma": ma}))   # mã chuẩn hóa qua được luật A3 (không đổi luật)
        for goc in ("a" * 65, "", "_", "-.-", None, "a/b", "ệ"):
            self.assertIsNone(kynang.ma_chuan_hoa(goc), goc)

    def test_pd37_trung_ma_khong_vao_bang(self):
        """(1a): trùng mã chuẩn hóa với 01 kỹ năng / 01 phụ lục khác, hoặc dài quá → phụ lục KHÔNG vào bảng tra (không vào
        danh sách, công cụ trả K26), 01 dòng nhật ký máy chủ / phụ lục (lần dựng sau không ghi lại); tệp gốc giữ nguyên."""
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.nap_mau(co_ngung=False)
        self.tai(tep_kynang(ma="quy-dinh", ten="Kỹ năng quy định", than="# KN quy định\n"))
        goc = {}
        for stem in ("Quy_Dinh", "Ab.c", "ab_c", "a" * 65, "pl-tot"):
            chu = tep_pl(stem, than_pl=f"# {stem}\n\nThân phụ lục {stem}.\n")
            # 0.11.0 P12 D1 (CDA 15.8, CPO T2-04-D1): tải lên nay CHẶN trùng mã sau chuẩn hóa → tệp trùng "đã có từ trước" ghi thẳng
            # bằng `quytac.ghi` (lớp loại lúc chạy `bang_tra` là lớp phòng cho đúng trường hợp này)
            self.assertFalse(quytac.ghi("phuluc", stem, chu, self.dl)["khong_doi"])
            goc[stem] = chu
        with self.assertLogs("igm360.kynang", logging.WARNING) as nk:
            bang = kynang.bang_tra(self.dl)
        self.assertEqual([x["ma"] for x in bang if x["kieu"] == "phuluc"], ["pl-tot"])
        self.assertEqual(sorted(x["ma"] for x in bang if x["kieu"] == "kynang"), sorted([m[0] for m in MAU] + ["quy-dinh"]))
        self.assertEqual(len(nk.records), 4, nk.output)                                   # 01 dòng / phụ lục bị loại
        for stem in ("Quy_Dinh", "Ab.c", "ab_c", "a" * 65):
            self.assertEqual(sum(stem in r.getMessage() for r in nk.records), 1, stem)
        with self.assertNoLogs("igm360.kynang", logging.WARNING):                          # dựng lại: không ghi lại
            kynang.bang_tra(self.dl)
            ds = kynang.danh_sach_loidan(self.dl)
        self.assertIn(dong_pl("pl-tot"), ds)
        self.assertEqual([x for x in dong_ds(ds) if "Phụ lục" in x], [dong_pl("pl-tot")])
        self.assertEqual(kynang.doc_cho_congcu("ab-c", self.dl)["chu"], K26)
        r = kynang.doc_cho_congcu("quy-dinh", self.dl)                                   # mã của kỹ năng → thân kỹ năng
        self.assertEqual((r["ok"], r["chu"]), (True, K30.format(ma="quy-dinh", ten="Kỹ năng quy định") + "\n# KN quy định\n"))
        for stem, chu in goc.items():                                                     # tệp gốc giữ nguyên
            self.assertEqual((self.dl / "bonao" / bonao.THUMUC_PHULUC / f"{stem}.md").read_text(encoding="utf-8"), chu)

    def test_pd37_tran_ka_41_muc(self):
        """(1b) K-a: 41 mục → 40 dòng có mô tả, mục 41 chỉ ghi mã; 02 lần ghép giống từng byte."""
        for i in range(1, 42):
            self.tai(tep_kynang(ma=f"kn-{i:02d}", ten=f"Kỹ năng {i:02d}", mota=f"Mô tả {i:02d}.", than=f"# {i}\n"))
        ds = kynang.danh_sach_loidan(self.dl)
        dong = dong_ds(ds)
        self.assertEqual(dong[:40], [f"- kn-{i:02d} (Kỹ năng {i:02d}): Mô tả {i:02d}." for i in range(1, 41)])
        self.assertEqual(dong[40:], ["- kn-41"])
        self.assertTrue(ds.startswith(kynang.CHU_AI["ds_dau"] + "\n"))
        self.assertEqual(kynang.danh_sach_loidan(self.dl).encode(), ds.encode())
        self.assertEqual(kynang.doc_cho_congcu("kn-41", self.dl)["ok"], True)               # mục chỉ mã vẫn mở được

    def _nap_dai(self, tong: int) -> list[str]:
        """05 kỹ năng mà danh sách ĐỦ mô tả dài đúng `tong` ký tự (gồm dòng đầu Q27, nối bằng "\\n")."""
        dau = len(kynang.CHU_AI["ds_dau"])
        ma = [f"kn-{c}" for c in "abcde"]
        ten = ["T" * 1500] * 4
        mau = lambda m, t: f"- {m} ({t}): Mô tả."  # noqa: E731
        con = tong - dau - sum(1 + len(mau(m, t)) for m, t in zip(ma, ten)) - 1 - len(mau(ma[4], ""))
        ten.append("T" * con)
        dong = [mau(m, t) for m, t in zip(ma, ten)]
        self.assertEqual(len("\n".join([kynang.CHU_AI["ds_dau"]] + dong)), tong)
        for m, t in zip(ma, ten):
            self.tai(tep_kynang(ma=m, ten=t, mota="Mô tả.", than=f"# {m}\n"))
        return dong

    def test_pd37_tran_ka_8001_ky_tu(self):
        """(1b) K-a: danh sách đủ mô tả 8.001 ký tự → mục cuối chỉ ghi mã (cắt đúng ranh giới mục, ≤ 8.000)."""
        dong = self._nap_dai(8_001)
        ds = kynang.danh_sach_loidan(self.dl)
        self.assertEqual(dong_ds(ds), dong[:4] + ["- kn-e"])
        self.assertLessEqual(len(ds), 8_000)

    def test_pd37_tran_ka_8000_ky_tu_giu_du(self):
        dong = self._nap_dai(8_000)
        ds = kynang.danh_sach_loidan(self.dl)
        self.assertEqual((dong_ds(ds), len(ds)), (dong, 8_000))

    def test_pd37_tran_ka_30_phuluc_30_kynang(self):
        """CDA 15.7 bài (1b): 30 phụ lục + 30 kỹ năng → 40 dòng có mô tả (30 phụ lục đầu, rồi 10 kỹ năng theo mã), 20 dòng
        chỉ mã, ≤ 8.000; giữ từng byte 02 lượt."""
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        for i in range(1, 31):
            self.tai(tep_pl(f"pl-{i:02d}", ten=f"Chủ đề {i:02d}", mota=f"Phụ lục {i:02d}.", than_pl=f"# P{i}\n"))
            self.tai(tep_kynang(ma=f"kn-{i:02d}", ten=f"Kỹ năng {i:02d}", mota=f"Mô tả {i:02d}.", than=f"# K{i}\n"))
        a = loidan.ghep("trochuyen", None, self.dl)["codinh"]
        b = loidan.ghep("trochuyen", None, self.dl)["codinh"]
        self.assertEqual(a.encode(), b.encode())
        self.assertEqual(dong_ds(a), [dong_pl(f"pl-{i:02d}", f"Chủ đề {i:02d}", f"Phụ lục {i:02d}.") for i in range(1, 31)]
                         + [f"- kn-{i:02d} (Kỹ năng {i:02d}): Mô tả {i:02d}." for i in range(1, 11)]
                         + [f"- kn-{i:02d}" for i in range(11, 31)])
        self.assertLessEqual(len(kynang.danh_sach_loidan(self.dl)), 8_000)

    def test_pd37_claude_kynang_thumuc(self):
        """Claude: phụ lục đang dùng chép vào `_kynang/<mã chuẩn hóa>.md` (thân, không khối đầu tệp) cạnh kỹ năng; phụ lục
        ngừng, lõi không chép; danh sách lời dặn có dòng phụ lục (trước kỹ năng) để Claude tự mở."""
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.nap_mau(co_ngung=False)
        self.tai(tep_loi())
        self.tai(tep_pl("Quy_Dinh.Ban-2"))
        self.tai(tep_pl("pl-ngung", ten="Phụ lục ngừng", than_pl="# Ngừng\n\nKhông được chép.\n"))
        self.assertEqual(kynang.ngung("pl-ngung", self.ng, self.dl), {"trangthai": "ngung"})
        luot = self.dl / "tam_luot" / "luot-thu"
        ra = kynang.chep_vao_luot(luot, self.dl)
        tep = sorted(p.name for p in (luot / kynang.THUMUC_KN).iterdir())
        self.assertEqual(tep, sorted([f"{m[0]}.md" for m in MAU] + ["quy-dinh-ban-2.md"]))
        self.assertEqual((luot / kynang.THUMUC_KN / "quy-dinh-ban-2.md").read_text(encoding="utf-8"), THAN_PL)
        self.assertIn("quy-dinh-ban-2", ra)
        self.assertEqual(kynang.slug_tu_duong(luot / kynang.THUMUC_KN / "quy-dinh-ban-2.md"), "quy-dinh-ban-2")   # PD33 đếm được
        codinh = loidan.ghep("trochuyen", None, self.dl)["codinh"]
        dong = dong_ds(codinh)
        self.assertEqual(dong[0], dong_pl("quy-dinh-ban-2"))                                   # phụ lục trước kỹ năng
        self.assertEqual(dong[1:], [f"- {m} ({t}): {mo}" for m, t, mo, _k in sorted(MAU)])
        self.assertNotIn("pl-ngung", codinh)
        self.assertNotIn("Không được chép", codinh)

    def test_pd37_codinh_hai_luot_giong_tung_byte(self):
        """Phần cố định (lõi + danh sách gồm phụ lục + hồ sơ) 02 lượt trùng từng byte; lõi đứng trước danh sách."""
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.nap_mau(co_ngung=False)
        self.tai(tep_loi())
        self.tai(tep_pl("Quy_Dinh.Ban-2"))
        a = loidan.ghep("trochuyen", self.ng, self.dl)["codinh"]
        b = loidan.ghep("trochuyen", self.ng, self.dl)["codinh"]
        self.assertEqual(a.encode("utf-8"), b.encode("utf-8"))
        self.assertIn(dong_pl("quy-dinh-ban-2"), a)
        self.assertTrue(a.startswith(quytac.cat_phan_gui(tep_loi()) + "\n\n" + loidan.CHU_DAN_TC + "\n\n" + kynang.danh_sach_loidan(self.dl)))   # QĐ711 PD111: + K19 giữa lõi và danh sách; T7-03: + câu dặn chọn nhanh (CPO T703-HOI-TL, QĐ434)
        self.assertNotIn(THAN_PL.strip(), a)                                                    # thân phụ lục không vào phần cố định

    def test_pd37_chon_chen_khi_chac(self):
        """QĐ720 (2) cho việc nền / khóa API: câu liên quan → chèn thân phụ lục (điểm ≥ 2,0 + cụm 02 tiếng); câu không liên
        quan → không chèn; phụ lục ngừng → không chèn."""
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        self.nap_mau(co_ngung=False)
        self.tai(tep_pl("Quy_Dinh.Ban-2"))
        kq = kynang.chon_cho_codex(CAU_LQ, self.dl)
        self.assertEqual(kq["ma"], "quy-dinh-ban-2")
        self.assertEqual(kq["than"], THAN_PL)
        self.assertTrue(kq["chen"].startswith(kynang.CHU_AI["chen_dau_pl"].format(ma="quy-dinh-ban-2", ten=f"Phụ lục: {TEN_PL}")))
        self.assertTrue(kq["chen"].endswith(kynang.CHU_AI["than_dau_pl"] + "\n" + THAN_PL))
        self.assertIsNone(kynang.chon_cho_codex(CAU_KLQ, self.dl))
        self.assertEqual(kynang.chon_cho_codex("Phân tích dòng tiền tháng này", self.dl)["ma"], MAU[0][0])   # kỹ năng như cũ
        kynang.ngung("Quy_Dinh.Ban-2", self.ng, self.dl)
        self.assertNotEqual((kynang.chon_cho_codex(CAU_LQ, self.dl) or {}).get("ma"), "quy-dinh-ban-2")


class KiemPD37Codex(NenP22):
    def setUp(self):
        super().setUp()
        if not CO_GIT:
            self.skipTest("máy không có git – máy GitHub (ảnh có git) kiểm phần này")
        kq = kynang.tai_len(tep_pl("Quy_Dinh.Ban-2").encode(), self.nguoi, self.dl)   # tải thật như màn 27
        self.assertEqual((kq.get("kieu"), "loi" in kq, "loi_git" in kq), ("phuluc", False, False), kq)

    def test_pd37_duong_that_codex_doc_phuluc(self):
        """Bài hợp đồng đường thật (L-C1-1): lời dặn thật có dòng phụ lục → app-server giả gọi K23 với ĐÚNG mã đọc từ danh
        sách lời dặn → nhận thân phụ lục (K30 + thân), success true; câu gửi không chèn thân; phần cố định 02 lượt trùng
        từng byte. Phụ lục ngừng → cùng mã trả K26 và không còn trong danh sách."""
        dau = f"(Phụ lục: {TEN_PL})"
        codinh = loidan.ghep("trochuyen", None, self.dl)["codinh"]
        kq, _n, _ = self.luot(CAU_LQ, {"buoc": [{"loai": "goi", "id": 11, "ma_tu_cau": dau}, *XONG]})
        self.assertEqual(kq["chu"], "ok")
        g = self.da_ghi()
        ma = g["ma_tu_cau"][0]
        self.assertEqual(ma, "quy-dinh-ban-2")                                                # CDA 15.7 bài (1a)
        self.assertIn(dong_pl(ma), g["cau"])
        self.assertTrue(g["cau"].startswith(codinh + "\n\n"))
        self.assertEqual(self.tra(g, 11)["result"], {"contentItems": [
            {"type": "inputText", "text": K30_PL.format(ma=ma, ten=f"Phụ lục: {TEN_PL}") + "\n" + THAN_PL}], "success": True})
        self.assertNotIn(THAN_PL.strip(), g["cau"])                                            # AI tự đọc, máy chủ không chèn
        self.luot(CAU_LQ, {"buoc": XONG})
        self.assertTrue(self.da_ghi()["cau"].startswith(codinh + "\n\n"))                      # lượt 02: cùng phần cố định
        self.assertEqual(kynang.ngung("Quy_Dinh.Ban-2", self.nguoi, self.dl), {"trangthai": "ngung"})
        self.luot("Câu hỏi", {"buoc": [goi(12, ma), *XONG]})
        g = self.da_ghi()
        self.assertEqual(self.tra(g, 12)["result"], {"contentItems": [{"type": "inputText", "text": K26}], "success": False})
        self.assertNotIn(f"- {ma} (", g["cau"])

    def test_pd37_chi_phuluc_van_khai_cong_cu(self):
        """Chỉ có phụ lục (0 kỹ năng đang dùng) → vẫn khai công cụ K23 và trả thân phụ lục."""
        for m in MAU:
            kynang.ngung(m[0], self.nguoi, self.dl)
        self.luot(CAU_LQ, {"buoc": [{"loai": "goi", "id": 21, "ma_tu_cau": f"(Phụ lục: {TEN_PL})"}, *XONG]})
        g = self.da_ghi()
        self.assertIn("dynamicTools", g["thread_start"])
        self.assertIs(self.tra(g, 21)["result"]["success"], True)

    def test_pd37_viec_nen_chen_khi_chac(self):
        """Việc nền (Codex exec): câu liên quan → câu gửi có Q28 + thân phụ lục; câu không liên quan → không có."""
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            congai.goi(CAU_LQ, loai_viec="dexuat")
            self.assertIn(kynang.CHU_AI["chen_dau_pl"].format(ma="quy-dinh-ban-2", ten=f"Phụ lục: {TEN_PL}"), self.vao[-1])
            self.assertIn(kynang.CHU_AI["than_dau_pl"] + "\n" + THAN_PL, self.vao[-1])
            congai.goi(CAU_KLQ, loai_viec="dexuat")
            self.assertNotIn(THAN_PL.strip(), self.vao[-1])
            self.assertNotIn(kynang.CHU_AI["than_dau"], self.vao[-1])


if __name__ == "__main__":
    unittest.main()
