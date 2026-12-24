"""TD-e (0.12.9; QĐ915, QĐ35): số người nạp gõ thay số trong tệp có dấu "sửa tay" ở Kho sạch, câu gốc lưu cùng giao dịch với số. Số bịa, tên giả, AI giả, 0 mạng."""
import json
import sqlite3
from unittest import mock

from kiemthu.ban0129.test_t129c1_ghiso import BA
from kiemthu.ban0129.test_t129tdc_thu import hang, x
from kiemthu.ban0129.test_t129tdd_caugo import NenGo, tt
from maychu.hethong import ghiso

QC = (*BA, "qc_gmvmax")


class KiemSoTay(NenGo):
    def go_so(self, lo, goc, r, truong="gmv", ma=None, them=(), cum="s2"):
        """Gõ số cho hàng `r` ở câu `ma`, không có câu nào thì ở "Sửa cách hiểu"; áp dụng."""
        t = self.go(lo, goc, tt(x("so", hang(r), truong=truong, cum=cum), *them), **({"ma": ma} if ma else {"phan": "p1"}))
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
        return self.ap(lo, t)

    def dau(self, con=1):
        """Dấu sửa tay: (số nguồn, số trước, số gõ, đúng lô)."""
        return [(json.loads(a)["nguon"], json.loads(a)["truoc"], json.loads(b)["so"], json.loads(b)["lonap"]) for a, b in
                self.dc("SELECT giatri_cu, giatri_moi FROM dieuchinh WHERE con_hieuluc = ? AND truong IN ('sotien_nguyente', 'giatri') ORDER BY rowid", con)]

    def goc(self, con=1):
        return [json.loads(b)["goc"] for b, in self.dc("SELECT giatri_moi FROM dieuchinh WHERE con_hieuluc = ? AND bang = 'lonap' AND truong = 'traloi_tudo' ORDER BY rowid", con)]

    def cho(self):
        return self.dc("SELECT loai_loi, trangthai FROM cuacho ORDER BY rowid")

    def loi_50(self):
        lo = self.nap_doc((15, "Shop A", "abc", 4), (16, "Shop A", 200, 5))
        self.go_so(lo, "GMV hàng 2 là 50 RM", 2, ma="CH12")
        self.ghi(lo)
        return lo

    def test_o_loi_go_so(self):
        lo = self.loi_50()
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.goc()), (5000, [(None, None, 5000, lo)], ["GMV hàng 2 là 50 RM"]))
        (moi, loai, luc), = self.dc("SELECT giatri_moi, nguoi_sua_loai, sua_luc FROM dieuchinh WHERE truong = 'traloi_tudo'")
        moi = json.loads(moi)
        self.assertEqual((set(moi) >= {"cau", "phan", "goc", "thaotac", "luc"}, moi["thaotac"][0]["ma"], loai in ("anh", "nhanvien"), bool(luc)), (True, "so", True, True))

    def test_tep_sau_van_loi(self):
        """Tệp sau vẫn lỗi đúng ô đó, đúng chữ đó: dùng số đã gõ, không hỏi lại, dấu và câu gốc giữ ở lô đầu; tệp thứ ba cũng vậy."""
        a = self.loi_50()
        for ten, don in (("b.csv", 6), ("c.csv", 7)):
            b = self.nap_doc((15, "Shop A", "abc", 4), (16, "Shop A", 200, don), ten=ten)
            m = self.xem(b)
            self.assertEqual([i for i in self.hoi(m) if i.startswith("CH12")], [])
            q, = [q for q in m["cau"] if q["ma"] == "CH12"]
            y, = q["traloi"]["them"]["so"]
            self.assertEqual((q["traloi"]["boi"], y["ten"], y["hang"], y["cot"], y["truong"], y["chu"], y["moi"]), ("ai", "Shop A", 2, "C", "gmv", "abc", {"tien": "MYR", "so": 5000}))
            self.assertNotIn("tudo", q["traloi"]["them"])
            for i in self.hoi(m):
                self.tra(b, i, "ghi")
            self.ghi(b)
            self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.goc(), self.cho()), (5000, [(None, None, 5000, a)], ["GMV hàng 2 là 50 RM"], []))

    def test_loai_bo_tep_dau_roi_tep_sau(self):
        """Tệp sau dùng lại số đã gõ: bỏ tệp đầu thì số gõ còn, thuộc tệp sau; bỏ nốt tệp sau thì số rời kho, tệp thứ ba phải hỏi lại."""
        a = self.loi_50()
        hai = (15, "Shop A", "abc", 4), (16, "Shop A", 200, 6)
        b = self.nap_doc(*hai, ten="b.csv")
        for i in self.hoi(self.xem(b)):
            self.tra(b, i, "ghi")
        self.ghi(b)
        self.assertEqual(self.goi_api(a, "loaibo", {}).status_code, 200)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], len(self.dau()), self.xem(b)["da_ghi"]["sua_tay"], self.hoi(self.xem(b))), (5000, 1, 1, []))
        self.assertEqual(self.goi_api(b, "loaibo", {"sua_tay": 1}).status_code, 200)
        self.assertEqual((self.so("gmv").get(("S1", 15, "gmv")), self.dau()), (None, []))
        c = self.nap_doc(*hai, ten="c.csv")
        self.assertIn("CH12", [i.partition(":")[0] for i in self.hoi(self.xem(c))])

    def test_tep_sau_chu_khac(self):
        """Chữ trong ô khác lúc gõ, hoặc thêm ô lỗi chưa gõ: hỏi như cũ."""
        self.loi_50()
        for ten, hai in (("b.csv", ((15, "Shop A", "xyz", 4), (16, "Shop A", 200, 5))), ("c.csv", ((15, "Shop A", "abc", 4), (16, "Shop A", "abc", 5)))):
            self.assertEqual([i.partition(":")[0] for i in self.hoi(self.xem(self.nap_doc(*hai, ten=ten)))], ["CH12"], ten)

    def test_tep_sau_doi(self):
        """Người nạp bấm Đổi ở tệp sau: hỏi lại, gõ số khác thì theo số mới, dấu chuyển sang lô này."""
        self.loi_50()
        b = self.nap_doc((15, "Shop A", "abc", 4), (16, "Shop A", 200, 6), ten="b.csv")
        i, = [q["id"] for q in self.xem(b)["cau"] if q["ma"] == "CH12"]
        self.tra(b, i, None)
        self.assertIn(i, self.hoi(self.xem(b)))
        self.go_so(b, "GMV hàng 2 là 60 RM", 2, ma="CH12")
        for i in self.hoi(self.xem(b)):
            self.tra(b, i, "ghi")
        self.ghi(b)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau()), (6000, [(None, 5000, 6000, b)]))

    def test_tep_sau_go_de_len_so_nho(self):
        """Tệp sau đang tự dùng số 50 đã gõ: gõ số khác ở câu đó (màn bỏ câu trả lời cũ rồi gửi chữ), hoặc ở "Sửa cách hiểu", đều nhận; "Trong tệp" là chữ trong ô, không phải 50."""
        for ma in ("CH12", None):
            with self.subTest(ma=ma):
                self.doCleanups()
                self.setUp()
                self.loi_50()
                b = self.nap_doc((15, "Shop A", "abc", 4), (16, "Shop A", 200, 6), ten="b.csv")
                i, = [q["id"] for q in self.xem(b)["cau"] if q["ma"] == "CH12"]
                self.tra(b, i, None) if ma else None
                t = self.go(b, "GMV hàng 2 là 60 RM", tt(x("so", hang(2), truong="gmv", cum="s2")), **({"cau": i} if ma else {"phan": "p1"}))
                self.assertEqual((t["trangthai"], [(y["cu"], y.get("chu"), y["cot"], y["moi"]) for y in t["so_doi"]]), ("cho_ap", [(None, "abc", "C", {"tien": "MYR", "so": 6000})]))
                self.ap(b, t)
                for i in self.hoi(self.xem(b)):
                    self.tra(b, i, "ghi")
                self.ghi(b)
                self.assertEqual((self.so("gmv")["S1", 15, "gmv"], [y[0] for y in self.dau()], self.goc()[-1]), (6000, [None], "GMV hàng 2 là 60 RM"))
                cau, = [json.loads(m) for m, in self.dc("SELECT giatri_moi FROM dieuchinh WHERE con_hieuluc = 1 AND truong = 'traloi_tudo' AND giatri_moi LIKE '%60 RM%'")]
                self.assertEqual([(y["cu"], y.get("chu")) for y in cau["so"]], [(None, "abc")])

    def test_go_hai_lan_cung_o(self):
        """Tệp ghi 100, gõ 90 rồi gõ lại 80 trong cùng tệp: "Trong tệp" vẫn là 100."""
        a = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        self.go_so(a, "GMV hàng 2 là 90 RM", 2)
        t = self.go(a, "GMV hàng 2 là 80 RM", tt(x("so", hang(2), truong="gmv", cum="s2")), phan="p1")
        self.assertEqual([y["cu"]["so"] for y in t["so_doi"]], [10000])

    def test_so_am_tep_sau(self):
        """Số đơn −3 gõ thành 25: tệp sau vẫn −3 thì dùng 25; số trong tệp đúng rồi thì theo cách cũ."""
        a = self.nap_doc((15, "Shop A", 100, -3), (16, "Shop A", 200, 5))
        self.go_so(a, "số đơn hàng 2 là 25", 2, "so_don", ma="CH12")
        self.ghi(a)
        b = self.nap_doc((15, "Shop A", 100, -3), (16, "Shop A", 200, 6), ten="b.csv")
        m = self.xem(b)
        self.assertEqual([i for i in self.hoi(m) if i.startswith("CH12")], [])
        for i in self.hoi(m):
            self.tra(b, i, "ghi")
        self.ghi(b)
        self.assertEqual((self.so("so_don")["S1", 15, "so_don"], len(self.dau())), (25, 1))

    def test_ghi_lai_khong_doi_gi(self):
        lo = self.loi_50()
        truoc = self.dc("SELECT id, con_hieuluc, giatri_cu, giatri_moi FROM dieuchinh ORDER BY id")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.dc("SELECT id, con_hieuluc, giatri_cu, giatri_moi FROM dieuchinh ORDER BY id"), self.so("gmv")["S1", 15, "gmv"]), (truoc, 5000))

    def test_tep_sau(self):
        """Tệp sau khác số gõ: giữ số gõ, báo, có việc chờ; vẫn lỗi như cũ thì giữ; đúng bằng số gõ thì hết dấu, đóng việc chờ."""
        a = self.loi_50()
        b = self.nap_doc((15, "Shop A", 77, 4), (16, "Shop A", 200, 5), ten="b.csv")
        self.assertEqual([(y["them"]["dong"][0]["sua_tay"], y["them"]["dong"][0]["tep"]) for y in self.xem(b)["bao"] if y["ma"] == "sua_tay_khac"], [(5000, 7700)])
        self.ghi(b)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.cho()), (5000, [(None, None, 5000, a)], [("xungdot_sua", "moi")]))
        self.nap_ghi((15, "Shop A", 50, 4), (16, "Shop A", 200, 5), ten="c.csv")
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.cho()), (5000, [], [("xungdot_sua", "daxuly")]))

    def test_go_thay_so_dang_co(self):
        """Tệp ghi 100, gõ 90: số nguồn là 100, tệp sau vẫn 100 thì giữ 90, không báo; đổi câu trả lời ở chính tệp đó thì theo câu mới."""
        hai = ((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        a = self.nap_doc(*hai)
        self.go_so(a, "GMV hàng 2 là 90 RM", 2)
        self.ghi(a)
        self.assertEqual(self.dau(), [(10000, None, 9000, a)])
        b = self.nap_doc(hai[0], (16, "Shop A", 200, 6), ten="b.csv")
        for q in self.hoi(self.xem(b)):
            self.tra(b, q, "ghi")
        self.assertEqual([y for y in self.xem(b)["bao"] if y["ma"] == "sua_tay_khac"], [])
        self.ghi(b)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.cho()), (9000, []))

    def test_go_lai_o_chinh_tep(self):
        lo = self.loi_50()
        self.go_so(lo, "GMV hàng 2 là 70 RM", 2)
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.dau(0), len(self.goc())), (7000, [(None, 5000, 7000, lo)], [(None, None, 5000, lo)], 1))

    def test_doi_sang_de_cho(self):
        lo = self.loi_50()
        q = next(q for q in self.xem(lo)["cau"] if q["ma"] == "CH12")
        self.tra(lo, q["id"], None)
        self.tra(lo, q["id"], "de_cho")
        self.ghi(lo, ghi_lai=True)
        self.assertEqual((self.so("gmv").get(("S1", 15, "gmv")), self.dau(), self.goc()), (None, [], []))

    def test_loai_bo(self):
        lo = self.loi_50()
        m = self.xem(lo)
        self.assertEqual(m["da_ghi"]["sua_tay"], 1)
        self.assertEqual(self.goi_api(lo, "loaibo", {"sua_tay": 1}).status_code, 200)
        self.assertEqual((self.so(), self.dau(), self.goc(), len(self.goc(0))), ({}, [], [], 1))

    def test_tep_sau_cung_go_so(self):
        self.loi_50()
        b = self.nap_doc((15, "Shop A", 77, 4), (16, "Shop A", 200, 5), ten="b.csv")
        self.go_so(b, "GMV hàng 2 là 70 RM", 2)
        self.assertEqual([y for y in self.xem(b)["bao"] if y["ma"] == "sua_tay_khac"], [])
        self.ghi(b)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.cho()), (7000, [(7700, 5000, 7000, b)], []))

    def test_hai_hang_cong(self):
        """60 và 40 cùng ngày, gõ 50 cho hàng 40 rồi cộng: ghi 110, tệp là 100."""
        lo = self.nap_doc((15, "Shop A", 60, 4), (15, "Shop A", 40, 3), (16, "Shop A", 200, 5))
        self.go_so(lo, "GMV hàng 3 là 50 RM", 3)
        q, = self.hoi(self.xem(lo))
        self.tra(lo, q, "cong")
        self.ghi(lo)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau()), (11000, [(10000, None, 11000, lo)]))
        b = self.nap_doc((15, "Shop A", 105, 7), (16, "Shop A", 200, 5), ten="b.csv")
        self.ghi(b)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.cho()), (11000, [("xungdot_sua", "moi")]))

    def test_don_vi_sau_khi_go_so(self):
        """Gõ số rồi mới gõ "theo nghìn": số nguồn là số đã nhân của tệp, số gõ giữ nguyên."""
        lo = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        self.go_so(lo, "GMV hàng 2 là 90 RM", 2)
        m = self.ap(lo, self.go(lo, "số ghi theo nghìn", tt(x("cach_doc", he_so=1000)), phan="p1"))
        while hoi := self.hoi(m):
            m = self.tra(lo, hoi[0], "dung")
        self.ghi(lo)
        self.assertEqual((self.so("gmv"), self.dau()), ({("S1", 15, "gmv"): 9000, ("S1", 16, "gmv"): 20_000_000}, [(10_000_000, None, 9000, lo)]))

    def test_so_don_va_quang_cao(self):
        lo = self.nap_doc((15, "Shop A", 100, 4, 7), (16, "Shop A", 200, 5, 8), cot=QC)
        self.go_so(lo, "GMV Max hàng 2 là 9 RM", 2, "qc_gmvmax")
        self.go_so(lo, "đơn hàng 3 là 6", 3, "so_don")
        self.ghi(lo)
        self.assertEqual((self.so("qc_gmvmax")["S1", 15, "qc_gmvmax"], self.so("so_don")["S1", 16, "so_don"], sorted(self.dau(), key=str)),
                         (900, 6, [(500, None, 600, lo), (700, None, 900, lo)]))

    def test_man_thay_so_cu_so_moi(self):
        """Câu gõ nào nêu số của câu đó: số trong tệp, chữ của ô lỗi, số mới; áp dụng xong vẫn còn để hiện (QĐ915)."""
        lo = self.nap_doc((15, "Shop A", "abc", 4), (16, "Shop A", 200, 5))
        t = self.go(lo, "GMV hàng 2 là 50 RM", tt(x("so", hang(2), truong="gmv", cum="s2")), ma="CH12")
        rut = lambda ds: [(y["hang"], y["cot"], y["truong"], y.get("chu"), y["cu"], y["moi"]) for y in ds]
        mot = [(2, "C", "gmv", "abc", None, {"tien": "MYR", "so": 5000})]
        self.assertEqual(rut(t["so_doi"]), mot)
        self.assertEqual(rut(self.ap(lo, t)["da_go"][t["id"]]["so"]), mot)
        t2 = self.go(lo, "đơn hàng 3 là 6", tt(x("so", hang(3), truong="so_don", cum="s2")), phan="p1")
        hai = [(3, "D", "so_don", None, {"tien": None, "so": 5}, {"tien": None, "so": 6})]
        self.assertEqual(rut(t2["so_doi"]), hai)
        m = self.ap(lo, t2)
        self.assertEqual({i: rut(y["so"]) for i, y in m["da_go"].items()}, {t["id"]: mot, t2["id"]: hai})
        self.ghi(lo)
        self.assertEqual(rut(self.xem(lo)["da_go"][t["id"]]["so"]), mot)

    def test_quang_cao_gop_chung(self):
        """02 cột quảng cáo chưa rõ loại, gõ 9 thay 7 ở 01 cột rồi chọn cộng: ghi 12, tệp là 10."""
        lo = self.nap_doc((15, "Shop A", 100, 4, 7, 3), (16, "Shop A", 200, 5, 8, 2), cot=(*BA, "qc_chung", "qc_cads"))
        self.go_so(lo, "quảng cáo hàng 2 là 9 RM", 2, "qc_chung")
        m = self.xem(lo)
        self.assertEqual(self.hoi(m), ["CH2::quangcao"])
        self.tra(lo, "CH2::quangcao", "cong")
        self.ghi(lo)
        self.assertEqual((sum(v for (_, n, _), v in self.so(*ghiso.QC).items() if n == 15), [(a, c) for a, _, c, _ in self.dau()]), (1200, [(1000, 1200)]))

    def test_bo_so_go_thi_tep_sau_theo_tep(self):
        lo = self.loi_50()
        q = next(q for q in self.xem(lo)["cau"] if q["ma"] == "CH12")
        self.tra(lo, q["id"], None)
        self.tra(lo, q["id"], "de_cho")
        self.ghi(lo, ghi_lai=True)
        b = self.nap_ghi((15, "Shop A", 77, 4), (16, "Shop A", 200, 5), ten="b.csv")
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], self.dau(), self.tt(b)), (7700, [], "xong"))

    def test_loai_bo_khi_tep_khac_chung_ngay(self):
        """Tệp sau đang giữ số gõ của tệp trước: không loại bỏ được, số gõ và dấu còn nguyên (TD-08)."""
        self.loi_50()
        b = self.nap_ghi((15, "Shop A", 77, 4), (16, "Shop A", 210, 5), ten="b.csv")
        r = self.goi_api(b, "loaibo", {"sua_tay": self.xem(b)["da_ghi"]["sua_tay"]})
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "con_lo_khac"))
        self.assertEqual((self.so("gmv"), [x[2] for x in self.dau()]), ({("S1", 15, "gmv"): 5000, ("S1", 16, "gmv"): 21000}, [5000]))

    def test_hong_giua_chung(self):
        """Lưu câu gốc hỏng thì số cũng không vào: cùng 01 giao dịch."""
        lo = self.nap_doc((15, "Shop A", "abc", 4))
        self.go_so(lo, "GMV hàng 2 là 50 RM", 2, ma="CH12")
        with mock.patch.object(ghiso, "_ghi_cau_go", side_effect=sqlite3.OperationalError("hỏng")):
            self.ghi(lo, 503)
        self.assertEqual((self.so(), self.dau(), self.goc()), ({}, [], []))
        self.ghi(lo)
        self.assertEqual((self.so("gmv")["S1", 15, "gmv"], len(self.goc())), (5000, 1))

    def test_de_cho_kem_ghi_chu(self):
        """Gõ để chờ: việc chờ giữ đúng câu người nạp đã gõ."""
        lo = self.nap_doc((15, "Shop A", "abc", 4), (16, "Shop A", 200, 5))
        self.ap(lo, self.go(lo, "để hỏi lại kế toán", tt(x("de_cho", hang(2))), ma="CH12"))
        self.ghi(lo)
        self.assertEqual([json.loads(d).get("ghichu") for d, in self.dc("SELECT dexuat_json FROM cuacho")], ["để hỏi lại kế toán"])

    def test_bang_so_sanh_co_dau(self):
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5))
        b = self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 210, 5), ten="b.csv")
        self.go_so(b, "GMV hàng 2 là 90 RM", 2)
        self.assertEqual([(d["ngay"][-2:], d["cot"], d["sau"], d.get("sua_tay", False)) for d in self.xem(b)["sosanh"]["dong"]], [("15", "gmv", 9000, True), ("16", "gmv", 21000, False)])
