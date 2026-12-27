"""0.12.10 T1210-11 (QĐ874, QĐ1094, QĐ1095, QĐ1116, QĐ1021): tìm mã viết kiểu nào cũng ra; thêm mã, tên gần giống thì hỏi, người thêm quyết; mã ngoài, combo, barcode,
giá vốn tạm so theo mã nên đổi SKU, shop "từ ngày" không ghi trùng được."""
import json
import re
import threading
import unittest

from kiemthu.ban0126.test_t12601_bomachung import U, H, NenBMC
from kiemthu.ban0126.test_t12602_giaodien import BMC, _node
from maychu.dulieu import bomachung, ketnoi, muigio

HN = muigio.hom_nay()
SAU = "2099-01-01"


class Nen(NenBMC):
    def setUp(self):
        super().setUp()
        self.s = self.post("/shop", {"ten": "Shop A", "hieuluc_tu": "2026-01-01"})
        self.a, self.b, self.c3 = (self.post("/sku", {"ten": t, "loai": "hang", "hieuluc_tu": "2026-01-01"}) for t in ("Áo thun trắng", "Áo thun đen", "Quần kaki be"))

    def ghep(self, ma, sku, http=200, **them):
        than = {"nguon": "tiktokshop", "shop_id": self.s["id"], "ma_ngoai": ma, "doituong_loai": "sku", "doituong_id": sku["ma"], "hieuluc_tu": "2026-02-01"} | them
        r = self.c.post(U + "/mangoai", json=than, headers=H)
        self.assertEqual(r.status_code, http, r.text)
        return r.json() if http == 200 else r.json()["detail"]

    def doi_ngay(self, ten, x, tu, pb=1, **doi):
        """"Thay đổi từ ngày" → mã có thêm 01 bản, `id` khác."""
        return self.post(f"/{ten}/{x['id']}/sua", {"kieu": "tungay", "thaydoi": doi, "phienban": pb, "tu_ngay": tu})

    def dem(self, bang="ghep_mangoai", dk="1"):
        return self.sql(f"SELECT count(*) FROM {bang} WHERE {dk}")[0][0]

    def tim(self, ten, chu, **them):
        return self.c.get(f"{U}/{ten}", params={"tim": chu, **them}).json()["ds"]


class KiemTim(Nen):
    def test_kieu_nao_cung_ra(self):
        self.ghep("AO-99", self.a)
        self.ghep("áo 1.02", self.b)
        for chu in ("AO99", "ao.99", "AO-99", "ao 99", " Áo_99 "):
            self.assertEqual([d["ma_ngoai"] for d in self.tim("mangoai", chu)], ["AO-99"], chu)
        self.assertEqual([d["ma_ngoai"] for d in self.tim("mangoai", "AO102")], ["áo 1.02"])
        self.assertEqual([d["ten"] for d in self.tim("sku", "ao thun TRANG")], ["Áo thun trắng"])
        self.assertEqual([d["ten"] for d in self.tim("sku", "aothun")], [])          # tên chỉ bỏ dấu, hoa thường
        self.assertEqual([d["ma_ngoai"] for d in self.tim("mangoai", "-")], ["AO-99"])          # toàn dấu câu: so nguyên chữ

    def test_tim_combo_theo_ma_ten_combo(self):
        cb = self.post("/sku", {"ten": "Bộ quà Tết", "loai": "combo", "hieuluc_tu": "2026-01-01"})
        self.post("/combo", {"combo_id": cb["id"], "sku_id": self.a["id"], "so_chiec": 2})
        self.assertEqual([len(self.tim("combo", x)) for x in ("bo qua tet", cb["ma"], "không có")], [1, 1, 0])

    def test_man_va_may_chu_cung_quy_tac(self):
        mau = ["AO-99", "áo 9.9", "Đầm_XL", "---", "", "日本-01", "ก่า 5", "กา 5", "ÀO\u0301", "A\u0301o", "ｶﾞ-1", "가-1", "Straße 1", "x²-3", "№ 5", "A/B\u00a0C", "🍎", "İ-1", "ΣΑΣ-1"]
        dau = "\n".join(x for x in BMC.splitlines() if x.startswith(("const bmcGap = ", "const bmcGapTen = ")))
        kq = json.loads(_node(dau + "\nconsole.log(JSON.stringify(" + json.dumps(mau) + ".map(x => [bmcGap(x), bmcGapTen(x)])))"))
        self.assertEqual(kq, [[bomachung._gap(x), bomachung._bo_dau(x)] for x in mau])
        self.assertNotEqual(kq[6][0], kq[7][0])          # dấu nguyên âm rời của chữ khác không bị bỏ


class KiemHoiMaNgoai(Nen):
    def test_khac_cach_viet_khac_hang_thi_hoi(self):
        self.ghep("AO-99", self.a)
        d = self.ghep("AO99", self.b, 409)
        self.assertEqual(d, {"loi": "ma_gan_giong", "ma_ngoai": "AO99", "chon": self.b["ma"],
                             "ds": [{"ma_ngoai": "AO-99", "loai": "sku", "id": self.a["ma"], "ma": self.a["ma"], "ten": "Áo thun trắng", "tu": None}]})
        self.assertEqual(self.dem(), 1)          # chưa trả lời thì 0 dòng mới
        self.ghep("AO99", self.a, da_hoi=[["AO-99", "sku", self.a["ma"]]])          # Cùng một mã
        self.assertEqual(self.sql("SELECT ma_ngoai, doituong_id FROM ghep_mangoai ORDER BY rowid"), [("AO-99", self.a["ma"]), ("AO99", self.a["ma"])])

    def test_ma_khac_thi_ghep_hang_vua_chon(self):
        self.ghep("AO-99", self.a)
        self.ghep("AO99", self.b, da_hoi=[["AO-99", "sku", self.a["ma"]]])
        self.assertEqual(self.sql("SELECT doituong_id FROM ghep_mangoai WHERE ma_ngoai = 'AO99'"), [(self.b["ma"],)])

    def test_khong_hoi_khi_khong_can(self):
        self.ghep("AO-99", self.a)
        self.ghep("AO.99", self.a)          # cùng hàng
        self.ghep("AO99", self.b, nguon="shopee")          # khác nguồn
        s2 = self.post("/shop", {"ten": "Cửa hàng 2"})
        self.ghep("AO99", self.b, shop_id=s2["id"])          # khác shop
        self.ghep("AO99", {"ma": self.s["ma"]}, doituong_loai="shop")          # loại shop
        self.ghep("...", self.a)
        self.ghep("---", self.b)          # gập ra rỗng thì so nguyên chữ

    def test_nhieu_ma_va_ma_tu_ngay_sau(self):
        self.ghep("AO-99", self.a, hieuluc_tu=SAU)
        self.assertEqual([(x["ma_ngoai"], x["tu"]) for x in self.ghep("AO99", self.b, 409)["ds"]], [("AO-99", SAU)])
        self.ghep("AO.99", self.c3, da_hoi=[["AO-99", "sku", self.a["ma"]]])
        ds = self.ghep("AO99", self.b, 409, da_hoi=[["AO-99", "sku", self.a["ma"]]])["ds"]          # có mã gần giống người thêm chưa thấy thì hỏi lại
        self.assertEqual([x["ma"] for x in ds], [self.c3["ma"], self.a["ma"]])
        self.ghep("AO99", self.b, da_hoi=[[x["ma_ngoai"], x["loai"], x["id"]] for x in ds])

    def test_ngay_ghep_cua_tung_ma(self):
        """QĐ1128: ghép từ hôm nay không kèm ngày, ghép từ ngày sau kèm ngày, đã hết hạn thì không nêu."""
        g = self.ghep("AO/99", self.c3)
        self.post(f"/mangoai/{g['id']}/boghep", {"den_ngay": HN})
        self.ghep("AO-99", self.a, hieuluc_tu=HN)
        self.ghep("AO.99", self.c3, hieuluc_tu=SAU, da_hoi=[["AO-99", "sku", self.a["ma"]]])
        self.assertEqual({x["ma_ngoai"]: x["tu"] for x in self.ghep("AO99", self.b, 409)["ds"]}, {"AO-99": None, "AO.99": SAU})

    def test_da_bo_ghep_thi_khong_hoi(self):
        g = self.ghep("AO-99", self.a)
        self.post(f"/mangoai/{g['id']}/boghep", {"den_ngay": HN})
        self.ghep("AO99", self.b)

    def test_da_tra_loi_mot_lan_thi_ghep_lai_khong_hoi(self):
        self.ghep("AO-99", self.a)
        g = self.ghep("AO99", self.b, da_hoi=[["AO-99", "sku", self.a["ma"]]])
        self.post(f"/mangoai/{g['id']}/boghep", {"den_ngay": HN})
        self.ghep("AO99", self.b, hieuluc_tu=HN)

    def test_ghep_lai_ma_chua_tung_cung_hieu_luc_thi_hoi(self):
        g = self.ghep("AO99", self.b)
        self.post(f"/mangoai/{g['id']}/boghep", {"den_ngay": "2026-03-01"})
        self.ghep("AO-99", self.a, hieuluc_tu="2026-04-01")
        self.ghep("AO99", self.b, 409, hieuluc_tu="2026-05-01")

    def test_shop_doi_tu_ngay_van_la_mot_shop(self):
        g = self.ghep("AO-99", self.a)
        moi = self.doi_ngay("shop", self.s, "2026-06-01", thitruong="MY")["id"]
        self.assertEqual(self.ghep("AO-99", self.a, 409, shop_id=moi, hieuluc_tu="2026-07-01")["loi"], "chong_lan_hieuluc")
        self.assertEqual(self.ghep("AO99", self.b, 409, shop_id=moi, hieuluc_tu="2026-07-01")["loi"], "ma_gan_giong")
        self.post(f"/mangoai/{g['id']}/boghep", {"den_ngay": "2026-08-01"})
        self.assertEqual(self.c.get(U + "/mangoai").json()["chua_ghep"], 1)
        self.ghep("AO-99", self.a, shop_id=moi, hieuluc_tu="2026-09-01")
        self.assertEqual(self.c.get(U + "/mangoai").json()["chua_ghep"], 0)

    def test_hai_nguoi_luu_cung_luc(self):
        self.ghep("AO-99", self.a)
        ra, cho = [], threading.Barrier(2)

        def gui(ma):
            cho.wait(10)
            r = self.c.post(U + "/mangoai", json={"nguon": "tiktokshop", "shop_id": self.s["id"], "ma_ngoai": ma, "doituong_loai": "sku", "doituong_id": self.b["ma"]}, headers=H)
            ra.append(r.status_code)
        ds = [threading.Thread(target=gui, args=("QK-1",)) for _ in range(2)]
        [t.start() for t in ds], [t.join(30) for t in ds]
        self.assertEqual((sorted(ra), self.dem(dk="ma_ngoai = 'QK-1'")), ([200, 409], 1))


class KiemTenGanGiong(Nen):
    def test_cap_ten(self):
        for a, b, hoi in (("Áo thun trắng M", "Ao thun trang size M", True), ("Áo thun trắng M", "Áo thun trắng L", False), ("Áo thun", "ÁO  THUN", True), ("Áo-thun", "aothun", True),
                          ("Kho Hà Nội", "Kho Hà Nội 2", True), ("Trắng áo thun", "Áo thun trắng", True), ("Nho", "Nho xanh", False), ("Shop A", "Shop B", False), ("Sữa 1.5 L", "Sữa 15 L", True),
                          ("Sữa tươi 1.5 L", "Sữa tươi 2.5 L", False), ("Áo M2", "Áo M 2", True), ("---", "...", False), ("Áo thun trắng", "Combo Áo thun trắng 02 cái", False)):
            self.assertIs(bomachung.ten_gan_giong(a, b), hoi, (a, b))
            self.assertIs(bomachung.ten_gan_giong(b, a), hoi, (b, a))

    def test_hoi_roi_van_them_hoac_thoi(self):
        d = self.loi("/sku", {"ten": "Ao thun trang size", "loai": "hang"}, 409, "ten_gan_giong")
        self.assertEqual(d["ds"], [{"ma": self.a["ma"], "ten": "Áo thun trắng"}])
        self.assertEqual(self.dem("sku"), 3)
        self.post("/sku", {"ten": "Ao thun trang size", "loai": "hang", "da_hoi": [self.a["ma"]]})
        d = self.loi("/sku", {"ten": "Áo thun trắng", "loai": "hang", "da_hoi": [self.a["ma"]]}, 409, "ten_gan_giong")          # mã thứ hai chưa thấy thì hỏi lại, nêu đủ
        self.assertEqual([x["ma"] for x in d["ds"]], [self.a["ma"], "00004"])

    def test_ma_ngung_dung_va_danh_muc_khac(self):
        self.post(f"/sku/{self.a['id']}/ngung")
        self.loi("/sku", {"ten": "ao thun trang", "loai": "hang"}, 409, "ten_gan_giong")
        self.post("/kho", {"ten": "Kho Hà Nội"})
        self.loi("/kho", {"ten": "Kho Ha Noi 2"}, 409, "ten_gan_giong")

    def test_gui_lai_cung_khoa_sau_khi_bi_hoi(self):
        k = {"ten": "Ao thun trang", "loai": "hang", "khoa_gui": "k1"}
        self.loi("/sku", k, 409, "ten_gan_giong")
        self.assertNotIn("trung", self.post("/sku", k | {"da_hoi": [self.a["ma"]]}))
        self.assertTrue(self.post("/sku", k | {"da_hoi": [self.a["ma"]]})["trung"])          # bấm 02 lần
        self.assertEqual(self.dem("sku"), 4)


class KiemSoTheoMa(Nen):
    def test_combo(self):
        cb = self.post("/sku", {"ten": "Bộ quà", "loai": "combo", "hieuluc_tu": "2026-01-01"})
        g = self.post("/combo", {"combo_id": cb["id"], "sku_id": self.a["id"], "so_chiec": 2, "hieuluc_tu": "2026-02-01"})
        a2 = self.doi_ngay("sku", self.a, "2026-03-01", donvi="cái")["id"]
        cb2 = self.doi_ngay("sku", cb, "2026-03-01", donvi="bộ")["id"]
        cb3 = self.doi_ngay("sku", {"id": cb2}, "2026-04-01", 2, donvi="hộp")["id"]
        for c, s in ((cb["id"], a2), (cb2, self.a["id"]), (cb3, a2)):
            self.loi("/combo", {"combo_id": c, "sku_id": s, "so_chiec": 1}, 409, "chong_lan_hieuluc")
        self.post(f"/combo/{g['id']}/boghep", {"den_ngay": HN})
        self.post("/combo", {"combo_id": cb3, "sku_id": a2, "so_chiec": 1, "hieuluc_tu": HN})

    def test_barcode(self):
        self.post("/barcode", {"sku_id": self.a["id"], "barcode": "8934567890123", "hieuluc_tu": "2026-02-01"})
        a2 = self.doi_ngay("sku", self.a, "2026-03-01", donvi="cái")["id"]
        self.loi("/barcode", {"sku_id": a2, "barcode": "8934567890123"}, 409, "chong_lan_hieuluc")          # cùng SKU: đã có, không phải "SKU khác"
        self.loi("/barcode", {"sku_id": self.b["id"], "barcode": "8934567890123"}, 409, "barcode_trung")

    def gia(self, sku, tien, tu, http=200):
        r = self.c.post(U + "/giavon_tam", json={"sku_id": sku, "gia_chiec": tien, "tien_ma": "VND", "hieuluc_tu": tu}, headers=H)
        self.assertEqual(r.status_code, http, r.text)

    def test_gia_von_tam(self):
        self.gia(self.a["id"], 100, "2026-02-01")
        a2 = self.doi_ngay("sku", self.a, "2026-03-01", donvi="cái")["id"]
        self.gia(a2, 120, "2026-01-15", 422)
        self.gia(a2, 120, "2026-04-01")
        self.assertEqual(self.sql("SELECT gia_chiec, hieuluc_den FROM giavon_chiec ORDER BY hieuluc_tu"), [(100, "2026-04-01"), (120, None)])
        self.assertEqual(self.c.get(U).json()["so"]["giavon_tam"], 1)

    def test_gia_von_tam_du_lieu_cu_con_hai_gia(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            for i, (s, tu) in enumerate(((self.a["id"], "2026-02-01"), (self.a["id"], "2026-03-01"))):
                cn.execute("INSERT INTO giavon_chiec (id, sku_id, loai_gia, gia_chiec, tien_ma, hieuluc_tu) VALUES (?, ?, 'tam', 100, 'VND', ?)", (f"g{i}", s, tu))
            cn.commit()
        finally:
            cn.close()
        self.gia(self.a["id"], 120, "2026-02-15", 422)
        self.gia(self.a["id"], 120, "2026-04-01")
        self.assertEqual(self.dem("giavon_chiec", "hieuluc_den IS NULL"), 1)

    def test_hoan_tac_xoa_khong_thanh_hai_dong(self):
        g = self.ghep("AO-99", self.a)
        kq = self.post(f"/mangoai/{g['id']}/xoa")
        self.ghep("AO-99", self.b)
        self.loi("/mangoai/hoantac", {"dieuchinh_id": kq["dieuchinh_id"]}, 409, "chong_lan_hieuluc")
        self.assertEqual(self.dem(), 1)


class KiemHopHoi(unittest.TestCase):
    """Chạy `bmcHoi` thật: chữ đúng bảng V12–V14a, nút gửi đúng phần kèm."""

    def hoi(self, ct):
        def khoi(dau, cuoi):
            i = BMC.index(dau)
            return BMC[i:BMC.index(cuoi, i)]
        ma = ("const BMC = {}, S = {}; const esc = s => String(s ?? ''), hai = n => String(n).padStart(2, '0'), bmcI = () => '';\n"
              + "\n".join(x for x in BMC.splitlines() if x.startswith(("const bmcChu = ", "const bmcNgay = "))) + "\n" + khoi("const CHU_BMC_HOI = ", "function bmcGoHoi")
              + "let than = ''; const o = {insertAdjacentHTML: (_, h) => { than = h; }, addEventListener() {}, classList: {add() {}}, innerHTML: '', scrollIntoView() {}, focus() {}};\n"
              "const $ = q => q === '.bmv-hoi' || q[0] === '#' || q[0] === '.' ? o : null; const bmcGoHoi = () => {};\n"
              "bmcHoi({ct: " + json.dumps(ct) + "}, () => {}); const go = s => s.replace(/<\\/(b|span)>(?=<(b|span)>|<\\/div>)/g, '\\n').replace(/<[^>]+>/g, '');\n"
              "console.log(JSON.stringify([go(than).trim().split('\\n'), BMC.hoi.nut, [...o.innerHTML.matchAll(/<button class=\"btn (btn-\\w+)/g)].map(m => m[1])]))")
        chu, nut, kieu = json.loads(_node(ma))
        return [re.sub("\u00a0", " ", x) for x in chu if x.strip()], [[re.sub("\u00a0", " ", t), x] for t, x in nut], kieu

    A = {"ma_ngoai": "AO-99", "loai": "sku", "id": "00001", "ma": "00001", "ten": "Áo thun trắng", "tu": None}
    C = {"ma_ngoai": "AO.99", "loai": "sku", "id": "00003", "ma": "00003", "ten": "Quần kaki be", "tu": None}

    def ma(self, *ds):
        return self.hoi({"loi": "ma_gan_giong", "ma_ngoai": "AO99", "chon": "00002", "ds": list(ds)})

    def test_v12(self):
        da = [["AO-99", "sku", "00001"]]
        phu = ["Cùng một mã: AO99 ghép với 00001, không phải 00002 vừa chọn.", "Mã khác: AO99 ghép với 00002 vừa chọn."]
        nut = [["Mã khác", {"da_hoi": da}], ["Cùng một mã", {"doituong_loai": "sku", "doituong_id": "00001", "da_hoi": da}]]
        self.assertEqual(self.ma(self.A), (["Mã gần giống AO-99, đang ghép 00001 Áo thun trắng. AO99 là cùng một mã hay mã khác?", *phu], nut, ["btn-phu", "btn-phu"]))
        self.assertEqual(self.ma(self.A | {"tu": "2027-01-01"})[0], ["Mã gần giống AO-99, ghép 00001 Áo thun trắng từ 01/01/2027. AO99 là cùng một mã hay mã khác?", *phu])

    def test_v12b(self):
        chu, nut, _ = self.ma(self.A, self.C)
        self.assertEqual(chu, ["AO99 gần giống 02 mã đã có. Ghép AO99 với mã nào?", "00001 Áo thun trắng: đang ghép với AO-99.", "00003 Quần kaki be: đang ghép với AO.99.", "Mã khác: AO99 ghép với 00002 vừa chọn."])
        self.assertEqual([t for t, _ in nut], ["Mã khác", "00001", "00003"])

    def test_v12d(self):
        """QĐ1128: mã chưa tới ngày ghép thì nêu ngày; có mã đang ghép thì vẫn "đang ghép với"."""
        sau = {"tu": "2027-01-01"}
        chu = self.ma(self.A | sau, self.C)[0]
        self.assertEqual(chu[1:3], ["00001 Áo thun trắng: ghép với AO-99 từ 01/01/2027.", "00003 Quần kaki be: đang ghép với AO.99."])
        chu = self.ma(self.A | sau, self.C, self.A | {"ma_ngoai": "AO/99"})[0]
        self.assertEqual(chu[1], "00001 Áo thun trắng: đang ghép với AO/99.")

    def test_v14(self):
        x = {"ma": "00001", "ten": "Áo thun trắng M"}
        chu, nut, kieu = self.hoi({"loi": "ten_gan_giong", "ds": [x]})
        self.assertEqual(chu, ["Tên gần giống 00001 Áo thun trắng M – vẫn thêm mã mới?", "Dùng mã cũ: giữ 00001, không thêm.", "Vẫn thêm: máy cấp mã mới."])
        self.assertEqual((nut, kieu), ([["Vẫn thêm", {"da_hoi": ["00001"]}], ["Dùng mã cũ", None]], ["btn-phu", "btn-chinh"]))
        chu = self.hoi({"loi": "ten_gan_giong", "ds": [x, {"ma": "00006", "ten": "Ao thun trang M"}]})[0]
        self.assertEqual(chu[:2], ["Tên gần giống 00001 Áo thun trắng M, 00006 Ao thun trang M – vẫn thêm mã mới?", "Dùng mã cũ: giữ các mã đã có, không thêm."])


if __name__ == "__main__":
    unittest.main()
