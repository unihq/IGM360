"""Tệp đã ghi mà còn hàng để chờ: mở lại tệp vẫn thấy dòng "Chờ xác nhận" ở chân trang, như trước khi ghi (QĐ955, QĐ956). Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_chuduyet import chu, ve
from kiemthu.ban0129.test_t129m4_decho import HAI, NGAY, SO, shop_a
from kiemthu.ban0129.test_t129m4_gopcau import NenGop
from kiemthu.ban0129.test_t129m4_ngangngay import DON, GMV, KiemNgangNgay
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import xemso

MOT = [[NGAY[0], "Shop A", 100, 4], [NGAY[1], "Shop A", 200, 5], ["2026-12-17", "Shop A", 300, 6], ["2026-12-16", "Shop A", 400, 7]]
RO = ("Ngày", "Shop", "GMV (RM)", "Số đơn")          # tiêu đề có loại tiền: không câu hỏi nào
hang4 = x("de_cho", {"hang": [[4, 4]]})


class KiemChoDaGhi(NenGop):
    def bang(self, hang, td=("Ngày", "Shop", "GMV", "Số đơn")):
        return self.nap_gop(("T", hang), td=[*td], truong=SO)

    def chan(self, m, gon=False):
        """Chữ ở khối chân trang."""
        return " ".join(chu('<div class="' + ve(m, gon).rsplit('<div class="the cna-c', 1)[1]))

    def cuoi(self, m, gon=False):
        """Phần từ "Chờ xác nhận:" ở chân trang; không có thì ''."""
        d = self.chan(m, gon)
        return d[d.index("Chờ xác nhận:"):] if "Chờ xác nhận:" in d else ""

    def soat(self, lo, m, mong, so=None):
        """Trước khi ghi, ngay sau khi ghi, mở lại, danh sách lần nạp: cùng 01 dòng chờ, ở cả máy tính và điện thoại. `so` = số hàng của từng phần."""
        for gon in (False, True):
            self.assertTrue(self.cuoi(m, gon).startswith(mong), self.cuoi(m, gon))
        self.assertEqual([y["so_dong"] for y in m["cho"]], so or [y["so_dong"] for y in m["cho"]])
        self.ghi(lo)
        sau = self.xem(lo)
        r = next(y for y in self.c.get("/api/congnap/lo").json()["ds"] if y["lonap_id"] == lo)
        self.assertEqual((sau["cho"], r["cho"]), (m["cho"], m["cho"]))
        if len(m["cho"]) == 1:
            self.assertIn(mong.removeprefix("Chờ xác nhận: "), " ".join(chu(ve({}, viec="console.log(JSON.stringify(cnaSl(VAO.v.r)))", r=r))))
        self.assertEqual((sau["trangthai"], sau["nhap"]), ("da_ghi", None))
        for gon in (False, True):
            with self.subTest(dien_thoai=gon):
                self.assertIn("Đã ghi ", self.chan(sau, gon))
                self.assertTrue(self.cuoi(sau, gon).startswith(mong), self.chan(sau, gon))

    def test_go_o_sua_cach_hieu(self):
        lo = self.bang(MOT, RO)
        t = self.go(lo, "để chờ hàng 4", tt(hang4), phan="p1")
        self.soat(lo, self.ap(lo, t), "Chờ xác nhận: 01 hàng")

    def test_bam_nut_o_cau_hoi(self):
        lo = self.bang(HAI)
        self.soat(lo, self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho"), "Chờ xác nhận: 04 hàng ở cột GMV")

    def test_go_o_cau_hoi(self):
        lo = self.bang(HAI)
        i = self.hoi(self.xem(lo))[0]
        m = self.ap(lo, self.go(lo, "Shop A để chờ, còn lại MYR", tt(shop_a, x("cach_doc", {}, tien="MYR")), cau=i))
        self.soat(lo, m, "Chờ xác nhận: 02 hàng ở cột GMV")

    def test_hai_hang(self):
        lo = self.bang(MOT, RO)
        self.soat(lo, self.ap(lo, self.go(lo, "để chờ hàng 4, 5", tt(x("de_cho", {"hang": [[4, 5]]})), phan="p1")), "Chờ xác nhận: 02 hàng", [2])

    def test_da_tra_loi_roi_cho_mot_hang(self):
        """Câu loại tiền 04 hàng đã trả lời MYR, sau đó gõ để chờ hàng 4: chỉ hàng 4 còn số nằm lại."""
        lo = self.bang(HAI)
        self.tra(lo, self.hoi(self.xem(lo))[0], "MYR")
        self.soat(lo, self.ap(lo, self.go(lo, "để chờ hàng 4", tt(hang4), phan="p1")), "Chờ xác nhận: 01 hàng", [1])

    def test_cho_ca_cau_roi_cho_mot_hang(self):
        """Đã để chờ cả câu 04 hàng, gõ thêm hàng 4: vẫn 04 hàng khác nhau, không thành 05."""
        lo = self.bang(HAI)
        self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho")
        m = self.ap(lo, self.go(lo, "để chờ hàng 4", tt(hang4), phan="p1"))
        self.assertEqual(sum(y["so_dong"] for y in m["cho"]), 4, m["cho"])
        self.soat(lo, m, "Chờ xác nhận: 0")

    def test_hai_cot_hai_phan(self):
        """01 hàng chờ ở 02 cột: mỗi cột 01 phần."""
        q = lambda i, cot, **k: {"id": i, "ma": "CH4", "so_dong": 9, "chon": [], "dulieu": {"trang": "T", "cot": cot, "tieu_de": k.get("ten")}}
        gop = lambda hang, *cau: [(y["cau"], y["tieu_de"], y["so_dong"], y.get("so_cau")) for y in xemso.gop_cho({i: [["T", None, [[a, b]]]] for i, (a, b) in hang.items()}, [*cau], [])]
        self.assertEqual(gop({"a": (2, 5), "b": (5, 6)}, q("a", "C", ten="GMV"), q("b", "D", ten="Hủy")), [("a", "GMV", 4, None), ("b", "Hủy", 2, None)])
        self.assertEqual(gop({"a": (2, 5), "b": (5, 6)}, q("a", "C", ten="GMV"), q("b", "C", ten="GMV")), [("a", "GMV", 5, 2)], "cùng cột: hàng 5 đếm 01 lần")
        self.assertEqual(gop({"a": (2, 5), "": (8, 8)}, q("a", "C", ten="GMV")), [("a", "GMV", 4, None), ("", None, 1, None)], "hàng không thuộc câu nào")

    def test_go_hang_de_cho_o_cau_shop(self):
        """KT-0129-166: gõ "hàng 3 để chờ" ở câu shop lạ, câu ô shop trống; ghi xong danh sách lần nạp vẫn nêu hàng đó."""
        for ten, ma, mong in (("Tiệm X", "CH8", "Chờ xác nhận: 01 hàng của “Tiệm X”"), ("", "CH6", "Chờ xác nhận: 01 hàng")):
            with self.subTest(ma):
                self.doCleanups(); self.setUp()
                lo = self.bang([[NGAY[0], ten, 100, 4], [NGAY[1], ten, 200, 5], ["2026-12-17", "Shop A", 300, 6]], RO)
                i, = self.hoi(self.xem(lo))
                self.assertEqual(i[:3], ma)
                viec = x("shop", {"hang": [[2, 2]]}, shop="Shop A") if ten else x("dien_trong", {"hang": [[2, 2]]}, truong="shop", shop="Shop A")
                m = self.ap(lo, self.go(lo, "hàng 2 là Shop A, hàng 3 để chờ", tt(viec, x("de_cho", {"hang": [[3, 3]]})), cau=i))
                self.soat(lo, m, mong, [1])

    def test_ghi_du_thi_khong_co(self):
        lo = self.bang(MOT, RO)
        self.ghi(lo)
        self.assertEqual(self.cuoi(self.xem(lo)), "")


class KiemChoBangNgang(KiemNgangNgay):
    """Bảng ngang 04 ngày: Shop B để chờ là 01 hàng của tệp, không phải 04 dòng số liệu."""
    def test_mot_hang(self):
        lo = self.ngang(["GMV (RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5], "Shop B": [100, 5]})
        m = self.ap(lo, self.go_y(lo, "Shop B để chờ", [x("de_cho", {"ten": "Shop B"})], phan="p1"))
        self.assertEqual([(y["cau"], y["so_dong"]) for y in m["cho"]], [("", 1)])
        self.ghi(lo)
        self.assertEqual([y["so_dong"] for y in self.xem(lo)["cho"]], [1])


for ten in [y for y in dir(KiemNgangNgay) if y.startswith("test_")]:          # chỉ mượn cách dựng tệp
    if ten not in KiemChoBangNgang.__dict__:
        setattr(KiemChoBangNgang, ten, None)
del KiemNgangNgay
