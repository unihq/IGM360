"""Bài kiểm 0.11.0 P13 T3-08 (QĐ725 (4); CDA PTD-23 mục 3 (6), mục 7; CTO A7, A8; QA Q2-25): bộ câu kiểm trí nhớ Đ6 +
quét ghi nguồn mã bên thứ ba.

A7: `bocau_d6.dung` ghi 02 cuộc mẫu × 120 tin dữ liệu tổng hợp vào H08 của thư mục THỬ (từ chối `/dulieu`); 20 câu (08 số ·
04 quyết định · 04 tệp / mã · 02 việc dở · 02 cách xưng) có đáp án nằm trong tin gốc ở phần đầu cuộc (ngoài 06 lượt gần
nhất); chấm so khớp chuỗi đúng / sai; `chay` sẵn 03 cấu hình cho lượt B – ở đây chạy với hàm gửi giả, 0 lượt AI.
A8: mỗi tệp `maychu` có đoạn lấy từ mã bên thứ ba ghi dòng nguồn (tệp gốc + commit + 02 tệp giấy phép); kho có thông báo
MIT; `tailieu/Giayphep_Benthuba.md`, `tailieu/Songuongoc.md` có dòng của từng commit / chỗ đặt.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi
from maychu.hethong.mohinh import congai, lichsu
from kiemthu.ban0110 import bocau_d6
from kiemthu.ban0110.khung_p13 import NenP13

GOC = Path(__file__).resolve().parents[2]
DONG_NGUON = "# Phần lấy từ mã nguồn bên thứ ba"
TEN_MA = "JA" + "VIS"                      # tên mã gốc ghép từ mảnh (bài kiemthu/test_chucam.py)
TEP_MIT = "Giayphep_" + TEN_MA.title() + "_MIT.txt"


class KiemBoCau(unittest.TestCase):
    def setUp(self):
        self.d = bocau_d6.nap()

    def test_20_cau_dung_co_cau(self):
        cau = self.d["cau"]
        self.assertEqual(len(cau), 20)
        self.assertEqual(len({c["ma"] for c in cau}), 20)
        self.assertEqual(len({c["hoi"] for c in cau}), 20)                     # câu hỏi không trùng
        dem = {}
        for c in cau:
            dem[c["loai"]] = dem.get(c["loai"], 0) + 1
            self.assertIn(c["cuoc"], self.d["cuoc"])
            self.assertTrue(c["hoi"].strip() and c["dap_an"] and all(x.strip() for x in c["dap_an"]), c["ma"])
        self.assertEqual(dem, bocau_d6.LOAI_CAU)

    def test_dap_an_nam_o_phan_dau_cuoc(self):
        """Đáp án có trong tin gốc của đúng lượt (cả tin người dùng và tin AI), lượt đó ngoài 06 lượt gần nhất; câu chèn
        không chứa đáp án nào (không trả lời đúng nhờ may)."""
        for c in self.d["cau"]:
            cuoc = self.d["cuoc"][c["cuoc"]]
            self.assertLessEqual(c["luot_goc"], self.d["so_luot"] - lichsu.GIU_TIN // 2, c["ma"])
            for vai in ("nguoi", "ai"):
                self.assertTrue(bocau_d6.cham(c, bocau_d6.chu_tin(cuoc, c["luot_goc"], vai, self.d["dai_tin"])), c["ma"])
            for ten, k in self.d["cuoc"].items():
                for x in k["chen"]:
                    self.assertFalse(bocau_d6.cham(c, x), (c["ma"], x))

    def test_cau_chen_khong_so_khong_ma(self):
        """Câu chèn không có chữ số / mã chữ hoa + số → bước kiểm số `kiem_ban_tom` chỉ phải giữ số của sự kiện."""
        for k in self.d["cuoc"].values():
            for x in k["chen"]:
                self.assertIsNone(re.search(r"\d", x), x)

    def test_cham(self):
        c = {"dap_an": ["18.450.000"]}
        self.assertTrue(bocau_d6.cham(c, "Dạ, giá nhập là 18 450 000 đồng ạ."))
        self.assertTrue(bocau_d6.cham(c, "18450000"))
        self.assertFalse(bocau_d6.cham(c, "Giá nhập là 18.540.000 đồng."))
        self.assertFalse(bocau_d6.cham(c, "Em chưa thấy số này trong cuộc."))
        self.assertTrue(bocau_d6.cham({"dap_an": ["3,7%"]}, "khoảng 3,7 % ạ"))
        self.assertTrue(bocau_d6.cham({"dap_an": ["Giao Nhanh Miền Nam"]}, "đã chọn GIAO NHANH MIỀN NAM"))
        self.assertTrue(bocau_d6.cham({"dap_an": ["62.000.000", "62 triệu"]}, "Ngân sách 62 triệu đồng"))
        self.assertFalse(bocau_d6.cham({"dap_an": ["chị Mai"]}, "Dạ anh"))

    def test_tu_choi_dulieu_that(self):
        for x in ("/dulieu", "/dulieu/", "/dulieu/con", "", None):
            with self.assertRaises(ValueError):
                bocau_d6.kiem_thumuc(x)
        with self.assertRaises(ValueError):
            bocau_d6.dung("/dulieu", "ng")

    def test_cau_hinh_dat_va_tra_lai(self):
        goc_tran, goc_co = lichsu.tran_cau, lichsu.NEN_BAT
        with bocau_d6.cau_hinh("nen"):
            self.assertIs(lichsu.NEN_BAT, True)
            self.assertIs(lichsu.tran_cau, goc_tran)
        with bocau_d6.cau_hinh("gui_du"):
            self.assertIs(lichsu.NEN_BAT, False)
            self.assertEqual(lichsu.tran_cau(258_400, 5), bocau_d6.TRAN_GUI_DU)
        with bocau_d6.cau_hinh("hien_nay"):
            self.assertIs(lichsu.NEN_BAT, False)
            self.assertEqual(lichsu.tran_cau(1_000_000), 24_000)
        self.assertIs(lichsu.tran_cau, goc_tran)
        self.assertIs(lichsu.NEN_BAT, goc_co)
        with self.assertRaises(ValueError):
            with bocau_d6.cau_hinh("la"):
                pass

    def test_dong_lenh_chay_phai_dong_y(self):
        with mock.patch.object(bocau_d6, "chay", side_effect=AssertionError("không được gọi")):
            self.assertEqual(bocau_d6.main(["chay", "--thumuc", "x", "--nguoidung", "n", "--cuoc", "a,b",
                                            "--cau-hinh", "nen"]), 2)


class KiemBoCauDuLieu(NenP13):
    def test_dung_02_cuoc_120_tin(self):
        kq = bocau_d6.dung(self.dl, self.ng)
        self.assertEqual(sorted(kq), ["A", "B"])
        cn = ketnoi.mo("Bot", self.dl)
        try:
            for ht in kq.values():
                r = cn.execute("SELECT nguoidung_id, loai FROM hoithoai WHERE id = ?", (ht,)).fetchone()
                self.assertEqual(r, (self.ng, "troly"))
                vai = [x[0] for x in cn.execute("SELECT vai FROM tinnhan WHERE hoithoai_id = ? ORDER BY luc, rowid", (ht,))]
                self.assertEqual(vai, ["nguoi", "ai"] * 60)
        finally:
            cn.close()
        for ht in kq.values():
            g = lichsu._doc(ht, self.dl)
            self.assertEqual(len(g["tin"]), 120)
            self.assertEqual(g["tin"][-1]["luot"], 60)
            self.assertGreater(len(lichsu.khoi(lichsu.phan_chua_nen(g))), 2 * lichsu.N_MACDINH)   # nén đồng bộ chạm được
        # đáp án có trong H08 thật của cuộc (đúng lượt gốc)
        d = bocau_d6.nap()
        for c in d["cau"]:
            g = lichsu._doc(kq[c["cuoc"]], self.dl)
            tin = [t["noidung"] for t in g["tin"] if t["luot"] == c["luot_goc"]]
            self.assertTrue(tin and all(bocau_d6.cham(c, x) for x in tin), c["ma"])

    def test_sao_cuoc_giu_thu_tu_va_ban_tom(self):
        kq = bocau_d6.dung(self.dl, self.ng)
        g = lichsu._doc(kq["A"], self.dl)
        self.dat_h07(kq["A"], "bản tóm mẫu", g["tin"][79]["id"])
        moi = bocau_d6.sao_cuoc(self.dl, kq["A"])
        g2 = lichsu._doc(moi, self.dl)
        self.assertEqual([(t["vai"], t["noidung"]) for t in g2["tin"]], [(t["vai"], t["noidung"]) for t in g["tin"]])
        self.assertEqual(self.h07(moi)[0], "bản tóm mẫu")
        self.assertEqual(self.h07(moi)[1], g2["tin"][79]["id"])                # mốc đổi theo mã tin của bản sao
        self.assertNotEqual(g2["tin"][79]["id"], g["tin"][79]["id"])

    def test_chay_03_cau_hinh_0_luot_ai(self):
        kq = bocau_d6.dung(self.dl, self.ng)
        d = bocau_d6.nap()
        da_hoi, da_tom = [], []

        def gui(ht, ng, hoi, thumuc, mohinh_id=None):
            da_hoi.append((ht, hoi, lichsu.NEN_BAT))
            self.assertEqual(len(lichsu._doc(ht, thumuc)["tin"]), 120)         # mỗi câu hỏi trên 01 bản sao sạch
            c = next(x for x in d["cau"] if x["hoi"] == hoi)
            return {"tra_loi": {"noidung": c["dap_an"][0] if c["loai"] in ("so", "xungho") else "Em chưa rõ."}}

        def tom(ht, n, thumuc):
            da_tom.append((ht, n))
            return "da_tom"
        with mock.patch.object(congai, "_chay", side_effect=AssertionError("0 CLI")), \
                mock.patch.object(congai, "_chay_as", side_effect=AssertionError("0 CLI")):
            ra = {ten: bocau_d6.chay(self.dl, self.ng, kq, ten, gui=gui, tom=tom) for ten in bocau_d6.CAU_HINH}
        for ten in bocau_d6.CAU_HINH:
            self.assertEqual((ra[ten]["dung"], ra[ten]["tong"]), (10, 20))
            self.assertEqual(ra[ten]["ty_le"], 0.5)
            self.assertIs(ra[ten]["so_lieu_du"], True)
        self.assertEqual(len(da_hoi), 60)                                        # 03 cấu hình × 20 câu
        self.assertEqual(len({x[0] for x in da_hoi}), 60)
        self.assertEqual([x[2] for x in da_hoi], [False] * 40 + [True] * 20)    # cờ nén chỉ BẬT ở cấu hình "nen"
        self.assertEqual(sorted(x[0] for x in da_tom), sorted(kq.values()))      # "nen": tóm cuộc gốc 01 lần / cuộc
        self.assertEqual(ra["nen"]["tom"], {"A": "da_tom", "B": "da_tom"})
        self.assertIs(lichsu.NEN_BAT, False)


class KiemA8GhiNguon(unittest.TestCase):
    def tep_ma(self):
        try:
            ra = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "maychu"], cwd=GOC,
                                capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:   # hộp không có lệnh git (CDA SOAT-T805 mục 58, CPO 18:46): như bản archive
            ra = None
        if ra is None or ra.returncode != 0 or not ra.stdout:   # thư mục không có .git (bản archive chạy trong hộp Linux): đọc thẳng cây tệp
            return sorted(p.relative_to(GOC).as_posix() for p in (GOC / "maychu").rglob("*.py") if "__pycache__" not in p.parts)
        return [d for d in ra.stdout.splitlines() if d.endswith(".py")]

    def test_moi_doan_lay_co_dong_nguon(self):
        bt = (GOC / "tailieu" / "Giayphep_Benthuba.md").read_text(encoding="utf-8")
        sn = (GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        dong_bt = next(x for x in bt.splitlines() if x.startswith("| " + TEN_MA + " OS"))
        co = {}
        for duong in self.tep_ma():
            for x in (GOC / duong).read_text(encoding="utf-8").splitlines():
                if x.startswith(DONG_NGUON):
                    co[duong] = x
        self.assertLessEqual({"maychu/hethong/mohinh/lichsu.py", "maychu/hethong/mohinh/loc_cau.py",   # T3-02, T3-07
                              "maychu/hethong/mohinh/quytac.py"}, set(co))                       # P12 PD41
        for duong, x in co.items():
            self.assertIn("tailieu/Giayphep_Benthuba.md", x, duong)
            self.assertIn("tailieu/Songuongoc.md", x, duong)
            self.assertIn("MIT", x, duong)
            self.assertRegex(x, r"server/\w+\.py", duong)
            cm = re.search(r"commit ([0-9a-f]{7,40})", x)
            self.assertIsNotNone(cm, duong)
            self.assertIn(cm.group(1), dong_bt, duong)                            # commit có trong dòng giấy phép
            dong_sn = [d for d in sn.splitlines() if Path(duong).name in d and cm.group(1) in d]
            self.assertTrue(dong_sn, duong)                                       # sổ nguồn gốc có dòng chỗ đặt + commit

    def test_thong_bao_mit(self):
        mit = (GOC / "tailieu" / TEP_MIT).read_text(encoding="utf-8")
        self.assertTrue(mit.startswith("MIT License"))
        self.assertIn("Copyright (c) 2026 Nguyễn Minh Quý (blogminhquy)", mit)
        self.assertIn("Permission is hereby granted, free of charge", mit)
        bt = (GOC / "tailieu" / "Giayphep_Benthuba.md").read_text(encoding="utf-8")
        self.assertIn("tailieu/" + TEP_MIT, bt)
        for x in ("ac82eeb", "40774792", "lichsu.py", "loc_cau.py"):
            self.assertIn(x, bt)


if __name__ == "__main__":
    unittest.main()
