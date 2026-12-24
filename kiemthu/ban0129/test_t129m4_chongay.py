"""T129-M4: câu "ngày không ghi năm" và "ngày, tháng viết lẫn" có nút "Ghi nhận phần đã rõ": số đã rõ ghi trước, các hàng chưa rõ ngày nằm ở "Chờ xác nhận",
trả lời sau thì chỉ ghi thêm (QĐ956, QĐ957, QĐ998).

AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
from kiemthu.ban0129 import test_t129c1_tong as c1t
from kiemthu.ban0129.test_t129m4_man04 import chu, ve

COT = ("ngay", "shop", "gmv", "so_don")
RO = [(f"2026-12-{n}", "Shop A", 100 + n, 2) for n in range(14, 18)]
NAM = [(f"{n}/12", "Shop B", 50 + n, 1) for n in range(18, 21)]
DAO = [(f"0{n}/08/2026", "Shop B", 50 + n, 1) for n in (3, 5, 7)]
SO_A = {("S1", n, "gmv"): (100 + n) * 100 for n in range(14, 18)}


class KiemChoNgay(c1t.NenTong):
    def cau5(self, lo):
        return [q for q in self.xem(lo)["cau"] if q["ma"] == "CH5"]

    def cho(self, lo):
        return [(q["ma"], q["cot"], q["so_dong"]) for q in next(x for x in self.lo()["ds"] if x["lonap_id"] == lo).get("cho") or ()]

    def test_ghi_phan_ro_roi_tra_loi_sau(self):
        for ten, hang, lua, tra, ngay in (("thiếu năm", NAM, [2026, 2025, "nam_khac", "de_cho"], 2026, range(18, 21)), ("ngày, tháng lẫn", DAO, ["dm", "md", "de_cho"], "dm", (3, 5, 7))):
            with self.subTest(ten):
                self.doCleanups()
                self.setUp()
                lo = self.nap_ky((COT, RO), (COT, hang))
                q, = self.cau5(lo)
                self.assertEqual(([c["ma"] for c in q["chon"]], q["con_ro"], q["so_dong"], self.xem(lo)["duoc_ghi"]), (lua, True, 3, False))
                x = self.tra(lo, q["id"], "de_cho")
                self.assertEqual((self.hoi(x), x["duoc_ghi"], x["so_dong_ghi"], [b["so"] for b in x["bao"] if b["ma"] == "cho"]), ([], True, 4, [3]))
                self.ghi(lo)
                self.assertEqual((self.so("gmv"), self.cho(lo)), (SO_A, [("CH5", "A", 3)]))
                viec = lambda: self.sql("Dulieu_Chinh", "SELECT loi, trangthai FROM cuacho WHERE lonap_id = ?", lo)
                self.assertEqual(viec(), [("CH5", "moi")] * 3)
                self.tra(lo, q["id"], tra)
                self.ghi(lo, ghi_lai=True)
                self.assertEqual(self.so("gmv"), SO_A | {("S2", n, "gmv"): (50 + v) * 100 for n, v in zip(ngay, range(18, 21) if hang is NAM else ngay)}, "chỉ ghi thêm, không trùng")
                self.assertEqual((self.cho(lo), viec()), ([], [("CH5", "daxuly")] * 3))

    def test_cung_mot_bang(self):
        """01 bảng có hàng ghi năm, có hàng không: chỉ các hàng không ghi năm nằm lại."""
        lo = self.nap_ky(COT, [("14/12/2026", "Shop A", 10, 1), ("15/12/2026", "Shop A", 11, 1), ("16/12", "Shop A", 12, 1)])
        q, = self.cau5(lo)
        self.tra(lo, q["id"], "de_cho")
        self.ghi(lo)
        self.assertEqual((self.so("gmv"), self.cho(lo)), ({("S1", 14, "gmv"): 1000, ("S1", 15, "gmv"): 1100}, [("CH5", "A", 1)]))

    def test_hai_cau_cung_cho(self):
        lo = self.nap_ky((COT, RO), (COT, NAM), (COT, DAO))
        for q in self.cau5(lo):
            x = self.tra(lo, q["id"], "de_cho")
        cum = "06 hàng ở cột “Ngày”"          # 02 câu cùng 01 cột: gộp 01 cụm, chân trang và danh sách cùng số (QĐ955)
        for gon in (False, True):
            t = "\n".join(chu(ve(x, gon)))
            self.assertEqual((t.count(f"Chờ xác nhận: {cum}"), t.count("ở cột “Ngày”")), (1, 1), t)
        self.ghi(lo)
        self.assertEqual((self.so("gmv"), self.cho(lo)), (SO_A, [("CH5", "A", 6)]))
        r = next(y for y in self.lo()["ds"] if y["lonap_id"] == lo)
        h = ve({}, viec="console.log(JSON.stringify(cnaSlCho(VAO.v.r)))", r=r)
        self.assertIn(cum, " ".join(chu(h)))
        self.assertIn(f'data-cna-toi="{r["cho"][0]["cau"]}"', h, "bấm thì tới câu đầu tiên")

    def test_khong_con_so_nao_ro(self):
        """Cả tệp chưa rõ ngày: không có số để ghi trước, màn không hiện nút."""
        for hang in (NAM, DAO):
            q, = self.cau5(self.nap_ky(COT, hang, ten=f"{len(hang[0][0])}.csv"))
            self.assertIs(q["con_ro"], False)
