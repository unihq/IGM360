"""T129-R4, phần màn: bấm 01 số ở Bảng điều hành → ngăn cách tính, các dòng tạo ra số → 01 dòng trong tệp (QĐ35, QĐ905, QĐ915, QĐ922, QĐ926).

Số đi đường thật: Kho sạch hoặc tệp giả nạp qua API → `GET /api/dieuhanh/solieu`, `/dong`, `/dong/{dong}` → khối `// <BDH>` của app.js chạy bằng node → soát chữ.
Tên giả, số giả, 0 mạng, 0 trình duyệt."""
import json
import re
import unittest
from unittest import mock

from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban0129.test_t129r3_man03 import CSS, NenMan, chu, node
from kiemthu.ban0129.test_t129r4_donggoc import DU, _Goi
from maychu.hethong import bocuc
from maychu.hethong.mohinh import bannhin

CAM = ("undefined", "NaN", "null", "Infinity", "[object")
CHU_O = "const cgnChuO = v => { const m = /^(\\d{4})-(\\d\\d)-(\\d\\d)$/.exec(v); return m ? m[3] + '/' + m[2] + '/' + m[1] : v; };"


def js(o):
    return json.dumps(o, ensure_ascii=False)


class _Ngan(_Goi):
    def goi_ve(self, ham, d, g, *them):
        h = node(f"{CHU_O} const d = {js(d)}, g = Object.assign({{loc: {{ky: '', san: '', shop: ''}}, shop: '', mot: null, loi: '', loi1: '', con: false}}, {js(g)}); if (g.x) g.ds = g.ds || g.x.ds; console.log(JSON.stringify({ham}(d, g{''.join(', ' + js(x) for x in them)})));")
        for cam in CAM:
            self.assertNotIn(cam, h)
        return h, chu(h)

    def ngan(self, so, hang="", d=None, **q):
        """Mở ngăn của 01 số (`hang` = bấm ở hàng shop đó) → (HTML, chữ, trả lời của máy chủ)."""
        d = d or self.solieu(**q)
        x = self.dong(so, **(q | ({"shop": hang} if hang else {})))
        h, c = self.goi_ve("bdhNganDs", d, {"so": so, "shop": hang, "x": x, "ds": x["ds"], "con": x["con"], "loc": {"ky": "", "san": "", "shop": ""} | q}, "2026-12-22")
        return h, c, x


class KiemNut(NenMan):
    def nut(self, h):
        return re.findall(r'<button type="button" data-bdh-so="(\w+)"(?: data-bdh-shop="(\w+)")? aria-haspopup="dialog" class="([\w-]+)', h)

    def test_moi_so_co_so_la_nut(self):
        self.mau()
        _, h, _ = self.man()
        self.assertEqual(self.nut(h), [("doanhthu", "", "bdh-so"), ("gmv", "", "bdh-d"), ("so_don", "", "bdh-d"), ("quangcao", "", "bdh-so"), ("ads", "", "bdh-d"), ("huyhoan", "", "bdh-so"),
                                       ("huyhoan", "", "bdh-d"), ("huyhoan", "", "bdh-d"), ("doanhthu", "", "n"), ("chiphi_don", "", "n"), *((so, s, c) for s in ("S1", "S2", "S3") for so, c in (("doanhthu", "bdh-xn"), ("ads", "bdh-ab")))])      # hàng shop: %Ads bấm riêng (QĐ1092)

    def test_chua_co_so_thi_khong_bam_duoc(self):
        self.ba_shop()
        self.them("S1", "2026-12-05", gmv=10000)
        _, h, _ = self.man()
        self.assertEqual({(a, c) for a, _, c in self.nut(h)}, {("doanhthu", "bdh-so"), ("gmv", "bdh-d"), ("doanhthu", "n"), ("doanhthu", "bdh-xn")})
        self.assertEqual([b for _, b, c in self.nut(h) if c == "bdh-xn"], ["S1"])                            # chưa có quảng cáo: chỉ có nút doanh thu (QĐ1092)

    def test_shop_chua_co_quang_cao_khong_co_nut_ads(self):
        """S1 có quảng cáo, S2 chưa có: S2 ghi "Chưa có số", chỉ mở doanh thu (QĐ1092)."""
        self.ba_shop()
        self.them("S1", "2026-12-05", gmv=10000, qc_gmvmax=1000)
        self.them("S2", "2026-12-05", gmv=9000)
        _, h, _ = self.man()
        self.assertEqual([(a, b) for a, b, _ in self.nut(h) if b], [("doanhthu", "S1"), ("ads", "S1"), ("doanhthu", "S2")])
        self.assertIn("Chưa có số", chu(h[h.index('data-bdh-shop="S2"'):]))


class KiemDanhSach(_Ngan, NenMan):
    def test_doanh_thu_dung_so_ban_ve(self):
        self.mau()
        h, c, x = self.ngan("doanhthu")
        for y in ("Doanh thu Tháng 12/2026 · đến 21/12 · Tất cả shop", "GMV 55.212,20 MYR", "Giá trị hủy −1.524,00 MYR", "Giá trị hoàn −574,20 MYR", "Doanh thu 53.114,00 MYR Quy đổi, tỷ giá 5.850 310.716.900 VND",
                  "58 dòng tạo ra số này", "Ngày Shop Dòng gốc MYR", "21/12 Shop A – 1.079,90", "Tổng 58 dòng 53.114,00 MYR", "Khớp số trên màn"):
            self.assertIn(y, c)
        self.assertEqual((h.count('class="bdh-l"'), [int(i) for i in re.findall(r'data-bdh-dong="(\d+)"', h)]), (58, list(range(58))))
        self.assertNotIn("Tổng quy đổi", c)
        self.assertNotIn("Đang tải thêm", c)

    def test_so_ty_le_hai_ve(self):
        self.mau()
        _, c, _ = self.ngan("ads")
        for y in ("%Ads trước thuế Tháng 12", "Chi phí quảng cáo 9.734,60 MYR Doanh thu 53.114,00 MYR %Ads trước thuế 18,3% Cách tính 9.734,60 ÷ 53.114,00", "58 dòng quảng cáo", "58 dòng doanh thu", "Khớp số trên màn"):
            self.assertIn(y, c)
        self.assertNotIn("Tổng", c)
        _, c, x = self.ngan("chiphi_don")
        for y in ("Chi phí/đơn Tháng 12", "Số đơn 2.162 Chi phí/đơn 4,50 MYR Cách tính 9.734,60 ÷ 2.162", "58 dòng quảng cáo", "58 dòng số đơn", "Dòng gốc Số đơn"):
            self.assertIn(y, c)
        self.assertEqual((x["tong_dong"], x["con"]), (116, True))
        self.assertIn("Đang tải thêm…", c)

    def test_moi_so_deu_khop_so_tren_man(self):
        """Mọi số bấm được, ở 02 kỳ, 02 sàn, 01 shop: tổng ở ngăn bằng số trên màn nên có dấu khớp; số lệch thì không có."""
        self.mau()
        for q in ({}, {"ky": "2026-11"}, {"san": "shopee"}, {"shop": "S2"}, {"ky": "2026-W51"}, {"ky": "2026-12-21"}):
            d = self.solieu(**q)
            for so in DU:
                with self.subTest(so, **q):
                    self.assertIn("Khớp số trên màn", self.ngan(so, d=d, **q)[1])
        d = self.solieu()
        self.assertIn("Khớp số trên màn", self.ngan("doanhthu", "S3", d=d)[1])
        self.them("S3", "2026-12-20", gmv=1000, so_don=1, giatri_huy=10, qc_gmvmax=5)
        for so in DU:
            with self.subTest(so + " đã đổi"):
                self.assertNotIn("Khớp", self.ngan(so, d=d)[1])

    def test_quang_cao_theo_loai(self):
        self.ba_shop()
        self.tygia("2026-12", 5850)
        self.them("S1", "2026-12-05", gmv=10000, qc_gmvmax=700, qc_cads=100)
        self.assertIn("GMV Max 7,00 MYR C Ads 1,00 MYR Quảng cáo 8,00 MYR Quy đổi, tỷ giá 5.850 46.800 VND", self.ngan("quangcao")[1])

    def test_mot_shop(self):
        self.mau()
        _, c, x = self.ngan("doanhthu", "S2")
        self.assertIn("Doanh thu Tháng 12/2026 · đến 21/12 · Shop B", c)
        self.assertEqual({o["shop"] for o in x["ds"]}, {"S2"})
        self.assertIn("đến 21/12 · Shopee", self.ngan("gmv", san="shopee")[1])

    def test_tuan_vat_02_thang(self):   # QĐ926: mỗi tháng 01 dòng quy đổi, tỷ giá của tháng đó
        self.mau()
        _, c, _ = self.ngan("doanhthu", ky="2026-W49")
        self.assertRegex(c, r"Quy đổi tháng 11, tỷ giá 5\.812 [\d.]+ VND Quy đổi tháng 12, tỷ giá 5\.850 [\d.]+ VND Tổng quy đổi [\d.]+ VND")

    def test_ty_gia_thang_truoc_va_thieu_ty_gia(self):
        self.ba_shop()
        self.them("S1", "2026-12-05", gmv=10000)
        self.assertIn("Quy đổi Thiếu tỷ giá", self.ngan("doanhthu")[1])
        self.tygia("2026-11", 5812)
        self.assertIn("Quy đổi, tỷ giá tháng 11 5.812 581.200 VND", self.ngan("doanhthu")[1])

    def test_hai_loai_tien(self):
        self.ba_shop()
        self.shop("S4", "Shop D", tien="VND")
        self.tygia("2026-12", 5850)
        self.them("S1", "2026-12-05", gmv=10000, so_don=2, qc_gmvmax=1000)
        self.them("S4", "2026-12-05", tien="VND", gmv=2000000, so_don=3, qc_gmvmax=100000)
        h, c, _ = self.ngan("doanhthu")
        for y in ("Doanh thu 100,00 MYR 2.000.000 VND Quy đổi, tỷ giá 5.850 585.000 VND Tổng quy đổi 2.585.000 VND", "Dòng gốc Giá trị", "Tổng 02 dòng 100,00 MYR + 2.000.000 VND"):
            self.assertIn(y, c)
        c = self.ngan("ads")[1]
        self.assertIn("Cách tính 158.500 ÷ 2.585.000", c)
        self.assertIn("Khớp số trên màn", c)

    def test_dong_tong_thang(self):
        self.ba_shop()
        self.them("S1", "2026-11", gmv=5000000, so_don=100)
        _, c, _ = self.ngan("gmv", ky="2026-11")
        self.assertIn("11/2026 Shop A – 50.000,00", c)

    def test_ten_co_ky_tu_la(self):
        self.shop("S2", '<b>"A"</b>')
        self.them("S2", "2026-12-05", gmv=100)
        h, _, _ = self.ngan("gmv")
        self.assertNotIn('<b>"A"', h)

    def test_trang_thai(self):
        self.mau()
        d = self.solieu()
        self.assertIn('aria-busy="true"', self.goi_ve("bdhNganDs", d, {"so": "gmv"}, "2026-12-22")[0])
        h, c = self.goi_ve("bdhNganDs", d, {"so": "gmv", "loi": "loi"}, "2026-12-22")
        self.assertIn("Chưa tải được số liệu. Kiểm tra mạng rồi bấm Thử lại. Thử lại", c)
        self.assertIn("data-bdh-ngai", h)
        o = self.dong("gmv")["ds"][0]
        h, c = self.goi_ve("bdhNganMot", d, {"so": "gmv", "x": {"ds": [o]}, "mot": 0, "loi1": "het"})
        self.assertIn("Dòng gốc Shop A · 21/12/2026 Dòng này không còn được tính Lần nạp chứa dòng này đã loại bỏ hoặc đã có số mới hơn. Tải lại số liệu", c)
        self.assertIn("data-bdh-tailai", h)

    def test_ten_shop_dai(self):
        """Có tên quá 06 ký tự thì cả danh sách xếp tên shop ở trên, chỗ trong tệp ở dưới; tên đủ chữ. Tên ngắn thì vẫn 02 cột."""
        self.mau()
        d, x = self.solieu(), self.dong("gmv")
        ds = [o | {"lonap_id": "L", "ten_hienthi": "t.xlsx", "trang": "Tháng 12", "hang": i + 2} for i, o in enumerate(x["ds"])]
        for ten, xep in (("Shop A", 0), ("Nam Minh", 58), ("Hoa Mai Mỹ Phẩm Chính Hãng", 58)):
            moi = [ds[0] | {"ten": ten}, *ds[1:]]
            h, c = self.goi_ve("bdhNganDs", d, {"so": "gmv", "x": x | {"ds": moi}}, "2026-12-22")
            self.assertEqual((h.count('class="bdh-l xep"'), h.count('class="bdh-l"')), (xep, 58 - xep))
            self.assertIn(f"{ten} Tháng 12, hàng 2", c)

    def test_mot_dong_ten_tep_dai_duoc_xuong_dong(self):   # số tiền giữ 01 dòng, tên tệp và trang tính thì không
        self.mau()
        d, o = self.solieu(), self.dong("gmv")["ds"][0]
        kq = {"ten_hienthi": "Bao_cao_" * 12 + ".xlsx", "trang": "Tháng 12", "vi_tri": [["Tháng 12", 7]], "o": [], "nhan_luc": None, "nguoi": "", "xem_duoc": False}
        h, _ = self.goi_ve("bdhNganMot", d, {"so": "gmv", "x": {"ds": [o]}, "mot": 0, "kq": kq})
        self.assertIn('<div class="tt mot">', h)
        self.assertNotIn('class="tt mot"', self.ngan("gmv", d=d)[0])
        self.assertIn(".bdh-n .tt:not(.mot) .kv b:not(.th)", CSS.split("@media(max-width:384px){.bdh-n", 1)[1].split("}", 1)[0].join((".bdh-n", "")))

    def test_nhieu_tep(self):
        """Tệp nối nhau thì mỗi tệp 01 hàng tên; tệp xen kẽ từng dòng thì tên tệp nằm trong dòng."""
        self.mau()
        d, x = self.solieu(), self.dong("gmv")
        for thu, dau, trong in ((lambda i: i >= 30, 2, 0), (lambda i: i % 2, 0, 58), (lambda i: 0, 1, 0)):
            ds = [o | {"lonap_id": f"L{int(thu(i))}", "ten_hienthi": f"tep{int(thu(i))}.xlsx", "trang": None, "hang": i + 2} for i, o in enumerate(x["ds"])]
            h, c = self.goi_ve("bdhNganDs", d, {"so": "gmv", "x": x | {"ds": ds}}, "2026-12-22")
            self.assertEqual((h.count("bdh-tep"), h.count("<em title=")), (dau, trong))
            self.assertIn("Shop A Hàng 2", c)
        ds = [o | {"lonap_id": "L", "ten_hienthi": "t.xlsx", "trang": '"T<12>"', "hang": 7} for o in x["ds"]]   # khổ hẹp cắt tên trang, không cắt số hàng
        h, _ = self.goi_ve("bdhNganDs", d, {"so": "gmv", "x": x | {"ds": ds}}, "2026-12-22")
        self.assertIn('<span class="bdh-cd" title="&quot;T&lt;12&gt;&quot;, hàng 7"><span class="c">&quot;T&lt;12&gt;&quot;,</span> <span class="h">hàng 7</span></span>', h)


class KiemMotDong(_Ngan, NenGhi):
    def nap_tep(self):
        with mock.patch.object(bocuc, "tim", return_value=None):
            lo = self.lo_moi("Ngày;Shop;GMV (RM);Ghi chú;Số đơn\n2026-12-15;Shop A;1250,50;<i>quen</i>;\n2026-12-16;Shop A;990;;2\n".encode())
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [{
                "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
                "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"},
                        {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "E", "truong": "so_don", "kieu": "so"}]}]})
        self.ghi(lo)
        return lo

    def mo_dong(self, q=None, **them):
        x = self.dong("gmv", ky="2026-12")
        i = next(i for i, o in enumerate(x["ds"]) if o["ngay"] == "2026-12-15")
        return (*self.goi_ve("bdhNganMot", self.solieu(ky="2026-12"), {"so": "gmv", "x": x, "mot": i, "kq": self.mot(x["ds"][i]["dong"]) | (q or {})} | them), x)

    def test_o_trong_tep(self):
        self.nap_tep()
        h, c, x = self.mo_dong()
        for y in ("Dòng gốc Shop A · 15/12/2026 · GMV 1.250,50 MYR", "Tệp so.csv Hàng 2 Nạp lúc", "Nội dung gốc Cột Giá trị Ngày 15/12/2026 Shop Shop A GMV (RM) 1250,50 Ghi chú", "Số đơn – Xem trước tệp"):
            self.assertIn(y, c)
        self.assertNotIn("Trang tính", c)
        self.assertNotIn("<i>quen", h)
        self.assertIn("data-bdh-lui", h)
        self.assertNotIn("Xem trước", self.mo_dong({"xem_duoc": False})[1])
        self.assertIn("Hàng 2", self.ngan("gmv", ky="2026-12")[1])
        self.assertIn("so.csv", self.ngan("gmv", ky="2026-12")[1])

    def test_so_sua_tay_va_nhieu_hang(self):   # QĐ915: số đang dùng, nhãn, dưới là chữ trong tệp
        self.nap_tep()
        o = [{"cot": "Số đơn", "truong": "so_don", "giatri": "-3", "sua_tay": True, "moi": 25}, {"cot": "GMV (RM)", "truong": "gmv", "giatri": None, "sua_tay": True, "moi": {"tien": "MYR", "so": 15000}},
             {"cot": None, "truong": "don_huy", "giatri": None, "sua_tay": True, "moi": 0}]
        _, c, _ = self.mo_dong({"o": o, "trang": "T12", "vi_tri": [["T12", 2], ["T12", 7]]})
        for y in ("Trang tính T12 Hàng 2, 7", "Số đơn 25 sửa tay Trong tệp: -3", "GMV (RM) 150,00 sửa tay Trong tệp: –", "Đơn hủy 0 sửa tay Xem trước"):
            self.assertIn(y, c)
        self.assertIn("Hàng T1, hàng 2 · T2, hàng 5", self.mo_dong({"trang": "T1", "vi_tri": [["T1", 2], ["T2", 5]]})[1])


GIA = """
  const goi = [], hop = [], than = {scrollTop: 0, scrollHeight: 4000, clientHeight: 500, addEventListener() {}}; let tra = {}, dong_ = 0;
  const lop = {hidden: true, className: '', innerHTML: '', contains: () => false, querySelector: s => s === '.hop-than' ? than : null, remove() {}};
  globalThis.api = async u => { goi.push(u); const k = Object.keys(tra).find(x => u.startsWith(x)); const v = typeof tra[k] === 'function' ? tra[k](u) : tra[k]; if (v && v.loi) throw v; return v || {}; };
  globalThis.bao = () => {}; globalThis.mo = () => { lop.hidden = false; }; globalThis.dongHop = () => { lop.hidden = true; };
"""


class KiemHanhVi(unittest.TestCase):
    def chay(self, ma):
        import kiemthu.ban0129.test_t129r3_man03 as g
        nen = g.nen_node().replace("$ = () => null", "$ = s => ({'#bdh-lop': lop, '#bdh-lop .hop-than': than})[s] || null", 1)
        with mock.patch.object(g, "nen_node", return_value=nen.replace("const hien = ", GIA + "const hien = ", 1)):
            return node(ma)

    SO = """const D1 = v => ({co_dulieu: true, ky: {ma: '2026-12'}, loc: {san: [], shop: []}, tien_le: {MYR: 2}, the: {doanhthu: {goc: [{tien: 'MYR', so: v}], gmv: [{tien: 'MYR', so: v}]}, quangcao: {goc: []}, huyhoan: {goc: []}}, xephang: [], cau10: []});
      const X = (v, n, con, tu) => ({cachtinh: [{ma: 'gmv', ve: null, tien: 'MYR', so: v, dau: '+'}], ds: Array.from({length: n}, (_, i) => ({dong: 'd' + (tu + i), ve: null, ngay: '2026-12-05', shop: 'S1', ten: 'A', tien: 'MYR', so: 1, hang: 2, lonap_id: 'L', ten_hienthi: 't.csv'})), tong_dong: v ? 150 : 0, tong: v ? [{tien: 'MYR', so: v}] : [], con, tien_le: {MYR: 2}});
      const nut = {closest: () => null}; globalThis.veBdh = () => {};
    """

    def test_mo_tai_them_va_quay_lai(self):
        kq = self.chay(self.SO + """(async () => { const ra = {}; BDH.d = D1(500); BDH.dLoc = {ky: '2026-12', san: '', shop: ''}; BDH.loc = {ky: '2026-11', san: '', shop: ''};
          tra = {'/dieuhanh/dong?': u => u.includes('trang=2') ? X(500, 51, false, 99) : X(500, 100, true, 0), '/dieuhanh/dong/': {o: [], vi_tri: [['T', 2]], xem_duoc: false}};
          await nutBdh(nut, {bdhSo: 'gmv'}); ra.goi = [...goi]; ra.mo = [lop.hidden, lop.className, BDH.ng.ds.length]; than.scrollTop = 700;
          await nutBdh(nut, {bdhDong: '3'}); ra.dong = goi[goi.length - 1]; ra.mot = lop.innerHTML.includes('data-bdh-lui'); than.scrollTop = 0; await nutBdh(nut, {bdhLui: ''}); ra.cuon = than.scrollTop;
          await Promise.all([bdhNganThem(), bdhNganThem()]); ra.them = [goi.filter(u => u.includes('trang=2')).length, BDH.ng.ds.length, BDH.ng.con]; bdhQuen(); ra.quen = BDH.ng; console.log(JSON.stringify(ra)); })();""")
        self.assertEqual(kq["goi"], ["/dieuhanh/dong?so=gmv&ky=2026-12&trang=1"], "theo bộ lọc của số đang hiện")
        self.assertEqual((kq["mo"], kq["dong"], kq["mot"], kq["cuon"], kq["them"], kq["quen"]), ([False, "lop keo bdh-n", 100], "/dieuhanh/dong/d3", True, 700, [1, 150, False], None))

    def test_so_moi_hon_man_thi_tai_lai_man(self):
        kq = self.chay(self.SO + """(async () => { const ra = {}; BDH.d = D1(500); BDH.dLoc = {ky: '', san: '', shop: ''};
          tra = {'/dieuhanh/dong?': X(700, 3, false, 0), '/dieuhanh/solieu': D1(700), '/dieuhanh/vanhanh': {}}; await nutBdh(nut, {bdhSo: 'gmv'}); ra.goi = goi.filter(u => u.includes('solieu')).length; ra.khop = lop.innerHTML.includes('circle-check');
          tra['/dieuhanh/dong?'] = X(0, 0, false, 0); tra['/dieuhanh/solieu'] = {...D1(1), n: 1}; await nutBdh(nut, {bdhSo: 'gmv'}); ra.het = BDH.ng.loi; await nutBdh(nut, {bdhTailai: ''}); ra.dong = [lop.hidden, BDH.ng]; console.log(JSON.stringify(ra)); })();""")
        self.assertEqual(kq, {"goi": 1, "khop": True, "het": "het", "dong": [True, None]})

    def test_loi(self):
        kq = self.chay(self.SO + """(async () => { const ra = {}; BDH.d = D1(500); BDH.dLoc = {ky: '', san: '', shop: ''}; const loi = s => ({loi: 1, status: s});
          tra = {'/dieuhanh/dong?': () => loi(500), '/dieuhanh/dong/': () => loi(404)}; await nutBdh(nut, {bdhSo: 'gmv'}); ra.a = BDH.ng.loi; tra['/dieuhanh/dong?'] = u => u.includes('trang=2') ? loi(0) : X(500, 100, true, 0);
          await nutBdh(nut, {bdhNgai: ''}); ra.b = [BDH.ng.loi, BDH.ng.ds.length]; await bdhNganThem(); await bdhNganThem(); ra.c = [goi.filter(u => u.includes('trang=2')).length, BDH.ng.con, lop.innerHTML.includes('data-bdh-them')];
          tra['/dieuhanh/dong?'] = X(500, 50, false, 100); await nutBdh(nut, {bdhThem: ''}); ra.d = BDH.ng.ds.length; await nutBdh(nut, {bdhDong: '0'}); ra.e = [BDH.ng.loi1, lop.innerHTML.includes('data-bdh-tailai')]; console.log(JSON.stringify(ra)); })();""")
        self.assertEqual(kq, {"a": "loi", "b": ["", 100], "c": [1, True, True], "d": 150, "e": ["het", True]})

    def test_mau(self):
        ngan = CSS.split("button.bdh-so,button.bdh-d", 1)[1]
        self.assertNotRegex(ngan, r"border-left|#[0-9a-fA-F]{3,6}\b")


if __name__ == "__main__":
    unittest.main()
