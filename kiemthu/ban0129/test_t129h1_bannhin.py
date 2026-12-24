"""Bài kiểm 0.12.9 T129-H1 – bản nhìn rút gọn gửi AI đọc bố cục tệp (QĐ903, QĐ905, QĐ35, QĐ50, QĐ887).

Tệp giả dựng ngay trong bài (tên giả, số giả), 0 mạng, 0 CLI. Chốt: ô gộp, loại tiền ở định dạng ô, hàng chưa đọc, phần ẩn đều
đọc được và nói rõ; giá trị cột mật khẩu không ra khỏi máy; đề không quá trần, phần không vừa thì nêu tên, không cắt im lặng."""
import copy
import random
import re
import time
import unicodedata
import zipfile
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import S, NenTep, xlsx
from maychu.hethong.mohinh import bannhin, docchu

MK = ("Sao-Bien-88", "trang.khuyet", "772913", "GioLong_5")   # mật khẩu giả


def o(ref, x, kieu=None):
    s = f' s="{kieu}"' if kieu else ""
    if isinstance(x, (int, float)):
        return f'<c r="{ref}"{s}><v>{x}</v></c>'
    return f'<c r="{ref}"{s} t="inlineStr"><is><t xml:space="preserve">{x}</t></is></c>'


def hang(bang: dict) -> str:
    """{"A1": giá trị | (giá trị, kiểu)} → các hàng XML."""
    ra = {}
    for ref, x in bang.items():
        ra.setdefault(int(ref.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")), []).append((ref, x))
    return "".join(f'<row r="{r}">' + "".join(o(ref, *(x if isinstance(x, tuple) else (x,))) for ref, x in ra[r]) + "</row>" for r in sorted(ra))


def kieu(*khuon) -> str:
    """styles.xml: kiểu ô thứ i + 1 dùng khuôn số thứ i (chữ = khuôn riêng, số = khuôn có sẵn)."""
    rieng = "".join(f'<numFmt numFmtId="{200 + i}" formatCode="{k}"/>' for i, k in enumerate(khuon) if isinstance(k, str))
    xf = "".join(f'<xf numFmtId="{k if isinstance(k, int) else 200 + i}"/>' for i, k in enumerate(khuon))
    return f'<styleSheet xmlns="{S}"><numFmts>{rieng}</numFmts><cellXfs><xf numFmtId="0"/>{xf}</cellXfs></styleSheet>'


class Nen(NenTep):
    def tep(self, *trang, sau=(), truoc="", **k):
        """`sau`: phần XML đứng sau <sheetData> của từng trang (mergeCells); `truoc`: phần đứng trước (cols)."""
        p = xlsx(self.d / "t.xlsx", [(t[0], t[1] if isinstance(t[1], str) else hang(t[1]), *t[2:]) for t in trang], **k)
        if sau or truoc:
            q = self.d / "t2.xlsx"
            with zipfile.ZipFile(p) as a, zipfile.ZipFile(q, "w", zipfile.ZIP_DEFLATED) as b:
                for n in a.namelist():
                    x = a.read(n).decode()
                    for i, s in enumerate(sau, 1):
                        if n.endswith(f"/sheet{i}.xml"):
                            x = x.replace("</sheetData>", "</sheetData>" + s)
                    b.writestr(n, x.replace("<sheetData>", truoc + "<sheetData>") if "/worksheets/sheet" in n else x)
            p = q
        return p

    def doc(self, p):
        kq = docchu.doc_bang(p, day_du=True)
        self.assertIsNone(kq["loi"], kq)
        return kq

    def nhin(self, p, ten="Số liệu.xlsx", **k):
        return bannhin.ban_nhin(self.doc(p), **k)

    def chu(self, p, **k):
        return "\n".join(x["chu"] for x in self.nhin(p, **k)["de"])


class KiemDocThem(Nen):
    """docchu: ô gộp, loại tiền ở định dạng ô, hàng chưa đọc, phần ẩn."""

    def test_o_gop(self):
        p = self.tep(("T", {"A1": "Shop", "B1": "GMV", "A2": "Shop A", "B2": 1, "B3": 2, "B4": 3}),
                     sau=['<mergeCells count="3"><mergeCell ref="A2:A4"/><mergeCell ref="C1:$D$1"/><mergeCell ref="hỏng"/></mergeCells>'])
        t = self.doc(p)["sheet"][0]
        self.assertEqual((t["gop"], t["so_gop"]), ([(2, 0, 4, 0), (1, 2, 1, 3)], 2))
        self.assertNotIn(0, dict(t["hang"])[3], "chỉ báo vùng gộp, không tự điền ô trống")
        self.assertNotIn("gop", docchu.doc_bang(p)["sheet"][0], "đường xem trước giữ nguyên")

    def test_tien_o_dinh_dang(self):
        k = kieu("&quot;RM&quot;#,##0.00", "[$₫-42A]#,##0", "[$-409]d\\-mmm;@", '&quot;RM&quot;#,##0.00;[Red]\\-&quot;RM&quot;#,##0.00',
                 "#,##0\\ \\₫", "_-* #,##0.00\\ [$MYR]_-", "[$-409]#,##0.00", 44, "[$$-409]#,##0", "[$$-1004]#,##0", 3,
                 "&quot;RM&quot;#,##0;&quot;₫&quot;#,##0", "#,##0&quot; đơn&quot;")
        p = self.tep(("T", {f"{docchu.chu_cot(i)}1": (5, i + 1) for i in range(13)}), kieu=k)
        t = self.doc(p)["sheet"][0]
        self.assertEqual([docchu.tien_o(t, 1, c) for c in range(13)],
                         ["MYR", "VND", None, "MYR", "VND", "MYR", None, "?", "USD", "?", None, "?", None])

    def test_tien_doi_giua_cot(self):
        p = self.tep(("T", {"A1": "GMV", "A2": (1, 1), "A3": (2, 1), "A5": (3, 1), "A6": (4, 2), "A7": 5, "A8": (6, 1)}),
                     kieu=kieu("&quot;RM&quot;0", "0&quot;₫&quot;"))
        t = self.doc(p)["sheet"][0]
        self.assertEqual(t["tien"], {0: [[2, 5, "MYR"], [6, 6, "VND"], [8, 8, "MYR"]]})
        self.assertEqual([docchu.tien_o(t, r, 0) for r in (1, 2, 5, 6, 7, 8, 9)], [None, "MYR", "MYR", "VND", None, "MYR", None])

    def test_hang_chua_doc(self):
        h = "".join(f'<row r="{i}"><c r="A{i}"><v>{i}</v></c></row>' for i in range(1, 5_004)) + '<row r="9000"/>'
        p = self.tep(("T", h), sau=['<mergeCells><mergeCell ref="A2:A3"/></mergeCells>'])
        t = self.doc(p)["sheet"][0]
        self.assertEqual((t["cat"], len(t["hang"]), t["hang_chua_doc"], t["gop"]), ("hang", 5_000, 3, [(2, 0, 3, 0)]))
        q = self.d / "a.csv"
        q.write_text("a,b\n" * 5_010 + "\n,\n", encoding="utf-8")
        self.assertEqual(docchu.doc_bang(q, day_du=True)["sheet"][0]["hang_chua_doc"], 10)
        h = "".join(f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>x{i}</t></is></c></row>' for i in range(1, 5_004)) \
            + '<row r="6000"><c r="A6000" t="inlineStr"><is><t></t></is></c></row>'
        self.assertEqual(self.doc(self.tep(("T", h)))["sheet"][0]["hang_chua_doc"], 3, "ô chữ ghi thẳng cũng là hàng có dữ liệu")
        with mock.patch.object(docchu, "BANG_O_TOIDA", 10):   # chạm trần cả tệp: không biết còn bao nhiêu
            self.assertIsNone(self.doc(p)["sheet"][0]["hang_chua_doc"])
        self.assertEqual(self.doc(self.tep(("T", {"A1": 1})))["sheet"][0]["hang_chua_doc"], 0)

    def test_phan_an(self):
        h = '<row r="1"><c r="A1"><v>1</v></c></row><row r="2" hidden="1"><c r="B2"><v>7</v></c></row><row r="3" hidden="1"/>'
        t = self.doc(self.tep(("T", h), truoc='<cols><col min="2" max="3" hidden="1"/><col min="5" max="5"/></cols>'))["sheet"][0]
        self.assertEqual((t["hang_an"], t["cot_an"], dict(t["hang"])[2][1][0]), ([[2, 2]], [[1, 2]], "7"))


    def test_dau_phay_chia_nghin(self):
        """Ô lưu 1.250.000 mà định dạng "#,##0," làm Excel hiện 1.250: đọc được số lần chia, nói rõ trong bản nhìn."""
        ds = (("#,##0", 0), ("#,##0,", 1), ("#,##0,,", 2), ("0.0,", 1), ("#,##0.00,,", 2), ("#,##0,.0", 1), ('#,##0,&quot; nghìn, đ&quot;', 1), ('&quot;a,&quot;#,##0', 0),
              ("#,##0,;[Red]\\-#,##0,", 1), ("[$RM-43E]#,##0,", 1), ("#,##0_,", 0), ("#,##0\\,", 0), ("0%", 0), ("General", 0), ("@", 0))
        p = self.tep(("T", {f"{docchu.chu_cot(i)}1": (1250000, i + 1) for i in range(len(ds))}), kieu=kieu(*(k for k, _ in ds)))
        t = self.doc(p)["sheet"][0]
        self.assertEqual([docchu.chia_o(t, 1, i) for i in range(len(ds))], [n for _, n in ds])
        self.assertEqual((t["hang"][0][1][1][0], docchu.tien_o(t, 1, 9)), ("1250000", "MYR"), "giữ số thật trong ô")
        x = self.chu(p)
        self.assertIn("Excel hiện nhỏ đi 1.000 lần, số trong ô đã đủ", x)
        self.assertIn("Excel hiện nhỏ đi 1.000.000 lần", x)

    def test_so_o_gop_khong_ro_thi_noi(self):
        h = "".join(f'<row r="{i}"><c r="A{i}"><v>1</v></c></row>' for i in range(1, 5_020))
        with mock.patch.object(docchu, "DEM_SAU_TOIDA", 3):
            self.assertIn("Ô GỘP: chưa đọc được", self.chu(self.tep(("T", h))))


class KiemCheMatKhau(Nen):
    def sach(self, p, co=()):
        x = self.chu(p)
        for m in MK:
            self.assertNotIn(m, x)
        for c in co:
            self.assertIn(c, x)
        return x

    def test_ten_cot_viet_nhieu_kieu(self):
        for ten in ("MẬT  KHẨU", "Mật khẩu shop", unicodedata.normalize("NFD", "Mật khẩu"), "mat khau", "MAT_KHAU", "matkhau", "Mật mã", "PassWord", " PASSWORD ", "Mật\nkhẩu", "M\u200bật\u00a0khẩu"):
            with self.subTest(ten):
                b = {"A40": "Shop", "B40": "Tài khoản", "C40": ten, "D40": "Ghi chú"}
                b.update({f"{c}{41 + i}": x for i, m in enumerate(MK) for c, x in (("A", "Shop A"), ("B", "nguoi@vi.du"), ("C", m), ("D", "ghi"))})
                self.sach(self.tep(("T", {"A1": "GMV", "B1": 5}), ("Ẩn", b, ' state="hidden"')), ("[mã che 1]", "[mã che 2]", "[mã che 3]", bannhin.CHE))

    def test_sau_hang_trong_va_khoi_sau(self):
        self.sach(self.tep(("T", {"A1": "Shop", "B1": "Tên", "C1": "Mật khẩu", "A2": "x", "C2": MK[0], "C9": MK[1], "C300": int(MK[2])})))

    def test_nhan_gia_tri(self):
        for b in ({"A1": "Mật khẩu", "B1": MK[0]}, {"A1": "Mật khẩu:", "C1": MK[0]}, {"A1": "Tài khoản", "B1": "abc", "C1": "Mật khẩu", "D1": MK[0]},
                  {"A1": "TK", "B1": "a", "C1": "Mật khẩu", "D1": MK[0], "A2": "TK", "B2": "b", "C2": "Mật khẩu", "D2": MK[1]},
                  {"A1": "Mật khẩu", "B1": "Ghi chú", "A2": MK[0], "B2": "x", "A3": MK[1], "B3": "y"}, {"A1": "Mật khẩu: " + MK[0]},
                  {"A1": "Mật khẩu = " + MK[0]}, {"A1": "mật khẩu " + MK[2]},
                  {"A1": "Mật khẩu vào trang bán hàng: mở trình duyệt, gõ tên shop rồi nhập " + MK[1] + " và bấm đăng nhập để xem số liệu trong ngày"}):
            with self.subTest(b):
                self.sach(self.tep(("T", b)))

    def test_tieu_de_gop_02_cot(self):
        self.sach(self.tep(("T", {"A1": "Shop", "B1": "Tên", "C1": "Mật khẩu", "E1": "Ghi", "A2": "x", "C2": MK[0], "D2": MK[1], "E2": "y"}),
                           sau=['<mergeCells><mergeCell ref="C1:D1"/></mergeCells>']))

    def test_tieu_de_02_tang(self):
        """Hàng dưới "Mật khẩu" ghi tên sàn, hàng trên có hay không có hàng trống: vẫn là tiêu đề của bảng đó, cột vẫn che."""
        for h2, dau in ((2, 3), (3, 4), (4, 5)):
            with self.subTest(h2):
                b = {"A1": "Shop", "B1": "Mật khẩu", "E1": "Ghi chú", f"B{h2}": "Shopee", f"C{h2}": "TikTok", f"D{h2}": "Email"}
                b.update({f"{c}{dau + i}": m for i, m in enumerate(MK) for c in "BCD"})
                b.update({f"A{dau + i}": f"Shop {i}" for i in range(4)})
                self.sach(self.tep(("T", b), sau=['<mergeCells><mergeCell ref="B1:D1"/></mergeCells>']))

    def test_hang_du_lieu_giong_tieu_de(self):
        """Mật khẩu trùng 01 từ hay gặp ở tên cột: các hàng sau vẫn che, kể cả khi hàng đó đứng sau hàng trống."""
        for r in (2, 4):
            with self.subTest(r):
                b = {"A1": "Kênh", "B1": "Tên shop", "C1": "Mật khẩu", f"A{r}": "Shopee", f"B{r}": "Shop Hoa", f"C{r}": "shopee"}
                b.update({f"{c}{r + 1 + i}": x for i, m in enumerate(MK) for c, x in (("A", "TikTok"), ("B", f"Shop {i}"), ("C", m))})
                x = self.sach(self.tep(("T", b)))
                self.assertNotIn("C: shopee", x)
                self.assertNotIn("shopee", x.replace("Shopee", ""))

    def test_nhan_ben_phai_giong_ten_cot(self):
        for b in ({"A1": "Mật khẩu", "B1": "shopee"}, {"A1": "Tài khoản", "B1": "Shop Hoa", "C1": "Mật khẩu", "D1": "shopee"},
                  {"A1": "Tài khoản", "B1": "Shop Hoa", "C1": "Mật khẩu", "D1": "shopee", "A2": "Tài khoản", "B2": "Shop Mai", "C2": "Mật khẩu", "D2": "shopee"}):
            with self.subTest(b):
                self.assertNotIn("shopee", self.chu(self.tep(("T", b))))

    def test_o_khong_bat_dau_bang_tu_khoa_la_chu_thuong(self):
        """QĐ919: luật loại trừ, không có ngoại lệ. Ô không bắt đầu bằng từ khóa thì hiện như mọi ô khác, kể cả tên trang tính."""
        for s in ("Combo rửa mặt + khẩu trang", "Mặt khẩu trang vải", "Khăn mặt/khẩu trang", "Bảo mật mã đơn", "Bí mật giảm giá", "Mật ong rừng", "Khẩu trang", "Nhập khẩu", "Mật mã đơn",
                  "Mat khau trang", "Lưu ý: đổi mật khẩu ngày 03/11", "Danh sách mật khẩu", "TK/mật khẩu", "Mật khẩu1", "Passwords", "passwordshop"):
            with self.subTest(s):
                self.assertIsNone(bannhin._nhan_mk(s))
                x = self.nhin(self.tep((s.replace("/", " ").replace(":", " "), {"A1": "Ngày", "B1": "Sản phẩm", "C1": "Đơn", "A2": "1/12/2026", "B2": s, "C2": 4321,
                                                                              "A3": "2/12/2026", "B3": "Son dưỡng", "C3": 7654321})))
                chu = "".join(d["chu"] for d in x["de"])
                self.assertEqual((x["da_che"], bannhin.CHE in chu), ([], False))
                for c in ("Son dưỡng", "4321", "7654321"):
                    self.assertIn(c, chu)

    def test_ten_cot_co_so_va_kieu_viet_tat(self):
        for ten in ("Mật khẩu 1", "Password 2", "Password (cũ)", "Mật khẩu / tài khoản", "Password_shop"):
            with self.subTest(ten):
                self.sach(self.tep(("T", {"A1": "Shop", "B1": ten, **{f"B{i + 2}": m for i, m in enumerate(MK)}})))
        self.assertIn("77.25", self.chu(self.tep(("T", {"A1": "Ngày", "B1": "MK", "C1": "Passport khách", "A2": "1/12", "B2": 77.25}))), "MK là marketing")

    def test_ten_trang_tinh(self):
        b = {"A1": "Shopee", "B1": "Shop Hoa", "C1": MK[0], "A2": "TikTok", "B2": MK[1]}
        ten = "Mật khẩu " + MK[2] + " " + MK[3]
        p = self.tep(("Mật khẩu shop", b), (ten, b, ' state="hidden"'), ("Số", {"A1": "GMV", "B1": 5}))
        self.sach(p, ("GMV",))
        kq = self.nhin(p)
        self.assertEqual(list(kq["bi_danh"].values()), [ten])
        self.assertIn(next(iter(kq["bi_danh"])), kq["de"][0]["chu"])
        self.assertEqual(kq["de"][0]["sheet"][1], ten, "máy vẫn giữ tên thật")
        p = self.tep(("Mật khẩu, tài khoản", {"A1": "Shop A", "B1": MK[0], "A3": "Ngày", "B3": "Shop", "C3": "GMV", "A4": "1/12", "B4": "Shop A", "C4": 777}))
        self.sach(p, ("GMV", "777"))

    def test_nhieu_gia_tri_ben_phai(self):
        self.sach(self.tep(("T", {"A1": "Shop", "B1": "Hoa", "C1": "Mai", "A2": "Mật khẩu", "B2": MK[0], "C2": "shopee", "D2": MK[1], "F2": MK[2]})))
        self.sach(self.tep(("T", {"A1": "Mật khẩu", "B1": "Shop Hoa: shopee", "A2": "Mật khẩu", "B2": MK[0], "A3": "Mật khẩu 2", "B3": MK[3]})))
        self.sach(self.tep(("T", {"A1": "Password", "B1": "ngay", "C1": "Email", "D1": MK[0]})))

    def test_bang_khac_van_doc_duoc(self):
        """Dưới bảng tài khoản có 01 bảng số liệu rõ ràng (hàng trống, đủ tên cột số liệu): không che nhầm."""
        b = {"A1": "Shop", "B1": "Tài khoản", "C1": "Mật khẩu", "A2": "Shop A", "B2": "abc", "C2": MK[0], "A5": "Ngày", "B5": "Shop", "C5": "GMV",
             "A6": "2026-12-01", "B6": "Shop A", "C6": 7777}
        x = self.sach(self.tep(("T", b)), ("7777", "GMV"))
        self.assertIn("Tài khoản", x)

    def test_mat_khau_giong_ten_cot(self):
        """Mật khẩu bắt đầu bằng chữ hay gặp ở tên cột ("ma-", "tien ") vẫn phải che."""
        for m in ("ma-phuong", "tien dat", "San@bay", "password1", "Mat khau@x"):
            with self.subTest(m):
                x = self.chu(self.tep(("T", {"A1": "Shop", "B1": "Tài khoản", "C1": "Mật khẩu", "A2": "Shop A", "B2": "nguoi@vi.du", "C2": m,
                                             "A3": "Shop B", "B3": "abc", "C3": m})))
                self.assertNotIn(m, x)

    def test_bang_khac_ben_duoi_van_doc_duoc(self):
        """Nhãn mật khẩu ở đầu trang, bên dưới là bảng số liệu dùng chung cột: bảng số liệu không bị che theo."""
        for b in ({"A1": "Tài khoản", "B1": "abc", "A2": "Mật khẩu", "B2": MK[0], "A5": "Ngày", "B5": "Shop", "C5": "GMV", "A6": "1/10", "B6": "Shop A", "C6": 5150},
                  {"A1": "Tài khoản", "B1": "abc", "A2": "Mật khẩu", "B2": MK[0], "A5": "Ngày", "B5": "GMV", "A6": "1/10", "B6": 5150}):
            x = self.sach(self.tep(("T", b)), ("A=Ngày", "A=1/10", "5150"))
            self.assertNotIn("A=" + bannhin.CHE, x.split("h5|")[1])

    def test_bang_xoay_ngang(self):
        self.sach(self.tep(("T", {"A1": "Shop", "B1": "A", "C1": "B", "D1": "C", "A2": "Mật khẩu", "B2": MK[0], "C2": MK[1], "D2": MK[3], "A3": "GMV", "B3": 7})), ("B=7",))

    def test_tu_de_nham_khong_che(self):
        """QĐ916, QĐ919: chỉ "mật khẩu", "mật mã", "password" là nhắc tới mật khẩu; từ tắt, từ trùng nghĩa khác trong sổ bán hàng thì hiện như thường."""
        for ten in ("Cookies", "Cookie dừa", "Pass", "Pass QC", "ID chiến dịch MK", "TK MK", "Tài khoản MK", "MK", "Mã pin", "Pin code", "Mã xác nhận", "Token", "OTP", "PW", "Secret",
                    "API key", "Mã đăng nhập"):
            with self.subTest(ten):
                x = self.chu(self.tep(("T", {"A1": "Ngày", "B1": "Shop", "C1": ten, "D1": "Đơn", "A2": "1/12/2026", "B2": "Shop Hoa Mai", "C2": "hoa mai", "D2": 4321,
                                             "A3": "2/12/2026", "B3": "Shop Hoa Mai", "C3": 7654321, "D3": 4322})))
                self.assertNotIn("CHE", x.upper().replace("CHẾ", ""))
                for s in (ten, "Shop Hoa Mai", "hoa mai", "7654321", "4321"):
                    self.assertIn(s, x)

    def test_mk_la_marketing(self):
        x = self.chu(self.tep(("T", {"A1": "Ngày", "B1": "MK", "C1": "Chi phí MK", "D1": "Password hóa", "A2": "x", "B2": 4321, "C2": 8765, "D2": 12})))
        self.assertIn("B=[mã che 1]", x, "chung hàng với ô nhắc mã bí mật: chỉ tên cột đã biết mới hiện")
        self.assertNotIn("4321", x, "trang có nhắc mã bí mật: cột MK không rõ là tên của số")
        self.assertIn("8765", x)
        self.assertIn("4321", self.chu(self.tep(("T", {"A1": "Ngày", "B1": "MK", "A2": "x", "B2": 4321}))))

    def test_bang_goc_giu_du(self):
        bang = self.doc(self.tep(("T", {"A1": "Shop", "B1": "Tên", "C1": "Mật khẩu", "A2": "x", "C2": MK[0]})))
        ra = bannhin.ban_nhin(bang)
        self.assertEqual(dict(bang["sheet"][0]["hang"])[2][2][0], MK[0], "che ở bản nhìn, không sửa bảng đã đọc")
        self.assertEqual(ra["da_che"], ["T!C1"])


class KiemCheTheoTrang(Nen):
    """Che theo hình dạng chữ, theo trang có nhắc mật khẩu, bí danh, số viết liền (Bổ sung QĐ905)."""

    def trang(self, hang_, gop=(), ten="T"):
        """Bảng dựng thẳng, không qua tệp: [[giá trị, …]]; None = ô trống, số = ô số Excel, bộ đôi = (chữ, kiểu)."""
        h = [(r, {c: (*(x if isinstance(x, tuple) else (str(x), "so" if isinstance(x, (int, float)) else "chu")), "") for c, x in enumerate(d) if x is not None})
             for r, d in enumerate(hang_, 1)]
        return {"ten": ten, "an": 0, "hang": [x for x in h if x[1]], "so_cot": max(map(len, hang_)), "cat": None, "loi": None, "gop": list(gop), "so_gop": len(gop),
                "hang_an": [], "cot_an": [], "hang_chua_doc": 0, "tien": {}, "chia": {}}

    def xem(self, *hang_, **k):
        return "\n".join(d["chu"] for d in bannhin.ban_nhin({"sheet": [self.trang(hang_, **k)]})["de"])

    def test_chu_cua_bang_so_lieu_giu_nguyen(self):
        for s in ("RM1,250.00", "1.250.000₫", "1250VND", "US$1,250.00", "(RM1,250.00)", "1.25tr", "1250k", "T12/2026", "Tuan51", "Tuần51", "W51/2026", "01-Dec", "Q4/2026",
                  "Tháng12", "2026-12-22T10:00:00Z", "GMV(RM)", "COD/ĐVVC", "%Ads", "ROAS7D", "GMV_T12", "Top10KOC", "Cột12", "Column12", "GMV[RM]", "HoaMai", "TikTokShop",
                  "Gió Đồng 2", "12,5%", "1.250.000", "20122024"):
            with self.subTest(s):
                self.assertIn(f"A={s}\n", self.xem(["Kênh"], [s], ["x"]) + "\n")

    def test_giong_mat_khau_thi_che_o_moi_noi(self):
        dai = "khoa1" * 20
        for m in ("Zx9kq@1", "hoa2024", "tiktok2024", "admin123", "Pa$$word", "Hoa@mai", "gmv@2024", "mk:hoa123", dai, "Ｈｏａ２０２４", "nguoi@vi.du", "SP-HOA-001", "ho\u200ba2024"):
            for b in ([["Shop", "Cột phụ"], ["A", m]], [["Shop"], ["A", m]], [["Lưu ý cho shop: vào bằng " + m + " nhé"]], [["Shop", m], ["A", "x"]]):
                with self.subTest(m=m[:12], b=str(b)[:20]):
                    self.assertNotIn(m, self.xem(*b))

    def test_bi_danh(self):
        """Cùng chữ cùng số trong cả tệp, tránh số tệp đã có, không nói độ dài; bảng đã đọc giữ nguyên, chữ thật chỉ ở `bi_danh`."""
        b = {"sheet": [self.trang([["Shop", "[mã che 1]"], ["HoaMai88", "Shop01"], ["Shop01", 5]]), self.trang([["HoaMai88"]], ten="T2")]}
        truoc = copy.deepcopy(b)
        kq = bannhin.ban_nhin(b)
        x = "\n".join(d["chu"] for d in kq["de"])
        self.assertEqual(kq["bi_danh"], {"[mã che 2]": "HoaMai88", "[mã che 3]": "Shop01"})
        self.assertEqual((x.count("[mã che 2]"), x.count("[mã che 3]"), b), (2, 2, truoc))
        self.assertIn("MÃ CHE×2", x)

    def test_mk_khong_phai_mat_khau(self):
        for b in ([["Shop", "TK", "MK"], ["A", "x", "hoa mai"]], [["TK", "x"], ["MK", "hoa mai"]]):
            self.assertIn("hoa mai", self.xem(*b))
        self.assertIn("hoa mai", self.xem(["Ngày", "GMV", "MK"], ["1/12", 5, "hoa mai"]))
        for ten in ("Password", "Mật khẩu TikTok", "Mật khẩu (cũ)"):
            with self.subTest(ten):
                self.assertNotIn("hoa mai", self.xem(["Shop", ten], ["A", "hoa mai"]))
        self.assertIn("hoa mai", self.xem(["Shop", "PIN"], ["A", "hoa mai"]))

    def test_so_o_trang_co_nhac_mat_khau(self):
        """Số viết liền từ 5 chữ số: che khi không rõ là chỉ số, dạng cột vẫn ghi là số; tiền, ngày, chỉ số giữ nguyên."""
        x = self.xem(["Mật khẩu đổi ngày 03/11"], ["Ngày", "GMV", "Boost Z", "Mã đơn"], ["01/12/2026", 1250000, 7654321, "20122024"], ["Mật khẩu: nhớ báo lại"],
                     ["02/12/2026", 1350000, 8654321, "20122025"], [None], ["03/12/2026", 1450000, 9654321, "20122026"])
        for co in ("Ngày", "GMV", "Boost Z", "Mã đơn", "01/12/2026", "02/12/2026", "03/12/2026", "1250000", "1350000", "1450000", "C: số Excel×3", "D: chữ-số ĐÃ CHE×3"):
            self.assertIn(co, x)
        for mat in ("7654321", "8654321", "9654321", "20122024", "20122025", "20122026"):
            self.assertNotIn(mat, x)
        self.assertIn("20122024", self.xem(["Mã đơn"], [20122024]), "trang không nhắc mật khẩu thì giữ")
        self.assertNotIn("20122024", self.xem(["Shop", "Tổng giá trị"], ["Mật khẩu\nA", 1], [None], ["B", "20122024\nhoa"]))
        for m in ("cpc@3485", "gia@1", "thu!x"):
            self.assertNotIn("10203040", self.xem([m, "Password"], [10203040, "Password"]), "mật khẩu mở đầu bằng chữ chỉ số không thành tên cột")
        self.assertIn("1250000", self.xem(["Mật khẩu ghi ở đây, không gửi"], ["Tổng doanh thu", 1250000]))

    def test_tieu_de_02_tang_khong_o_gop(self):
        """CSV không có ô gộp: ô trống bên phải tên cột mật khẩu vẫn thuộc cột đó, tới ô có chữ kế tiếp."""
        for cuoi in ("", ",Ghi chú"):
            with self.subTest(cuoi=cuoi):
                p = self.d / "a.csv"
                p.write_text(f"Shop,Mật khẩu,{cuoi}\n,Shopee,TikTok\nShop A,hoa mai,mai hoa,giao nhanh\nShop B,san ho,ho san,\n", encoding="utf-8")
                x = self.chu(p)
                for m in ("hoa mai", "mai hoa", "san ho", "ho san"):
                    self.assertNotIn(m, x)
                self.assertNotIn("giao nhanh", x)
                self.assertEqual("D=[mã che" in x, bool(cuoi), "cột có tên khác: chữ lạ thành bí danh; dưới tên cột mật khẩu: che hẳn")

    def test_o_rat_dai_khong_lam_dung_may(self):
        """01 ô chữ dài bất thường (tệp hỏng) không được làm máy đứng; ô dài có nhắc mật khẩu thì che cả ô."""
        n = 131_000
        ca = ["mật khẩu" + " " * n + "x!", "mã" + "-" * n + "z mật khẩu", "mật" + " " * n + "z", "mật khẩu " * (n // 9), "mật khẩu hoamai " + "b " * (n // 2),
              "user " * (n // 5) + "mật khẩu", "tk/" * (n // 3), "user mk " * (n // 8), "%(" * (n // 2), "0" * n, "0," * (n // 2), "-" * n, "RM" * (n // 2), "a1" * (n // 2),
              "a" + "\u0301\u0323" * (n // 2), "\u0301" * n + "mật khẩu", "a - " * (n // 4), "12345\n" * (n // 6), "mật " * (n // 4), "\n" * n + "x", "\n ," * (n // 3)]
        for s in ca:
            with self.subTest(s[:20]):
                t = [["Shop", s, "Ghi chú"], ["Mật khẩu", None, s]]
                t0 = time.perf_counter()
                x = self.xem(*t)
                self.assertLess(time.perf_counter() - t0, 1)
                self.assertNotIn("hoamai", x)

    def test_khuon_so_tuy_gia_tri(self):
        """Khuôn hiện K, M tùy số lớn hay nhỏ: nói rõ số trong ô đã đủ, không nêu số lần, không tự nhân."""
        for khuon, noi in (("[&lt;1000]0;[&lt;1000000]0,&quot;K&quot;;0,,&quot;M&quot;", "tùy số lớn hay nhỏ"), ("[&gt;=1000]#,##0,&quot;K&quot;;0", "tùy số lớn hay nhỏ"),
                           ("[&lt;0]0,;0,", "1.000 lần"), ("0,&quot;K&quot;;-0", "1.000 lần"), ("[Red]0;0,", None), ("#,##0;[Red]-#,##0", None)):
            with self.subTest(khuon):
                x = self.chu(self.tep(("T", {"A1": "GMV", "A2": (1250000, 1)}), kieu=kieu(khuon)))
                self.assertIn("1250000", x)
                self.assertEqual(f"[Excel hiện nhỏ đi {noi}, số trong ô đã đủ]" in x if noi else "nhỏ đi" not in x, True, x)

    def test_bo_cuc_ngau_nhien_khong_lo(self):
        """600 bảng ngẫu nhiên, 14 kiểu bố cục: mật khẩu toàn chữ, chữ kèm số, số Excel, chữ toàn số không lọt; có tên cột rõ thì cả loại
        có dấu cách, ngắn, trùng chữ quen cũng không lọt. Bảng số liệu đứng riêng phía trên còn nguyên."""
        chac = ("Mật khẩu", "MẬT KHẨU SHOP", "Password", "PASSWORD", "Mật khẩu (cũ)", "mat_khau", "Mật khẩu 1", "Mật khẩu và tài khoản")
        yeu = ("Mật khẩu đổi ngày 03/11", "MẬT KHẨU CÁC SHOP CỦA CÔNG TY, KHÔNG GỬI", "Mật khẩu ghi ở cột 3")
        for i in range(600):
            R = random.Random(i)
            ds, n, w = [], R.randint(1, 4), R.randint(2, 4)

            def m(ro=True):
                s, so = "".join(R.choice("bcdfghjkmpqvxz") for _ in range(5)), R.randint(10 ** 6, 10 ** 8)
                x = R.choice([s + "aa", s + str(so)[:3], so, str(so), f"{s[:3]}@{so}"] + ([f"{s} {s[::-1]}", s[:4], "Shopee zq" + s, so % 9000 + 1000] if ro else []))
                ds.append(str(x))
                return x
            k, ten, g = i % 14, R.choice(chac), ()
            if k < 2:
                b = [["Shop", ten]] + [["A", m()] for _ in range(n)]
            elif k < 4:
                b = [["Shop", ten] + [None] * (w - 1) + ["GMV"] * (k - 2), [None, *("Shopee", "TikTok", "Chính", "Phụ")[:w]]] + [["A"] + [m() for _ in range(w)] + [5] * (k - 2) for _ in range(n)]
            elif k == 4:
                b, g = [["Shop", ten] + [None] * (w - 1)] + [["A"] + [m() for _ in range(w)] for _ in range(n)], [(5, 1, 5, w)]
            elif k < 7:
                b, g = [[None if j else ten, "Shopee", m()] for j in range(n + 1)], [(5, 0, 5 + n, 0)] * (k - 5)
            elif k == 7:
                b = [[None if j else ten, "Shopee", m(), "TikTok", m()] for j in range(n)]
            elif k == 8:
                b = [["Tên", "Shop A", "Shop B"], [ten, m(), m()]]
            elif k == 9:
                b = [["Ngày", "GMV", None, "Shop", ten]] + [["01/12", 5, None, "A", m()] for _ in range(n)]
            elif k == 10:
                b = [["Shop", ten], ["A", m()], [None], ["Ngày", "GMV"], ["01/12", 5], [None], ["B", m(False)]]
            elif k == 11:
                b = [[R.choice(yeu)], ["Shop", "Tài khoản", "Khác"]] + [["A", "hoa", m(False)] for _ in range(n)]
            elif k == 12:
                b = [["A", m(False)] for _ in range(n)] + [["Shop", ten]]
            else:
                b = [["Shop", "TK", "Mật khẩu"]] + [["A", "hoa", m()] for _ in range(n)]
            b = [["Ngày", "GMV", "Đơn"], ["01/12/2026", 1250000, 31], ["02/12/2026", 1350000, 32], [None], *b]
            x = self.xem(*b, gop=g)
            with self.subTest(i=i, b=b):
                self.assertEqual([v for v in ds if re.search(rf"(?<!\w){re.escape(v)}(?!\w)", x)], [])
                self.assertEqual([v for v in ("Ngày", "01/12/2026", "1250000", "1350000", "Đơn") if v not in x], [])

    def lot(self, x: str, mk: str) -> bool:
        return bool(re.search(rf"(?<!\w){re.escape(mk)}(?!\w)", x))

    GIONG_NHAN = ("matkhau1", "Password12", "pass", "token", "pass word", "otp", "secret9", "MatKhau@1", "shopee", "Doanh thu", "ngay", "12/05/1995", "1.250.000")

    def test_vi_tri_quyet_dinh_truoc(self):
        """Ô nằm trong vùng của tên cột mật khẩu: chữ giống tên cột, giống ngày, giống tiền cũng che. Mỗi kiểu là 01 nhánh từng được miễn."""
        for m in self.GIONG_NHAN:
            for ten, b, g in (
                    ("dưới tên cột, cả hàng toàn chữ quen", [["Shop", "Kênh", "Mật khẩu"], ["TikTok", "Shopee", m], ["A", "TikTok", "Xy@9kk"]], ()),
                    ("dưới tên cột, hàng nào cũng vậy", [["Kênh", "Mật khẩu", "Ghi chú"], ["TikTok", m, "Shopee"], ["Shopee", m, "TikTok"]], ()),
                    ("bên phải nhãn", [["Kênh", "TikTok"], ["Mật khẩu", m], ["Ghi chú", "x"]], ()),
                    ("bên phải, cách 01 ô", [["Mật khẩu", "Shopee", m]], ()),
                    ("bên phải, nhãn gộp dọc", [["Mật khẩu", "Shopee", m], [None, "TikTok", m]], [(1, 0, 2, 0)]),
                    ("bên phải, cả hai đều giống tên cột số liệu", [["Password", "Shopee", m, "TikTok", "gmv"], [None, "Shopee", "Xy@9kk", "TikTok", m]], ()),
                    ("TK, mật khẩu", [["TK", "Mật khẩu"], ["shop a", m]], ()),
                    ("qua hàng trống", [["Shop", "Mật khẩu"], ["A", "Xy@9kk"], [None], ["Shopee", m]], ()),
                    ("dưới 01 mật khẩu cũng giống nhãn", [["Mật khẩu:", "matkhau1", None], [None, m, "x"]], ())):
                with self.subTest(ten, m=m):
                    x = self.xem(*b, gop=g)
                    self.assertFalse(self.lot(x, m), x)

    def test_ten_trang_nhac_mat_khau_thi_che_het(self):
        for m in self.GIONG_NHAN:
            with self.subTest(m):
                x = self.chu(self.tep(("Mật khẩu shop", {"A1": "TikTok", "B1": m, "A2": "Shopee", "B2": m})))
                self.assertFalse(self.lot(x, m), x)

    def test_trong_chinh_o_nhan(self):
        """Phần sau từ khóa ở chính ô đó, nhất là sau dấu hai chấm, có thể là mật khẩu."""
        for s, m in (("Password: shop12", "shop12"), ("Mật khẩu: shop", "shop"), ("Mật khẩu = app", "app"), ("mật khẩu: 12", "12"),
                     ("Password: email", "email")):
            with self.subTest(s):
                x = self.xem(["Kênh", s], ["Tên", "x"])
                self.assertFalse(self.lot(x, m), x)
        x = self.xem(["Shop", "Mật khẩu 1", "Mật khẩu (shop)", "Mật khẩu:"], ["A", "motmot", "haihai", "ba"])
        for s in ("Mật khẩu •••", "Mật khẩu (shop)", "Mật khẩu:"):
            self.assertIn(s, x)
        self.assertFalse(any(self.lot(x, m) for m in ("motmot", "haihai", "ba")), x)

    CAU = ["Mật khẩu đổi ngày 03/11"]

    def test_chu_so_xen_ke(self):
        """Mật khẩu máy sinh: chữ cái đơn xen chữ số, dù chữ nào cũng là đơn vị quen (k, m, x)."""
        for m in ("k7m2x9p4", "7k2m9x4p", "k2m9x", "k7m29484", "28x91746m", "k7-m2-x9-p4", "kg7ml2cm9"):
            with self.subTest(m):
                self.assertFalse(self.lot(self.xem(self.CAU, ["Shop", "Khác"], ["Gió Đồng", m]), m))
        for s in ("2026-12-22T10:00:00Z", "T10-T12/2026", "W51/2026", "1250k", "ROAS7D", "Top10KOC", "10h30m", "30x40x50cm", "1tr250", "T1-T6"):
            with self.subTest(s):
                self.assertIn(s, self.xem(["Shop", "Khác"], ["Gió Đồng", s]))
                self.assertEqual(s in self.xem(self.CAU, ["Shop", "Khác"], ["Gió Đồng", s]), s[-1] in "Z6", "trang có nhắc mật khẩu: chỉ ngày, kỳ được hiện")

    def test_ten_nguoi_trung_chu_chi_so(self):
        """Số từ 5 chữ số: chỉ giữ khi tên cột, đầu hàng đúng là tên của số; tên người, chức danh, địa danh trùng chữ thì che."""
        for ten in ("Huy", "Thu", "Hoàn", "Thu ngân", "Tổng đài", "KOC Lan", "Tiến", "Phi", "Gia Lai", "Tiền Giang", "Thu Hoàn", "Công ty", "Đơn vị A", "Chi nhánh 1", "Lương", "Giá trị"):
            with self.subTest(ten):
                self.assertNotIn("10203040", self.xem(self.CAU, ["Gió Đồng", "Khác"], [ten, 10203040], [ten, "10203040"]))
                self.assertNotIn("10203040", self.xem(self.CAU, ["Gió Đồng", ten], ["Shop A", 10203040]))
        for ten in ("Tổng doanh thu", "Doanh thu Miền Nam", "Tổng", "Cộng", "Tổng cộng", "Phí sàn", "Giá vốn", "Hoàn tiền", "Tiền hàng", "Lương thưởng", "GMV (RM)", "Chi phí quảng cáo", "Đơn hủy", "Tồn kho",
                    "Tổng thu", "%Ads", "Tháng 12", "Số tiền", "Thuế", "Tong doanh thu"):
            with self.subTest(ten):
                self.assertIn("10203040", self.xem(self.CAU, ["Gió Đồng", "Khác"], [ten, 10203040]))
                self.assertIn("10203040", self.xem(self.CAU, ["Gió Đồng", ten], ["Shop A", 10203040]))

    def test_so_chung_o_voi_chu(self):
        for s in ("hoa / 10203040", "Shopee: 10203040", "10203040 - TikTok", "Gió Đồng 10203040", "(10203040)", "Lan, 10203040.", "Thu ngân: 10203040"):
            with self.subTest(s):
                self.assertNotIn("10203040", self.xem(self.CAU, ["Shop", "Khác"], ["Gió Đồng", s]))
        for s in ("Doanh thu: 10203040", "10203040 VND", "RM 10203040", "10203040đ", "Tổng cộng 10203040 / Phí sàn 12500", "1.250.000", "10203040.50"):
            with self.subTest(s):
                x = self.xem(self.CAU, ["Shop", "Khác"], ["Gió Đồng", s])
                self.assertNotIn("10203040", x)
                self.assertNotIn(s, x)
        for s in ("10203040 VND", "RM 10203040", "1.250.000", "10203040.50", "12,5%"):
            with self.subTest(s, cot="GMV"):
                self.assertIn(s, self.xem(self.CAU, ["Shop", "GMV"], ["Gió Đồng", s]), "dưới tên của số thì hiện")
        for s in ("10203040.50 VND", "RM 1,250.00", "1.250.000đ", "$12.50"):
            with self.subTest(s):
                self.assertIn(s, self.xem(self.CAU, ["Shop", "Khác"], ["Gió Đồng", s]), "tiền có dấu ngăn thì hiện")

    def test_nhan_de_trong_khong_lam_mat_ten_cot(self):
        """"Mật khẩu:" để trống, cách 01 hàng tới bảng bán hàng: bảng còn đủ tên cột, ngày, số."""
        for nhan in (["Mật khẩu:"], ["Tên shop", "Mật khẩu"]):
            with self.subTest(nhan):
                x = self.xem(nhan, [None], ["Shop", "Ngày", "GMV"], ["Gió Đồng", "01/12/2026", 1250000])
                for s in ("Shop", "Ngày", "GMV", "01/12/2026", "1250000"):
                    self.assertIn(s, x)

    # ---- trang có nhắc mật khẩu: chỉ hiện theo danh sách; dòng còn lại che
    YEU = (("cột khác, có câu nhắc", lambda m: [["Mật khẩu đổi ngày 03/11"], ["Shop", "Tài khoản", "Khác"], ["Gió Đồng", "hoa", m]]),
           ("danh sách không tên cột", lambda m: [["Mật khẩu của công ty, danh sách"], ["Gió Đồng", m], ["Bến Xuân", m]]),
           ("nhãn nằm dưới", lambda m: [["Gió Đồng", m], ["Shop", "Mật khẩu"]]),
           ("chung ô", lambda m: [["Mật khẩu ghi ở cột khác"], ["Shop", "Thông tin"], ["Gió Đồng", f"tên: {m}"]]),
           ("trong câu", lambda m: [["Mật khẩu: tuần sau đổi"], ["Ghi chú"], [f"báo cáo doanh thu tháng này {m} gửi quản lý"]]))

    def test_ngoai_danh_sach_thi_che(self):
        for m in ("1020-3040", "10 203 040", "102.030", "1234", "01/01/1990", "01-01-90", "1990-01-01", "hoàngyến", "sanhô", "hoa/mai", "hoa mai", "hoa.mai", "thu1995", "max2024", "RM1250", "88a",
                  "T12@x", "zq,ma,sa", "Huy", "Quý 12", "năm 88", "12:88", "hoa_2024", "k7", "0123.456.789", "+84012345678", "１２３４５６", "mua hoa"):
            for ten, b in self.YEU:
                with self.subTest(ten, m=m):
                    x = self.xem(*b(m))
                    self.assertFalse(self.lot(x, m), x)
        for m in (1234, 10203040, 12.5):
            for ten, b in self.YEU[:3]:
                with self.subTest(ten, m=m):
                    self.assertFalse(self.lot(self.xem(*b(m)), str(m)))
        self.assertNotIn("10203040", self.xem(self.CAU, ["Khác", "Sinh"], [("10203040", "loi"), ("1990-01-01", "ngay")]))
        self.assertNotIn("1990", self.xem(self.CAU, ["Ngày", "Shop"], ["01/01/1990", "x"], [("1990-02-02", "ngay"), "x"]), "ngày sinh: cả ở cột ngày")

    def test_trong_danh_sach_thi_hien(self):
        for s in ("01/12/2026", "1/12", "12/2026", "2026-12-01", "Tháng 12", "T12/2026", "Tuần 51", "Q4/2026", "Số đơn hàng", "Doanh thu thuần", "Phí sàn / Đơn hủy", "Tổng cộng", "Shopee", "RM1,250.00",
                  "1.250.000₫", "Doanh thu tháng 12/2026", "Báo cáo bán hàng – TikTok", "10 sản phẩm", "Kỳ", "Hủy"):
            with self.subTest(s):
                self.assertIn(s, self.xem(self.CAU, [None], [s]))
        x = self.xem(self.CAU, ["BÁO CÁO BÁN HÀNG BẾN XUÂN THÁNG 12/2026"])
        self.assertIn("A=BÁO CÁO BÁN HÀNG [mã che 1] THÁNG 12/2026", x, "tiêu đề báo cáo còn kỳ, tên lạ thành bí danh")

    def test_dang_dau_ngan_cua_so_da_che(self):
        x = self.xem(self.CAU, ["Boost Z", "Khác"], ["1.250,50", "1020-3040"], ["2.350,75", "2020-3040"])
        self.assertIn("A: chữ-số ĐÃ CHE 0.000,00×2", x)
        self.assertIn("chữ-số ĐÃ CHE×2", x)
        self.assertNotIn("350,75", x)

    TIEU_DE = (["Ngày", "Gian hàng", "Mật khẩu", "GMV (RM)", "Số đơn", "Chi phí QC", "Boost Z"], ["Mật khẩu", "Ngày", "Kênh lạ", "GMV", "Đơn hủy"], ["Ngày", "SĐ", "DT", "QC", "Đ.hủy", "GT hủy", "Đ.hoàn", "Điểm"],
               ["TT", "Mã", "Họ và tên", "Bộ phận", "Công", "Lương cơ bản", "Phụ cấp", "Thưởng KPI", "BHXH", "Tạm ứng", "Thực lĩnh"], ["#", "Shop", "Quảng cáo (RM)", "GMV (RM)", "Đơn", "Hủy (đơn)", "Trả hàng (RM)"],
               ["Date", "Store", "Revenue", "Orders", "Ad boost"], ["Ngày", "GMV", "Số đơn", "Tiền tệ", "Mật khẩu shop", "Doanh thu\n(VND)"])

    def test_dem_tieu_de_mat(self):
        """Đếm tên cột bị che: 0 ở mọi hàng tiêu đề, cả khi trang có câu nhắc mật khẩu ở trên, ở dưới; ô dưới cột mật khẩu vẫn che. Chỉ tên lạ
        chung hàng với cột mật khẩu thành bí danh."""
        dem = 0
        for td in self.TIEU_DE:
            h = [["01/12/2026" if c.startswith(("Ngày", "Date")) else "hoamai" if "Mật khẩu" in c else 1250 + r for c in td] for r in range(6)]
            for ten, b in (("nguyên", [td, *h]), ("câu ở trên", [self.CAU, [None], td, *h]), ("câu ở dưới", [td, *h, [None], self.CAU])):
                with self.subTest(ten, td=td[:3]):
                    x = re.sub(r"\\n", "\n", self.xem(*b))
                    self.assertEqual([c for c in td if c not in x], [c for c in td if c in ("Boost Z", "Kênh lạ")], x)
                    self.assertNotIn("hoamai", x)
                    dem += len(td)
        self.assertEqual(dem, 3 * sum(map(len, self.TIEU_DE)))

    def test_nhan_trong_hang_tieu_de(self):
        """Hàng tiêu đề có nhãn mật khẩu, ở vị trí nào, ô dưới nhãn có chữ hay để trống: ô khác chỉ hiện khi cả ô là tên cột đã biết hoặc tên sàn."""
        so, quen = {"Ngày": "01/11/2026", "GMV": 412501, "Số đơn": 57}, ("Ngày", "GMV", "Số đơn")
        for nhan in ("Mật khẩu", "Mật khẩu:", "Mật khẩu file", "Password file", "MẬT KHẨU GIAN HÀNG", "Password", "Mật khẩu (đổi hằng tháng)", "Mật khẩu / tài khoản"):
            for m in ("hoamai", "ShopLan", "hoa mai", "GMV hoamai", "Shop Lan", "Mai", "Q7tr0ng", "10203040", "Tháng 88"):
                for cho in range(5):
                    for tren in (True, False):
                        td = list(quen)
                        td[cho:cho] = [nhan, None, m] if cho % 2 else [m, None, nhan] if tren else [nhan, m]   # mật khẩu bên phải, bên trái, cách 01 ô
                        for duoi in (None, "matkhau9x"):
                            with self.subTest(nhan, m=m, cho=cho, td=td, duoi=duoi):
                                x = self.xem(td, *[[so.get(c, duoi if c == nhan else None) for c in td] for _ in range(2)])
                                self.assertFalse(self.lot(x, m) or self.lot(x, "matkhau9x"), x)
                                if not re.search(r"\d", m):
                                    for c in (*quen, "412501"):
                                        self.assertIn(c, x)
        x = self.xem(["Ngày", "Shopee", "Mật khẩu", "TikTok", "GMV", "Kho", "Số đơn"], ["01/11/2026", 1, "hoamai", 2, 412501, "x", 57])
        for c in ("Shopee", "TikTok", "Kho", "412501"):
            self.assertIn(c, x)

    def test_khong_du_tieu_de_thi_che_ben_phai(self):
        """Hàng có nhãn mà không đủ điều kiện hàng tiêu đề: che mọi ô bên phải, kể cả tên sàn, tên cột."""
        for b in ([["Mật khẩu", "Shopee", "Tổng đơn"]], [["Shop", "Mật khẩu", "Shopee", "Tổng đơn"], ["Lan", "x", "y", "z"]], [["Mật khẩu file", "Shopee", "Tổng đơn"], ["a", "b", "c"]], [["Ngày", "Mật khẩu file", "Shopee"], ["01/11/2026", "a", "b"]]):
            with self.subTest(str(b)):
                x = self.xem(*b)
                self.assertFalse(self.lot(x, "Shopee") or self.lot(x, "Tổng đơn"), x)

    def test_nhan_mo_vung(self):
        """Ô bắt đầu bằng từ khóa, phần sau ngắn, không số, không dấu câu: là nhãn, che bên dưới và bên phải. Câu ghi chú thì không."""
        for s in ("Mật khẩu file", "Password file", "Mật khẩu (đổi hằng tháng)", "Mật khẩu shop (đổi ngày 03/11)", "Mật khẩu tệp tháng này", "Matkhau", "MẬT KHẨU  KÉT SẮT:", "Mật khẩu của chị kế toán"):
            with self.subTest(s):
                self.assertTrue(bannhin._nhan_mk(s)[1])
                x = self.xem([s, "Shopee"], ["Doanh thu"], [None], ["Shopee"])
                self.assertFalse(self.lot(x, "Shopee") or self.lot(x, "Doanh thu"), x)
        for s in ("Mật khẩu đổi ngày 03/11", "Mật khẩu shop, không gửi ai", "Mật khẩu đã đổi; hỏi kho", "Mật khẩu: hoamai", "Mật khẩu " + "các bên giữ riêng " * 3):
            with self.subTest(s):
                self.assertFalse(bannhin._nhan_mk(s)[1])
                self.assertIn("Doanh thu", self.xem([s], ["Doanh thu"]))

    def test_mat_khau_moi_o_quanh_nhan(self):
        """Mật khẩu ở mọi ô quanh nhãn (trên, dưới, trái, phải, chéo, cách 01 ô), nhãn ở mọi chỗ trong bảng bán hàng kể cả hàng tiêu đề: không ô nào lộ."""
        R = random.Random(23)
        for lan in range(1200):
            ten = R.sample(["Gian hàng", "GMV", "Số đơn", "Chi phí", "Doanh thu"], 4)
            b = [[None] * 9 for _ in range(9)]
            b[2][1:6] = ["Ngày", *ten]
            for r in range(3, 7):
                b[r][1:6] = [f"0{r}/11/2026", *("Gió Đồng" if c == "Gian hàng" else 1000 + 7 * r for c in ten)]
            m = R.choice(["hoamai", "ShopLan", "hoa mai", "Lan88", "sanho", "BienXanh"])
            r, c = R.randint(1, 7), R.randint(1, 7)
            b[r][c] = R.choice(["Mật khẩu", "Mật khẩu file", "mat khau", "Mật khẩu shop:", "Mật khẩu (đổi hằng tháng)", "PASSWORD"])
            dat = R.choice([(i, j) for i in range(r - 2, r + 3) for j in range(c - 2, c + 3) if (i, j) != (r, c) and 0 <= i < 9 and 0 <= j < 9 and (i in (r - 1, r, r + 1) or j in (c - 1, c, c + 1))])
            b[dat[0]][dat[1]] = m
            if dat[0] == 2 != r:
                continue   # hàng tiêu đề không có nhãn mật khẩu: tên lạ được hiện để AI đọc được bố cục
            x = self.xem(*b)
            self.assertFalse(self.lot(x, m), (lan, m, (r, c), dat, b[r], x))

    def test_cot_mk_marketing_o_trang_co_mat_khau(self):
        x = self.xem(["Mật khẩu:", "hoamai"], [None], ["Ngày", "Số đơn", "GMV", "MK"], ["01/12/2026", 12, 400.5, 77.25])
        self.assertIn("D=MK", x)
        self.assertNotIn("77.25", x)
        self.assertIn("D: chữ×1, số Excel×1", x)

    BANG = [["Ngày", "Gian hàng", "GMV", "Số đơn"], ["01/12/2026", "Gió Đồng", 1250001, 101], ["02/12/2026", "Gió Đồng", 1250002, 102]]

    def test_bang_so_lieu_nam_sat_duoi(self):
        """Không có hàng trống ở giữa: vùng mật khẩu hết ngay trước hàng tiêu đề đủ điều kiện."""
        for ten, tren in (("bảng tài khoản", [["Shop", "Mật khẩu"], ["A", "hoamai"], ["B", "sanho"]]), ("nhãn trống", [["Mật khẩu:"]]), ("nhãn, giá trị", [["Tài khoản:", "hoa"], ["Mật khẩu:", "hoamai"]])):
            with self.subTest(ten):
                x = self.xem(*tren, *self.BANG)
                for s in (*self.BANG[0], "01/12/2026", "02/12/2026", "1250001", "1250002"):
                    self.assertIn(s, x)
                self.assertFalse(any(self.lot(x, m) for m in ("hoamai", "sanho")), x)

    def test_thieu_01_dieu_thi_van_che(self):
        """Hàng tài khoản có thể giả dạng tiêu đề: thiếu bất kỳ điều nào thì vùng mật khẩu chưa hết."""
        d = ["01/12/2026", "Gió Đồng", 10203040, 101]
        for ten, b in (("chỉ 02 ô", [["Ngày", "GMV"], ["01/12/2026", 10203040]]), ("01 ô nhắc mật khẩu", [["Ngày", "Mật khẩu", "GMV", "Số đơn"], d]), ("01 tên lạ", [["Ngày", "hoamai", "GMV", "Số đơn"], d]),
                       ("không có cột ngày", [["Shop", "Kênh", "GMV", "Số đơn"], ["A", "B", 10203040, 101]]), ("01 tên của số", [["Ngày", "Gian hàng", "GMV", "Ghi chú"], ["01/12/2026", "Gió Đồng", 10203040, "x"]]),
                       ("hai tên trùng nhau", [["Ngày", "Gian hàng", "GMV", "GMV"], d]), ("ô ngày không phải ngày", [["Ngày", "Gian hàng", "GMV", "Số đơn"], ["hoa", "Gió Đồng", 10203040, 101]]),
                       ("ngày sinh", [["Ngày", "Gian hàng", "GMV", "Số đơn"], ["01/12/1990", "Gió Đồng", 10203040, 101]]), ("01 cột số không có số", [["Ngày", "Gian hàng", "GMV", "Số đơn"], ["01/12/2026", "Gió Đồng", 10203040, "hoa"]]),
                       ("hàng dưới trống", [["Ngày", "Gian hàng", "GMV", "Số đơn"], [None], ["01/12/2026", "Gió Đồng", 10203040, 101]])):
            for nhan in (["Mật khẩu", None, None, "Ghi chú"], ["Shop", "Mật khẩu"]):
                with self.subTest(ten, nhan=nhan):
                    b_ = [[c for c in h] for h in b]
                    x = self.xem([nhan[0], *["Mật khẩu"] * (len(b[0]) - 1)], *b_)
                    self.assertFalse(self.lot(x, "10203040") or self.lot(x, "hoamai"), x)

    def test_hang_tai_khoan_gia_dang_tieu_de(self):
        for b in ([["Mật khẩu", "hoa mai", "san ho"], ["Điện thoại", 123456789, 198765432]], [["Shop", "Gió Đồng", "Bến Xuân"], ["Mật khẩu", "hoa mai", "san ho"], ["Số đơn", 31, 32]],
                  [self.CAU, ["Shop", "hoa mai", "san ho"], ["Điện thoại", 123456789, 198765432]], [self.CAU, ["Hoàn tiền", "hoa mai", "Phí"], ["Huy", "san ho", "Thu"], [123456789, 31, 32]]):
            with self.subTest(str(b)[:50]):
                x = self.xem(*b)
                self.assertFalse(self.lot(x, "hoa mai") or self.lot(x, "san ho"), x)


class KiemBanNhin(Nen):
    def test_noi_ro_gop_tien_an_loi(self):
        b = {"A1": "Shop", "B1": "Ngày", "C1": "GMV", "A2": "Shop A"}
        b.update({f"B{r}": f"{r}/10" for r in range(2, 32)})
        b.update({f"C{r}": (r * 11, 1) for r in range(2, 32)})
        h = hang(b).replace('<row r="5">', '<row r="5" hidden="1">').replace('<c r="C9" s="1"><v>99</v></c>', '<c r="C9"><f>1+1</f></c>')
        x = self.chu(self.tep(("Tháng 10", h), kieu=kieu("&quot;RM&quot;0.00"), sau=['<mergeCells><mergeCell ref="A2:A31"/></mergeCells>']))
        self.assertIn('TRANG TÍNH "Tháng 10"', x)
        self.assertIn("A2:A31", x)
        self.assertIn("[MYR]", x)
        self.assertIn("Đang ẩn trong Excel: hàng 5\n", x)
        self.assertRegex(x, r"C: .*LỖI")

    def test_du_hang_dau_cuoi_va_hang_la(self):
        b = {}
        for r in range(1, 401):
            b.update({f"A{r}": f"{r % 28 + 1}/10/2026", f"B{r}": "Shop A", f"C{r}": r * 7 + 0.5})
        b["A200"] = "Tổng tuần 28"
        b["D333"] = "ghi chú lạ"
        x = self.chu(self.tep(("T", b)))
        for r in (1, 25, 200, 333, 393, 400):
            self.assertRegex(x, rf"(?m)^h{r}\| ")
        self.assertRegex(x, r"cùng dạng h\d+")
        self.assertLess(len(x), 9_000)

    def test_o_dai_nhieu_dong(self):
        x = self.chu(self.tep(("T", {"A1": "a" * 32_767, "B1": "dòng 1\ndòng 2\nh9| A=giả"})))
        self.assertLess(len(x), 1_500)
        self.assertIn("…", x)
        self.assertNotIn("\nh9| A=giả", x, "chữ trong ô không tạo được hàng giả")

    def test_tran_va_chia_theo_trang(self):
        nho = {f"{docchu.chu_cot(c)}{r}": f"{r}-{c} " + "chữ" * 8 for r in range(1, 26) for c in range(8)}
        kq = self.nhin(self.tep(*[(f"T{i}", nho) for i in range(1, 21)]), tran=20_000)
        self.assertGreater(len(kq["de"]), 1)
        self.assertEqual([s for d in kq["de"] for s in d["sheet"]], [f"T{i}" for i in range(1, 21)])
        self.assertTrue(all(len(d["chu"]) <= 20_000 for d in kq["de"]))
        self.assertEqual((kq["chua_doc"], kq["du"]), ([], True))

    def test_trang_qua_lon_neu_ten(self):
        rong = {f"{docchu.chu_cot(c)}1": f"Cột số {c}" for c in range(16_384)}
        kq = self.nhin(self.tep(("Rộng", rong), ("Nhỏ", {"A1": "GMV", "A2": 5})))
        self.assertEqual([d["sheet"] for d in kq["de"]], [["Nhỏ"]])
        self.assertEqual(kq["chua_doc"], [{"sheet": "Rộng", "lydo": "qua_dai", "hang": 1}])
        self.assertFalse(kq["du"])

    def test_cat_hang_thi_khong_du(self):
        h = "".join(f'<row r="{i}"><c r="A{i}"><v>{i}</v></c></row>' for i in range(1, 5_004))
        kq = self.nhin(self.tep(("T", h)))
        self.assertEqual(kq["chua_doc"], [{"sheet": "T", "lydo": "nhieu_hang", "hang": 3}])
        self.assertFalse(kq["du"])
        self.assertIn("còn 3 hàng chưa đọc", kq["de"][0]["chu"])

    def test_thu_nho_truoc_khi_bo(self):
        """Trang dài hơn trần ở mức đầy đủ thì gửi ít hàng mẫu hơn, vẫn đủ tiêu đề, hàng tổng, hàng cuối."""
        b = {f"{docchu.chu_cot(c)}{r}": f"{'Cột' if r == 1 else 'ô'} {c} " + "mô tả dài " * 5 for r in range(1, 60) for c in range(12)}
        day, gon = (len(self.nhin(self.tep(("T", b)), tran=n)["de"][0]["chu"]) for n in (60_000, 14_000))
        self.assertLess(gon, 14_000)
        self.assertLess(gon, day)

    def test_bang_ngang_300_cot(self):
        """31 ngày × 10 cột nằm ngang vẫn vừa 01 đề: các cột liền nhau cùng dạng gộp 01 dòng."""
        b = {f"{docchu.chu_cot(c)}{r}": (f"{c // 10 + 1}/10" if r == 1 else "Doanh thu" if r == 2 else r * c + 0.5) for r in range(1, 40) for c in range(1, 311)}
        kq = self.nhin(self.tep(("T", b | {f"A{r}": f"Shop {r}" for r in range(3, 40)})))
        self.assertEqual((kq["chua_doc"], len(kq["de"])), ([], 1))
        self.assertIn("KY=", kq["de"][0]["chu"])
        self.assertIn("B–KY: chữ", kq["de"][0]["chu"].replace("0/0, ", ""))

    def test_200_trang_va_trang_trong(self):
        kq = self.nhin(self.tep(*[(f"T{i}", {"A1": "GMV", "A2": i} if i % 2 else "") for i in range(1, 201)]))
        self.assertEqual(sum(len(d["sheet"]) for d in kq["de"]), 100)
        self.assertEqual((len(kq["trong"]), kq["chua_doc"]), (100, []))

    def test_csv_va_tep_khong_co_gi(self):
        p = self.d / "a.csv"
        p.write_text("Ngày;GMV\n1/10;5\n", encoding="utf-8")
        kq = bannhin.ban_nhin(docchu.doc_bang(p, day_du=True))
        self.assertIn("A=Ngày | B=GMV", kq["de"][0]["chu"])
        self.assertEqual(bannhin.ban_nhin({"loi": None, "sheet": []})["de"], [])

    def test_nhanh_voi_bang_rong(self):
        """5.000 hàng × 40 cột, cột nào cũng có nhãn mật khẩu lặp lại: thời gian tăng theo số ô, không theo bình phương."""
        h = {c: ("Mật khẩu" if c % 2 else "chữ", "chu", "x") for c in range(40)}
        s = {"ten": "T", "an": False, "hang": [(r, h) for r in range(1, 5_001)], "cat": None, "loi": None, "gop": [], "so_gop": 0, "tien": {},
             "hang_chua_doc": 0, "hang_an": [], "cot_an": []}
        d = time.perf_counter()
        bannhin.ban_nhin({"loi": None, "sheet": [s]})
        self.assertLess(time.perf_counter() - d, 6)
