"""T1210-S1 (KT-01211-21; QĐ1153, QĐ1158, QĐ1134, QĐ958): bấm "Ghi nhận phần đã rõ" khi câu đã gõ chưa áp dụng thì không được ghi số trái câu đó. Số bịa, tên giả, AI giả, 0 mạng.

Đang chờ "Đúng, áp dụng" hoặc AI đang hỏi lại: câu hỏi còn nguyên. AI lỗi, chưa hiểu: cả trang đang hỏi chờ, trang khác đã rõ vẫn ghi; không có trang khác thì câu hỏi còn nguyên."""
import json
import unittest
from datetime import timedelta

from kiemthu.ban0129.test_t129m4_gopcau import NenGop
from kiemthu.ban0129.test_t129m4_man04 import ve
from kiemthu.ban0129.test_t129m4_traloikhac import BAM
from kiemthu.ban0129.test_t129tdb_dichcau import ht
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.dulieu import ketnoi, muigio
from maychu.hethong import doctep

NGAY = ("2026-12-14", "2026-12-15")
GOC = "là Shop A, số ghi theo nghìn"
NGHIN = x("cach_doc", cot="C", he_so=1000)
MOT = (("T1", [[NGAY[0], "Tiệm X", 1030, 5], [NGAY[1], "Shop B", 1031, 6]]),)
HAI = (*MOT, ("T2", [[NGAY[0], "Shop B", 700, 3]]))
TD, TRUONG = ("Ngày", "Shop", "GMV (RM)", "Số đơn"), ("ngay", "shop", "gmv", "so_don")
LOI = ("cho_ap", "hoi_lai", "chua_hieu", "ai_loi")


class KiemGiuCauGo(NenGop):
    def moi(self, *ds):
        self.doCleanups()
        self.setUp()
        return self.nap_gop(*ds, td=[*TD], truong=TRUONG)

    def go_(self, lo, tt_):
        """Gõ `GOC` ở câu tên shop, để lại ở trạng thái `tt_`."""
        tra = {"cho_ap": [tt(x("shop", shop="Shop A"), NGHIN)], "hoi_lai": [ht("Shop nào theo nghìn?", "Shop A")], "chua_hieu": [tt(), tt()], "ai_loi": [None, None]}[tt_]
        t = self.go(lo, GOC, *tra)
        self.assertEqual(t["loi_ma"] or t["trangthai"], tt_)
        return t

    def bam_nut(self, lo):
        return self.tra(lo, "CH8::Tiệm X", "de_cho")

    def con(self, m):
        return [q["id"] for q in m["cau"] if q["traloi"] is None or q["con_lai"]]

    def test_mot_trang_thi_cau_con_nguyen(self):
        for tt_ in LOI:
            with self.subTest(tt_):
                lo = self.moi(*MOT)
                t = self.go_(lo, tt_)
                truoc = self.xem(lo)
                m = self.bam_nut(lo)
                self.assertEqual((self.con(m), m["duoc_ghi"], m["tudo"]["id"], m["tudo"]["trangthai"]), (["CH8::Tiệm X"], False, t["id"], t["trangthai"]))
                self.assertEqual(self.xem(lo), truoc)
                self.ghi(lo, 409)
                self.assertEqual(self.so_kho(), {})

    def test_trang_khac_da_ro_van_ghi(self):
        for tt_ in LOI:
            with self.subTest(tt_):
                lo = self.moi(*HAI)
                t = self.go_(lo, tt_)
                m = self.bam_nut(lo)
                if tt_ in ("cho_ap", "hoi_lai"):
                    self.assertEqual((self.con(m), m["duoc_ghi"], m["tudo"]["id"]), (["CH8::Tiệm X"], False, t["id"]))
                    continue
                self.assertEqual((self.con(m), m["duoc_ghi"], [y["so_dong"] for y in m["cho"]]), ([], True, [2]))
                self.ghi(lo)
                self.assertEqual(self.kho("gmv"), {("S2", NGAY[0]): 700})
                m = self.tra(lo, "CH8::Tiệm X", None)
                self.assertEqual((m["tudo"]["id"], m["tudo"]["goc"]), (t["id"], GOC), "mở lại câu thì chữ đã gõ còn nguyên")

    def test_ap_dung_roi_thi_ghi_theo_nghin(self):
        """Câu không nêu shop: cả cột theo nghìn (QĐ958); câu nêu shop chỉ áp shop đó."""
        for goc, tra, mong in (("số ghi theo nghìn", [NGHIN], 1031000), (GOC, [x("shop", shop="Shop A"), NGHIN], 1031)):
            with self.subTest(goc):
                lo = self.moi(*MOT)
                m = self.ap(lo, self.go(lo, goc, tt(*tra)))
                if self.con(m):
                    self.tra(lo, "CH8::Tiệm X", "S1")
                self.ghi(lo)
                self.assertEqual(self.kho("gmv"), {("S1", NGAY[0]): 1030000, ("S2", NGAY[1]): mong})

    def test_bam_nut_khi_da_ap_mot_phan(self):
        """Đã áp "theo nghìn", chưa rõ shop: bấm nút thì ghi phần đã rõ theo đúng câu đã áp."""
        lo = self.moi(*MOT)
        self.ap(lo, self.go(lo, "số ghi theo nghìn", tt(NGHIN)))
        self.assertTrue(self.bam_nut(lo)["duoc_ghi"])
        self.ghi(lo)
        self.assertEqual(self.kho("gmv"), {("S2", NGAY[1]): 1031000})

    def test_cau_nghia_cot_loai_tien(self):
        """Câu chỉ nghi 01 cột: còn câu gõ AI chưa hiểu thì cả trang chờ, không chỉ cột đó."""
        t2 = ("T2", [[NGAY[0], "Shop B", 700, 3]], (TD, TRUONG))
        for ma, ds in (("CH2", (("T1", [[NGAY[0], "Shop A", 100, 7], [NGAY[1], "Shop B", 200, 8]], (("Ngày", "Shop", "GMV (RM)", "Số tiền (RM)"), ("ngay", "shop", "gmv", "?"))), t2)),
                       ("CH3", (("T1", [[NGAY[0], "Shop A", 100, 7], [NGAY[1], "Shop B", 200, 8]], (("Ngày", "Shop", "GMV", "Số đơn"), TRUONG)), t2))):
            with self.subTest(ma):
                lo = self.moi(*ds)
                m = self.xem(lo)
                i, = self.con(m)
                self.assertEqual(i[:3], ma)
                self.assertEqual(self.go(lo, "bỏ hàng 3", tt(), tt(), cau=i)["loi_ma"], "chua_hieu")
                m = self.tra(lo, i, "de_cho")
                self.assertEqual((self.con(m), m["duoc_ghi"], [(y["ma"], y["so_dong"]) for y in m["cho"]]), ([], True, [(ma, 2)]))
                self.ghi(lo)
                self.assertEqual({(n, f): so // 100 if f != "so_don" else so for (s, n, f), (_, so) in self.so_kho().items() if s == "S1" or n == NGAY[1]}, {})
                self.assertEqual(self.kho("gmv"), {("S2", NGAY[0]): 700})
                m = self.xem(lo)
                self.assertEqual([(y["ma"], y["so_dong"]) for y in m["cho"]], [(ma, 2)])

    def test_bo_cau_roi_bam_thi_ghi_phan_da_ro(self):
        for tt_ in LOI:
            with self.subTest(tt_):
                lo = self.moi(*MOT)
                self.goi_tudo(lo, f"/{self.go_(lo, tt_)['id']}/bo", {})
                self.assertTrue(self.bam_nut(lo)["duoc_ghi"])
                self.ghi(lo)
                self.assertEqual(self.kho("gmv"), {("S2", NGAY[1]): 1031})

    def test_de_cho_roi_xoa_chu_thi_ghi_phan_da_ro(self):
        """Đã để cả trang chờ vì câu gõ chưa áp dụng: màn vẫn thấy câu đó và nút; xóa chữ rồi bấm nút thì bỏ câu, hàng đã rõ của trang ghi được."""
        cau = "CH8::Tiệm X"
        for tt_ in ("chua_hieu", "ai_loi"):
            for da_ghi in (False, True):
                with self.subTest(tt_, da_ghi=da_ghi):
                    lo = self.moi(*HAI)
                    t = self.go_(lo, tt_)
                    m = self.bam_nut(lo)
                    if da_ghi:
                        self.ghi(lo)
                        m = self.xem(lo)
                    self.assertEqual(((m["tudo"] or {}).get("id"), m["duoc_ghi"]), (t["id"], True))
                    q = next(q for q in m["cau"] if q["id"] == cau)
                    i = str(next(i for i, c in enumerate(q["chon"]) if c["ma"] == "de_cho"))
                    html = ve(m, doi=cau)
                    self.assertIn(f'data-cna-chon="{i}"', html[html.index('class="cna-cx"'):])
                    r = ve(m, viec=BAM, nut=[{"go": "", "k": "q:" + cau}, {"cnaCau": cau, "cnaChon": i}], tra=[[200, m | {"tudo": None}], [200, m | {"tudo": None}]])
                    self.assertEqual([y[1].rsplit("/", 1)[1] for y in r["goi"]], ["bo", "traloi"])
                    m = self.goi_tudo(lo, f"/{t['id']}/bo", {}).json()
                    self.assertEqual([(y["tudo"], [z["so_dong"] for z in y["cho"]], y["duoc_ghi"]) for y in (m, self.bam_nut(lo))], [(None, [1], True)] * 2)
                    self.ghi(lo, ghi_lai=da_ghi)
                    self.assertEqual(self.kho("gmv"), {("S2", NGAY[0]): 700, ("S2", NGAY[1]): 1031})

    def test_giu_trang_roi_tra_loi_lai(self):
        """Để cả trang chờ rồi mở lại câu, chọn shop: mọi hàng của trang lại ghi được."""
        lo = self.moi(*HAI)
        self.go_(lo, "chua_hieu")
        self.bam_nut(lo)
        self.tra(lo, "CH8::Tiệm X", None)
        self.assertTrue(self.tra(lo, "CH8::Tiệm X", "S1")["duoc_ghi"])
        self.ghi(lo)
        self.assertEqual(self.kho("gmv"), {("S1", NGAY[0]): 1030, ("S2", NGAY[1]): 1031, ("S2", NGAY[0]): 700})

    def test_tep_da_bam_o_ban_truoc(self):
        """Tệp đã bấm nút ở bản cũ mà chưa ghi: mở ra thì hỏi lại, câu đã gõ hiện lại."""
        lo = self.moi(*MOT)
        t = self.go_(lo, "cho_ap")
        self.goi_tudo(lo, f"/{t['id']}/bo", {})
        dau = self.bam_nut(lo)["dau_xem"]
        cn = ketnoi.mo("Viecnen")
        try:
            viec, kq = cn.execute("SELECT id, ketqua_json FROM viecnen WHERE json_extract(ketqua_json, '$.traloi') IS NOT NULL ORDER BY batdau_luc DESC LIMIT 1").fetchone()
        finally:
            cn.close()
        cu = json.loads(kq)
        self.assertIsNone(cu["tudo_dang"])
        dang = {"id": t["id"], "cau": "CH8::Tiệm X", "phan": None, "goc": GOC, "chuoi": [{"hoi": None, "goi_y": [], "goc": GOC}], "hoi": None, "dem": 0, "trangthai": "loi", "loi_ma": "chua_hieu", "boot": "x", "luc": "x", "nguoi": ["nguoi", "x"]}
        self.assertTrue(doctep._luu_lai(viec, {"tudo_dang": dang}, None, None))
        r = self.goi_api(lo, "ghi", {"dau_xem": dau})
        self.assertEqual((r.status_code, self.so_kho()), (409, {}), r.text[:200])
        m = self.xem(lo)
        self.assertEqual((self.con(m), m["tudo"]["goc"]), (["CH8::Tiệm X"], GOC))

    def test_sua_cach_hieu_chua_ap_thi_may_chu_khong_ghi(self):
        lo = self.moi(("T2", [[NGAY[0], "Shop B", 700, 3]]))
        t = self.go(lo, "cột C ghi theo nghìn", tt(NGHIN), phan="p1")
        self.assertEqual(t["trangthai"], "cho_ap", t["loi_ma"])
        self.ghi(lo, 409)
        self.assertEqual(self.so_kho(), {})
        self.goi_tudo(lo, f"/{t['id']}/bo", {})
        self.ghi(lo)
        self.assertEqual(self.kho("gmv"), {("S2", NGAY[0]): 700})

    def test_chu_chua_gui_con_trong_o(self):
        """Gói AI chưa dùng lại được, trang khác đã rõ: bấm nút thì trang đã rõ ghi được, ô vẫn mở, chữ vừa gõ thêm, câu AI chưa đọc được còn nguyên. Gõ tiếp khi lệnh đang chạy cũng còn; gửi xong thì ô trống."""
        k, moi, tiep = "q:CH8::Tiệm X", "là Shop B", "là Shop B, bỏ hàng 3"
        lo = self.moi(*HAI)
        self.go_(lo, "ai_loi")
        d = self.xem(lo)
        sau = self.bam_nut(lo)
        self.assertEqual((self.con(sau), sau["duoc_ghi"]), ([], True))
        khoa = d | {"tudo": d["tudo"] | {"loi_ma": "het_hanmuc", "dung_lai_luc": (muigio.bay() + timedelta(hours=1)).isoformat()}}
        chua = d | {"tudo": d["tudo"] | {"loi_ma": "chua_hieu"}}
        nut = {"cnaCau": k[2:], "cnaChon": str(next(i for i, c in enumerate(d["cau"][0]["chon"]) if c["ma"] == "de_cho"))}
        bam = BAM.replace("const [ma, y] = TRA.shift();", "if (x && VAO.v.tiep) CNA.v.nhap[VAO.v.k] = VAO.v.tiep; const [ma, y] = TRA.shift();", 1).replace("hoi: CNA.v.hoi", "hoi: CNA.v.hoi, doi: CNA.v.doi || null", 1)
        cho, gui = [[200, sau]], [[200, {"id": "9"}], [200, d]]
        for ten, xem, go, them, tra, duong, con in (("khóa hạn mức", khoa, moi, None, cho, "traloi", {k: moi}), ("khóa hạn mức, câu đã gửi", khoa, GOC, None, cho, "traloi", {k: GOC}), ("AI chưa hiểu câu đã gửi", chua, None, None, cho, "traloi", {k: GOC}),
                                                    ("gõ tiếp khi đang để chờ", khoa, moi, tiep, cho, "traloi", {k: tiep}), ("gõ tiếp khi đang gửi", d, moi, tiep, gui, "tudo", {k: tiep}), ("gửi xong", d, moi, None, gui, "tudo", {})):
            with self.subTest(ten):
                r = json.loads(json.dumps(ve(xem, viec=bam, nut=[*([{"go": go, "k": k}] if go else []), nut], tra=tra, tiep=them, k=k)).replace("\\u00a0", " "))
                self.assertEqual((r["goi"][0][1].rsplit("/", 1)[1], r["nhap"], r["doi"]), (duong, con, k[2:] if con and duong == "traloi" else None))


if __name__ == "__main__":
    unittest.main()
