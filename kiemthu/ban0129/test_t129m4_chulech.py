"""T129-M4: câu "Số này đúng không?" khi số lệch cỡ (CH11) nêu đúng cột bị lệch, kèm số trong tệp và số thường ngày (QĐ986); tệp lẫn loại tiền thì mỗi câu nói rõ loại tiền của mình (QĐ990).

Số bịa, tên giả, AI giả, 0 mạng.
"""
from pathlib import Path

from kiemthu.ban0129.test_t129m4_lechcot import KiemLechCot as _Lech
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129m4_ogo import NenOgo, cau, cc
from kiemthu.ban0129.test_t129m4_phamvi import NGAY, KiemCoTungTien as _Tien

GOC = Path(__file__).resolve().parents[2]
CAU = """console.log(JSON.stringify(VAO.v.ds.map(q => { const d = {cau: VAO.v.ds, phan: [], bao: [], tien_le: {MYR: 2, USD: 2, VND: 0}, so_shop: 2, ...VAO.d}, c = cnaTra(d, q);
  return {hoi: cnaNb(c.hoi), phu: cnaNb(c.phu || ''), bang: c.bang || '', a: cnaNb(c.a), nut: q.chon.filter(x => x.ma !== 'de_cho').map(x => c.nut(x.ma, x.ketqua).filter(Boolean).join(' ')), xn: cnaXn(d, q).map(cnaNb)}; })));"""
TIEU = {"gmv_don": "GMV (RM)", "gmv": "GMV (RM)", "giatri_huy": "Hủy (RM)", "giatri_hoan": "Hoàn (RM)", "qc_chung": "Quảng cáo", "qc_gmvmax": "GMV Max", "qc_cads": "C Ads"}


def lech(*cot, so=19, tien="MYR", mau=(), id_="CH11::S2:co", chon=("dung", "chon_lai")):
    """Câu lệch cỡ đúng khuôn máy chủ trả; `cot` = (trường, số trong tệp, số thường ngày)."""
    ds = [{"truong": f, "cot": "E", "tieu_de": TIEU[f], "tep": {"tien": tien, "so": a}, "thuong": {"tien": tien, "so": b}, "lan": max(a // b, b // a), "cao": a > b, "so_dong": so} for f, a, b in cot]
    k = {"gmv_don": ds[0]["tep"], "gmv_don_thuong": ds[0]["thuong"]} if cot[0][0] == "gmv_don" else {"gmv_don": None, "gmv_don_thuong": None}
    return cau("CH11", so, chon, "lech_co", shop="S2", ten="Shop B", cot="E", tieu_de=ds[0]["tieu_de"], cot_lech=ds, lan=ds[0]["lan"], hai_so=None, mau=[{"o": o, "chu": x} for o, x in mau] or None, **k) | {"id": id_}


class KiemChuLech(NenOgo):
    def cau_(self, *ds):
        sach = lambda x: x.replace("\u00a0", " ").replace("\u2060", "")
        return [{k: [sach(y) for y in v] if isinstance(v, list) else sach(v) if k != "bang" else v for k, v in x.items()} for x in ve({}, viec=CAU, ds=list(ds))]

    def test_tung_cot(self):
        """Hỏi đúng tên cột bị lệch; cột không chia theo đơn thì ghi "/ngày"."""
        for f, ten, duoi in (("gmv_don", "GMV/đơn", ""), ("gmv", "GMV", "/ngày"), ("giatri_huy", "Hủy", "/ngày"), ("giatri_hoan", "Hoàn", "/ngày"), ("qc_chung", "Quảng cáo", "/ngày"), ("qc_gmvmax", "Quảng cáo", "/ngày"), ("qc_cads", "Quảng cáo", "/ngày")):
            with self.subTest(f):
                a, b = self.cau_(lech((f, 76_613, 2_554)), lech((f, 40, 40_000)))
                self.assertEqual((a["hoi"], a["phu"]), (f"{ten} Shop B cao gấp 29 lần thường ngày. Số này đúng không?", f"19 hàng · trong tệp 766,13{duoi} · thường ngày 25,54{duoi}"))
                self.assertEqual((b["hoi"], b["phu"]), (f"{ten} Shop B thấp hơn 1.000 lần thường ngày. Số này đúng không?", f"19 hàng · trong tệp 0,40{duoi} · thường ngày 400,00{duoi}"))
                self.assertEqual((a["nut"], a["a"]), (["Đúng, giữ nguyên", "Chọn lại loại tiền, đơn vị tiền"], f"{ten} Shop B khác thường ngày:"))
                cot, dau = ("GMV, Số đơn", "GMV/đơn ") if f == "gmv_don" else (ten, "")      # QĐ1010
                self.assertEqual((a["xn"], b["xn"]), ([f"19 hàng ở cột {cot}", f"Shop B · {dau}cao gấp 29 lần thường ngày"], [f"19 hàng ở cột {cot}", f"Shop B · {dau}thấp hơn 1.000 lần thường ngày"]))

    def test_so_lan_cham_ngan_nghin(self):
        a, b = self.cau_(lech(("gmv", 1_050_000, 1_000)), lech(("gmv", 3_000, 1_000)))
        self.assertIn("cao gấp 1.050 lần", a["hoi"])
        self.assertIn("cao gấp 03 lần", b["hoi"])

    def test_nhieu_cot_mot_cau(self):
        """Nhiều cột cùng lệch: 01 câu nêu đủ tên cột; mỗi cột 01 hàng số trong tệp, số thường ngày. Lệch khác nhau thì không gán số lần của 01 cột cho cả câu."""
        x, y, z = self.cau_(lech(("giatri_huy", 300, 9_000), ("qc_chung", 1_000, 30_000)), lech(("giatri_huy", 300, 9_000), ("qc_chung", 1_000, 40_000)), lech(("gmv_don", 300_000, 1_000), ("qc_gmvmax", 1_000, 300_000), ("qc_cads", 1_000, 300_000)))
        self.assertEqual((x["hoi"], x["phu"]), ("Hủy, quảng cáo Shop B thấp hơn 30 lần thường ngày. Số này đúng không?", "19 hàng"))
        self.assertEqual(y["hoi"], "Hủy, quảng cáo Shop B khác xa thường ngày. Số này đúng không?")
        self.assertEqual(z["hoi"], "GMV/đơn, quảng cáo Shop B khác xa thường ngày. Số này đúng không?")
        self.assertEqual(chu(y["bang"]), ["Cột | Trong tệp | Thường ngày", "Hủy (RM) | 3,00/ngày | 90,00/ngày", "Quảng cáo | 10,00/ngày | 400,00/ngày"])
        self.assertEqual(chu(z["bang"])[1:], ["GMV (RM) | 3.000,00 | 10,00", "GMV Max | 10,00/ngày | 3.000,00/ngày", "C Ads | 10,00/ngày | 3.000,00/ngày"])
        self.assertEqual([k["xn"] for k in (x, y, z)], [["19 hàng ở cột Hủy, Quảng cáo", "Shop B · thấp hơn 30 lần thường ngày"], ["19 hàng ở cột Hủy, Quảng cáo", "Shop B · khác xa thường ngày"],
                                                       ["19 hàng ở cột GMV, Số đơn, Quảng cáo", "Shop B · khác xa thường ngày"]])      # QĐ1010

    def test_bang_mau_to_cot_bi_hoi(self):
        """01 cột lệch: bảng mẫu là các ô của đúng cột đó, viết như trong tệp, tô màu; không có ô mẫu thì không có bảng."""
        a, b = self.cau_(lech(("giatri_huy", 40, 40_000), mau=(("E2", "0.4"), ("E3", "0.4"))), lech(("gmv", 40, 40_000)))
        self.assertEqual(chu(a["bang"]), ["Hàng | Hủy (RM)", "2 | 0.4", "3 | 0.4"])
        self.assertEqual(a["bang"].count('class="cna-hq"'), 2)
        self.assertEqual(b["bang"], "")

    def test_lo_cu_khong_co_truong_moi(self):
        q = lech(("gmv_don", 76_613, 2_554))
        q["dulieu"].pop("cot_lech")
        r, = self.cau_(q)
        self.assertEqual((r["hoi"], r["phu"]), ("GMV/đơn Shop B cao gấp 29 lần thường ngày. Số này đúng không?", "19 hàng · trong tệp 766,13 · thường ngày 25,54"))

    def test_hai_loai_tien_hai_cau(self):
        """01 shop có 02 câu cùng loại: câu nào cũng ghi loại tiền của mình."""
        lai = cau("CH3", 2, ("MYR", "USD"), "chon_lai", shop=[{"shop": "S2", "ten": "Shop B", "ten_tep": "Shop B", "tien": "MYR", "so_dong": 2}], dong=[{"ghi": "MYR", "so": 1}, {"ghi": "USD", "so": 2}], khai=None, cac_cot=cc("GMV", "Hủy")) | {"id": "CH3::S2@USD:lai"}
        dv = cau("CH14", 2, (1, 1000), "chon_lai", tieu_de="GMV", ten_shop="Shop B") | {"id": "CH14::S2@USD:lai"}
        a, b, c, d, e = self.cau_(lech(("gmv", 500, 500_000), tien="USD", id_="CH11::S2@USD:co"), lech(("gmv", 400, 400_000), id_="CH11::S2@MYR:co"), lai, dv, dv | {"id": "CH14::S2:lai"})
        self.assertEqual((a["phu"], b["phu"]), ("19 hàng · trong tệp 5,00 USD/ngày · thường ngày 5.000,00 USD/ngày", "19 hàng · trong tệp 4,00 MYR/ngày · thường ngày 4.000,00 MYR/ngày"))
        self.assertEqual((c["hoi"], c["phu"]), ("02 hàng của Shop B. Dùng tiền gì?", "02 hàng · tệp ghi USD"))
        self.assertEqual((d["phu"], e["phu"]), ("02 hàng · tệp ghi USD", "02 hàng"))
        self.assertEqual([x["xn"] for x in (a, b, c)], [["19 hàng ở cột GMV", "Shop B · tệp ghi USD · thấp hơn 1.000 lần thường ngày"], ["19 hàng ở cột GMV", "Shop B · tệp ghi MYR · thấp hơn 1.000 lần thường ngày"],
                                                       ["02 hàng ở cột GMV, Hủy", "Shop B · tệp ghi USD · chưa rõ loại tiền"]])      # QĐ1010
        self.assertEqual(d["xn"], ["02 hàng ở cột GMV", "Shop B · chưa rõ ghi đủ hay theo nghìn"])

    def test_khac_khai_moi_loai_mot_cau(self):
        """Tệp ghi 02 loại tiền khác phần khai: mỗi câu chỉ nêu loại của câu đó, dù phần liệt kê còn loại khác (`ghi`)."""
        q = lambda m: cau("CH3", 1, ("MYR", m), "khac_khai", shop=[], ghi=m, dong=[{"ghi": "MYR", "so": 1}, {"ghi": "USD", "so": 1}, {"ghi": "VND", "so": 1}], khai={"ten": "Shop A", "tien": "MYR"}, cac_cot=cc("GMV")) | {"id": f"CH3::S1:{m}"}
        a, b = self.cau_(q("USD"), q("VND"))
        self.assertEqual((a["hoi"], b["hoi"]), ("01 hàng của Shop A ghi USD, shop đang khai MYR. Dùng tiền gì?", "01 hàng của Shop A ghi VND, shop đang khai MYR. Dùng tiền gì?"))
        self.assertEqual((a["nut"], b["nut"]), (["MYR shop đang khai", "USD tệp ghi"], ["MYR shop đang khai", "VND tệp ghi"]))
        self.assertEqual((a["a"], b["xn"]), ("01 hàng của Shop A ghi USD, shop khai MYR:", ["01 hàng ở cột GMV", "Shop A · tệp ghi VND · shop khai MYR"]))      # QĐ1010


class KiemDuongThat(_Lech):
    """Tệp giả → máy chủ → chữ trên màn."""

    def test_man(self):
        self.cu(gmv=5000, huy=90, qc=400)
        _, m = self.nap_ngay(("12-01",), 5000, 3, 400, ten="b.csv")
        t = "\n".join(chu(ve(m)))
        self.assertIn("Hủy Shop A thấp hơn 30 lần thường ngày. Số này đúng không?", t)
        self.assertIn("01 hàng · trong tệp 3,00/ngày · thường ngày 90,00/ngày", t)


class KiemTienThat(_Tien):
    def test_man(self):
        lo, _ = self.tep([(f"2026-11-{n:02}", 5000, "", "USD") for n in range(1, 21)] + [(f"2026-11-{n}", 4000, "", "MYR") for n in range(21, 28)], "a.csv")
        self.ghi(lo)
        lo, m = self.tep([(NGAY[0], 5, "", "USD"), (NGAY[1], 4, "", "MYR")], "b.csv")
        for i, tien in (("CH11::S1@MYR:co", "4,00 MYR"), ("CH11::S1@USD:co", "5,00 USD")):
            t = "\n".join(chu(ve(m, hoi=i)))
            self.assertIn("GMV Shop A thấp hơn 1.000 lần thường ngày. Số này đúng không?", t)
            self.assertIn(f"trong tệp {tien}/ngày", t)
        m = self.tra(lo, "CH11::S1@USD:co", "chon_lai")
        for i in ("CH3::S1@USD:lai", "CH14::S1@USD:lai"):
            self.assertIn("tệp ghi USD", "\n".join(chu(ve(m, hoi=i))))


class KiemTenCotLien(NenOgo):
    def test_ten_cot_khong_tach_giua_chu(self):
        """Tên shop rất dài ở khổ 360: chỉ ô đầu được ngắt giữa chữ, tên cột "GMV" ở ô sau vẫn liền."""
        css = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
        ngat, giu = css.find(".cna .cna-bg.ml td.tr{white-space:normal;overflow-wrap:anywhere}"), css.find(".cna .cna-bg.ten td.tr:not(:first-child){overflow-wrap:break-word}")
        self.assertGreater(ngat, 0)
        self.assertGreater(giu, ngat)


for _k in (KiemDuongThat, KiemTienThat):          # chỉ chạy bài viết ở đây, không chạy lại bài của lớp cha
    for _t in [x for x in dir(_k) if x.startswith("test_") and x not in vars(_k)]:
        setattr(_k, _t, None)
del _k, _t, _Lech, _Tien
