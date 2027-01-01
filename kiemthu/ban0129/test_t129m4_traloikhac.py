"""T129-M4: "Trả lời khác" – ô gõ câu trả lời tự do trên trang đọc 01 tệp (QĐ915, QĐ917).

Đi đường thật: gõ → máy chủ, AI giả dịch → màn vẽ lại bằng node → bấm áp dụng. Số bịa, tên giả, 0 mạng.
Chốt: chưa bấm áp dụng thì số, nút Ghi không đổi; chữ đã gõ không mất; lời gửi đi đúng khuôn máy chủ nhận.
"""
import json
import re
import unittest
from datetime import timedelta

from kiemthu.ban0129.test_t129m4_man04 import XAU, chu, ve
from kiemthu.ban0129.test_t129tdc_thu import ngay, x
from kiemthu.ban0129.test_t129tdb_dichcau import ht
from kiemthu.ban0129.test_t129tdd_caugo import BA_NGAY, NenGo, tt
from maychu.dulieu import muigio
from maychu.hethong import doctep

Q = "q:CH8::Tiệm X"
# bấm lần lượt các nút thật; `go` = gõ chữ vào ô
BAM = """const CSS = {escape: s => s}, NHAT = [], TRA = VAO.v.tra; bao = (t, l) => NHAT.push(['bao', t]);
const api = async (d, x) => { NHAT.push(x === undefined ? ['GET', d] : ['POST', d, x]); const [ma, y] = TRA.shift(); if (ma !== 200) throw Object.assign(new Error('x'), {status: ma, ct: y}); return y; };
cnaVe = () => {}; cnaHen = () => {};
Object.assign(CNA, {lo: 'L1', r: {lonap_id: 'L1', nhom: 'a', ten_hienthi: 'Tệp thử.xlsx'}, d: VAO.d, v: cnaV()});
(async () => { for (const n of VAO.v.nut) { if (n.go !== undefined) CNA.v.nhap[n.k || Object.keys(CNA.v.nhap).pop()] = n.go; else await nutCna({}, n); } console.log(JSON.stringify({goi: NHAT, nhap: CNA.v.nhap, hoi: CNA.v.hoi, ban: CNA.ban})); })();""".replace("bao = (t, l)", "const bao = (t, l)", 1)


class NenMan(NenGo):
    def nhan_nut(self, d, *nut, tra=()):
        return json.loads(json.dumps(ve(d, viec=BAM, nut=nut, tra=[list(y) for y in tra])).replace("\\u00a0", " "))

    def man_(self, d, co=(), khong=(), **v):
        """Chữ trên màn, soát ở cả 02 khổ."""
        for gon in (True, False):
            t = "\n".join(chu(ve(d, gon, **v)))
            self.assertIsNone(XAU.search(t), t)
            for y in co:
                self.assertIn(y, t)
            for y in khong:
                self.assertNotIn(y, t)
        return t


class KiemMoO(NenMan):
    def test_nut_dung_cho(self):
        """Nút đứng sau các lựa chọn, trước nút để chờ ("Ghi nhận phần đã rõ", QĐ955); mở thì nút giữ trạng thái mở, ô nằm trong thẻ câu hỏi."""
        x_ = self.xem(self.nap_doc(*BA_NGAY, (4, "Shop A", 40, 1)))      # còn 01 dòng đã rõ thì mới có nút để chờ (QĐ955)
        self.assertNotIn('class="cna-sh"', ve(x_))
        h = ve(x_, khac={x_["cau"][0]["id"]: 1})      # danh sách shop chỉ mở khi bấm "Shop khác" (QĐ921, ảnh 604)
        self.assertEqual(h.count("data-cna-tl="), 1)
        self.assertLess(h.rindex("data-cna-chon", 0, h.index("data-cna-tl=")), h.index("data-cna-tl="))
        cho = next(i for i, c in enumerate(x_["cau"][0]["chon"]) if c["ma"] == "de_cho")
        self.assertLess(h.index("data-cna-tl="), h.replace("\u00a0", " ").index(f'data-cna-chon="{cho}">Ghi nhận phần đã rõ<'))
        self.assertEqual(h.count(f'data-cna-chon="{cho}"'), 1)
        self.assertIn(f'data-cna-tl="{Q}" aria-expanded="false"', h)
        self.assertNotIn("<textarea", h)
        h = ve(x_, nhap={Q: ""})
        self.assertIn(f'data-cna-tl="{Q}" aria-expanded="true"', h)
        self.assertRegex(h, r'<button type="button" class="btn btn-chinh" data-cna-tdgui="[^"]+" disabled>', "ô trống thì chưa gửi được")
        self.assertIn('maxlength="500"', h)
        self.assertRegex(ve(x_, nhap={Q: "là <b>Shop A"}), r'<textarea[^>]*>là &lt;b&gt;Shop A</textarea>[\s\S]*data-cna-tdgui="[^"]+">')

    def test_moi_kieu_cau_deu_co(self):
        """Câu có nút theo từng shop, câu chọn shop cũng có nút này; câu AI đã tự trả lời thì bấm Đổi mới có (QĐ915 "Mọi câu hỏi", QĐ939)."""
        x_ = self.xem(self.nap_doc(*BA_NGAY))
        q = x_["cau"][0]
        ai = x_ | {"cau": [q | {"con_lai": 0, "traloi": {"chon": "S1", "them": None, "boi": "ai"}}]}
        self.assertNotIn("data-cna-tl=", ve(ai))
        self.assertEqual(ve(ai, doi=q["id"]).count(f'data-cna-tl="{Q}"'), 1)

    def test_bam_gui(self):
        x_ = self.xem(self.nap_doc(*BA_NGAY))
        r = self.nhan_nut(x_, {"cnaTl": Q}, {"go": "  đều là Shop A "}, {"cnaTdgui": Q}, tra=[(200, {"id": "1"}), (200, x_)])
        self.assertEqual(r, {"goi": [["POST", "/congnap/lo/L1/tudo", {"goc": "đều là Shop A", "cau": "CH8::Tiệm X"}], ["GET", "/congnap/lo/L1/doc"]], "nhap": {}, "hoi": "CH8::Tiệm X", "ban": False})

    def test_gui_loi_thi_con_chu(self):
        """Máy chủ từ chối: báo bằng tiếng Việt, chữ đang gõ còn nguyên."""
        x_ = self.xem(self.nap_doc(*BA_NGAY))
        r = self.nhan_nut(x_, {"cnaTl": Q}, {"go": "đều là Shop A"}, {"cnaTdgui": Q}, tra=[(409, {"loi": "dang_hieu"}), (200, x_)])
        self.assertEqual((r["nhap"], r["goi"][1]), ({Q: "đều là Shop A"}, ["bao", "AI đang đọc câu trả lời trước. Chờ ít giây rồi gửi lại."]))

    def test_dong(self):
        x_ = self.xem(self.nap_doc(*BA_NGAY))
        self.assertEqual(self.nhan_nut(x_, {"cnaTl": Q}, {"go": "abc"}, {"cnaTl": Q}), {"goi": [], "nhap": {}, "hoi": "CH8::Tiệm X", "ban": False})


class KiemCachHieu(NenMan):
    def test_chia_theo_ngay(self):
        """Đủ chuỗi: xem trước, áp dụng, còn dòng chưa trả lời, gõ tiếp, xong."""
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A")))
        x_ = self.xem(lo)
        s = self.man_(x_, co=("Đã nhận câu trả lời “ngày 1 là Shop A”", "Ghi vào | Ngày | Hàng | GMV", "Shop A | 01/12 | 1 | 10,00", "Tổng | | 1 | 10,00", "Còn 2 hàng chưa rõ, vẫn chờ xác nhận.".replace("2", "02"), "Đúng, áp dụng Sửa lại"), khong=("<textarea",))      # QĐ991
        self.assertIn("Còn 01 câu cần trả lời", s)
        r = self.nhan_nut(x_, {"cnaTdap": Q}, tra=[(200, x_)])
        self.assertEqual(r["goi"], [["POST", f"/congnap/lo/L1/tudo/{t['id']}/apdung", {"dau_thu": t["dau_thu"]}]])
        m = self.ap(lo, t)
        s = self.man_(m, co=("Shop A 01/12 · 01 hàngĐã nhận câu trả lời: “ngày 1 là Shop A”", "Còn 02/03 hàng", "Ghi nhận phần đã rõ Chờ xác nhận: 02 hàng của “Tiệm X”", "Cần trả lời 01 câu"), khong=("Để 02 hàng chờ",))      # số dòng đã trả lời; nút và dòng "Chờ xác nhận" theo QĐ955 (QĐ991)
        self.assertLess(s.index("Đã nhận câu trả lời: “ngày 1"), s.index("Còn 02/03 hàng"), "câu đã trả lời đứng trên phần còn hỏi")      # QĐ991
        t = self.go(lo, "còn lại là Shop B", tt(x("shop", {"con_lai": True}, shop="Shop B")))
        self.man_(self.xem(lo), co=("Shop B | 02/12–03/12 | 2 | 50,00", "Tổng | | 3 | 60,00"), khong=("chưa nói tới",))
        m = self.ap(lo, t)
        self.man_(m, co=("Shop A 01/12, Shop B 02/12–03/12 Đã nhận câu trả lời: “ngày 1 là Shop A”, “còn lại là Shop B”", "03 dòng mới"), khong=("Cần trả lời", "theo câu trả lời"))
        self.assertIn('data-cna-bo="CH8::Tiệm X"', ve(m))

    def test_go_mot_phan_roi_bam_nut(self):
        lo = self.nap_doc(*BA_NGAY)
        self.ap(lo, self.go(lo, "ngày 1 là Shop A", tt(x("shop", ngay(1), shop="Shop A"))))
        self.man_(self.tra(lo, "CH8::Tiệm X", "S2"), co=("Shop A 01/12, còn lại Shop B Đã nhận câu trả lời: “ngày 1 là Shop A”",))

    def test_bo_va_cho(self):
        lo = self.nap_doc(*BA_NGAY)
        ds = tt(x("shop", ngay(1), shop="Shop A"), x("hang", ngay(2), lay=False), x("de_cho", ngay(3)))
        self.go(lo, "ngày 1 là Shop A, bỏ ngày 2, ngày 3 để chờ", ds)
        self.man_(self.xem(lo), co=("Chờ, kèm ghi chú | 03/12 | 1 | 30,00", "Không ghi | 02/12 | 1 | 20,00", "Tổng | | 3 | 60,00"), khong=("chưa có chỗ ghi",))
        t = self.go(lo, "ngày 1 là Shop A, bỏ ngày 2, ngày 3 chia đôi", tt(x("shop", ngay(1), shop="Shop A"), x("hang", ngay(2), lay=False), x("de_cho", ngay(3), ly="chua_co_cho")))
        self.man_(self.xem(lo), co=("Phần mềm chưa có chỗ ghi khoản này. Số nằm lại trong tệp, các số khác vẫn ghi.",))      # QĐ991
        self.man_(self.ap(lo, t), co=("Shop A 01/12, bỏ 02/12, để chờ 03/12", "01 dòng mới · 01 hàng không ghiChờ xác nhận: 01 hàng của “Tiệm X”"), khong=("01 hàng chờ ·",))      # phần chờ xuống hàng riêng (QĐ955) (QĐ991)

    def test_dong_con_hoi_trung_van_neu_so(self):
        """Gõ xong thì 02 hàng cùng shop, cùng ngày: phần đó còn hỏi, bảng vẫn nêu đủ GMV của mọi dòng, không tách thành quảng cáo."""
        lo = self.nap_doc((1, "Tiệm X", 100, 3), (2, "Tiệm X", 200, 3), (1, "Shop A", 50, 2))
        t = self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))
        self.assertEqual([(y["ghi_vao"], y["so_dong"], y["tien"][0]) for y in t["thu"]], [("chiso_shop", 2, {"truong": "gmv", "tien": "MYR", "so": 30000})])
        self.man_(self.xem(lo), co=("Shop A | 01/12–02/12 | 2 | 300,00", "Tổng | | 2 | 300,00"))

    def test_chon_san(self):
        lo = self.nap_doc(*BA_NGAY)
        self.go(lo, "để chờ hết", tt({"ma": "chon", "chon": "de_cho"}))
        self.man_(self.xem(lo), co=("Để chờ",))

    def test_go_so_kem_shop(self):
        """Câu gõ vừa nêu shop vừa thay số: thẻ nêu số thay kèm nút áp dụng (QĐ915, QĐ1005)."""
        lo = self.nap_doc(*BA_NGAY)
        self.go(lo, "đều là Shop A, đơn ngày 3 là 12", tt(x("shop", shop="Shop A"), x("so", ngay(3), truong="so_don", cum="s2")))
        x_ = self.xem(lo)
        self.assertEqual((x_["tudo"]["trangthai"], len(x_["tudo"]["so_doi"])), ("cho_ap", 1))
        self.man_(x_, co=("Đúng, áp dụng", "Số mới"), khong=("Chưa hiểu câu này",))

    def test_sua_lai(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))
        x_ = self.xem(lo)
        self.assertEqual(self.nhan_nut(x_, {"cnaTdsua": Q})["nhap"], {Q: "đều là Shop A"})
        self.man_(x_, khong=("Đúng, áp dụng", "Chưa hiểu"), nhap={Q: "đều là Shop A"})
        self.assertEqual(self.nhan_nut(x_, {"cnaTdsua": Q}, {"cnaTl": Q}, tra=[(200, x_)])["goi"], [["POST", f"/congnap/lo/L1/tudo/{t['id']}/bo", {}]], "Đóng thì bỏ câu đang xem")

    def test_so_doi_sau_luc_xem(self):
        lo = self.nap_doc(*BA_NGAY)
        self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))
        x_ = self.xem(lo)
        r = self.nhan_nut(x_, {"cnaTdap": Q}, tra=[(409, {"loi": "da_doi", "xem": x_}), (200, x_)])
        self.assertEqual(r["goi"][1:], [["bao", "Số liệu vừa thay đổi. Xem lại rồi áp dụng."], ["GET", "/congnap/lo/L1/doc"]])


class KiemHoiTiep(NenMan):
    """AI hỏi tiếp tới khi rõ (QĐ998 tới QĐ1002): các câu đã đáp hiện đủ, ô gõ luôn mở, gợi ý bấm là gửi đúng chữ trên nút."""
    def dap(self, lo, *luot, **k):
        """Lần lượt các câu trả lời (chữ, AI đáp gì) của cùng 01 câu hỏi."""
        t = {}
        for goc, tra in luot:
            t = self.go(lo, goc, tra, **({"tiep": t["id"]} if t else {}), **k)
        return t

    def test_dang_hoi(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.dap(lo, ("là shop kia", ht("Đó là shop nào?", "Shop A", "Shop B")))
        x_ = self.xem(lo)
        self.man_(x_, co=("Đã nhận câu trả lời “là shop kia”", "Đó là shop nào?", "Shop A Shop B", "Câu trả lời", "Gửi"), khong=("Sửa lại", "Đúng, áp dụng", "Chưa hiểu", "Chưa đủ rõ"))
        h = ve(x_)
        self.assertRegex(h, r"<textarea[^>]*placeholder=\"\"[^>]*></textarea>")
        self.assertRegex(h, r"<button[^>]*data-cna-tdgui[^>]* disabled>", "ô trống")
        moi = {"cau": "CH8::Tiệm X", "tiep": t["id"]}
        r = self.nhan_nut(x_, {"cnaTdgoiy": "1", "k": Q}, tra=[(200, {"id": "2"}), (200, x_)])
        self.assertEqual(r["goi"][0], ["POST", "/congnap/lo/L1/tudo", {"goc": "Shop B"} | moi])
        r = self.nhan_nut(x_, {"go": "Shop C mới mở", "k": Q}, {"cnaTdgui": Q}, tra=[(200, {"id": "2"}), (200, x_)])
        self.assertEqual((r["goi"][0], r["nhap"]), (["POST", "/congnap/lo/L1/tudo", {"goc": "Shop C mới mở"} | moi], {}), "gõ khác gợi ý vẫn gửi được (QĐ1001)")
        self.assertIn(">Shop C</textarea>", ve(x_, nhap={Q: "Shop C"}))

    def test_da_ro(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.dap(lo, ("là shop kia", ht("Đó là shop nào?", "Shop A", "Shop B")), ("Shop A", tt(x("shop", shop="Shop A"))))
        x_ = self.xem(lo)
        s = self.man_(x_, co=("“là shop kia”", "Đó là shop nào?", "“Shop A”", "Cách hiểu", "Đúng, áp dụng", "Sửa lại"), khong=("Gửi",))
        self.assertLess(s.index("“là shop kia”"), s.index("Đó là shop nào?"))
        self.assertLess(s.index("Đó là shop nào?"), s.index("“Shop A”"))
        r = self.nhan_nut(x_, {"cnaTdsua": Q})
        self.assertEqual((r["goi"], r["nhap"]), ([], {Q: "Shop A"}), "Sửa lại chỉ thay câu trả lời cuối, không bỏ chuỗi")
        s = self.man_(x_, co=("“là shop kia”", "Đó là shop nào?", "Shop A Shop B", "Gửi"), khong=("“Shop A”", "Đúng, áp dụng"), nhap={Q: "Shop A"})
        r = self.nhan_nut(x_, {"cnaTdsua": Q}, {"cnaTdgoiy": "1", "k": Q}, tra=[(200, {"id": "3"}), (200, x_)])
        self.assertEqual(r["goi"][0][2], {"goc": "Shop B", "cau": "CH8::Tiệm X", "tiep": t["id"]})

    def test_dung(self):
        """02 lượt liền chưa rõ thêm: đủ các câu đã đáp, không còn câu hỏi, gợi ý; ô gõ trống vẫn mở."""
        lo = self.nap_doc(*BA_NGAY, (4, "Shop A", 40, 1))
        self.dap(lo, ("là shop kia", ht("Đó là shop nào?", "Shop A", chua_ro=True)), ("không nhớ", ht("Tháng trước là shop nào?", chua_ro=True)))
        x_ = self.xem(lo)
        self.man_(x_, co=("Đã nhận câu trả lời “là shop kia”", "“không nhớ”", "Chưa đủ rõ để ghi 03 hàng của “Tiệm X”. Gõ thêm hoặc chọn nút có sẵn.", "Gửi"), khong=("Tháng trước", "hoặc ghi nhận"))      # QĐ1158
        self.assertNotIn("data-cna-tdgoiy", ve(x_))
        self.assertRegex(ve(x_), r"<textarea[^>]*></textarea>")
        q = x_["cau"][0] | {"con_ro": False}
        self.man_(x_ | {"cau": [q]}, co=("Chưa đủ rõ để ghi 03 hàng của “Tiệm X”. Gõ thêm hoặc chọn nút có sẵn.",))
        r = self.nhan_nut(x_, {"cnaTdgui": Q})
        self.assertEqual(r["goi"], [], "ô trống thì không gửi lại câu cũ")

    def test_khong_doc_ra_y_nao(self):
        lo = self.nap_doc(*BA_NGAY)
        self.go(lo, "abc", {"chu": "không phải JSON"}, {"chu": "không phải JSON"})
        self.man_(self.xem(lo), co=("“abc”", "Chưa hiểu câu này. Chọn nút có sẵn hoặc gõ câu khác."), khong=("Chưa đủ rõ",))      # QĐ991

    def test_ai_loi_giua_chuoi(self):
        lo = self.nap_doc(*BA_NGAY)
        self.dap(lo, ("là shop kia", ht("Đó là shop nào?", "Shop A")), ("shop đầu", {"loi": "không gọi được AI"}))
        x_ = self.xem(lo)
        self.man_(x_, co=("“là shop kia”", "Đó là shop nào?", "Shop A", "AI đang lỗi. Câu trả lời còn nguyên, gửi lại hoặc chọn nút có sẵn."), khong=("“shop đầu”",))
        self.assertIn(">shop đầu</textarea>", ve(x_))

    def test_dang_doc(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.dap(lo, ("là shop kia", ht("Đó là shop nào?", "Shop A")))
        x_ = self.xem(lo) | {"tudo": t | {"trangthai": "dang_hieu", "goc": "Shop A"}}
        self.man_(x_, co=("“là shop kia”", "Đó là shop nào?", "“Shop A”", "AI đang đọc câu trả lời"), khong=("Gửi",))

    def test_chu_ai_viet_khong_thanh_ma(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.dap(lo, ("là shop kia", ht("Đó là shop nào?", "Shop A")))
        h = ve(self.xem(lo) | {"tudo": t | {"hoi": {"cau": "<img src=x>", "goi_y": ["<b>a"]}, "chuoi": [{"hoi": "<i>", "goi_y": [], "goc": "<u>"}]}})
        for y in ("<img src=x>", "<b>a", "“<u>"):
            self.assertNotIn(y, h)

    def test_sua_cach_hieu_cung_duong(self):
        lo = self.nap_doc(*BA_NGAY)
        p = self.xem(lo)["phan"][0]["ma"]
        self.dap(lo, ("sai rồi", ht("Cột nào sai?", chua_ro=True)), ("không nhớ", ht("Cột nào?", chua_ro=True)), phan=p)
        self.man_(self.xem(lo), co=("Phần này cần hiểu thế nào?", "“không nhớ”", "Chưa đủ rõ. Gõ rõ hơn: cột nào, hàng nào, là số gì."))


class KiemNhieuO(NenMan):
    """Mỗi câu hỏi giữ chuỗi và chữ chưa gửi của riêng mình (QĐ998)."""
    HAI = [(1, "Tiệm X", 100, 3), (2, "Tiệm Y", 200, 3), (3, "Tiệm X", 300, 3)]

    def test_hai_cau(self):
        lo = self.nap_doc(*self.HAI)
        a, b = (q["id"] for q in self.xem(lo)["cau"])
        ta = self.go(lo, "là shop kia", ht("Đó là shop nào?", "Shop A"), cau=a)
        self.go(lo, "Shop B", tt(x("shop", shop="Shop B")), cau=b)
        x_ = self.xem(lo)
        self.man_(x_, co=("Đúng, áp dụng",), khong=("“là shop kia”",))      # câu vừa gõ mở trước
        self.man_(x_, co=("“là shop kia”", "Đó là shop nào?"), khong=("Đúng, áp dụng",), hoi=a)
        r = self.nhan_nut(x_, {"cnaMocau": a}, {"go": "Shop A nhé", "k": "q:" + a}, {"cnaMocau": b}, {"cnaTdap": "q:" + b}, {"cnaTdgui": "q:" + a}, tra=[(200, x_), (409, {"loi": "dang_hieu"}), (200, x_)])
        self.assertEqual((r["goi"][1][2], r["nhap"]), ({"goc": "Shop A nhé", "cau": a, "tiep": ta["id"]}, {"q:" + a: "Shop A nhé"}), "áp câu này, gửi lỗi: chữ của câu kia còn nguyên")

    def test_bam_nut_chi_xoa_chu_cua_cau_do(self):
        x_ = self.xem(self.nap_doc(*self.HAI))
        a, b = (q["id"] for q in x_["cau"])
        r = self.nhan_nut(x_, {"cnaTl": "q:" + a}, {"go": "chữ A"}, {"cnaTl": "q:" + b}, {"go": "chữ B", "k": "q:" + b}, {"cnaCau": b, "cnaChon": "0"}, tra=[(200, x_)])
        self.assertEqual(r["nhap"], {"q:" + a: "chữ A"})


class KiemLoiAi(NenMan):
    def test_het_han_muc(self):
        """Còn trong giờ nghỉ thì nút Gửi mờ, qua giờ thì gửi lại được; không rõ giờ thì không ghi giờ."""
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "đều là Shop A", {"loi": "không gọi được AI", "bo_qua": [{"lydo": "hết hạn mức"}]})
        x_ = self.xem(lo)
        self.assertIsNone(t["dung_lai_luc"])
        self.man_(x_, co=("Gói AI đã hết hạn mức. Câu trả lời còn nguyên, các nút có sẵn vẫn bấm được.",))      # QĐ991
        for gio, mo in ((1, True), (-1, False)):
            luc = (muigio.bay() + timedelta(hours=gio)).isoformat()
            h = ve(x_ | {"tudo": t | {"dung_lai_luc": luc}})
            self.assertRegex(chu(h) and "\n".join(chu(h)), r"Gói AI đã hết hạn mức, dùng lại được lúc \d\d:\d\d( ngày \d\d/\d\d)?\. ")
            self.assertEqual(bool(re.search(r"<button[^>]*data-cna-tdgui[^>]* disabled>", h)), mo)

    def test_ai_loi(self):
        lo = self.nap_doc(*BA_NGAY)
        self.go(lo, "đều là Shop A", {"loi": "không gọi được AI"})
        x_ = self.xem(lo)
        self.man_(x_, co=("AI đang lỗi. Câu trả lời còn nguyên, gửi lại hoặc chọn nút có sẵn.",))      # QĐ991
        self.assertEqual(self.nhan_nut(x_, {"cnaTdgui": Q}, tra=[(200, {"id": "2"}), (200, x_)])["goi"][0][2]["goc"], "đều là Shop A", "bấm Gửi lại không phải gõ lại")

    def test_dang_doc_thi_hoi_lai_may_chu(self):
        lo = self.nap_doc(*BA_NGAY)
        t = self.go(lo, "đều là Shop A", tt(x("shop", shop="Shop A")))
        x_ = self.xem(lo) | {"tudo": t | {"trangthai": "dang_hieu", "hieu": None, "thu": None, "tong": None}}
        self.man_(x_, co=("AI đang đọc câu trả lời", "Đã nhận câu trả lời “đều là Shop A”"), khong=("Gửi",))
        self.assertTrue(ve(x_, viec="console.log(JSON.stringify(cnaDangTd(VAO.d) && !cnaDang(VAO.d)));"))


class KiemGioDungLai(NenGo):
    def test_gio_tu_hang(self):
        """Hãng có báo giờ mở lại thì câu gõ giữ giờ đó."""
        from unittest import mock
        lo = self.nap_doc(*BA_NGAY)
        with mock.patch.object(doctep.congai, "_nguon", return_value=[1, 2]), mock.patch.object(doctep.congai, "tk_nghi_den", side_effect=lambda d: ["", "2026-12-22T14:00:00+07:00", "2026-12-22T15:00:00+07:00"][d]):
            t = self.go(lo, "đều là Shop A", {"loi": "không gọi được AI", "bo_qua": [{"lydo": "hết hạn mức"}]})
        self.assertEqual((t["loi_ma"], t["dung_lai_luc"]), ("het_hanmuc", "2026-12-22T14:00:00+07:00"))


if __name__ == "__main__":
    unittest.main()
