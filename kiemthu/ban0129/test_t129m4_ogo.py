"""T129-M4: câu trả lời bằng ô gõ mở sẵn, nút "Ghi nhận phần đã rõ", dòng "Chờ xác nhận" (QĐ952, QĐ953, QĐ955, QĐ956, QĐ957), 04 chỗ sửa bố cục.

Màn vẽ bằng node từ kết quả đọc của máy chủ; trường máy chủ chưa trả thì điền tay đúng khuôn đã hẹn, và luôn thử cả lúc vắng trường.
AI giả, số bịa, tên giả, 0 mạng.
"""
import json
import re

from kiemthu.ban0129.test_t129h3_chepso import COT
from kiemthu.ban0129.test_t129m4_man04 import CSS, chu, ve
from kiemthu.ban0129.test_t129m4_suahieu import NenSua
from kiemthu.ban0129.test_t129tdc_thu import hang, ngay, x
from kiemthu.ban0129.test_t129tdd_caugo import BA_NGAY, tt
from maychu.hethong import xemso

TD5 = ["Ngày", "Shop", "GMV (RM)", "Số đơn", "Số tiền"]
CO_RO = [*BA_NGAY, (4, "Shop A", 40, 1)]        # 03 dòng đang hỏi tên shop, 01 dòng đã rõ: máy chủ trả `con_ro` đúng (QĐ955)
CHO = {"ma": "de_cho", "goiy": False, "ketqua": None}
XN = "console.log(JSON.stringify(VAO.v.ds.map(q => cnaXn({cau: VAO.v.ds.filter(y => y.nhom === q.nhom), phan: [], so_shop: q.so_shop || 3}, q))))"
DS = "console.log(JSON.stringify(cnaSl(VAO.v.r)))"


def cau(ma, so=21, chon=(), ly=None, **dl):
    return {"id": f"{ma}:T:{ly}", "ma": ma, "ly": ly, "so_dong": so, "con_lai": so, "chon": [*({"ma": c} for c in chon), CHO], "traloi": None, "ai": None, "lan_truoc": None, "da_go": None, "con_ro": True,
            "dulieu": {"trang": None, "cot": None, "tieu_de": None, "mau": None, "cac_cot": [], **dl}}


def cot2(tieu="Số tiền", ly="chua_biet", so=21, trang="Chi QC", cot="E", o=("50", "50", "50"), **dl):
    """Câu CH2 trả lời bằng ô gõ."""
    q = cau("CH2", so, ("gmv", "so_don", "khong_dung"), ly, **{"trang": trang, "cot": cot, "tieu_de": tieu, "cac_cot": [{"cot": cot, "tieu_de": tieu}], "lech": None, "qc": None, "truong": None,
            "hang_mau": [{"hang": i + 2, "cot": None, "o": [y], "o_cot": [cot]} for i, y in enumerate(o)], **dl})
    return q


def cc(*ten):
    """Các cột câu đang hỏi, theo tiêu đề trong tệp."""
    return [{"cot": "CDEFGHIJ"[i], "tieu_de": t} for i, t in enumerate(ten)]


def mau_ngay(*ds):
    return [{"shop": s, "ten": f"Shop {s}", "ngay": f"2026-{d[3:]}-{d[:2]}", "hang": [2] * n} for s, d, n in ds]


class NenOgo(NenSua):
    def d_(self, *cau_, **k):
        """Kết quả đọc thật của 01 tệp nhỏ, thay các câu hỏi bằng `cau_`."""
        if not hasattr(self, "_d"):
            self._d = self.xem(self.nap_doc(*BA_NGAY))
        return self._d | {"cau": list(cau_)} | k

    def hai_cot(self):
        return self.nap_trang(("Bán", [TD5, *([f"2026-12-{n:02d}", "Shop A", n * 100, n, n * 10] for n in range(1, 4))]))

    def them_cho(self, d, **k):
        """Máy chủ sẽ trả lựa chọn để chờ cho câu CH1, CH2."""
        return d | {"cau": [q | {"chon": [*(c for c in q["chon"] if c["ma"] != "de_cho"), CHO]} | k for q in d["cau"]]}


class KiemMoSan(NenOgo):
    def test_cau_that(self):
        """Cột chưa rõ nghĩa: ô gõ mở sẵn, không nút chọn, không "Trả lời khác", không "Đóng"; "Gửi" là nút chính (QĐ953)."""
        d = self.them_cho(self.xem(self.hai_cot()))
        self.man_(d, co=("Cột “Số tiền” thuộc khoản tiền gì?", "Trang tính “Bán” · 03 hàng", "Ghi nhận phần đã rõ", "Chờ xác nhận: 03 hàng ở cột “Số tiền”"),      # QĐ991
                  khong=("là số gì", "Số khác", "Không dùng cột này", "Trả lời khác", "Đóng", "Để 03 hàng chờ", "{"))      # QĐ991
        h = ve(d)
        self.assertEqual((h.count("<textarea"), h.count("data-cna-tl="), h.count("data-cna-chon=")), (1, 0, 1))
        self.assertIn('placeholder="Ví dụ: chi phí quảng cáo của Shop A"', h.replace("\u00a0", " "))
        self.assertRegex(h, r'class="btn btn-chinh" data-cna-tdgui="q:CH2:Bán:1:E" disabled')
        self.assertLess(h.index("<textarea"), h.index('class="cna-cx"'))
        k = "q:CH2:Bán:1:E"
        self.assertNotIn("disabled", re.search(r"<button[^>]*data-cna-tdgui[^>]*>", ve(d, nhap={k: "chi phí"})).group())

    def test_hoi_khoan_tien_hay_loai_so_lieu(self):
        """Cột tiền thì hỏi khoản tiền, còn lại hỏi loại số liệu (QĐ952)."""
        for q, mong in ((cot2(), "Cột “Số tiền” thuộc khoản tiền gì?"), (cot2("DT2", o=("5", "6", "7")), "Cột “DT2” thuộc loại số liệu gì?"), (cot2("Phí (RM)"), "Cột “Phí (RM)” thuộc khoản tiền gì?"),
                        (cot2("DT2", o=("RM 5", "RM 6", "")), "Cột “DT2” thuộc khoản tiền gì?"), (cot2("Màu nền", o=("5",)), "Cột “Màu nền” thuộc loại số liệu gì?"),
                        (cot2("Chi", o=("500đ",)), "Cột “Chi” thuộc khoản tiền gì?"), (cot2("Số đơn", "trung_ten", truong="so_don", cot="F", cac_cot=[{"cot": c, "tieu_de": "Số đơn"} for c in "DF"]), "02 cột cùng tên “Số đơn”. Cột F thuộc loại số liệu gì?"),
                        (cot2("Hủy", "trung_ten", truong="giatri_huy", cot="F", cac_cot=[{"cot": c, "tieu_de": "Hủy"} for c in "EF"]), "02 cột cùng tên “Hủy”. Cột F thuộc khoản tiền gì?")):
            with self.subTest(mong):
                self.man_(self.d_(q), co=(mong,), khong=("là số gì", "Số khác"))

    def test_ch1(self):
        q = cau("CH1", 21, ("quangcao_tieu", "chiso_shop", "doichieu", "giu_goc"), "loai", trang="Chi QC", cac_cot=[{"cot": c, "tieu_de": t} for c, t in zip("AB", ("Ngày", "Số tiền"))],
                hang_mau=[{"hang": 2, "o_cot": ["A", "B"], "o": ["2026-12-01", "10"]}])
        self.man_(self.d_(q), co=("Trang tính “Chi QC” thuộc loại số liệu gì?", "01/12 | 10", "Chờ xác nhận: 21 hàng ở trang tính “Chi QC”"), khong=("Giữ ở bản gốc", "Chỉ để đối chiếu Giữ", "Trả lời khác"))      # QĐ991
        self.man_(self.d_(q | {"dulieu": q["dulieu"] | {"trang": None}}), co=("Tệp này thuộc loại số liệu gì?",))

    def test_quang_cao_giu_nut(self):
        """Chọn giữa các cột quảng cáo vẫn bấm nút (QĐ924)."""
        q = cau("CH2", 58, ("E", "F"), None, trang="Bán", truong="qc_chung", tieu_de="Quảng cáo", cac_cot=[{"cot": c, "tieu_de": "Quảng cáo"} for c in "EF"])
        h = ve(self.d_(q))
        self.assertNotIn("<textarea", h)
        self.assertEqual((h.count("data-cna-tl="), h.count("data-cna-chon=")), (1, 3))

    def test_loi(self):
        """Hết hạn mức, AI lỗi: chữ đã gõ còn nguyên trong ô, gửi lại được; chưa hiểu: chữ đã gõ nằm ở phần đã đáp, ô trống (QĐ1002). Không nhắc tới nút có sẵn."""
        d = self.them_cho(self.xem(self.hai_cot()))
        go = {"id": "g", "cau": d["cau"][0]["id"], "phan": None, "goc": "tiền gì đó", "trangthai": "loi", "hieu": [], "thu": [], "hoi": None, "dung_lai_luc": None}
        for them, mong in (({"loi_ma": "chua_hieu", "chuoi": [{"hoi": None, "goi_y": [], "goc": "tiền gì đó"}]}, "Chưa hiểu câu này. Gõ rõ hơn: cột nào, hàng nào, là số gì."), ({"loi_ma": "ai_loi"}, "AI đang lỗi. Câu trả lời còn nguyên, gửi lại sau ít phút."),
                           ({"loi_ma": "het_hanmuc", "dung_lai_luc": "2026-12-22T14:00:00+07:00"}, "Gói AI đã hết hạn mức, dùng lại được lúc 14:00. Câu trả lời còn nguyên.")):      # QĐ991; không mời bấm nút không ghi được: QĐ1158
            with self.subTest(mong):
                self.man_(d | {"tudo": go | them}, co=(mong, "Ghi nhận phần đã rõ"), khong=("nút có sẵn", "Đóng"))
                h = ve(d | {"tudo": go | them})
                het = them["loi_ma"] == "chua_hieu"
                self.assertEqual((">tiền gì đó</textarea>" in h, "“tiền gì đó”" in h), (not het, het))
                self.assertEqual("disabled" in re.search(r"<button[^>]*data-cna-tdgui[^>]*>", h).group(), het)


class KiemNut(NenOgo):
    def test_con_ro(self):
        """Tệp không còn số nào rõ thì bỏ nút cùng 02 dòng dưới; nút chỉ hiện khi máy chủ báo còn số rõ (QĐ955, QĐ998)."""
        d = self.xem(self.nap_doc(*BA_NGAY))
        self.assertIs(d["cau"][0].pop("con_ro"), False, "cả 03 hàng cùng chờ tên shop: máy chủ báo không còn số nào rõ")      # QĐ991
        for k, co in (({}, False), ({"con_ro": True}, True), ({"con_ro": False}, False)):
            for gon in (False, True):
                with self.subTest(str(k), gon=gon):
                    t = "\n".join(chu(ve(d | {"cau": [d["cau"][0] | k]}, gon)))
                    for y in ("Ghi nhận phần đã rõ", "Chờ xác nhận: 03 hàng của “Tiệm X”", "01/12–03/12"):      # QĐ991
                        (self.assertIn if co or y[0] == "0" else self.assertNotIn)(y, t)
        self.assertNotIn("cna-cx", ve(d | {"cau": [d["cau"][0] | {"chon": [c for c in d["cau"][0]["chon"] if c["ma"] != "de_cho"]}]}), "máy chủ không cho để chờ thì không có nút")

    def test_vi_tri(self):
        """"Trả lời khác" cuối hàng nút; ô gõ khi mở nằm trên đường kẻ; nút ghi nhận là thứ cuối của thẻ."""
        d = self.xem(self.nap_doc(*CO_RO))
        k = "q:" + d["cau"][0]["id"]
        for v in ({}, {"nhap": {k: ""}}):
            h = ve(d, **v)
            cx = h.index('class="cna-cx"')
            self.assertLess(h.index("data-cna-tl="), cx)
            self.assertGreater(h.index("data-cna-chon=", cx), cx)
            self.assertNotIn("data-cna-chon=", h[h.index("data-cna-tl="):cx])
            if v:
                self.assertLess(h.index("<textarea"), cx)

    def test_bam_gui_de_cho(self):
        d = self.xem(self.nap_doc(*CO_RO))
        q = d["cau"][0]
        i = next(i for i, c in enumerate(q["chon"]) if c["ma"] == "de_cho")
        self.assertIn(f'data-cna-chon="{i}">Ghi', ve(d).replace("\u00a0", " "))
        r = self.nhan_nut(d, {"cnaCau": q["id"], "cnaChon": str(i)}, tra=[(200, d)])
        self.assertEqual(r["goi"], [["POST", "/congnap/lo/L1/traloi", {"cau": q["id"], "chon": "de_cho", "them": None}]])

    def test_chan_trang(self):
        """Bấm nút: phần rõ ở trên, phần chờ ở hàng dưới, nút Ghi sáng. Gõ để chờ một phần cũng vậy."""
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Shop A", 20, 1))
        d = self.tra(lo, "CH8::Tiệm X", "de_cho")
        self.man_(d, co=("01 dòng mới", "Chờ xác nhận: 01 hàng của “Tiệm X”"), khong=("01 hàng chờ",))      # QĐ991
        self.assertIn('class="cna-cxd"', ve(d))
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "ngày 1 là Shop A, bỏ ngày 2, ngày 3 để chờ", tt(x("shop", ngay(1), shop="Shop A"), x("hang", ngay(2), lay=False), x("de_cho", ngay(3))))
        self.man_(self.ap(lo, t), co=("01 dòng mới · 01 hàng không ghi", "Chờ xác nhận: 01 hàng của “Tiệm X”"))      # QĐ991

    def test_het_dong_ghi_duoc(self):
        d = self.tra(self.nap_doc(*BA_NGAY), "CH8::Tiệm X", "de_cho")
        self.man_(d, co=("Chưa có dòng nào ghi được", "Chờ xác nhận: 03 hàng của “Tiệm X”"), khong=("chờ xem lại",))      # QĐ991

    def test_bao_cot_cho(self):
        """Cột nằm lại trong tệp: nêu ở chân trang, dù không còn câu nào."""
        d = self.tra(self.nap_doc((1, "Tiệm X", 10, 1), (2, "Shop A", 20, 1)), "CH8::Tiệm X", "S1")
        b = lambda tr, so: {"ma": "cot_cho", "so": so, "them": {"trang": tr, "cot": "E", "tieu_de": "Số tiền", "so_dong": so, "tong": "50", "tien": None, "cau": f"CH2:{tr}:1:E"}}
        cho = lambda x: x | {"cho": xemso.gop_cho({y["them"]["cau"]: [[y["them"]["trang"], None, [[2, y["so"] + 1]]]] for y in x["bao"]}, x["cau"], x["bao"])}          # máy chủ đếm, màn chỉ hiện
        self.man_(cho(d | {"bao": [b("Bán", 2)]}), co=("02 dòng mới", "Chờ xác nhận: 02 hàng ở cột “Số tiền”"))      # QĐ991
        q = cot2(trang="Bán", so=2) | {"con_lai": 0, "traloi": {"chon": "de_cho", "them": None, "boi": "nguoi"}}
        b1 = b("Bán", 2)
        b1["them"]["cau"] = q["id"]
        t = self.man_(cho(d | {"cau": [q], "bao": [b1]}), co=("Chờ xác nhận: 02 hàng ở cột “Số tiền”",))      # QĐ991
        self.assertEqual(t.count("ở cột “Số tiền”"), 1, "câu để chờ và cột nằm lại là 01 phần")
        self.man_(cho(d | {"bao": [b("Shop A", 2), b("Shop B", 3)]}), co=("Chờ xác nhận: 05 hàng ở cột “Số tiền”",))      # QĐ991


class KiemChuCho(NenOgo):
    def test_bang(self):
        """Từng câu: số dòng trước, chỗ chưa rõ sau; dòng nhỏ dưới (bảng chữ của QĐ955)."""
        ng_ = lambda *ds: [f"2026-{d[3:]}-{d[:2]}" for d in ds]
        qc = lambda *ds: [{"trang": t, "cot": c, "tieu_de": n, "tien": "MYR", "so": 1} for t, c, n in ds]
        ds = [
            (cau("CH1", trang="Chi QC", tu="2026-12-01", den="2026-12-21"), "21 hàng ở trang tính “Chi QC”", "01/12–21/12"),      # QĐ991
            (cot2(tong="3972.94", tien="MYR"), "21 hàng ở cột “Số tiền”", "Trang tính “Chi QC” · tổng 3.972,94 MYR"),      # QĐ991
            (cot2(), "21 hàng ở cột “Số tiền”", "Trang tính “Chi QC”"),      # QĐ991
            (cot2("Hủy (RM)", "trung_ten", 58, None, "F", truong="giatri_huy", cac_trang=["Shop A", "Shop B", "Shop C"], tong="574.2", tien="MYR"), "58 hàng ở cột F “Hủy (RM)”", "03 trang tính · tổng 574,20 MYR"),      # QĐ991
            (cau("CH2", 58, ("E",), "quangcao", qc=qc((None, "E", "Quảng cáo"), (None, "F", "C Ads"))), "58 hàng ở 02 cột quảng cáo", "“Quảng cáo” và “C Ads”"),      # QĐ991
            (cau("CH2", 21, ("E",), "quangcao", qc=qc(("Shop A", "E", "Quảng cáo"), ("Chi QC", "B", "Số tiền")), dong_mau=mau_ngay(("A", "01/12", 1))) | {"so_shop": 1}, "21 hàng của Shop A ở 02 cột quảng cáo", "Trang tính “Shop A” và “Chi QC”"),      # QĐ991
            (cau("CH2", 58, ("E",), "quangcao", qc=qc((None, "E", "Quảng cáo khác"), (None, "F", "GMV Max"), (None, "G", "C Ads"))), "58 hàng ở 03 cột quảng cáo", "“Quảng cáo khác”, “GMV Max”, “C Ads”"),      # QĐ991
            (cau("CH3", 39, shop=[{"ten": "Shop A", "ten_tep": "A", "tien": "MYR", "so_dong": 21}, {"ten": "Shop C", "ten_tep": "C", "tien": "MYR", "so_dong": 18}], dong=[], khai=None, cac_cot=cc("GMV", "Hủy", "Quảng cáo")), "39 hàng ở cột GMV, Hủy, Quảng cáo", "Chưa rõ loại tiền · Shop A 21 hàng · Shop C 18 hàng"),      # QĐ1010
            (cau("CH3", 19, ly="khac_khai", shop=[], dong=[{"ghi": "USD"}], khai={"ten": "Shop B", "tien": "MYR"}, cac_cot=cc("GMV", "Hủy", "Quảng cáo")), "19 hàng ở cột GMV, Hủy, Quảng cáo", "Shop B · tệp ghi USD · shop khai MYR"),      # QĐ1010
            (cau("CH5", 4, ly="tuan_shop", shop={"ten": "Shop B"}, ngay=ng_("16/11", "23/11", "30/11", "07/12"), so_ngay=4), "04 hàng của Shop B", "16/11, 23/11, 30/11, 07/12"),      # QĐ991
            (cau("CH6", 6, thieu="shop", hang=[3, 4, 5, 6, 7, 8]), "06 hàng trống tên shop", "Hàng 3 đến hàng 8"),      # QĐ991
            (cau("CH6", 2, thieu="ngay", hang=[3, 4]), "02 hàng trống ngày", "Hàng 3, hàng 4"),      # QĐ991
            (cau("CH7", 4, ly="ngoai", trang="Shop B", hang=[26, 27, 28, 29], so_hang=4), "04 hàng nằm ngoài bảng", "Trang tính Shop B · hàng 26 đến hàng 29"),      # QĐ991
            (cau("CH7", 1, ly="tong", trang="Shop A", hang=[23], so_hang=1, cong={}), "01 hàng cộng không khớp", "Trang tính Shop A · hàng 23"),      # QĐ991
            (cau("CH8", 18, ly="ten_la", ten_tep="Shop Mới", tu="2026-12-01", den="2026-12-18", shop=[]), "18 hàng của “Shop Mới”", "01/12–18/12"),      # QĐ991
            (cau("CH8", 4, ly="da_ngung", ten_tep="Shop C", tu="2026-12-15", den="2026-12-18", shop=[{"ten": "Shop C", "ngung": "2026-12-14"}]), "04 hàng của Shop C", "15/12–18/12 · sau ngày ngừng"),      # QĐ991
            (cau("CH9", 18, ten_tep="Shop C", shop=[{"ten": "Shop C"}]), "18 hàng của Shop C", "Chưa khai công ty"),      # QĐ991
            (cau("CH10", 4, ten="Shop B", som_nhat="2026-12-01", tu="2026-12-01", den="2026-12-04"), "04 hàng của Shop B", "01/12–04/12 · trước ngày hiệu lực"),      # QĐ991
            (cau("CH11", 19, ly="lech_co", ten="Shop B", lan=30, gmv_don={"so": 3000}, gmv_don_thuong={"so": 100}), "19 hàng ở cột GMV, Số đơn", "Shop B · GMV/đơn cao gấp 30 lần thường ngày"),      # QĐ1010
            (cau("CH11", 2, ly="don_0", cac_cot=cc("GMV", "Số đơn"), dong_mau=mau_ngay(("A", "01/12", 1), ("A", "02/12", 1))), "02 hàng ở cột GMV, Số đơn", "Có GMV nhưng 0 đơn · Shop A 01/12, 02/12"),      # QĐ1010
            (cau("CH11", 2, ly="huy_qua_don", cac_cot=cc("Số đơn", "Đơn hủy", "Đơn hoàn"), dong_mau=mau_ngay(("A", "01/12", 1), ("A", "02/12", 1))), "02 hàng ở cột Số đơn, Đơn hủy, Đơn hoàn", "Đơn hủy, hoàn nhiều hơn số đơn · Shop A 01/12, 02/12"),      # QĐ1010
            (cau("CH11", 3, ly="huy_qua_gmv", cac_cot=cc("GMV", "Hủy", "Hoàn"), dong_mau=mau_ngay(("A", "04/12", 1), ("B", "11/12", 1), ("C", "16/12", 1))), "03 hàng ở cột GMV, Hủy, Hoàn", "Hủy, hoàn lớn hơn GMV · Shop A 04/12 · Shop B 11/12 · Shop C 16/12"),      # QĐ1010
            (cau("CH11", 3, ly="qc_tong", cac_cot=cc("Quảng cáo", "GMV Max", "C Ads"), dong_mau=mau_ngay(("A", "03/12", 1), ("B", "07/12", 1), ("B", "14/12", 1))), "03 hàng ở 03 cột quảng cáo", "Shop A 03/12 · Shop B 07/12, 14/12"),      # QĐ1010
            (cau("CH14", 8, (1, 1000), tieu_de="GMV", ten_shop="Shop B", cac_cot=cc("GMV", "Hủy", "Quảng cáo")), "08 hàng ở cột GMV, Hủy, Quảng cáo", "Shop B · chưa rõ ghi đủ hay theo nghìn"),      # QĐ1010
            (cau("CH14", 8, (1, 1000), tieu_de="GMV", ten_shop="Shop B", cac_cot=cc("GMV", "Hủy", "Hoàn", "C Ads", "GMV Max", "GMV")), "08 hàng ở cột GMV, Hủy, Hoàn, C Ads…", "Shop B · chưa rõ ghi đủ hay theo nghìn"),      # QĐ1010
            (cau("CH3", 8, ly="chon_lai", shop=[{"ten": "Shop B", "ten_tep": "B", "tien": "MYR", "so_dong": 8}], dong=[], khai=None, cac_cot=cc("GMV", "Hủy", "Quảng cáo")), "08 hàng ở cột GMV, Hủy, Quảng cáo", "Shop B · chưa rõ loại tiền"),      # QĐ1010
            (cau("CH14", 18, (1, 1000), tieu_de="GMV", ten_shop=None), "18 hàng ở cột GMV", "Chưa rõ ghi đủ hay theo nghìn"),      # QĐ991
            (cau("CH14", 18, (1, 1000), tieu_de="GMV", ten_shop="Shop C"), "18 hàng ở cột GMV", "Shop C · chưa rõ ghi đủ hay theo nghìn"),      # QĐ991
            (cau("CH14", 18, (1, 1000, 1000000), tieu_de="GMV", ten_shop="Shop C"), "18 hàng ở cột GMV", "Shop C · chưa rõ đơn vị tiền"),      # QĐ991
            (cau("CH16", 5, ly="hang", nhom="chiso_shop", so_ngay=2, so_shop=1, dong_mau=mau_ngay(("B", "10/12", 3), ("B", "15/12", 2))), "05 hàng của Shop B", "10/12 có 03 hàng · 15/12 có 02 hàng"),      # QĐ991
            (cau("CH16", 19, ly="trang", so_ngay=19, ngay_lech=0, so_shop=1, bang=[{"trang": ["Shop B"]}, {"trang": ["Tổng hợp"]}], dong_mau=mau_ngay(("B", "10/12", 2))), "19 hàng của Shop B", "Trang tính “Shop B” và “Tổng hợp”"),      # QĐ991
            (cau("CH16", 58, ly="trang", so_ngay=58, ngay_lech=2, so_shop=3, bang=[], dong_mau=[y | {"lech": ["gmv"]} for y in mau_ngay(("B", "05/12", 2), ("A", "12/12", 2))]), "02 dòng lệch số", "Shop B 05/12 · Shop A 12/12"),
        ]
        ra = json.loads(json.dumps(ve({}, viec=XN, ds=[q | {"nhom": i} for i, (q, _, _) in enumerate(ds)])).replace("\\u00a0", " ").replace("\\u2060", ""))
        for (q, a, b), y in zip(ds, ra):
            with self.subTest(a + " / " + b):
                self.assertEqual(y, [a, b])
        hai = [cau("CH16", 5, ly="hang", nhom=n, so_ngay=2, so_shop=1, dong_mau=mau_ngay(("B", "10/12", 3), ("B", "15/12", 2))) | {"nhom": 1} for n in ("chiso_shop", "quangcao")]
        self.assertEqual(ve({}, viec=XN, ds=hai), [["05 hàng doanh số của Shop B", "10/12, 15/12"], ["05 hàng quảng cáo của Shop B", "10/12, 15/12"]])      # QĐ991

    def test_tong_cot(self):
        """Tổng của cột lấy ở phần báo của máy chủ, theo mã câu; vắng loại tiền thì không ghi mã; cột đếm thì không nêu."""
        q = cot2()
        b = lambda **k: {"bao": [{"ma": "cot_cho", "so": 21, "them": {"trang": "Chi QC", "cot": "E", "tieu_de": "Số tiền", "so_dong": 21, "cau": q["id"], **k}}]}
        self.man_(self.d_(q, **b(tong="2900.5", tien="MYR")), co=("Trang tính “Chi QC” · tổng 2.900,50 MYR",))
        self.man_(self.d_(q, **b(tong="2900", tien=None)), co=("Trang tính “Chi QC” · tổng 2.900,00",))
        self.man_(self.d_(q, **b(tong="2900", tien="MYR", cau="CH2:khac")), khong=("tổng 2.900",))
        dem = cot2("DT2", o=("5", "6"))
        self.man_(self.d_(dem, **b(tong="11", tien=None, cau=dem["id"])), khong=("tổng 11",))

    def test_mot_phan(self):
        """Trả lời được một phần thì chỉ nêu phần còn lại; hàng đã trả lời có số dòng."""
        lo = self.nap_doc(*BA_NGAY)
        m = self.ap(lo, self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A"))))
        self.man_(m, co=("Shop A 01/12 · 01 hàng", "Chờ xác nhận: 02 hàng của “Tiệm X”", "02/12–03/12"))      # QĐ991

    def test_tien_chua_ghi(self):
        """Loại tiền phần mềm chưa ghi được: đầu trang, chân trang cùng khuôn (QĐ35)."""
        d = self.tra(self.nap_doc((1, "Tiệm X", 10, 1), (2, "Shop A", 20, 1)), "CH8::Tiệm X", "S1")
        b = lambda *ds: {"ma": "tien_chua_ghi", "so": sum(y[1] for y in ds), "them": {"cac_trang": [], "dong": [{"tien": "THB", "shop": s, "ten": f"Shop {s}", "so_dong": n} for s, n in ds]}}
        self.man_(d | {"bao": [b(("B", 19))]}, co=("Chưa ghi: 19 hàng của Shop B, tiền THB", "Chưa ghi: 19 hàng tiền THB"), khong=("19 hàng chờ", "Chờ xác nhận"))      # QĐ991
        cho = lambda n, c: {"ma": "cho", "so": n, "them": {"so_ngay": 1, "ngay": [], "cung_tien": c}}
        self.man_(d | {"bao": [b(("A", 2)), cho(3, 2)], "cho": [{"cau": "", "ma": None, "so_dong": 1}]}, co=("Chờ xác nhận: 01 hàng Chưa ghi: 02 hàng của Shop A, tiền THB",))      # QĐ991
        self.man_(d | {"bao": [b(("A", 2)), cho(2, 2)]}, co=("Chưa ghi: 02 hàng của Shop A, tiền THB",))      # QĐ991
        self.man_(d | {"bao": [b(("A", 20), ("B", 19), ("C", 19))]}, co=("Chưa ghi: 58 hàng của 03 shop, tiền THB",))      # QĐ991


class KiemNhacLai(NenOgo):
    def go_cot(self, goc, *tra):
        lo = self.hai_cot()
        self.go(lo, goc, tt(*tra), ma="CH2")
        return self.them_cho(self.xem(lo))

    def test_khoan_tien(self):
        """AI nhắc lại khoản, shop, ngày, số dòng, số tiền; đang xem lại thì chỉ còn "Đúng, áp dụng", "Sửa lại" (QĐ953)."""
        d = self.go_cot("giá trị hủy", x("nghia_cot", cot="E", truong="giatri_huy"))
        self.assertEqual(d["tudo"]["trangthai"], "cho_ap", d["tudo"])
        self.man_(d, co=("Giá trị hủy / Shop A · 01/12–03/12 | 3 | 60,00", "Số tiền (MYR)", "Đúng, áp dụng", "Sửa lại"), khong=("Ghi nhận phần đã rõ", "Chưa ghi"))
        t = json.loads(json.dumps(d["tudo"]).replace("giatri_huy", "qc_chung"))
        self.man_(d | {"tudo": t}, co=("Chi phí quảng cáo / Shop A · 01/12–03/12 | 3 | 60,00", "Số tiền (MYR)", "Đúng, áp dụng", "Sửa lại"), khong=("Ghi nhận phần đã rõ", "Chưa ghi"))

    def test_khong_phai_tien(self):
        d = self.go_cot("là đơn hủy", x("nghia_cot", cot="E", truong="don_huy"))
        self.man_(d, co=("Ghi vào | Hàng | Đơn hủy", "Đơn hủy / Shop A · 01/12–03/12 | 3 | 60"), khong=("Số tiền (",))      # QĐ991

    def test_khong_dung(self):
        d = self.go_cot("không dùng cột này", x("nghia_cot", cot="E", truong="khong_dung"))
        self.man_(d, co=("Không ghi | 3",))

    def test_chua_co_cho_ghi(self):
        """Khoản phần mềm chưa có chỗ ghi: chỉ cột đó nằm lại, số khác vẫn ghi (QĐ956)."""
        d = self.go_cot("Tiền thuê kho", x("de_cho", ly="chua_co_cho"))
        self.assertEqual((d["cau"][0]["dulieu"]["tong"], d["cau"][0]["dulieu"]["tien"]), ("60", None), "tổng nay do máy chủ trả ngay ở câu hỏi (QĐ955)")
        d["cau"][0]["dulieu"]["tien"] = "MYR"
        self.man_(d, co=("Chưa ghi: cột “Số tiền”, tiền thuê kho, tổng 60,00 MYR", "Phần mềm chưa có chỗ ghi khoản này. Số nằm lại trong tệp, các số khác vẫn ghi.", "Đúng, áp dụng"), khong=("kèm câu đã gõ", "Ghi nhận phần đã rõ"))

    def test_xet_theo_ma_ly_do_khong_do_chu(self):
        """Câu gõ có hay không có chữ "chờ" đều không quyết định: máy chủ trả mã lý do thì "Chưa ghi", không có mã thì "Chờ xác nhận" (QĐ955, QĐ956)."""
        d = self.go_cot("tiền thuê kho, chờ kế toán xem", x("de_cho", ly="chua_co_cho"))
        self.man_(d, co=("Chưa ghi: cột “Số tiền”", "Phần mềm chưa có chỗ ghi khoản này."), khong=("Chờ xác nhận: 03",))
        d = self.go_cot("kế toán xem lại", x("de_cho"))
        self.man_(d, co=("Chờ xác nhận: 03 hàng ở cột “Số tiền”",), khong=("Chưa ghi", "chưa có chỗ ghi"))      # QĐ991

    def test_xep_theo_ngay(self):
        lo = self.nap_doc(*BA_NGAY)
        self.go(lo, "ngày 1 là Shop A, bỏ ngày 2, ngày 3 để chờ", tt(x("de_cho", ngay(3)), x("hang", ngay(2), lay=False), x("shop", ngay(1), shop="Shop A")))
        t = self.man_(self.xem(lo))
        self.assertLess(t.index("Shop A | 01/12"), t.index("ghi | 02/12"))
        self.assertLess(t.index("ghi | 02/12"), t.index("ghi chú | 03/12"))


class KiemDoi(NenOgo):
    def test_cau_ai_da_tra_loi(self):
        """Bấm Đổi ở câu AI đã trả lời: có "Trả lời khác" (QĐ915, QĐ939); gửi thì hỏi lại câu đó trước rồi mới nhận chữ."""
        d = self.xem(self.nap_doc(*CO_RO))
        q = d["cau"][0] | {"con_lai": 0, "traloi": {"chon": "S1", "them": None, "boi": "ai"}}
        m = d | {"cau": [q]}
        h = ve(m, doi=q["id"])
        self.assertEqual(h.count("data-cna-tl="), 1)
        self.assertLess(h.index("data-cna-tl="), h.index('class="cna-cx"'))
        self.assertIn("<textarea", ve(m, doi=q["id"], nhap={"q:" + q["id"]: ""}))
        self.assertNotIn("data-cna-tl=", ve(m))
        r = self.nhan_nut(m, {"cnaDoi": q["id"]}, {"cnaTl": "q:" + q["id"]}, {"go": "đều là Shop B"}, {"cnaTdgui": "q:" + q["id"]}, tra=[(200, d), (200, {"id": "1"}), (200, d)])
        self.assertEqual([y[1:] for y in r["goi"]], [["/congnap/lo/L1/traloi", {"cau": q["id"], "chon": None, "them": None, "ca": True}], ["/congnap/lo/L1/tudo", {"goc": "đều là Shop B", "cau": q["id"]}], ["/congnap/lo/L1/doc"]])

    def test_may_chu_nhan(self):
        """Đúng 02 lời gọi trên, gửi vào máy chủ thật: nhận được chữ gõ."""
        lo = self.nap_doc(*BA_NGAY)
        self.tra(lo, "CH8::Tiệm X", "S1")
        self.tra(lo, "CH8::Tiệm X", None)
        self.assertEqual(self.go(lo, "đều là Shop B", tt(x("shop", shop="Shop B")))["trangthai"], "cho_ap")


class KiemDanhSach(NenOgo):
    R = {"lonap_id": "L1", "nhom": "a", "ten_hienthi": "Tệp thử.xlsx", "trangthai_day": "da_day", "trangthai": "xong", "doc": {"trangthai": "da_ghi", "so_dong": 26}}

    def sl(self, **k):
        h = ve({}, viec=DS, r=self.R | k)
        t = " ".join(chu(h))
        self.assertNotRegex(t, r"undefined|null|\{")
        return h, t

    def test_hang_cho(self):
        c = {"cau": "CH2:Bán:1:E", "ma": "CH2", "trang": "Bán", "cot": "E", "tieu_de": "Số tiền", "so_dong": 21}
        h, t = self.sl(cho=[c])
        self.assertIn("Chờ xác nhận: / 21 hàng ở cột “Số tiền”", t)      # QĐ991
        self.assertIn('data-cna-toi="CH2:Bán:1:E"', h)
        h, t = self.sl(cho=[c, c | {"cau": "CH8::X", "ma": "CH8", "cot": None, "tieu_de": None}])
        self.assertIn("Chờ xác nhận: / 02 câu", t)
        self.assertIn('data-cna-toi="CH2:Bán:1:E"', h, "bấm tới câu đầu tiên")
        self.assertIn("Chờ xác nhận: / 04 hàng", self.sl(cho=[c | {"ma": "CH8", "cot": None, "tieu_de": None, "so_dong": 4}])[1])      # QĐ991
        self.assertIn("21 hàng ở trang tính “Bán”", self.sl(cho=[c | {"ma": "CH1", "cot": None, "tieu_de": None}])[1])      # QĐ991

    def test_hang_cho_neu_cot(self):
        """Câu chỉ nghi một số cột thì danh sách nạp cũng nêu tên cột (QĐ1010); lần ghi cũ chưa lưu tên cột thì như trước."""
        c = {"trang": "Bán", "cot": None, "tieu_de": None, "so_dong": 19}
        for them, mong in (({"ma": "CH3", "cau": "CH3:Bán:1", "ly": None, "cac_cot": cc("GMV", "Hủy")}, "19 hàng ở cột GMV, Hủy"), ({"ma": "CH3", "cau": "CH3:Bán:1"}, "19 hàng chưa rõ loại tiền"),
                           ({"ma": "CH14", "cau": "CH14:Bán:1", "ly": None, "tieu_de": "GMV", "cot": "C", "cac_cot": cc("GMV")}, "19 hàng ở cột GMV"),
                           ({"ma": "CH11", "cau": "CH11::S2:co", "ly": "lech_co", "cac_cot": cc("Hủy (RM)", "Quảng cáo (RM)"), "cot_lech": [{"truong": "giatri_huy"}, {"truong": "qc_chung"}]}, "19 hàng ở cột Hủy, Quảng cáo"),
                           ({"ma": "CH11", "cau": "CH11::x", "ly": "qc_tong", "cac_cot": cc("Quảng cáo", "GMV Max", "C Ads")}, "19 hàng ở 03 cột quảng cáo")):
            with self.subTest(mong):
                self.assertIn("Chờ xác nhận: / " + mong, self.sl(cho=[c | them])[1])

    def test_hang_cho_neu_cot_that(self):
        """Đường thật: để chờ câu loại tiền rồi ghi, danh sách nạp nêu cột."""
        lo = self.nap_trang(("Bán", [["Ngày", "Shop", "GMV", "Số đơn"], ["2026-12-01", "Shop A", 100, 1], ["2026-12-02", "Shop A", "RM 500", 5]]))
        self.tra(lo, next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH3"), "de_cho")
        self.ghi(lo)
        r = next(y for y in self.c.get("/api/congnap/lo").json()["ds"] if y["lonap_id"] == lo)
        self.assertEqual([(c["ma"], c["cac_cot"]) for c in r["cho"]], [("CH3", [{"cot": "C", "tieu_de": "GMV"}])])
        self.assertIn("Chờ xác nhận: / 01 hàng ở cột GMV", " ".join(chu(ve({}, viec=DS, r=r))))

    def test_vang_truong(self):
        for k in ({}, {"cho": None}, {"cho": []}, {"cho": [{"cau": "a", "so_dong": 1}], "doc": {"trangthai": "hoi", "so_cau": 1}}):
            with self.subTest(str(k)):
                self.assertNotIn("cna-slc", self.sl(**k)[0])

    def test_chu_la(self):
        h, _ = self.sl(cho=[{"cau": 'a"><b', "ma": "CH2", "trang": "T", "cot": "E", "tieu_de": "<i>x", "so_dong": 1}])
        self.assertNotIn("<i>x", h)
        self.assertNotIn('"><b"', h)


class KiemBoCuc(NenOgo):
    def test_dien_thoai_bon_nut(self):
        """Từ 04 nút trong ô gõ: không ép hẹp làm mất chữ ở điện thoại."""
        self.assertIn(".mb .cna-q.d .cna-td .n:has(.btn:nth-of-type(4)) .btn{flex:1 0 auto", CSS)

    def test_ten_shop_dinh_ngay(self):
        lo = self.nap_doc(*BA_NGAY)
        m = self.ap(lo, self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A"))))
        self.assertIn("Shop\u00a0A\u00a001/12", ve(m))

    def test_dong_cho_ten_shop_khong_gay(self):
        """Dòng nhỏ của phần chờ: tên shop ngắn đứng liền số hàng, số ngày; tên dài vẫn được xuống dòng."""
        dai = "Shop Mỹ Phẩm Chăm Sóc Da Selangor"
        s = lambda t, n: {"shop": t, "ten": t, "ten_tep": t, "tien": "MYR", "so_dong": n}
        ds = [cau("CH3", 39, shop=[s("Shop A", 21), s(dai, 18)], cac_cot=cc("GMV")), cau("CH11", 2, ly="don_0", cac_cot=cc("GMV"), dong_mau=mau_ngay(("A", "01/12", 1), ("A", "02/12", 1)))]
        a, b = (y[1] for y in ve({}, viec=XN, ds=[q | {"nhom": i} for i, q in enumerate(ds)]))
        self.assertIn("Shop\u00a0A\u00a021", a)
        self.assertIn(dai + " 18", a)
        self.assertIn("Shop\u00a0A\u00a001/12", b)

    def test_khong_nen_do_khong_thanh_mep(self):
        cx = "\n".join(d for d in CSS.splitlines() if ".cna-cx" in d or ".cna-slc" in d)
        self.assertNotRegex(cx, r"border-left|background|--do|--hong")

    def test_dien_thoai_nut_rong_theo_chu(self):
        """Hàng 02 nút trong ô gõ ở mọi khổ điện thoại: rộng theo chữ, không chia đôi làm chữ sát mép nút."""
        self.assertIn(".mb .cna-td .n .btn,.mb .cna-q.d .cna-td .n .btn{flex:1 0 auto;", CSS)
        self.assertNotRegex(CSS, r"\.mb [^{}]*\.cna-td \.n \.btn\{flex:1 1 0")


class KiemTienKhongTen(NenOgo):
    TIEN = {"dong": [], "khai": None}

    def dong(self, so, *shop):
        q = cau("CH3", so, ("MYR", "VND"), shop=[{"shop": f"S{s}", "ten": f"Shop {s}", "ten_tep": s, "tien": "MYR", "so_dong": n} for s, n in shop], cac_cot=cc("GMV"), **self.TIEN) | {"nhom": 1}
        return [y.replace("\u00a0", " ") for y in ve({}, viec=XN, ds=[q])[0]]

    def test_cong_du(self):
        """Câu loại tiền nêu cả dòng trống tên shop, cộng đủ số dòng của câu (QĐ955)."""
        self.assertEqual(self.dong(3, ("A", 1), ("B", 1)), ["03 hàng ở cột GMV", "Chưa rõ loại tiền · Shop A 01 hàng · Shop B 01 hàng · 01 hàng trống tên shop"])      # QĐ1010
        self.assertEqual(self.dong(5, ("A", 3)), ["05 hàng ở cột GMV", "Chưa rõ loại tiền · Shop A 03 hàng · 02 hàng trống tên shop"], "01 shop và dòng không tên: không gán hết cho shop đó")      # QĐ1010
        self.assertEqual(self.dong(39, ("A", 21), ("C", 18)), ["39 hàng ở cột GMV", "Chưa rõ loại tiền · Shop A 21 hàng · Shop C 18 hàng"])      # QĐ1010
        self.assertEqual(self.dong(19, ("B", 19)), ["19 hàng ở cột GMV", "Shop B · chưa rõ loại tiền"])      # QĐ1010
        self.assertEqual(self.dong(4)[1], "Chưa rõ loại tiền")
        self.assertEqual(self.dong(12, *((s, 2) for s in "ABCDE"))[1], "Chưa rõ loại tiền · Shop A 02 hàng · Shop B 02 hàng · Shop C 02 hàng · Shop D 02 hàng… · 02 hàng trống tên shop")      # QĐ1010

    def test_tep_that(self):
        """Đường thật: 03 dòng không ghi loại tiền, 01 dòng trong đó trống tên shop; dòng thứ tư ghi RM nên vẫn còn số để ghi."""
        lo = self.nap_trang(("Bán", [["Ngày", "Shop", "GMV", "Số đơn"], ["2026-12-01", "Shop A", 100, 1], ["2026-12-02", None, 350, 4], ["2026-12-03", "Shop B", 200, 2], ["2026-12-04", "Shop A", "RM 500", 5]]))
        d = self.xem(lo)
        q = next(y for y in d["cau"] if y["ma"] == "CH3")
        self.assertEqual((q["so_dong"], [(s["ten_tep"], s["so_dong"]) for s in q["dulieu"]["shop"]]), (3, [("Shop A", 1), ("Shop B", 1)]))
        self.man_(d | {"cau": [q]}, co=("Chờ xác nhận: 03 hàng ở cột GMV", "Chưa rõ loại tiền · Shop A 01 hàng · Shop B 01 hàng · 01 hàng trống tên shop"))      # QĐ991

    def test_da_tra_loi_mot_phan(self):
        """Đường thật: đã gõ để chờ 02 ngày đầu thì chỉ đếm trên số dòng còn hỏi."""
        r = [["2026-12-01", "Shop A", 100, 1], ["2026-12-02", None, 350, 4], ["2026-12-03", "Shop B", 200, 2], ["2026-12-04", "Shop A", "RM 500", 5], ["2026-12-05", None, 360, 4]]
        lo = self.nap_trang(("Bán", [["Ngày", "Shop", "GMV", "Số đơn"], *r]))
        self.man_(self.xem(lo), co=("Shop A 01 hàng · Shop B 01 hàng · 02 hàng trống tên shop",))      # QĐ991
        d = self.ap(lo, self.go(lo, "ngày 1 và 2 để chờ", tt(x("de_cho", {"tu": "2026-12-01", "den": "2026-12-02"})), ma="CH3"))
        q = next(y for y in d["cau"] if y["ma"] == "CH3")
        self.assertEqual((q["so_dong"], q["con_lai"]), (4, 2))
        self.man_(d, co=("Chờ xác nhận: 02 hàng ở cột GMV", "Chưa rõ loại tiền · Shop B 01 hàng · 01 hàng trống tên shop"), khong=("03 hàng trống tên shop",))      # QĐ991


class KiemMayChuMoi(NenOgo):
    """Các trường máy chủ thêm cho dòng "Chờ xác nhận" và bảng mẫu (QĐ955): đường thật."""
    TD = ["Ngày", "Shop", "GMV (RM)", "Số đơn", "Số tiền"]

    def test_bang_mau_cot_hoi_o_cuoi(self):
        """Bảng mẫu có Ngày, GMV và cột đang hỏi; cột đang hỏi luôn đứng cuối và không bao giờ bị cắt, kể cả khi nằm trước GMV hoặc máy chủ gửi thừa cột."""
        d = self.xem(self.hai_cot())
        self.man_(d, co=("Hàng | Ngày | GMV (RM) | Số tiền\n2 | 01/12 | 100 | 10\n3 | 02/12 | 200 | 20\n4 | 03/12 | 300 | 30\n",))
        self.assertEqual([b for b in d["bao"] if b["ma"] == "cot_bo"], [])
        self.man_(d, khong=("Cột không dùng",))
        q = d["cau"][0]
        mau = lambda cot, *o: d | {"cau": [q | {"dulieu": q["dulieu"] | {"hang_mau": [{"hang": 2, "cot": None, "o_cot": cot, "o": list(o)}]}}]}
        self.man_(mau(["A", "E", "C"], "2026-12-01", "10", "100"), co=("Hàng | Ngày | GMV (RM) | Số tiền\n2 | 01/12 | 100 | 10\n",))
        thua = mau(["A", "B", "C", "D", "E"], "2026-12-01", "Shop A", "100", "1", "10")
        for gon, dau in ((False, "Hàng | Ngày | Shop | GMV (RM) | Số tiền"), (True, "Hàng | Ngày | Shop | Số tiền")):
            self.assertIn(dau, chu(ve(thua, gon)))

    def test_tong_khi_chua_tra_loi(self):
        d = self.xem(self.hai_cot())
        self.assertEqual((d["cau"][0]["dulieu"]["tong"], d["cau"][0]["dulieu"]["tien"]), ("60", None))
        self.man_(d, co=("Chờ xác nhận: 03 hàng ở cột “Số tiền” Trang tính “Bán” · tổng 60,00\n",))      # QĐ991
        lo = self.nap_trang(("Bán", [[*self.TD[:4], "DT2"], *([f"2026-12-{n:02d}", "Shop A", n * 100, n, n + 4] for n in (1, 2, 3))]))
        d = self.xem(lo)
        self.assertEqual(d["cau"][0]["dulieu"]["tong"], "18")
        self.man_(d, khong=("tổng",))      # cột đếm thì không nêu tổng tiền

    def test_chua_ghi_mot_phan_khong_neu_tong_ca_cot(self):
        """Gõ cho 01 trong 03 ngày: tổng của cả cột không phải số nằm lại nên không nêu; gõ cho cả 03 ngày thì nêu."""
        lo = self.hai_cot()
        self.go(lo, "ngày 1 kế toán xem lại", tt(x("de_cho", ngay(1), ly="chua_co_cho")), ma="CH2")
        self.man_(self.xem(lo), co=("Chưa ghi: cột “Số tiền”, ngày 1 kế toán xem lại Phần mềm chưa có chỗ ghi",), khong=("kế toán xem lại, tổng",))
        self.go(lo, "kế toán xem lại", tt(x("de_cho", ly="chua_co_cho")), ma="CH2")
        self.man_(self.xem(lo), co=("Chưa ghi: cột “Số tiền”, kế toán xem lại, tổng 60,00 ",))

    def test_don_vi_neu_ten_shop(self):
        """Câu đơn vị: 01 shop thì nêu tên, nhiều shop thì không."""
        td = ["Ngày", "Shop", "GMV (RM, nghìn)", "Số đơn"]
        for shop, ten, mong in (("Shop A", "Shop A", "Shop A · chưa rõ ghi đủ hay theo nghìn"), ("Shop B", None, "Chưa rõ ghi đủ hay theo nghìn")):
            with self.subTest(shop):
                self.doCleanups()
                self.setUp()
                d = self.xem(self.nap_trang(("Bán", [td, ["2026-12-01", "Shop A", 100, 1], ["2026-12-02", shop, 200, 2]])))
                q = next(y for y in d["cau"] if y["ma"] == "CH14")
                self.assertEqual(q["dulieu"]["ten_shop"], ten)
                self.man_(d | {"cau": [q | {"con_ro": True}]}, co=(f"Chờ xác nhận: 02 hàng ở cột GMV (RM, nghìn) {mong}\n",))      # QĐ991

    def test_som_hon_hieu_luc_neu_khoang(self):
        self.dc("UPDATE shop SET hieuluc_tu = '2026-12-20'")
        d = self.xem(self.nap_doc(*((n, "Shop A", 10, 1) for n in (1, 2, 3, 4))))
        q = next(y for y in d["cau"] if y["ma"] == "CH10")
        self.assertEqual((q["dulieu"]["tu"], q["dulieu"]["den"]), ("2026-12-01", "2026-12-04"))
        dong = ve({}, viec=XN, ds=[q | {"nhom": 1}])[0]
        self.assertEqual([y.replace("\u00a0", " ").replace("\u2060", "") for y in dong], ["04 hàng của Shop A", "01/12–04/12 · trước ngày hiệu lực"])      # QĐ991


class KiemXepNgay(NenOgo):
    def test_cau_da_tra_loi(self):
        """Câu đã trả lời: các ý xếp theo ngày, không theo thứ tự AI trả; ý không có ngày đứng sau."""
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "ngày 3 để chờ, bỏ ngày 2, ngày 1 là Shop A", tt(x("de_cho", ngay(3)), x("hang", ngay(2), lay=False), x("shop", ngay(1), shop="Shop A")))
        self.man_(self.ap(lo, t), co=("Shop A 01/12, bỏ 02/12, để chờ 03/12",))

    def test_go_hai_lan(self):
        """Gõ ngày sau trước, ngày trước sau: vẫn xếp theo ngày."""
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "ngày 3 là Shop B", tt(x("shop", ngay(3), shop="Shop B"))))
        self.man_(self.ap(lo, self.go(lo, "ngày 1 và 2 là Shop A", tt(x("shop", {"tu": "2026-12-01", "den": "2026-12-02"}, shop="Shop A")))), co=("Shop A 01/12–02/12, Shop B 03/12",))
