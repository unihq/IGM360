"""Bài kiểm 0.12.9 T129-H2 – AI viết cách tách, máy kiểm (QĐ903, QĐ905, QĐ35, QĐ60; phiếu tác động CX-201 … CX-211).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: chỉ nhận đúng 01 JSON, chỉ nhận trường và chỗ có thật; tối đa 03 lượt
mỗi lần đọc; lỗi thì giữ lô, không ghi số liệu nào, đọc lại được; chữ trong tệp không vào nhật ký."""
import copy
import json
import logging
import re
import threading
import time
import unittest
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0128.test_t12802_congnap import H, NenNap
from maychu.hethong import capnhat, congnap, doctep
from maychu.hethong.mohinh import bannhin, cachtach, congai, traloi, tukiem

BANG = "Ngày,Gian hàng,GMV (RM),Đơn\n15/12/2026,Shop A,1250,3\n16/12/2026,Shop A,990,2\nTổng,,2240,5\n".encode()
CT = {"tep_la": "Số bán theo ngày", "loai_tep": "chiso_shop_ngay", "khoi": [{
    "ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "hang_cuoi": None,
    "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["d/m/yyyy"]}, {"cot": "B", "truong": "shop", "kieu": "chu"},
            {"cot": "C", "truong": "gmv", "kieu": "tien"}, {"cot": "D", "truong": "so_don", "kieu": "so"}],
    "hang_tong": [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"], "pham_vi": "toan_khoi"}],
    "tien_ma": {"ma": None}}]}
LOI = {"loi": "Mọi nguồn AI đều chưa dùng được", "bo_qua": [{"nguon": "gói 1", "lydo": "lỗi AI giả"}]}


def khung(so_cot=4, cuoi=4, ten=""):
    return {"sheet": [{"ten": ten, "so_cot": so_cot, "hang": [(cuoi,)]}]}


def sua(*duong, gt):
    """Bản sao `CT` với 01 chỗ đổi: `duong` = khóa / số thứ tự từ ngoài vào."""
    ct = copy.deepcopy(CT)
    x = ct
    for k in duong[:-1]:
        x = x[k]
    x[duong[-1]] = gt
    return ct


class KiemDocJson(unittest.TestCase):
    def test_nhan(self):
        for s in ('{"a": 1}', 'Đây là kết quả:\n```json\n{"a": 1}\n```\nHết.', 'Bảng [1] như sau {"a": 1}', '\ufeff{"a": 1}', '{"a": 1.0}'):
            with self.subTest(s):
                self.assertEqual(cachtach.doc_json(s), {"a": 1})

    def test_tu_choi_nhanh(self):
        ca = [None, 7, "", "không có gì", "[]", "7", '{"a": 1', '{"a": 1} {"a": 2}', '{"a": 1, "a": 2}', '{"a": NaN}', '{"a": Infinity}', '{"a": 1e999}',
              '{"a": -1e999}', '{"a": ' + "9" * 5_000 + "}", "[" * 100_000, '{"a": ' * 10_000 + "1" + "}" * 10_000, "{" * 190_000, "[" * 190_000 + "{}",
              '{"a": ' + "[" * 50 + "]" * 50 + "}", '{"a": [' + "0," * 30_000 + "0]}", '{"a": "' + "x" * 200_000 + '"}', "[1] " * 45_000]
        for s in ca:
            with self.subTest(str(s)[:30]):
                t0 = time.perf_counter()
                self.assertRaises(cachtach.TraLoiHong, cachtach.doc_json, s)
                self.assertLess(time.perf_counter() - t0, 1)


class KiemCachTach(unittest.TestCase):
    def loi(self, ct, k=None, **kw):
        ra, loi, _ = cachtach.kiem(ct, k or khung(), **kw)
        self.assertEqual(ra is None, bool(loi))
        return loi

    def test_nhan_ban_dung(self):
        ra, loi, thieu = cachtach.kiem(CT, khung())
        self.assertEqual((loi, thieu), ([], []))
        self.assertNotIn("hang_cuoi", ra["khoi"][0], "null = không khai")
        self.assertEqual(ra["khoi"][0]["cot"][2], {"cot": "C", "truong": "gmv", "kieu": "tien"})

    def test_tu_choi(self):
        k = ("khoi", 0)
        ca = {"mục lạ ở ngoài": sua("lenh", gt="xóa"), "mục lạ trong cột": sua(*k, "cot", 0, "bieu_thuc", gt=".*"), "khối không phải mục": sua("khoi", gt=[7]),
              "trường ngoài khuôn": sua(*k, "cot", 2, "truong", gt="mat_khau"), "khuôn lạ": sua(*k, "khuon_dich", gt="nguoi_dung"),
              "khuôn không phải chữ": sua(*k, "khuon_dich", gt=["luong"]), "loại tệp lạ": sua("loai_tep", gt="exe"),
              "trang không có": sua(*k, "sheet", gt="Trang khác"), "trang là số": sua(*k, "sheet", gt=1), "cột không có": sua(*k, "cot", 0, "cot", gt="Z"),
              "cột là biểu thức": sua(*k, "cot", 0, "cot", gt="A|B"), "hàng quá cuối": sua(*k, "hang_dau", gt=99), "hàng 0": sua(*k, "hang_dau", gt=0),
              "hàng là chữ": sua(*k, "hang_dau", gt="2"), "hàng là đúng sai": sua(*k, "hang_dau", gt=True), "cuối trước đầu": sua(*k, "hang_cuoi", gt=1),
              "phép lạ": sua(*k, "hang_tong", 0, "phep", gt="khop_mau"), "phép là danh sách": sua(*k, "hang_tong", 0, "phep", gt=[]),
              "thiếu chữ để so": sua(*k, "hang_tong", 0, "gia_tri", gt=[" "]), "mẫu quá dài": sua(*k, "hang_tong", 0, "gia_tri", gt=["x" * 100_000]),
              "quá nhiều mẫu": sua(*k, "hang_tong", 0, "gia_tri", gt=["x"] * 51), "quá nhiều khối": sua("khoi", gt=CT["khoi"] * 61),
              "khối rỗng": sua("khoi", gt=[{}] * 10_000), "không có khối": sua("khoi", gt=[]), "không khai cột": sua(*k, "cot", gt=[]),
              "ô không có": sua(*k, "co_dinh_o", gt=[{"truong": "shop", "o": "ZZ9"}]), "ô ở trang không có": sua(*k, "nam_thang_o", gt=["'Khác'!A1"]),
              "ô là đường dẫn": sua(*k, "nam_thang_o", gt=["../a"]), "tiền không chỉ chỗ": sua(*k, "tien_ma", gt={"ma": "MYR"}),
              "mã tiền lạ": sua(*k, "tien_ma", gt={"ma": "rm", "o": "A1"}), "hệ số lạ": sua(*k, "cot", 2, "he_so", gt=7),
              "hệ số không chỉ chỗ": sua(*k, "cot", 2, "he_so", gt=1000), "kiểu ngày là biểu thức": sua(*k, "cot", 0, "kieu_ngay", gt=["(.*)+"]),
              "vùng bỏ ở trang không có": sua("vung_bo", gt=[{"sheet": "X", "vung": "A1"}]), "không phải mục": [CT]}
        for ten, ct in ca.items():
            with self.subTest(ten):
                t0 = time.perf_counter()
                ly = self.loi(ct)
                self.assertTrue(ly)
                self.assertLess(time.perf_counter() - t0, 1)
                self.assertLessEqual(len(ly), cachtach.LYDO_TOIDA)

    def test_ly_do_khong_chep_chu(self):
        """Lý do đưa vào lượt sửa chỉ nêu vị trí, không chép chữ của AI hay của tệp."""
        ly = "\n".join(self.loi(sua("khoi", 0, "cot", 0, "truong", gt="CHU-LA-9")) + self.loi(sua("CHU-LA-9", gt=1)) + self.loi(sua("khoi", 0, "sheet", gt="CHU-LA-9")))
        self.assertNotIn("CHU-LA-9", ly)
        self.assertIn("JSON.khoi[1].cot[1].truong", ly)

    def test_dia_chi_o(self):
        b = khung(ten="Số liệu")
        b["sheet"].append({"ten": "Ghi 'chú'", "so_cot": 2, "hang": [(3,)]})
        for vao, ra in {"$D$2": "D2", "b": "B", "D2:E76": None, "A1:D4": "A1:D4", "'ghi ''chú'''!B3": "'Ghi ''chú'''!B3", "Ghi 'chú'!C1": None,
                        "ten_sheet": "ten_sheet", "A1:": None, "": None, "3": "3", "A5": None}.items():
            with self.subTest(vao):
                ct = copy.deepcopy(CT)
                ct["khoi"][0].update(sheet="số  LIỆU", nam_thang_o=[vao])
                kq, loi, _ = cachtach.kiem(ct, b)
                self.assertEqual(kq and kq["khoi"][0]["nam_thang_o"][0], ra, loi)
                self.assertEqual(kq and kq["khoi"][0]["sheet"], ra and "Số liệu")

    def test_thieu_truong_bat_buoc(self):
        """Thiếu ngày hoặc shop: không từ chối, báo để AI sửa rồi hỏi người nạp; trường lấy từ ô cố định, tiêu đề nhóm cũng tính."""
        ct = sua("khoi", 0, "cot", gt=CT["khoi"][0]["cot"][2:])
        ra, loi, thieu = cachtach.kiem(ct, khung())
        self.assertEqual((loi, len(thieu)), ([], 2))
        ct["khoi"][0].update(co_dinh_o=[{"truong": "shop", "o": "ten_sheet"}], hang_ngucanh=[{"cot": "A", "phep": "la_ngay", "truong": "ngay"}])
        self.assertEqual(cachtach.kiem(ct, khung())[1:], ([], []))

    def test_bi_danh_va_chu_da_che(self):
        """Chữ để so: nhận bí danh có trong tệp và giữ nguyên; không nhận "•••", bí danh không có. Tên trang có mật khẩu không ra kết quả."""
        bi = {"[mã che 1]": "HoaMai88", "Trang tính 1": "mật khẩu abc"}
        k = khung(ten="mật khẩu abc")
        for gt, dat in ((["[mã che 1]"], True), (["Shop [mã che 1]"], True), (["•••"], False), (["[mã che 9]"], False)):
            with self.subTest(gt):
                ct = sua("khoi", 0, "hang_tong", 0, "gia_tri", gt=gt)
                ct["khoi"][0]["sheet"] = "Trang tính 1"
                ct["khoi"][0]["nam_thang_o"] = ["'Trang tính 1'!A1"]
                ra, loi, _ = cachtach.kiem(ct, k, bi)
                self.assertEqual(ra is not None, dat, loi)
                self.assertNotIn("abc", json.dumps([ra, loi], ensure_ascii=False))
                if dat:
                    self.assertEqual((ra["khoi"][0]["sheet"], ra["khoi"][0]["hang_tong"][0]["gia_tri"]), ("Trang tính 1", gt))
        self.assertEqual(cachtach.hien(["Shop [mã che 1], [mã che 2], [mã che 3]"], {"[mã che 1]": "HoaMai88", "[mã che 2]": "mk-that9"}, {"[mã che 2]": "ô A5"}),
                         ["Shop HoaMai88, (xem ô A5), [mã che 3]"])

    def test_bi_danh_khong_co_trong_de(self):
        """Bí danh có trong tệp nhưng không nằm trong đề đã gửi: câu trả lời sai ở mọi chỗ ghi được chữ; không bao giờ đổi ra chữ thật."""
        bi = {"[mã che 1]": "HoaMai88", "[mã che 2]": "SaoBien77"}
        trong = cachtach.trong_de(bi, "h2: A=[mã che 1] | B=[mã che 9]")
        self.assertEqual(trong, {"[mã che 1]": "HoaMai88", "[mã che 9]": None})
        k = ("khoi", 0)
        cho = {"tep_la": lambda x: sua("tep_la", gt=x), "ky": lambda x: sua("ky", gt=x), "hoi": lambda x: sua("hoi", gt=[x]), "co_thong_tin": lambda x: sua("co_thong_tin", gt=[x]),
               "ten": lambda x: sua(*k, "ten", gt=x), "ly_do": lambda x: sua("vung_bo", gt=[{"sheet": bannhin.TEN_CSV, "vung": "A1", "ly_do": x}]),
               "gia_tri": lambda x: sua(*k, "hang_tong", 0, "gia_tri", gt=[x]), "bo_dau_chu": lambda x: sua(*k, "co_dinh_o", gt=[{"truong": "shop", "o": "A1", "bo_dau_chu": x}])}
        for ten, dat in cho.items():
            with self.subTest(ten):
                self.assertEqual(self.loi(dat("Có [mã che 1]"), bi_danh=trong), [])
                ly = self.loi(dat("Có [mã che 1], [mã che 2]"), bi_danh=trong)
                self.assertTrue(ly)
                self.assertNotRegex("".join(ly), "SaoBien|mã che 2")
        self.assertEqual(self.loi(cho["hoi"]("Ô ghi [mã che 9] là gì?"), bi_danh=trong), [], "chữ có sẵn trong tệp giống bí danh: vẫn được nhắc")
        self.assertTrue(self.loi(cho["gia_tri"]("[mã che 9]"), bi_danh=trong))
        self.assertEqual(cachtach.hien("[mã che 1] [mã che 2] [mã che 9]", trong, {}), "HoaMai88 [mã che 2] [mã che 9]")

    def test_ten_trang_so_dung_truoc(self):
        """02 trang tính tên gần giống: lấy đúng trang AI ghi; tên không khớp hẳn mà có từ 02 trang gần giống thì không tự chọn."""
        ten = ("Số liệu", "Số  liệu", "T12", "T12 ", "Kho")
        for ds in (ten, ten[::-1]):
            b = {"sheet": [khung(ten=x)["sheet"][0] for x in ds]}
            for vao, ra in {**{x: x for x in ten}, "SỐ LIỆU": None, "t12": None, "kho": "Kho", " KHO ": "Kho"}.items():
                with self.subTest(vao, dau=ds[0]):
                    ct = sua("khoi", 0, "sheet", gt=vao) | {"vung_bo": [{"sheet": vao, "vung": "A1"}]}
                    kq, loi, _ = cachtach.kiem(ct, b)
                    self.assertEqual(kq and (kq["khoi"][0]["sheet"], kq["vung_bo"][0]["sheet"]), ra and (ra, ra), loi)
                    ct = sua("khoi", 0, "sheet", gt="Kho")
                    ct["khoi"][0]["nam_thang_o"] = [f"'{vao}'!A1"]
                    kq = cachtach.kiem(ct, b)[0]
                    self.assertEqual(kq and kq["khoi"][0]["nam_thang_o"], ra and ["A1" if ra == "Kho" else f"'{ra}'!A1"])

    def test_ten_trang_trong_de_khong_trung_nhau(self):
        """Tên khác nhau ở dấu cách cuối thì trong đề ghi thêm số thứ tự trang, câu trả lời dẫn về đúng trang."""
        def trang(ten):
            return {"ten": ten, "an": False, "loi": None, "cat": None, "hang_chua_doc": 0, "gop": [], "so_gop": 0, "tien": {}, "chia": {}, "hang_an": [], "cot_an": [], "so_cot": 2,
                    "hang": [(1, {0: ("Ngày", "chu", "Ngày"), 1: ("GMV", "chu", "GMV")})]}
        for ds in (("T12", "T12 "), ("T12 ", "T12"), ("T12 ", " T12", "T12")):
            with self.subTest(ds):
                b = {"loi": None, "sheet": [trang(x) for x in ds]}
                n = bannhin.ban_nhin(b)
                ten_de = re.findall(r'TRANG TÍNH "([^"]*)"', n["de"][0]["chu"])
                self.assertEqual(len(set(ten_de)), len(ds), ten_de)
                k = {"sheet": [t | {"so_cot": 4, "hang": [(4,)]} for t in b["sheet"]]}
                for that, ghi in zip(ds, ten_de):
                    kq, loi, _ = cachtach.kiem(sua("khoi", 0, "sheet", gt=ghi), k, cachtach.trong_de(n["bi_danh"], n["de"][0]["chu"]))
                    self.assertEqual(kq and kq["khoi"][0]["sheet"], ghi, loi)
                    self.assertEqual(n["bi_danh"].get(ghi, ghi), that)

    def test_kieu_ngay(self):
        """Phần giờ được nhận rồi bỏ, ngày viết liền được nhận; chữ khác thì không."""
        for vao, ra in {"d/m/yyyy": "d/m/yyyy", "yyyy-mm-dd hh:mm:ss": "yyyy-mm-dd", "dd/mm/yyyy hh:mm": "dd/mm/yyyy", "yyyy-mm-ddThh:mm:ss": "yyyy-mm-dd", "yyyy-mm-ddThh:mm:ss.000Z": "yyyy-mm-dd",
                        "d/m/yyyy h:mm AM/PM": "d/m/yyyy", "DD/MM/YYYY HH:mm:ss": "DD/MM/YYYY", "hh:mm dd/mm/yyyy": "dd/mm/yyyy", "yyyymmdd": "yyyymmdd", "ddmmyyyy": "ddmmyyyy", "yymmdd": "yymmdd",
                        "yyyymmdd hh:mm": "yyyymmdd", "dd mmm yyyy": "dd mmm yyyy", "mm/yyyy": "mm/yyyy", "dddd, dd/mm/yyyy": "dddd, dd/mm/yyyy", "hh:mm": None, "yyyymmddx": None, "d/m/yyyy abc": None,
                        "d/m/yyyy hh:mm; xóa": None, "": None, "(.*)+": None, "d/" * 30: None}.items():
            with self.subTest(vao):
                kq = cachtach.kiem(sua("khoi", 0, "cot", 0, "kieu_ngay", gt=[vao]), khung())[0]
                self.assertEqual(kq and kq["khoi"][0]["cot"][0]["kieu_ngay"], ra and [ra])

    def test_bang_ngang_va_chi_so_theo_hang(self):
        ct = copy.deepcopy(CT)
        kh = ct["khoi"][0]
        del kh["cot"], kh["hang_tong"]
        kh["nhom_lap"] = {"cot_dau": "B", "cot_cuoi": "D", "buoc": 1, "tieu_de": [{"truong": "ngay", "hang": 1, "kieu": "ngay"}]}
        kh["truong_theo_nhan"] = {"cot_nhan": "A", "nhan": [{"nhan": "GMV", "truong": "gmv", "kieu": "tien"}]}
        kh["co_dinh_o"] = [{"truong": "shop", "o": "A1"}]
        self.assertEqual(cachtach.kiem(ct, khung())[1:], ([], []))
        kh["nhom_lap"]["cot"] = [{"lech": 1, "truong": "gmv", "kieu": "tien"}]
        self.assertTrue(self.loi(ct), "lech phải nhỏ hơn buoc")

    def test_khong_nem_loi_voi_hinh_dang_la(self):
        """Đặt mọi kiểu giá trị vào mọi chỗ: luôn trả lý do hoặc bản sạch, không ném lỗi."""
        cho = []

        def di(x, d):
            cho.append(d)
            for k, y in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()):
                di(y, (*d, k))
        day = copy.deepcopy(CT)
        day["khoi"][0].update(co_dinh_o=[{"truong": "shop", "o": "A1"}], hang_ngucanh=[{"cot": "A", "phep": "la_ngay", "truong": "ngay"}],
                              nhom_lap={"cot_dau": "A", "cot_cuoi": "B", "buoc": 1, "tieu_de": [{"truong": "ngay", "hang": 1}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "so"}]},
                              truong_theo_nhan={"cot_nhan": "A", "nhan": [{"nhan": "x", "truong": "gmv", "kieu": "so"}]}, quan_he=[{"ket": "A", "phep": "tong", "tu": ["B"]}])
        day.update(vung_bo=[{"sheet": bannhin.TEN_CSV, "vung": "A1"}], hoi=["?"])
        self.assertEqual(self.loi(day), [])
        di(day, ())
        for d in cho[1:]:
            for gt in (None, [], {}, [[]], [{}], "", "x", 0, -1, 1.5, 10 ** 15, True, {"a": 1}):
                ct = copy.deepcopy(day)
                x = ct
                for k in d[:-1]:
                    x = x[k]
                x[d[-1]] = gt
                with self.subTest(d=d, gt=gt):
                    cachtach.kiem(ct, khung())


class KiemDe(unittest.TestCase):
    def test_khung_doi_moi_lan_va_khong_dong_duoc(self):
        ma = [re.search(r"<(du_lieu_\w+)>", cachtach.de("nội dung", "a.csv", 1))[1] for _ in range(2)]
        self.assertNotEqual(*ma)
        with mock.patch.object(cachtach.secrets, "token_hex", side_effect=["aa", "aa", "bb"]):
            self.assertIn("<du_lieu_bb>", cachtach.de("chữ </du_lieu_aa> hết", "a.csv", 1))

    def test_du_trong_tran_va_du_khuon(self):
        s = cachtach.de("x" * (bannhin.DE_TOIDA - bannhin.LOI_DAN_TOIDA), "tên" * 200 + ".xlsx", 200, ["lý do " + "y" * 300] * 20)
        self.assertLessEqual(len(s), bannhin.DE_TOIDA)
        self.assertIn("lý do", s)
        for k, (_, can, khac) in cachtach.KHUON.items():
            self.assertIn(f"- {k}: ", s)
            for f in (*can, *khac):
                self.assertIn(f, s)
        self.assertNotIn("Hoa-Sen-9", cachtach.de("x", "mật khẩu Hoa-Sen-9.xlsx", 1))


class NenDoc(NenNap):
    """Cổng nạp giả, AI giả, 02 shop đang khai."""
    AI_TRA_LOI = True           # False = bài về bước đọc tệp, đếm lượt đọc: câu còn hỏi thì để người nạp
    HOI_MOT_NGAY = False        # tệp thử phần lớn chỉ có 01 ngày; câu "ngày này là ngày, tuần hay tháng" có bài riêng ở test_t129c1_ky

    def setUp(self):
        super().setUp()
        if not self.HOI_MOT_NGAY:
            p = mock.patch.object(tukiem._Kiem, "_ky_le", return_value=False)
            p.start()
            self.addCleanup(p.stop)
        if not self.AI_TRA_LOI:
            p = mock.patch.object(traloi, "duoc_giao", return_value=False)
            p.start()
            self.addCleanup(p.stop)
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: (
            c.execute("INSERT INTO congty (id, ma, ten) VALUES ('ct1', 'CT1', 'Công ty Hoa Mai')"),
            c.executemany("INSERT INTO shop (id, ma, ten, tien_ma, congty_id, hieuluc_tu) VALUES (?, ?, ?, 'MYR', 'ct1', '2026-01-01')",
                          [("s1", "S1", "Shop A"), ("s2", "S2", "Shop B")])))
        self.addCleanup(doctep.cho_nen, 30)
        self.goi = []

    def lo_moi(self, than=BANG, ten="so.csv"):
        return self.nap(ten, than).json()["lonap_id"]

    def bam(self, lo, c=None):
        return (c or self.c).post(f"/api/congnap/lo/{lo}/doc", headers=H)

    def xem(self, lo, c=None):
        return (c or self.c).get(f"/api/congnap/lo/{lo}/doc").json()

    def ai(self, *tra):
        """AI giả: trả lần lượt; phần tử là hàm thì gọi, là dict lời giải thì đổi ra JSON."""
        def goi(cau, **k):
            self.goi.append((cau, k))
            x = tra[min(len(self.goi), len(tra)) - 1]
            x = x() if callable(x) else x
            return x if "loi" in x or "chu" in x else {"chu": json.dumps(x, ensure_ascii=False)}
        return mock.patch.object(congai, "goi", side_effect=goi)

    def doc(self, lo, *tra):
        self.goi.clear()
        with self.ai(*tra):
            r = self.bam(lo)
            self.assertEqual((r.status_code, r.json()), (200, {"trangthai": "dangdoc"}), r.text)
            doctep.cho_nen(30)
        return self.xem(lo)

    def g02(self):
        return self.sql("Viecnen", "SELECT id, trangthai, goi_ai, khoa_chongtrung, ketqua_json, xong_luc FROM viecnen WHERE loai = 'doctep' ORDER BY rowid")


class KiemViec(NenDoc):
    AI_TRA_LOI = False

    def test_dat_ngay_luot_dau(self):
        lo = self.lo_moi()
        self.assertEqual(self.xem(lo), {"trangthai": "chua_doc", "doc_lai": True})
        kq = self.doc(lo, CT)
        self.assertEqual((kq["trangthai"], kq["ly_do"], kq["luot"], kq["tep_la"], kq["doc_lai"]), ("xem", "da_hieu", 1, "Số bán theo ngày", True))
        (cau, k), = self.goi
        ma, tt, ai, khoa, ct, xong = self.g02()[0]
        self.assertEqual((tt, ai, khoa, bool(xong), self.b01()[0][5]), ("xong", 1, f"doctep:{lo}", True, "cho_xuly"))
        self.assertEqual(json.loads(ct)["bam"], self.b01()[0][6], "số hàng chỉ dùng cho đúng tệp này")
        self.assertEqual((k["giay"], k["viecnen_id"], k["loai_viec"], k["bo_kynang"]), (180, ma, "viecnen_chung", True))
        self.assertEqual(set(k), {"giay", "viecnen_id", "loai_viec", "bo_kynang", "thumuc", "chi_chu", "tra_toida"}, "không kỹ năng, hồ sơ, tệp, kho, bộ não")
        self.assertEqual((k["chi_chu"], k["tra_toida"]), (True, doctep.TRA_TOIDA), "không công cụ, đủ chỗ cho câu trả lời dài")
        self.assertIn("Shop A", cau)
        self.assertEqual(self.tep_tam(), [], "tệp tạm đã xóa")
        self.assertEqual(self.sql("Nhatky", "SELECT thamso_tomtat, ketqua FROM nhatky_thaotac WHERE lenhcon = 'doc'"), [(f"lô {lo}: da_hieu (1 lượt AI)", "dat")])

    def test_sua_roi_moi_hoi(self):
        lo = self.lo_moi()
        sai, thieu = sua("khoi", 0, "hang_dau", gt=99), sua("khoi", 0, "cot", gt=CT["khoi"][0]["cot"][1:])
        kq = self.doc(lo, sai, CT)
        self.assertEqual((kq["trangthai"], kq["luot"]), ("xem", 2))
        self.assertIn("JSON.khoi[1].hang_dau", self.goi[1][0], "lượt sửa nêu đúng chỗ sai")
        kq = self.doc(lo, thieu)
        self.assertEqual((kq["trangthai"], kq["ly_do"], kq["luot"], len(kq["thieu"])), ("hoi", "cho_chu", 3, 1))
        kq = self.doc(lo, thieu, LOI)
        self.assertEqual((kq["trangthai"], len(kq["thieu"])), ("hoi", 1), "lượt sửa lỗi thì vẫn dùng câu trả lời trước")
        kq = self.doc(lo, CT | {"hoi": ["Loại tiền gì?"]})
        self.assertEqual((kq["trangthai"], kq["hoi"], len(self.goi)), ("xem", ["Loại tiền gì?"], 1), "máy không thấy gì phải hỏi thì câu của AI không chặn")

    def test_loi_thi_giu_lo(self):
        het = {"loi": "Mọi nguồn AI đều chưa dùng được", "bo_qua": [{"nguon": "gói 1", "lydo": "hết hạn mức: x"}]}
        cham = {"loi": "Mọi nguồn AI đều chưa dùng được", "bo_qua": [{"nguon": "gói 1", "lydo": "quá giờ"}]}

        def no():
            raise RuntimeError("CHU-DAU-7")
        for tra, ly, ma, so in ((LOI, "ai_loi", "loi", 1), (cham, "ai_loi", "qua_gio", 1), (het, "het_hanmuc", None, 1), ({"chu": "{"}, "ai_loi", "traloi_hong", 3),
                                ({"chu": json.dumps(CT)[:300]}, "ai_loi", "traloi_hong", 3),
                                ({"chu": None}, "ai_loi", "loi", 1), (no, "ai_loi", "loi", 1)):
            with self.subTest(ly=ly, ma=ma), mock.patch.object(congai, "_nguon", return_value=[{"id": 1}, {"id": 2}]), \
                    mock.patch.object(congai, "tk_nghi_den", side_effect=["2026-12-22T18:00:00+07:00", None]):
                lo = self.lo_moi()
                kq = self.doc(lo, tra)
                self.assertEqual((kq["trangthai"], kq["ly_do"], kq["loi_ma"], kq["luot"], kq["doc_lai"]), ("giu", ly, ma, so, True))
                self.assertEqual(kq["dung_lai_luc"], "2026-12-22T18:00:00+07:00" if ly == "het_hanmuc" else None)
                self.assertEqual(self.b01()[0][5], "cho_xuly")

    def test_tep_khong_doc_duoc_thi_khong_goi_ai(self):
        lo = self.lo_moi(b"\n\n", "rong.csv")
        kq = self.doc(lo, CT)
        self.assertEqual((kq["trangthai"], kq["ly_do"], kq["loi_ma"], self.goi), ("giu", "tep_loi", "tep_rong", []))
        lo = self.lo_moi()
        for x, ma in (({"de": [{"sheet": ["T"], "chu": "x"}], "chua_doc": [{"sheet": "Rộng", "lydo": "qua_dai", "hang": 1}], "bi_danh": {}, "kin": {}}, "qua_dai"),
                      ({"de": [{"sheet": ["T"], "chu": "x"}] * 4, "chua_doc": [], "bi_danh": {}, "kin": {}}, "nhieu_phan")):
            with self.subTest(ma), mock.patch.object(bannhin, "ban_nhin", return_value=x):
                kq = self.doc(lo, CT)
                self.assertEqual((kq["loi_ma"], kq["chua_doc"], self.goi), (ma, x["chua_doc"], []))
        self.gia.tep.clear()
        kq = self.doc(lo, CT)
        self.assertEqual((kq["ly_do"], kq["loi_ma"], self.goi), ("tep_loi", "mat_tep_drive", []))

    def test_mat_khau_khong_vao_de_khong_luu(self):
        """Mật khẩu trong ô, trong tên cột lạ, trong câu AI nhắc lại: không vào đề, không vào nhật ký; câu AI nhắc lại chỉ nêu ô. Hàng mẫu lấy từ tệp thì
        để nguyên cho người nạp xem (QĐ887)."""
        lo = self.lo_moi("Ngày,Shop,Khác,GMV\n1/12/2026,HoaMai88,x,5\n1/12/2026,Shop B,x,5\n2/12/2026,Shop B,Sao-Bien-88,6\n3/12/2026,Shop B,Trang-Khuyet-99,7\nMật khẩu,Gio-Mua-77,,\n".encode())

        def tra():      # số bí danh lấy đúng ở đề, vì đánh số theo thứ tự gặp
            a, b = (re.search(rf"{h}[^\n]*C=(\[mã che \d+\])", self.goi[0][0])[1] for h in ("h4", "h5"))
            return CT | {"tep_la": f"Có {a} và {b}", "hoi": [f"Cột C ghi {a}, {b} là gì?"]}
        kq = self.doc(lo, tra)
        de = self.goi[0][0]
        for m in ("Sao-Bien-88", "Trang-Khuyet-99", "Gio-Mua-77"):
            self.assertNotIn(m, de)
            self.assertNotIn(m, json.dumps([kq["tep_la"], kq["hoi"]], ensure_ascii=False))
            for ten in ("Dulieu_Chinh", "Nhatky"):
                for p in self.dl.rglob(ten + "*"):
                    self.assertNotIn(m.encode(), p.read_bytes(), p.name)
        self.assertEqual(kq["hoi"], ["Cột C ghi (xem ô C4), (xem ô C5) là gì?"])
        self.assertIn("[mã che", de)

    def test_bi_danh_ngoai_de_khong_hien_khong_luu(self):
        """AI ghi số bí danh không có trong đề: giữ lô; chữ thật không ra màn hình, không vào cơ sở dữ liệu."""
        ma = [f"SaoBien{i:03d}x" for i in range(200)]
        lo = self.lo_moi(("Mã đơn,Ngày,GMV\n" + "".join(f"{m},1/12/2026,5\n" for m in ma)).encode())
        kq = self.doc(lo, lambda: CT | {"hoi": [" ".join(x for i in range(1, 201) if (x := f"[mã che {i}]") not in self.goi[-1][0])[:480]]})
        self.assertEqual((kq["trangthai"], kq["loi_ma"], kq["luot"]), ("giu", "traloi_hong", 3))
        de = self.goi[0][0]
        self.assertFalse([m for m in ma if m in json.dumps(kq)])
        self.assertIn("[mã che 1]", de)
        for p in self.dl.rglob("Viecnen*"):
            self.assertFalse([m for m in ma if m.encode() in p.read_bytes()], p.name)

    def test_mat_khau_nhac_o_trang_khac(self):
        """Mật khẩu ở trang "Tài khoản" dùng lại ở trang số liệu: vẫn chỉ nêu ô. Mã không có ở trang nhắc mật khẩu thì hiện chữ thật."""
        def trang(ten, *hang):
            return {"ten": ten, "an": False, "loi": None, "cat": None, "hang_chua_doc": 0, "gop": [], "so_gop": 0, "tien": {}, "chia": {}, "hang_an": [], "cot_an": [],
                    "hang": [(r, {c: (v, "chu", v) for c, v in enumerate(h) if v}) for r, h in enumerate(hang, 1)]}
        so_lieu = trang("Tháng 12", ("Shop", "Mã", "Ghi chú"), ("Shop A", "SaoBien88", "HoaMai77"))
        for ten, tk in (("ở cột mật khẩu", trang("TK", ("Shop", "Mật khẩu"), ("Shop A", "SaoBien88"))), ("trong câu", trang("TK", ("Mật khẩu: x", ""), ("nhớ=SaoBien88", "")))):
            for thu_tu in ((so_lieu, tk), (tk, so_lieu)):
                with self.subTest(ten, dau=thu_tu[0]["ten"]):
                    n = bannhin.ban_nhin({"loi": None, "sheet": list(thu_tu)})
                    ma = {that: m for m, that in n["bi_danh"].items()}
                    self.assertEqual(cachtach.hien(ma["SaoBien88"] + " " + ma["HoaMai77"], n["bi_danh"], n["kin"]), "(xem ô B2, trang Tháng 12) HoaMai77")

    def test_doi_quy_tac_che_thi_doc_lai(self):
        """Kết quả cũ đánh số bí danh theo quy tắc cũ: không dùng, cho đọc lại."""
        lo = self.lo_moi()
        self.doc(lo, lambda: CT)
        with mock.patch.object(bannhin, "BAN_CHE", bannhin.BAN_CHE + 1):
            self.assertEqual(self.c.get(f"/api/congnap/lo/{lo}/doc").json(), {"trangthai": "chua_doc", "doc_lai": True})

    def test_nhieu_phan_tong_03_luot(self):
        """Tệp 02 phần: phần đầu sửa được 01 lần, vẫn còn lượt cho phần sau; mỗi phần chỉ được chỉ vào trang của phần đó."""
        x = {"de": [{"sheet": ["A"], "chu": "phần A"}, {"sheet": ["B"], "chu": "phần B"}], "chua_doc": [], "bi_danh": {}, "kin": {}}
        ct = {t: sua("khoi", 0, "sheet", gt=t) | {"hoi": ["Hỏi " + t]} for t in "AB"}
        dong = {t: "".join(f'<row r="{r}">' + "".join(f'<c r="{c}{r}" t="inlineStr"><is><t>{v}</t></is></c>' if isinstance(v, str) else f'<c r="{c}{r}"><v>{v}</v></c>'
                                                     for c, v in zip("ABCD", h)) + "</row>" for r, h in enumerate(ds, 1))
                for t, ds in (("A", [("Ngày", "Shop", "GMV (RM)", "Đơn"), ("15/12/2026", "Shop A", 5, 1)]),
                              ("B", [("Ngày", "Shop", "GMV (RM)", "Đơn"), ("15/12/2026", "Shop B", 7, 1), ("16/12/2026", "Shop B", 8, 1)]))}
        lo = self.lo_moi(xlsx(self.dl / "hai.xlsx", list(dong.items())).read_bytes(), "hai.xlsx")
        with mock.patch.object(bannhin, "ban_nhin", return_value=x):
            kq = self.doc(lo, {"chu": "hỏng"}, ct["A"], ct["B"])
            self.assertEqual((kq["trangthai"], kq["luot"], kq["hoi"], kq["so_dong"]), ("xem", 3, ["Hỏi A", "Hỏi B"], 3))
            self.assertEqual([x["sheet"] for x in json.loads(self.g02()[-1][4])["cach_tach"]["khoi"]], ["A", "B"])
            kq = self.doc(lo, {"chu": "hỏng"})
            self.assertEqual((kq["loi_ma"], len(self.goi)), ("traloi_hong", 2), "phần đầu không dùng lượt dành cho phần sau")
            kq = self.doc(lo, ct["B"], ct["A"])
            self.assertEqual(kq["trangthai"], "giu", "phần A chỉ vào trang của phần B rồi mới đúng; phần B không còn đúng")
            self.assertIn("trang tính không có trong tệp", self.goi[1][0])

    def test_bam_02_lan_chi_01_viec(self):
        lo, cho, vao = self.lo_moi(), threading.Event(), threading.Event()
        self.addCleanup(cho.set)

        def cham():
            vao.set()
            cho.wait(20)
            return CT
        with self.ai(cham):
            self.assertEqual(self.bam(lo).status_code, 200)
            self.assertTrue(vao.wait(20))
            self.assertEqual(self.bam(lo).json(), {"trangthai": "dangdoc"})
            kq = self.xem(lo)
            self.assertEqual((kq.pop("da_chay") in range(20), kq), (True, {"trangthai": "dangdoc", "doc_lai": False, "buoc": "ai_doc"}))
            self.assertEqual(capnhat.so_viec_ai_dangchay(self.dl), 1, "cập nhật phần mềm biết đang có việc AI")
            cho.set()
            doctep.cho_nen(30)
        self.assertEqual((len(self.goi), len(self.g02())), (1, 1))

    def giua_chung(self, viec):
        lo = self.lo_moi()

        def tra():
            viec(lo)
            return CT
        with self.ai(tra):
            self.bam(lo)
            doctep.cho_nen(30)
        return lo, self.xem(lo)

    def test_khoi_dong_lai_giua_chung(self):
        lo, kq = self.giua_chung(lambda lo: (congnap.don_khoi_dong(), congnap.don_khoi_dong()))
        self.assertEqual((kq["trangthai"], kq["ly_do"], kq["doc_lai"], self.b01()[0][5], self.g02()[0][1]), ("giu", "bi_ngat", True, "moi", "hong"))
        self.assertNotIn("cach_tach", self.g02()[0][4], "kết quả về muộn không dùng")
        self.assertEqual(self.doc(lo, CT)["trangthai"], "xem")
        truoc = self.xem(lo)
        congnap.don_khoi_dong()
        self.assertEqual(self.xem(lo), truoc, "kết quả đã xong còn nguyên sau khi khởi động lại")

    def test_bo_lo_giua_chung(self):
        def bo(lo):
            congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE lonap SET trangthai = 'loaibo' WHERE id = ?", (lo,)))
        lo, kq = self.giua_chung(bo)
        self.assertEqual((kq, self.b01()[0][5], self.g02()[0][1]), ({"trangthai": "bo", "doc_lai": False}, "loaibo", "huy"))
        self.assertNotIn("cach_tach", self.g02()[0][4])
        self.assertEqual((self.bam(lo).status_code, self.bam(lo).json()["detail"]), (409, {"loi": "da_xong"}))

    def test_tu_choi_truoc_khi_chay(self):
        lo = self.lo_moi()
        with self.ai(CT):
            self.assertEqual(self.bam("khong-co").status_code, 404)
            with mock.patch.object(capnhat, "dang_cho", return_value=True):
                self.assertEqual(self.bam(lo).json()["detail"], {"loi": "dang_capnhat"})
            self.noi.return_value = False
            self.assertEqual(self.bam(lo).json()["detail"], {"loi": "chua_noi_drive"})
            self.noi.return_value = True
            anh = self.nap("a.png", b"\x89PNG\r\n\x1a\n" + b"0" * 50).json()["lonap_id"]
            self.assertEqual(self.bam(anh).json()["detail"], {"loi": "khong_phai_bang"})
            with mock.patch.object(threading.Thread, "start", side_effect=RuntimeError("hết luồng")), self.assertRaises(RuntimeError):
                doctep.bat_dau(lo, {"nguoidung_id": "1", "vaitro": "chu"}, self.dl)
        self.assertEqual((self.goi, self.b01()[0][5], [x[1] for x in self.g02()]), ([], "moi", ["hong"]), "không chạy được thì lô về như cũ")
        c = self.khach("nhanvien")
        self.assertEqual((self.bam(lo, c).status_code, c.get(f"/api/congnap/lo/{lo}/doc").status_code), (403, 403), "nhân viên chưa có quyền ở màn này")

    def test_khong_ghi_so_lieu_khong_lo_chu(self):
        """Đọc xong chưa có dòng nào vào bảng số liệu; chữ trong tệp, chữ của AI không vào nhật ký máy chủ, F04, G04."""
        dau, ghi = "CHUDAU7731", []

        class Bat(logging.Handler):
            def emit(self, r):
                ghi.append(self.format(r))
        h, goc = Bat(), logging.getLogger()
        muc = goc.level
        goc.addHandler(h)
        goc.setLevel(logging.DEBUG)
        self.addCleanup(lambda: (goc.removeHandler(h), goc.setLevel(muc)))
        lo = self.lo_moi(BANG.replace(b"Shop A", dau.encode()))
        bang = [x[0] for x in self.sql("Dulieu_Chinh", "SELECT name FROM sqlite_master WHERE type = 'table' AND name <> 'lonap'")]

        def dem():
            return {b: self.sql("Dulieu_Chinh", f'SELECT count(*) FROM "{b}"')[0][0] for b in bang}
        truoc = dem()
        for tra in (CT | {"hoi": [dau]}, {"chu": '{"khoi": "' + dau}, sua("khoi", 0, "sheet", gt=dau), {"loi": dau, "bo_qua": []}):
            self.doc(lo, tra)
        self.assertEqual(dem(), truoc)
        self.assertEqual([x for x in ghi if dau in x], [])
        for p in self.dl.rglob("*"):
            if p.is_file() and p.name.lower().startswith("nhatky"):
                self.assertNotIn(dau.encode(), p.read_bytes(), p.name)
        self.assertEqual(self.sql("Viecnen", "SELECT count(*) FROM viecnen WHERE loi LIKE ?", f"%{dau}%"), [(0,)])


if __name__ == "__main__":
    unittest.main()
