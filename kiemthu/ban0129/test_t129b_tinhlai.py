"""T129-B: tệp có số giống hết tệp trước mà khác ngày: số nào rời báo cáo thì tính lại từ các tệp còn hiệu lực (QĐ937).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: loại bỏ tệp nào thì báo cáo như chưa từng nạp tệp đó; mỗi số chỉ tính 01 lần, không mất."""
import collections
import random
from datetime import date, timedelta
from unittest import mock

from kiemthu.ban0129 import test_t129c1_trungso as trungso
from kiemthu.ban0129.test_t129c1_ghiso import BA
from maychu.dulieu import ketnoi
from maychu.hethong import congnap, ghiso, napghi

DAY = [(500, 4), (410, 5), (520, 6), (530, 3), (440, 7), (550, 4), (560, 5), (470, 6), (480, 3), (540, 7)]          # 10 ngày, 5.000
THEM = [(390, 3), (410, 9)]
BON_BANG = ("chiso_shop", "quangcao_tieu", "dieuchinh", "lonap")


def hang(tu, ds, thang=12, shop="Shop A"):
    return [(f"{thang:02d}-{tu + i:02d}", shop, *x) for i, x in enumerate(ds)]


class NenTinhLai(trungso.KiemTrungSo):
    def bo(self, lo, ma=200):
        self.assertEqual(self.goi_api(lo, "loaibo", {}).status_code, ma)

    def gmv(self):
        return self.tong()[0]

    def nap_chon(self, chon, *h, ten, **k):
        """Nạp 01 tệp trùng số, đúng 01 câu, trả lời rồi ghi."""
        lo = self.nap_doc(*h, ten=ten, **k)
        q, = self.ch15(lo)
        self.tra(lo, q["id"], chon)
        self.ghi(lo)
        return lo

    def dang_co(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return sorted((c.shop, c.ngay, c.truong, c.tien, c.so, c.lo) for c in ghiso.doc_kho(cn, ["S1", "S2"]) if c.con)
        finally:
            cn.close()

    def se_co(self, lo):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return sorted((c.shop, c.ngay, c.truong, c.tien, c.so, c.lo) for c in ghiso._sau_bo(cn, lo, self.dl)[1])
        finally:
            cn.close()

    def chup(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return [[tuple(x) for x in cn.execute(f"SELECT * FROM {t} ORDER BY id")] for t in BON_BANG]
        finally:
            cn.close()


for _n in [n for n in dir(NenTinhLai) if n.startswith("test_")]:          # chỉ mượn phần nền
    setattr(NenTinhLai, _n, None)


class KiemTinhLai(NenTinhLai):
    def test_ghi_lai_tep_dau_cau_hoi_gom_moi_tep(self):
        """A; B, C cùng dãy khác ngày, chọn bỏ số lần trước; ghi lại A, chọn bỏ các dòng này: cả ngày trùng B lẫn ngày trùng C."""
        a = self.nap_ghi(*hang(1, DAY, 11))
        self.nap_chon("thay", *hang(1, DAY[:8], 10), ten="b.csv")
        self.nap_chon("thay", *hang(1, DAY[2:], 9), ten="c.csv")
        x = self.xem(a)
        for q in [q for q in x["cau"] if q["traloi"] is None]:
            x = self.tra(a, q["id"], "bo") or x
        if self.tt(a) == "xong" and self.xem(a)["nhap"] == "xem":
            self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), 500000)

    def test_tep_da_bo_mot_doan_van_nhan_ra(self):
        """A 05 ngày; B 08 ngày chọn bỏ các dòng này, còn 03 ngày; C, D, E thay nhau; ghi lại B: hỏi đúng 01 câu."""
        self.nap_ghi(*hang(1, DAY[:5], 11))
        b = self.nap_chon("bo", *hang(1, DAY[:8], 10), ten="b.csv")
        for ten, thang in (("c.csv", 9), ("d.csv", 8), ("e.csv", 7)):
            self.nap_chon("thay", *hang(1, DAY[:8], thang), ten=ten)
            self.assertEqual(self.gmv(), sum(x[0] for x in DAY[:8]) * 100, ten)
        q, = self.ch15(b)
        self.tra(b, q["id"], "thay")
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.gmv(), sum(x[0] for x in DAY[:8]) * 100)

    def test_loai_bo_tep_dau_roi_nap_tep_cung_day(self):
        ds = [(300 + 10 * i, 3 + i % 4) for i in range(10)]          # 08 ngày đầu 2.680, đủ 10 ngày 3.450
        a = self.nap_ghi(*hang(1, ds[:8], 11))
        self.nap_chon("bo", *hang(1, ds), ten="b.csv")
        self.bo(a)
        self.assertEqual(self.gmv(), 345000)
        self.nap_chon("thay", *hang(1, ds, 10), ten="c.csv")
        self.assertEqual(self.tong(), (345000, [f"10-{i:02d}" for i in range(1, 11)]))

    def test_nap_lai_dung_ngay_khong_hoi(self):
        self.nap_ghi(*hang(1, DAY, 11))
        self.nap_chon("thay", *hang(1, DAY), ten="b.csv")
        lo = self.nap_doc(*hang(1, [*DAY, (333, 3)]), ten="c.csv")
        self.assertEqual(self.hoi(self.xem(lo)), [])

    def test_doi_y_cho_cau_da_tra_loi(self):
        """B chọn thay rồi đổi thành vẫn ghi: số của A trở lại; đổi về thay: rời báo cáo."""
        self.nap_ghi(*hang(1, DAY, 11))
        b = self.nap_chon("thay", *hang(1, DAY), ten="b.csv")
        for chon, tong in (("ghi", 1000000), ("thay", 500000)):
            q = next(q for q in self.xem(b)["cau"] if q["ma"] == "CH15")
            self.tra(b, q["id"], chon)
            self.ghi(b, ghi_lai=True)
            self.assertEqual(self.gmv(), tong)


class KiemNgayTuVe(NenTinhLai):
    def test_ve_du_ngay(self):
        """A 10 ngày, B 12 ngày chọn bỏ các dòng này; loại bỏ A: B về đủ, mở lại không hỏi, ghi lại số không đổi, mở được dòng gốc."""
        a = self.nap_ghi(*hang(1, DAY, 11))
        b = self.nap_chon("bo", *hang(1, DAY + THEM), ten="b.csv")
        self.assertEqual(self.gmv(), 580000)
        ve = self.xem(a)["da_ghi"]["ve_lai"]
        self.assertEqual(ve["tep"], [{"lo": b, "ten": "b.csv", "shop": "S1", "ten_shop": "Shop A", "so_ngay": 10, "tu": "2026-12-01", "den": "2026-12-10"}])
        self.assertEqual([(y["ky"], y["nhom"], [z["so"] for z in y["truoc"] or ()], [z["so"] for z in y["sau"] or ()]) for y in ve["so"]],
                         [("2026-11", "ban", [500000], []), ("2026-12", "ban", [80000], [580000])])
        du = self.se_co(a)
        self.bo(a)
        self.assertEqual((self.dang_co(), self.gmv()), (du, 580000))
        x = self.xem(b)
        self.assertEqual((self.hoi(x), x["so_dong"], x["da_ghi"]["so_dong"], x["da_ghi"]["ve_lai"], x["con_ghi"]), ([], 12, 12, None, False))
        self.assertNotIn("bo_khong_con", [y["ma"] for y in x["bao"]])
        self.assertTrue(napghi.dong_goc("S1", "2026-12-03", "gmv", self.dl))
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.gmv(), 580000)
        self.bo(b)
        self.assertEqual(self.gmv(), 0)

    def test_tep_tung_bi_thay_cung_neu(self):
        """B trùng dãy số ở tháng khác, người nạp chọn thay: loại bỏ B thì số của A về lại tháng cũ, hộp phải nêu A cùng số trước, số sau."""
        a = self.nap_ghi(*hang(1, DAY, 11), ten="a.csv")
        b = self.nap_chon("thay", *hang(1, DAY), ten="b.csv")
        ve = self.xem(b)["da_ghi"]["ve_lai"]
        self.assertEqual([(y["lo"], y["ten"], y["so_ngay"], y["tu"], y["den"]) for y in ve["tep"]], [(a, "a.csv", 10, "2026-11-01", "2026-11-10")])
        self.assertEqual([(y["ky"], [z["so"] for z in y["truoc"] or ()], [z["so"] for z in y["sau"] or ()]) for y in ve["so"]], [("2026-11", [], [500000]), ("2026-12", [500000], [])])

    def test_con_tep_khac_giu_so_thi_chua_ve(self):
        a = self.nap_ghi(*hang(1, DAY, 11))
        self.nap_chon("bo", *hang(1, DAY + THEM), ten="b.csv")
        c = self.nap_chon("thay", *hang(1, DAY, 10), ten="c.csv")
        self.assertIsNone(self.xem(a)["da_ghi"]["ve_lai"])
        self.bo(a)
        self.assertEqual((self.gmv(), len(self.tong()[1])), (580000, 12), "số còn ở tệp C: B chưa về, không tính 02 lần")
        self.assertEqual([y["ten"] for y in self.xem(c)["da_ghi"]["ve_lai"]["tep"]], ["b.csv"])
        self.bo(c)
        self.assertEqual(self.tong(), (580000, [f"12-{i:02d}" for i in range(1, 13)]))

    def test_hai_tep_cung_bo_chi_mot_tep_ve(self):
        a = self.nap_ghi(*hang(1, DAY, 11))
        b = self.nap_chon("bo", *hang(1, DAY + THEM), ten="b.csv")
        self.nap_chon("bo", *hang(1, [*DAY, (610, 8)], 10), ten="d.csv")
        self.bo(a)
        self.assertEqual(self.tong(), (641000, ["10-11", *(f"12-{i:02d}" for i in range(1, 13))]))
        self.bo(b)
        self.assertEqual(self.gmv(), 561000)

    def test_ngay_cua_tep_ghi_sau_thi_giu(self):
        """Ngày 03/12 của B trúng ngày của tệp C ghi sau: giữ số của C."""
        a = self.nap_ghi(*hang(1, DAY, 11))
        self.nap_chon("bo", *hang(1, [*DAY, (390, 3)]), ten="b.csv")
        self.nap_ghi(("12-03", "Shop A", 999, 9), ten="c.csv")
        self.bo(a)
        self.assertEqual((self.gmv(), self.so("gmv")["S1", 3, "gmv"]), (539000 - 52000 + 99900, self.so("gmv")["S1", 3, "gmv"]))

    def test_quang_cao_cung_ve(self):
        ds = [(*x, 10 + i) for i, x in enumerate(DAY)]
        cot = (*BA, "qc_gmvmax")
        a = self.nap_ghi(*hang(1, ds, 11), cot=cot)
        self.nap_chon("bo", *hang(1, [*ds, (390, 3, 99)]), ten="b.csv", cot=cot)
        self.bo(a)
        self.assertEqual((self.gmv(), self.tong("qc_gmvmax")[0]), (539000, (145 + 99) * 100))

    def test_lech_mot_ngay(self):
        a = self.nap_ghi(*hang(1, DAY))
        b = self.nap_doc(*hang(2, [*DAY, (390, 3)]), ten="b.csv")
        self.tra(b, "CH15::kho", "bo")
        self.ghi(b)
        self.bo(a)
        self.assertEqual(self.tong(), (539000, [f"12-{i:02d}" for i in range(2, 13)]))

    def test_hong_giua_chung_so_nhu_truoc(self):
        a = self.nap_ghi(*hang(1, DAY, 11))
        b = self.nap_chon("bo", *hang(1, DAY + THEM), ten="b.csv")
        truoc = self.chup()
        for ham in ("_ghi_ve", "_bo_thu"):          # trước và sau khi đã ghi các ngày tự về
            with self.subTest(ham), mock.patch.object(ghiso, ham, side_effect=RuntimeError("thử")):
                try:
                    self.assertNotEqual(self.goi_api(a, "loaibo", {}).status_code, 200)
                except RuntimeError:
                    pass
            self.assertEqual(self.chup(), truoc, ham)
        self.bo(a)
        nay, x = self.chup(), self.xem(b)
        with mock.patch.object(ghiso, "_phienban_shop", side_effect=RuntimeError("thử")):
            try:
                self.assertNotEqual(self.goi_api(b, "ghi", {"dau_xem": x["dau_xem"], "ghi_lai": True}).status_code, 200)
            except RuntimeError:
                pass
        self.assertEqual((self.chup(), self.hoi(self.xem(b))), (nay, []), "lần ghi hỏng: các ngày tự về vẫn còn")


class KiemChuoi(NenTinhLai):
    """Chuỗi ngẫu nhiên có hạt cố định; đáp án tính riêng: mỗi số của các tệp còn hiệu lực có đúng 01 lần ở báo cáo."""
    BUOC, CHUOI = 7, 3

    def _chuoi(self, r, dau, ty_thay):
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: [c.execute("DELETE FROM " + t) for t in ("dieuchinh", "chiso_shop", "quangcao_tieu", "cuacho", "lonap")])
        so = [(dau + 137 + (i * i * 7) % 97 + i * 31, 3 + (i * 3) % 7, 40 + 31 * i + (i * i) % 29) for i in range(14)]
        theo = {"gmv": {v[0]: i for i, v in enumerate(so)}, "so_don": collections.defaultdict(list), "qc_gmvmax": {v[2]: i for i, v in enumerate(so)}}
        qc, tep, con, nk = r.random() < .5, [], [], []
        cot = (*BA, "qc_gmvmax") if qc else BA
        for _ in range(self.BUOC):
            viec = r.choice("++=-") if con else "+"
            if viec == "+":
                a = r.choice([0, 0, 0, 1, 3])
                n = min(r.choice([5, 6, 8, 10, 14]), 14 - a)
                if any(0 < min(a + n, y + z) - max(a, y) < 5 for _, y, z in tep):          # chung dưới 05 hàng thì không hỏi, đúng luật
                    continue
                d0 = date(2026, 12, 1) - timedelta(days=16 * (len(tep) + 1))
                tep.append((self.nap_doc(*[((d0 + timedelta(days=i)).isoformat()[5:], "Shop A", *so[i][:3 if qc else 2]) for i in range(a, a + n)], ten=f"t{len(tep)}.csv", cot=cot), a, n))
                j = len(tep) - 1
            else:
                j = r.choice(con)
            lo = tep[j][0]
            if viec == "-":
                cho = self.se_co(lo)
                self.bo(lo)
                self.assertEqual(self.dang_co(), cho, (nk, "xem trước khác sau khi loại bỏ"))
                con.remove(j)
            else:
                while self.tt(lo) != "loaibo" and (ds := self.ch15(lo)):
                    chon = "thay" if r.random() < ty_thay else "bo"
                    y = self.tra(lo, ds[0]["id"], chon)
                    nk.append((j, chon))
                    if y.get("mo_loaibo"):
                        break
                if self.tt(lo) == "loaibo":          # chọn bỏ cả tệp
                    continue
                if not self.ch15(lo):
                    self.ghi(lo, ghi_lai=j in con)
                    con = [i for i in con if i != j] + [j]
            nk.append((viec, *tep[j][1:]))
            can = {i for k in con for i in range(tep[k][1], tep[k][1] + tep[k][2])}
            for f in ("gmv", *(("qc_gmvmax",) if qc else ())):
                co = collections.Counter(theo[f][int(c[4]) // 100] for c in self.dang_co() if c[2] == f)
                self.assertEqual(co, collections.Counter(can), (f, nk))
            don = sum(c[4] // 100 for c in self.dang_co() if c[2] == "so_don")
            self.assertEqual(don, sum(so[i][1] for i in can), ("so_don", nk))

    def test_luon_bo_so_lan_truoc(self):
        r = random.Random(78)
        for k in range(self.CHUOI):
            self._chuoi(r, 1000 * k + 1000, 1)

    def test_tron_hai_cach(self):
        r = random.Random(84002)
        for k in range(self.CHUOI):
            self._chuoi(r, 1000 * k + 1000, .5)
