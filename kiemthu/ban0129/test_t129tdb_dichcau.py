"""TD-b (QĐ915, QĐ917, QĐ35, QĐ1000): đề gửi AI dịch câu gõ tự do và vòng hỏi. AI giả, số bịa, tên giả, 0 mạng.

Chốt: đề không có danh sách shop, mã shop đang khai; chữ đã che trong bản nhìn thì câu gõ cũng che; AI không trả số; sai khuôn thì hỏi lại đúng 01 lần;
hết hạn mức thì giữ câu gõ."""
import json
from unittest import mock

from kiemthu.ban0129.test_t129b2_xemso import SHOP_DU
from kiemthu.ban0129.test_t129h3_chepso import TD
from kiemthu.ban0129.test_t129tdc_thu import NenThu, ngay, ngay_la, x
from maychu.hethong import tinhthu, xemso
from maychu.hethong.mohinh import bannhin, dichcau, traloi, tudo


def js(*ds):
    return json.dumps({"thaotac": list(ds)}, ensure_ascii=False)


def ht(cau, *goi_y, chua_ro=False):
    return {"hoi_them": {"cau": cau, "goi_y": list(goi_y), "chua_ro_them": chua_ro}}


HOI = json.dumps(ht("Đó là shop nào?", "Shop A"), ensure_ascii=False)


class NenDich(NenThu):
    def dich(self, ma, goc, *tra, truoc=(), bi=None, ten_tep="so.xlsx", gon=None):
        """Gõ `goc` cho câu `ma`; `truoc` = [(câu AI đã hỏi trước đó hoặc None, câu đã gõ)], câu hỏi ngay trước `goc` là phần tử lẻ cuối; `tra` = các câu AI giả trả lần lượt, None = hết hạn mức."""
        man, xem, tra = self.man(), self.xem(self.r), list(tra)
        self.truoc = xem
        self.q = next(q for q in xem.kq["cau"] if q["ma"] == ma)
        self.cau = next(q for q in man["cau"] if q["id"] == self.q["id"])
        nhin = bannhin.ban_nhin(self.b)
        nhin["bi_danh"] |= bi or {}
        self.pv, self.de = tinhthu.pham_vi(xem, self.q, nhin["bi_danh"]), []

        def hoi_ai(s):
            self.de.append(s)
            y = tra.pop(0)
            return (y, None) if y is not None else (None, "het_hanmuc")
        thu = lambda ds, g, cum: tinhthu.thu(self.tinh, self.xem, self.q, self.truoc, self.r["traloi"], {}, g, ds, cum, "g1")
        *truoc, vua = [*truoc, None] if not truoc or isinstance(truoc[-1], tuple) else truoc
        return dichcau.dich([*({"hoi": h, "goi_y": [], "goc": g} for h, g in truoc), {"hoi": vua, "goi_y": [], "goc": goc}], self.cau, self.q, self.pv, nhin, ten_tep, hoi_ai, thu, gon)


class KiemDe(NenDich):
    def test_khong_gui_shop_dang_khai(self):
        self.mo(ngay_la(), shop=[{**s, "ten": f"Gian hàng riêng {i}", "ma": f"MASHOP{i}"} for i, s in enumerate(SHOP_DU)])
        ra = self.dich("CH8", "tới ngày 10 là shop số một", HOI)
        self.assertEqual((ra["thaotac"], ra["loi_ma"], ra["hoi"]), (None, None, {"cau": "Đó là shop nào?", "goi_y": ["Shop A"], "chua_ro_them": False}))
        self.assertNotIn("Gian hàng riêng", self.de[0])
        self.assertNotIn("MASHOP", self.de[0])
        for c in ("Tiệm X", "tới ngày 10 là shop số một", "19 dòng", "hàng 2–20", "2026-12-01 tới 2026-12-19", '{"s1": "10"}'):
            self.assertIn(c, self.de[0])

    def test_trong_tran_va_du_truong(self):
        self.mo([TD, *([f"2026-12-{d:02d}", f"Tiệm {i} " + "x" * 40, i * 7 + d, 1] for i in range(200) for d in range(1, 20))])
        self.dich("CH8", "a" * tudo.GOC_TOIDA, HOI)
        self.assertLessEqual(len(self.de[0]), bannhin.DE_TOIDA)
        self.assertLessEqual(len(dichcau.DAN), bannhin.LOI_DAN_TOIDA)
        for f in tudo.CHI_SO:
            self.assertIn(f"{f} (", dichcau.DAN)
        for ma in tudo.THAOTAC:
            self.assertIn(f'"ma": "{ma}"', dichcau.DAN)
        self.assertNotIn("@", dichcau.DAN)

    def test_nhieu_cau_khong_quet_lap(self):
        """200 tên shop chưa rõ = 200 câu: dòng của mỗi câu chỉ tính 01 lần, không quét lại cả tệp cho từng cặp câu."""
        lan, goc = [0], xemso._Xem.khoa_cua

        def dem(x_, q):
            lan[0] += id(q) not in x_._khoa
            return goc(x_, q)
        with mock.patch.object(xemso._Xem, "khoa_cua", dem):
            self.mo([TD, *([f"2026-12-{d:02d}", f"Tiệm {i}", i * 7 + d, 1] for i in range(200) for d in (1, 2))])
        self.assertLess(lan[0], 200 * 10)

    def test_chi_gui_trang_dang_hoi(self):
        pv = {"shop": [], "phan": ["A"], "trang": {"A": {}, "B": {}}, "dong": [{"trang": "A", "hang": 2, "nhom": 0, "ten": None, "ngay": None, "hoi": True}]}
        nhin = {"bi_danh": {}, "de": [{"sheet": ["A"], "chu": "CHU TRANG A"}, {"sheet": ["B"], "chu": "CHU TRANG B"}]}
        s, _ = dichcau.de([{"hoi": None, "goi_y": [], "goc": "bỏ hàng 2"}], [], None, None, pv, {}, nhin, "so.xlsx")
        self.assertIn("CHU TRANG A", s)
        self.assertNotIn("CHU TRANG B", s)

    def test_vi_du_trong_loi_dan_dung_khuon(self):
        """Ví dụ trong lời dặn phải qua đúng cổng đọc khuôn, nếu không là dạy AI trả sai."""
        ngoac = [d.partition("→ ")[2] for d in dichcau.DAN.splitlines() if "→ {" in d]
        self.assertEqual(len(ngoac), 4)
        pv = {"chon": [], "phan": ["T"], "trang": {"T": {"khuon": "chiso_shop_ngay"}}, "dong": [{"ten": "Shop A"}], "shop": [], "bi_danh": {}}
        for s in ngoac:
            self.assertEqual(tudo.doc(s, [{"ma": "s1"}, {"ma": "s2"}], pv)[1], [], s)


class KiemChe(NenDich):
    def test_thay_bi_danh(self):
        bi = {"[mã che 1]": "Nguyễn Văn Ví Dụ", "[mã che 2]": "Ví Dụ"}
        self.assertEqual(dichcau.thay("của NGUYEN  van ví dụ và Ví dụ, không phải Ví dụng", bi), "của [mã che 1] và [mã che 2], không phải Ví dụng")

    def test_cau_go_duoc_che_va_doi_lai(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "tới ngày 10 là tiệm hoa mẫu", *[js(x("shop", ngay(1, 10), shop="[mã che 91]"))] * 2, bi={"[mã che 91]": "Tiệm Hoa Mẫu"})
        self.assertNotIn("hoa mẫu", self.de[0].lower())
        self.assertIn("[mã che 91]", self.de[0])
        self.assertEqual((ra["loi_ma"], ra["goc"]), ("chua_hieu", "tới ngày 10 là tiệm hoa mẫu"), "không shop đang khai nào khớp")
        self.assertIn("không shop đang khai nào khớp “[mã che 91]”", self.de[1])
        self.assertNotIn("hoa mẫu", self.de[1].lower(), "lý do gửi lại cũng che")
        self.assertEqual([c["chu"] for c in ra["cum"]], ["10"], "số trong mã che không phải số người gõ")


class KiemVong(NenDich):
    DUNG = x("shop", ngay(1, 10), shop="Shop A")

    def test_sai_khuon_hoi_lai_dung_01_lan(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "tới ngày 10 là Shop A", "không phải JSON", js(self.DUNG))
        self.assertEqual((ra["thaotac"], ra["luot"], ra["loi_ma"]), ([self.DUNG], 2, None))
        self.assertNotIn("sai khuôn. Viết lại", self.de[0])
        self.assertIn("sai khuôn. Viết lại", self.de[1])
        ra = self.dich("CH8", "tới ngày 10 là Shop A", "hỏng", "hỏng", js(self.DUNG))
        self.assertEqual((ra["thaotac"], ra["luot"], ra["loi_ma"], ra["goc"]), (None, 2, "chua_hieu", "tới ngày 10 là Shop A"))

    def test_ai_tra_so_thay_ma_cum(self):
        """AI ghi thẳng con số thay mã cụm: từ chối, không có đường nào để số AI viết đi vào kho."""
        self.mo(ngay_la())
        for cum in (200, "200", "s9"):
            with self.subTest(cum=cum):
                sai = js({"ma": "so", "cho": ngay(5), "truong": "gmv", "cum": cum})
                ra = self.dich("CH8", "ngày 5 GMV là 200", sai, sai)
                self.assertEqual((ra["thaotac"], ra["loi_ma"]), (None, "chua_hieu"))

    def test_het_han_muc_giu_cau_go(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "tới ngày 10 là Shop A", None)
        self.assertEqual((ra["thaotac"], ra["loi_ma"], ra["luot"], ra["goc"]), (None, "het_hanmuc", 1, "tới ngày 10 là Shop A"))

    def test_go_tiep_sau_khi_ai_hoi(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "là Shop A", js(self.DUNG), truoc=[(None, "tới ngày 10"), "Đó là shop nào?"])
        self.assertEqual((ra["goc"], ra["thaotac"]), ("tới ngày 10\nlà Shop A", [self.DUNG]))
        self.assertIn('NGƯỜI NẠP: "tới ngày 10"\nBẠN HỎI: "Đó là shop nào?"\nNGƯỜI NẠP: "là Shop A"', self.de[0])

    def test_lua_chon_doi_ve_ma_that(self):
        """Mã lựa chọn có tên cột thì AI chỉ thấy mã ngắn; nhận về phải ra đúng mã thật."""
        pv = {"shop": [{"ma": "S1"}]}
        chon = dichcau.lua_chon({"chon": [{"ma": m} for m in ("S1", "cot:T!E", "cot:T!F", "de_cho", "theo_shop")]}, pv)
        self.assertEqual(chon, {"cot1": "cot:T!E", "cot2": "cot:T!F", "de_cho": "de_cho"})

    def test_chon_de_cho(self):
        self.mo(ngay_la())
        ra = self.dich("CH8", "để chờ hết", js({"ma": "chon", "chon": "de_cho"}))
        self.assertEqual(ra["thaotac"], [{"ma": "chon", "chon": "de_cho"}])
        ra = self.dich("CH8", "S1", js({"ma": "chon", "chon": "S1"}), js({"ma": "chon", "chon": "S1"}))
        self.assertIsNone(ra["thaotac"], "mã shop không nằm trong danh sách AI được chọn")

    def test_ly_do_cho(self):
        """Khoản chưa có chỗ ghi có mã riêng; đang chờ xác nhận thì không có mã; mã lạ thì từ chối (QĐ955, QĐ956)."""
        self.mo(ngay_la())
        self.assertEqual(self.dich("CH8", "phí đóng gói", js(x("de_cho", ly="chua_co_cho")))["thaotac"], [x("de_cho", ly="chua_co_cho")])
        self.assertEqual(self.dich("CH8", "kế toán xem lại", js(x("de_cho")))["thaotac"], [x("de_cho")])
        self.assertIsNone(self.dich("CH8", "phí đóng gói", *[js(x("de_cho", ly="khac"))] * 2)["thaotac"])

    def test_noi_voi_tinh_thu(self):
        """Đường đủ: câu gõ → AI giả → tính thử → đúng số."""
        self.mo(ngay_la())
        ra = self.dich("CH8", "tới ngày 10 là Shop A, còn lại là Shop B", js(self.DUNG, x("shop", {"con_lai": True}, shop="Shop B")))
        kq = tinhthu.thu(self.tinh, self.xem, self.q, self.truoc, self.r["traloi"], {}, ra["goc"], ra["thaotac"], ra["cum"], "g1")
        self.assertEqual(self.so(self.nhan(kq)), {"Shop A": (10, 5500), "Shop B": (9, 13500)})


class KiemMoTa(NenDich):
    """Câu nào cũng phải có lời hỏi, mọi lựa chọn đều có nghĩa, để AI không phải đoán mã."""
    def test_moi_loai_cau(self):
        pv = {"shop": [], "phan": ["T"], "trang": {"T": {}}, "dong": [{"trang": "T", "hang": 2, "nhom": 0, "ten": None, "ngay": None, "hoi": True}]}
        for ma in (f"CH{i}" for i in range(1, 17) if i != 14):
            if ma in traloi._GIAO:
                continue
            s = dichcau._dang_hoi({"ma": ma, "chon": []}, None, pv, {"de_cho": "de_cho"}, json.dumps, str)
            with self.subTest(ma):
                self.assertIn("CÂU ĐANG HỎI: ", s)
                self.assertIn("để các dòng này chờ, chưa ghi", s)
