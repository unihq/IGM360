"""T129-B: 02, 03 tệp cùng dãy số khác tháng, trả lời, mở lại, loại bỏ theo mọi thứ tự: số nào ở báo cáo (QĐ925, QĐ926, QĐ937, QĐ1003).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: mỗi ngày của mỗi tệp chỉ rời báo cáo vì đúng câu trả lời cho cặp ngày đó, hoặc vì cặp chưa ai trả lời."""
import json
from unittest import mock

from kiemthu.ban0129 import test_t129b_tinhlai as tinhlai
from kiemthu.ban0129 import test_t129c1_ghiso as c1g
from kiemthu.ban0129 import test_t129tdd_caugo as caugo
from kiemthu.ban0129 import test_t129tde_sotay as sotay
from maychu.hethong import congnap

SO = [(100 + 7 * i, 4 + i % 3) for i in range(14)]
THANG = {"a": 8, "b": 9, "c": 10}
RIENG = {"a": (901, 2), "b": (902, 2), "c": (903, 2)}           # mỗi tệp thêm 01 ngày riêng (ngày 28): bỏ hết các ngày trùng thì tệp vẫn còn số để ghi


class NenDapAn(tinhlai.NenTinhLai):
    def setUp(self):
        super().setUp()
        self.lo_cua = {}

    def nap_tep(self, t, tu=0, den=8, rieng=True, doi=None):
        """Nạp tệp `t`: các số thứ `tu` đến trước `den` ở ngày 2, 3…, thêm ngày riêng; `doi` = {số thứ: số khác}."""
        m = THANG[t]
        self.lo_cua[t] = self.nap_doc(*((f"{m:02d}-{p + 2:02d}", "Shop A", *(doi or {}).get(p, SO[p])) for p in range(tu, den)), *([(f"{m:02d}-28", "Shop A", *RIENG[t])] if rieng else []), ten=f"{t}.csv")
        return self.lo_cua[t]

    def dap(self, t, chon):
        """Trả lời mọi câu trùng số của tệp bằng `chon`, cả câu đã trả lời khác thế; câu khác thì ghi hết."""
        lo = self.lo_cua[t]
        for _ in range(9):
            if self.tt(lo) == "loaibo":
                return
            ds = self.xem(lo)["cau"]
            q = next((q for q in ds if q["ma"] == "CH15" and (q["traloi"] or {}).get("chon") != chon), None) or next((q for q in ds if q["traloi"] is None), None)
            if q is None:
                return
            self.tra(lo, q["id"], chon if q["ma"] == "CH15" else "giu" if "giu" in (ma := [c["ma"] for c in q["chon"]]) else ma[0])
        self.fail("hỏi mãi")

    def buoc(self, ds):
        """`ds` = "a", "b:thay" (nạp hoặc mở lại rồi trả lời, ghi), "-c" (loại bỏ)."""
        for y in ds:
            t, _, chon = y.partition(":")
            if t[0] == "-":
                self.bo(self.lo_cua[t[1:]])
                continue
            cu = t in self.lo_cua
            if not cu:
                self.nap_tep(t)
            if chon:
                self.dap(t, chon)
            self.ghi(self.lo_cua[t], **({"ghi_lai": True} if cu else {}))

    def con(self, day=range(8)):
        """{tệp: các số thứ mấy của dãy đang ở báo cáo}, mỗi tệp còn hiệu lực phải còn ngày riêng."""
        ra, co = {}, [(c[1][5:7], int(c[1][-2:]) - 2) for c in self.dang_co() if c[2] == "gmv"]
        for t, lo in self.lo_cua.items():
            if self.tt(lo) == "xong":
                self.assertIn((f"{THANG[t]:02d}", 26), co, f"tệp {t} mất ngày riêng")
            if ds := sorted(p for m, p in co if m == f"{THANG[t]:02d}" and p in day):
                ra[t] = ds
        return ra

    def dung(self, ds, con):
        for i in range(len(ds) + 1):          # xem trước ở hộp Loại bỏ phải khớp số sau khi loại bỏ
            if i == len(ds) - 1 and ds[-1][0] == "-":
                se = self.se_co(self.lo_cua[ds[-1][1:]])
            if i < len(ds):
                self.buoc(ds[i:i + 1])
        self.assertEqual(self.con(), {t: list(range(8)) for t in con})
        if ds[-1][0] == "-":
            self.assertEqual(self.dang_co(), se)


for _n in [n for n in dir(NenDapAn) if n.startswith("test_")]:          # chỉ mượn phần nền
    setattr(NenDapAn, _n, None)


class KiemDapAn(NenDapAn):
    BANG = (
        (1, "a b:thay", "b"), (2, "a b:bo", "a"), (3, "a b:ghi", "ab"), (4, "a b:ghi c:thay", "c"), (5, "a b:ghi c:bo", "ab"), (6, "a b:thay c:ghi", "bc"),
        (7, "a b:thay c:thay -c", "b"), (8, "a b:bo c:thay -c", "a"), (9, "a b:bo c:thay a:bo -c", "a"), (10, "a b:thay a:thay", "a"), (11, "a b:thay c:thay a:thay", "a"),
        (12, "a b:thay c:thay a:thay -c", "a"), (13, "a b:thay c:thay a:ghi", "ac"), (14, "a b:thay c:thay a:ghi -c", "a"),
        # còn cặp chưa ai trả lời: số đang ở báo cáo giữ nguyên, số ở ngoài không tự quay lại
        (15, "a b:thay c:thay -b", "c"), (16, "a b:thay c:ghi -b", "c"), (17, "a b:bo c:ghi -a", "c"), (18, "a b:bo c:bo -a", "b"),
        # ngày đã được ghi lại thì mọi câu trước đó bảo nó thua hết hiệu lực (QĐ1016)
        (19, "a b:bo c:thay b:thay -c", "b"), (20, "a b:thay c:thay a:thay b:thay -a", "b"))

    def test_bang_20_dong(self):
        for so, ds, con in self.BANG:
            with self.subTest(so, buoc=ds):
                self.doCleanups()
                self.setUp()
                self.dung(ds.split(), con)

    def test_ngay_de_nhau(self):
        """KT-0129-159: 03 tệp cùng dãy số, ngày đè nhau. Ghi lại một tệp thì đủ 08 ngày của nó ở báo cáo; loại bỏ tệp đã rời báo cáo thì số đang xem giữ nguyên (QĐ1016)."""
        for lech, ds, t in (((1, 0, 3), "a b:thay c:thay a:thay -c", "a"), ((0, 1, 3), "a b:ghi c:thay b:ghi a:thay", "a"), ((0, 1, 3), "a b:thay c:thay a:thay b:thay -a", "b")):
            with self.subTest(ds, lech=lech):
                self.doCleanups()
                self.setUp()
                tu = dict(zip("abc", lech))
                with mock.patch.object(self, "nap_tep", lambda t: self.lo_cua.__setitem__(t, self.nap_doc(*((f"11-{13 + tu[t] + p}", "Shop A", *SO[p]) for p in range(8)), ten=f"{t}.csv"))):
                    self.buoc(ds.split())
                self.assertEqual([(c[1][-2:], c[4]) for c in self.dang_co() if c[2] == "gmv"], [(f"{13 + tu[t] + p}", SO[p][0] * 100) for p in range(8)])

    def test_trung_ca_tep_chon_bo_tep_nay(self):
        """Không có ngày riêng, chọn "Bỏ tệp này" thì cả lô bị loại bỏ: loại bỏ tệp cũ xong nó không tự quay lại."""
        self.buoc(["a"])
        b = self.nap_tep("b", rieng=False)
        self.dap("b", "bo")
        self.assertEqual((self.tt(b), self.con()), ("loaibo", {"a": list(range(8))}))
        self.buoc(["-a"])
        self.assertEqual(self.con(), {})

    def test_con_duoi_05_ngay_thi_giu_ca_hai(self):
        """Loại bỏ tệp giữa xong, 02 tệp còn lại chỉ trùng 04 ngày: không đủ mức hỏi, cả hai cùng còn (QĐ926)."""
        self.nap_tep("a", 0, 8)
        self.ghi(self.lo_cua["a"])
        for t, tu, den in (("b", 0, 14), ("c", 4, 14)):
            self.nap_tep(t, tu, den)
            self.dap(t, "thay")
            self.ghi(self.lo_cua[t])
        self.assertEqual(self.con(range(14)), {"b": [0, 1, 2, 3], "c": list(range(4, 14))})
        self.buoc(["-b"])
        self.assertEqual(self.con(range(14)), {"a": list(range(8)), "c": list(range(4, 14))})

    def test_mo_lai_tep_giua(self):
        """A; B bỏ A; C bỏ B; mở lại B, đổi thành "Vẫn ghi" với cả A và C: cả 03 tệp cùng còn."""
        self.dung(["a", "b:thay", "c:thay", "b:ghi"], "abc")

    def test_cau_hoi_chi_neu_mot_phan_ngay(self):
        """A 09 ngày; C bỏ cả 09 ngày; B chỉ có 05 ngày cuối, bỏ C ở 05 ngày đó. Mở lại C, bỏ B: B rời, A không quay lại."""
        self.nap_tep("a", 0, 9)
        self.ghi(self.lo_cua["a"])
        for t, tu in (("c", 0), ("b", 4)):
            self.nap_tep(t, tu, 9)
            self.dap(t, "thay")
            self.ghi(self.lo_cua[t])
        self.assertEqual(self.con(range(9)), {"c": [0, 1, 2, 3], "b": [4, 5, 6, 7, 8]})
        for chon, con in (("thay", {"c": list(range(9))}), ("ghi", {"c": list(range(9)), "b": [4, 5, 6, 7, 8]})):
            self.dap("c", chon)
            self.ghi(self.lo_cua["c"], ghi_lai=True)
            if chon == "thay":
                self.assertEqual(self.con(range(9)), con)
        self.assertEqual({t: d for t, d in self.con(range(9)).items() if t == "c"}, {"c": list(range(9))})

    def test_ghi_lai_khong_doi_cau_nao(self):
        """Ghi lại mà không đổi câu trả lời thì báo cáo không đổi; loại bỏ rồi nạp lại đúng tệp đó thì hỏi lại."""
        self.buoc(["a", "b:thay", "c:thay"])
        truoc = self.dang_co()
        self.buoc(["c"])
        self.assertEqual(self.dang_co(), truoc)
        self.buoc(["-c"])
        c = self.nap_tep("c")
        self.assertEqual(len(self.ch15(c)), 1)

    def test_tep_khac_de_cung_ngay(self):
        """B bỏ A, rồi tệp khác ghi đè đúng các ngày của B bằng số khác: A không tự quay lại."""
        self.buoc(["a", "b:thay"])
        d = self.nap_doc(*((f"09-{p + 2:02d}", "Shop A", 300 + p, 9) for p in range(8)), ten="d.csv")
        self.lo_cua["d"], THANG["d"] = d, 9
        self.addCleanup(THANG.pop, "d", None)
        self.dap("d", "ghi")
        self.ghi(d)
        self.assertNotIn("a", self.con())
        self.assertEqual({c[4] for c in self.dang_co() if c[2] == "gmv" and c[5] == d}, {30000 + 100 * p for p in range(8)})

    def test_so_sua_tay_o_man_so_lieu(self):
        """Người dùng sửa 01 số của A ở màn số liệu; B bỏ A rồi B bị loại bỏ: A quay lại với số đã sửa (QĐ1003)."""
        self.buoc(["a"])
        (i, cu), = self.dc("SELECT id, sotien_nguyente FROM chiso_shop WHERE ma_chiso = 'gmv' AND ngay = '2026-08-04'")
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (c.execute("UPDATE chiso_shop SET sotien_nguyente = 77700 WHERE id = ?", (i,)), c.execute(
            "INSERT INTO dieuchinh (id, bang, dong_id, truong, giatri_cu, giatri_moi, nguoi_sua_loai, con_hieuluc) VALUES ('d1', 'chiso_shop', ?, 'sotien_nguyente', ?, ?, 'anh', 1)",
            (i, json.dumps({"nguon": cu, "truoc": cu}), json.dumps({"so": 77700})))))
        self.buoc(["b:thay"])
        self.assertEqual(self.con(), {"b": list(range(8))})
        self.buoc(["-b"])
        self.assertEqual(self.con(), {"a": list(range(8))})
        self.assertEqual([c[4] for c in self.dang_co() if c[1:3] == ("2026-08-04", "gmv")], [77700])
        self.assertEqual(self.dc("SELECT con_hieuluc FROM dieuchinh WHERE id = 'd1'"), [(1,)])


class KiemGoSo(NenDapAn):
    goi_tudo, go, ap, cau, go_so, dau = caugo.NenGo.goi_tudo, caugo.NenGo.go, caugo.NenGo.ap, caugo.NenGo.cau, sotay.KiemSoTay.go_so, sotay.KiemSoTay.dau

    def go_o(self, t):
        """Người nạp gõ 50 RM thay GMV hàng 4 (số thứ 2) của tệp, trước khi ghi."""
        self.go_so(self.lo_cua[t], "GMV hàng 4 là 50 RM", 4)

    def test_so_go_khong_lam_het_trung(self):
        """So trùng bằng số trong tệp: tệp sau gõ sửa 01 số vẫn được hỏi đủ 08 ngày; bỏ tệp cũ thì cả ngày đó rời, không tính 02 lần."""
        self.buoc(["a"])
        lo = self.nap_tep("b")
        self.go_o("b")
        q, = self.ch15(lo)
        self.assertEqual(q["so_dong"], 8)
        self.dap("b", "thay")
        self.ghi(lo)
        self.assertEqual((self.con(), [c[4] for c in self.dang_co() if c[1:3] == ("2026-09-04", "gmv")]), ({"b": list(range(8))}, [5000]))

    def test_so_go_o_cot_theo_nghin(self):
        """Cột của B ghi theo nghìn, đơn vị rõ ở câu đơn vị hoặc chọn lại ở câu số lệch cỡ: số trong tệp của ô đã gõ tính theo đơn vị đang dùng rồi mới so với tệp cũ (QĐ1005)."""
        for cot in ("GMV (nghìn RM)", "GMV (RM)"):
            with self.subTest(cot):
                self.doCleanups()
                self.setUp()
                self.buoc(["a"])
                with mock.patch.dict(c1g.COT, gmv=(cot, "tien")):
                    self.lo_cua["b"] = lo = self.nap_doc(*((f"09-{p + 2:02d}", "Shop A", g / 1000, n) for p, (g, n) in enumerate(SO[:8])), ("09-28", "Shop A", 0.902, 2), ten="b.csv")
                self.go_o("b")
                while q := next((q for q in self.xem(lo)["cau"] if q["con_lai"] and q["ma"] in ("CH3", "CH11", "CH14")), None):
                    self.tra(lo, q["id"], {"CH3": "MYR", "CH11": "chon_lai", "CH14": 1000}[q["ma"]])
                q, = self.ch15(lo)
                self.assertEqual(q["so_dong"], 8)

    def test_so_go_ve_theo_dong(self):
        """B gõ sửa 01 số, chọn "Bỏ tệp này" nên các ngày đó chưa vào báo cáo; loại bỏ A thì số đã gõ vào cùng dấu sửa tay (QĐ1003)."""
        self.buoc(["a"])
        lo = self.nap_tep("b")
        self.go_o("b")
        self.dap("b", "bo")
        self.ghi(lo)
        self.assertEqual(self.con(), {"a": list(range(8))})
        self.buoc(["-a"])
        self.assertEqual((self.con(), [c[4] for c in self.dang_co() if c[1:3] == ("2026-09-04", "gmv")]), ({"b": list(range(8))}, [5000]))
        self.assertEqual(self.dau(), [(SO[2][0] * 100, None, 5000, lo)])


class KiemChoHoi(NenDapAn):
    """Loại bỏ xong mà còn cặp trùng số chưa ai trả lời: tệp chưa vào báo cáo có báo ở danh sách, ở chuông; mở ra trả lời được (QĐ925, QĐ926)."""

    def bao_o(self):
        """Các tệp danh sách đang báo; đang có báo thì "Đã ghi" kèm số dòng chờ, vì mỗi tệp còn 01 ngày riêng ở báo cáo."""
        ds = {t for t, lo in self.lo_cua.items() for d in self.lo()["ds"] if d["lonap_id"] == lo and d.get("cho")}
        for t in ds:
            d, = (d for d in self.lo()["ds"] if d["lonap_id"] == self.lo_cua[t])
            self.assertEqual((d["cho"], "trung_so" in d["doc"]), ([{"ma": "CH15", "ly": "kho", "so_dong": 8, "cau": self.ch15(self.lo_cua[t])[0]["id"]}], False))
        self.assertEqual(sorted(x[1] for x in self.chuong()), sorted(f"{t}.csv" for t in ds))
        return "".join(sorted(ds))

    def test_bao_o_dung_tep(self):
        for ds, tep, con in (("a b:thay c:thay -b", "a", "c"), ("a b:thay c:ghi -b", "a", "c"), ("a b:bo c:ghi -a", "b", "c"), ("a b:bo c:bo -a", "c", "b"),
                             ("a b:thay c:thay", "", "c"), ("a b:thay c:thay -c", "", "b"), ("a b:thay c:thay a:thay -c", "b", "a"), ("a b:thay c:thay a:ghi -c", "b", "a"), ("a b:bo c:thay b:thay -c", "", "b")):
            with self.subTest(ds):
                self.doCleanups()
                self.setUp()
                self.dung(ds.split(), con)
                self.assertEqual(self.bao_o(), tep)

    def test_thua_tep_da_roi_thi_van_bao(self):
        """KT-0129-153: B từng thua C ở 05 số, C nay đã rời báo cáo; 03 số của B còn nằm ngoài vì trùng D, cặp B – D ở 03 số đó chưa ai trả lời: B báo chờ đúng 03 ngày, trả lời xong thì hết báo."""
        with mock.patch.dict(THANG, {"d": 11}), mock.patch.dict(RIENG, {"d": (904, 2)}):
            for t, tu, den, chon in (("a", 6, 13, ""), ("b", 3, 13, "ghi"), ("c", 6, 11, "thay"), ("d", 2, 9, "thay"), ("a", 0, 0, "thay")):
                cu = t in self.lo_cua
                if not cu:
                    self.nap_tep(t, tu, den)
                if chon:
                    self.dap(t, chon)
                self.ghi(self.lo_cua[t], **({"ghi_lai": True} if cu else {}))
            self.assertEqual(self.con(range(14)), {"a": [6, 7, 8, 9, 10, 11, 12], "b": [9, 10, 11, 12], "d": [2, 3, 4, 5, 6, 7, 8]})
            cho = lambda: {t: next((y["so_dong"] for y in l.get("cho") or () if y["ma"] == "CH15"), 0) for l in self.lo()["ds"] for t, i in self.lo_cua.items() if i == l["lonap_id"]}
            self.assertEqual(cho(), {"a": 0, "b": 3, "c": 0, "d": 0})
            q, = [q for q in self.xem(self.lo_cua["b"])["cau"] if q["traloi"] is None]
            self.assertEqual(q["ma"], "CH15")
            self.tra(self.lo_cua["b"], q["id"], "ghi")
            self.ghi(self.lo_cua["b"], ghi_lai=True)
            self.assertEqual((cho()["b"], self.con(range(14))["b"]), (0, list(range(3, 13))))

    def test_loai_bo_tep_giu_cau_tra_loi_thi_van_bao(self):
        """KT-0129-153: mọi câu trả lời trùng số nằm ở C; loại bỏ C thì cặp A – B chưa ai trả lời: A báo chờ, mở ra trả lời được, trả lời xong thì hết báo."""
        self.buoc(["a", "c:thay", "b:thay"])
        c = self.lo_cua["c"]
        q, = [q for q in self.xem(c)["cau"] if q["traloi"] is None]
        self.tra(c, q["id"], "ghi")          # chỉ câu mới về B, câu cũ về A giữ nguyên
        self.ghi(c, ghi_lai=True)
        self.buoc(["b", "-c"])
        self.assertEqual((self.con(), self.bao_o()), ({"b": list(range(8))}, "a"))
        self.buoc(["a:ghi"])
        self.assertEqual((self.con(), self.bao_o()), ({t: list(range(8)) for t in "ab"}, ""))

    def test_ngay_ghi_lai_thi_hoi_lai_cau_cu(self):
        """KT-0129-159: B từng chọn "Bỏ tệp này" với A; C bỏ cả hai; mở lại B chỉ trả lời câu mới về C, ghi. Loại bỏ C: số của B giữ nguyên, B mở ra hỏi lại về A (QĐ1016)."""
        self.buoc(["a", "b:bo", "c:thay"])
        b = self.lo_cua["b"]
        q, = [q for q in self.xem(b)["cau"] if q["traloi"] is None]
        self.assertEqual(q["dulieu"]["tep_cu"], ["c.csv"])
        self.tra(b, q["id"], "thay")
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.con(), {"b": list(range(8))})
        self.buoc(["-c"])
        self.assertEqual((self.con(), self.bao_o()), ({"b": list(range(8))}, "a"))
        self.buoc(["a:ghi"])
        self.assertEqual((self.con(), self.bao_o()), ({t: list(range(8)) for t in "ab"}, ""))

    def test_mo_tep_dang_bao_thi_co_cau_hoi(self):
        """KT-0129-159: B thắng A, C thắng B, ghi lại A thắng C, loại bỏ C: A giữ số, B báo chờ; mở B có đúng 01 câu về A, trả lời xong thì hết báo."""
        for chon, con in (("thay", "b"), ("ghi", "ab"), ("bo", "a")):
            with self.subTest(chon):
                self.doCleanups()
                self.setUp()
                self.buoc(["a", "b:thay", "c:thay", "a:thay", "-c"])
                q, = [q for q in self.xem(self.lo_cua["b"])["cau"] if q["traloi"] is None]
                self.assertEqual((self.con(), self.bao_o(), q["dulieu"]["tep_cu"], q["so_dong"]), ({"a": list(range(8))}, "b", ["a.csv"], 8))
                self.buoc([f"b:{chon}"])
                self.assertEqual((self.con(), self.bao_o()), ({t: list(range(8)) for t in con}, ""))

    def test_ca_tep_cho(self):
        """Tệp không còn dòng nào ở báo cáo: báo "Cần xác nhận" như tệp chưa ghi, không kèm số dòng."""
        for t, chon in (("a", None), ("b", "thay"), ("c", "thay")):
            self.nap_tep(t, rieng=t != "a")
            if chon:
                self.dap(t, chon)
            self.ghi(self.lo_cua[t])
        self.buoc(["-b"])
        d, = (d for d in self.lo()["ds"] if d["lonap_id"] == self.lo_cua["a"])
        self.assertEqual((d["doc"]["trangthai"], d["doc"].get("trung_so"), "cho" in d), ("da_ghi", True, False))
        self.assertEqual([(p["tinhtrang"], p["so_dong"]) for p in self.xem(self.lo_cua["a"])["phan"]], [("de_cho", 8)])

    def test_tu_loai_bo_toi_tra_loi_xong(self):
        """Mỗi lựa chọn: mở tệp đang báo, đúng 01 câu trùng số với tệp đang ở báo cáo; trả lời, ghi thì hết báo, số đúng theo lựa chọn."""
        for chon, con in (("thay", "a"), ("ghi", "ac"), ("bo", "c")):
            with self.subTest(chon):
                self.doCleanups()
                self.setUp()
                self.buoc(["a", "b:thay", "c:thay", "-b"])
                a, truoc = self.lo_cua["a"], self.dang_co()
                q, = self.ch15(a)
                self.assertEqual((self.bao_o(), q["dulieu"]["tep_cu"], q["so_dong"], [c["ma"] for c in q["chon"]]), ("a", ["c.csv"], 8, ["bo", "thay", "ghi"]))
                self.assertEqual(self.dang_co(), truoc, "chưa trả lời thì số ở báo cáo giữ nguyên")
                m = self.xem(a)
                self.assertEqual((m["trangthai"], m["nhap"], m["hoi_lai"], m["duoc_ghi"]), ("da_ghi", "hoi", True, False), "mở ra là màn hiện câu hỏi, chưa có gì để bỏ")
                self.assertEqual([p["tinhtrang"] for p in m["phan"]], ["da_ghi"], "còn ngày riêng ở báo cáo")
                self.dap("a", chon)
                m = self.xem(a)
                self.assertEqual((m["nhap"], "hoi_lai" in m, m["duoc_ghi"]), ("xem", False, True), "đổi câu trả lời rồi thì bỏ thay đổi được")
                self.buoc([f"a:{chon}"])
                self.assertEqual((self.bao_o(), self.hoi(self.xem(a)), self.con()), ("", [], {t: list(range(8)) for t in con}))
