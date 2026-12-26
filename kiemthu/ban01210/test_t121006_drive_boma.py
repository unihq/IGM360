"""0.12.10 T1210-06 lỗi 1 và 17: Bộ mã chung không ra mã thì có câu báo và nút quay lại (QĐ1094); kết nối Google Drive chưa được thì lý do nằm lại
trên thẻ tới khi kết nối được, địa chỉ Google không nhận thì báo trước khi bấm (QĐ1090). Google giả, 0 mạng."""
import json
import re
import unittest
from unittest import mock

import httpx

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.khung_p7 import NenP7
from kiemthu.ban0111.test_sua1013_hep import chay as chay_app
from kiemthu.ban0126.test_t12602_giaodien import _node
from kiemthu.ban0127.test_t12700_nhom import _dong, _ham
from maychu.ketnoi import drive

H = {"X-IGM360": "1"}
UD = {"client_id": "123456789-abcdwxyz.apps.googleusercontent.com", "client_secret": "-".join(("mau", "giatri", "thu"))}
V5 = {"phien": "Phiên kết nối đã hết hạn. Bấm Kết nối lại.", "tu_choi_ma": "Google chưa cấp quyền. Bấm Kết nối lại.",
      "sai_quyen": "Google cấp chưa đúng quyền. Bấm Kết nối lại, cho phép IGM360 lưu tệp.",
      "dai_han": "Google chưa cấp quyền dài hạn. Vào tài khoản Google gỡ IGM360, rồi bấm Kết nối lại.",
      "nguoi": "chưa cấp quyền cho IGM360 trên Google. Bấm Kết nối lại.", "khac": "Chưa kết nối được Google Drive. Bấm Kết nối lại."}


class KiemLyDoDrive(NenP7):
    def setUp(self):
        super().setUp()
        drive._TRANGTHAI.clear()
        self.addCleanup(drive._TRANGTHAI.clear)
        self.addCleanup(drive._MA_TRUYCAP.clear)
        self.c = self.khach("chu")
        self.assertEqual(self.c.post("/api/ketnoi/drive/ungdung", json=UD, headers=H).status_code, 200)

    def ma(self):
        url = self.c.post("/api/ketnoi/drive/batdau", headers=H).json()["url"]
        return httpx.URL(url).params["state"]

    def ve(self, tra, ma=None, **them):
        """Google chuyển về; `tra` = câu trả lời giả của Google (hoặc lỗi) khi đổi mã."""
        def gia(req):
            if isinstance(tra, Exception):
                raise tra
            return httpx.Response(tra)
        that = httpx.Client
        with mock.patch.object(drive, "_client", lambda c: that(transport=httpx.MockTransport(gia))):
            return self.c.get("/api/ketnoi/drive/vetrang", params={"code": "x", "state": ma or self.ma(), **them})

    def the(self):
        return self.c.get("/api/nguon").json()["drive"]

    def test_06_ly_do_nam_lai_tren_the(self):
        q = {"scope": drive.PHAMVI, "access_token": "a", "expires_in": 3600}
        for ten, lam in (("phien", lambda: self.ve(200, ma="ma-la")), ("tu_choi_ma", lambda: self.ve(400)),
                         ("sai_quyen", lambda: self.ve_json({**q, "scope": "openid"})),
                         ("dai_han", lambda: self.ve_json(q)), ("nguoi", lambda: self.ve(200, error="access_denied")),
                         ("khac", lambda: self.ve(httpx.ConnectError("mất mạng"))), ("khac", lambda: self.ve(200, error="server_error"))):
            with self.subTest(ten):
                r = lam()
                self.assertEqual(r.status_code, 200)
                self.assertIn("/#nguon-loi", r.text)
                self.assertIn(V5[ten], r.text)
                for _ in range(2):   # tải lại trang vẫn còn
                    d = self.the()
                    self.assertTrue(d["loi"].endswith(V5[ten]), d["loi"])
                    self.assertNotEqual(d["trangthai"], "dung")
                self.assertNotIn("{", d["loi"])
                self.assertNotRegex(d["loi"], r"\b[45]\d\d\b")

    def ve_json(self, kq):
        that = httpx.Client
        with mock.patch.object(drive, "_client", lambda c: that(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=kq)))):
            return self.c.get("/api/ketnoi/drive/vetrang", params={"code": "x", "state": self.ma()})

    def test_ket_noi_duoc_thi_het_cau(self):
        self.ve(400)
        r = self.ve_json({"scope": drive.PHAMVI, "access_token": "a", "refresh_token": "b", "expires_in": 3600})
        self.assertNotIn("nguon-loi", r.text)
        d = self.the()
        self.assertEqual((d["trangthai"], d["phien"], d["loi"]), ("dung", "dang_noi", None))

    def test_dang_noi_tot_thi_link_cu_khong_lam_hong_the(self):
        """Mở lại đường chuyển về đã dùng (hoặc ai đó gọi bừa) khi Drive đang nối tốt: thẻ giữ nguyên."""
        self.ve_json({"scope": drive.PHAMVI, "access_token": "a", "refresh_token": "b", "expires_in": 3600})
        self.ve(200, ma="ma-la")
        self.ve(200, ma="ma-la", error="access_denied")
        d = self.the()
        self.assertEqual((d["trangthai"], d["loi"]), ("dung", None))


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemThe(unittest.TestCase):
    def the(self, diachi, drv, chu=True, bat=True):
        n = {"la_chu": chu, "drive_bat": bat, "duong_ve": "x", "drive": drv}
        js = kn_node.doc("app.js")
        khoi = js[js.index("const CHU_NG = {"):js.index("async function nutNguon(")]
        return chay_app("globalThis.ICON = globalThis.ICON || {}; const O = {innerHTML: ''}; globalThis.document = {querySelector: s => s === '#nguon-drive' ? O : null}; globalThis.$ = s => document.querySelector(s);"
                        "Object.assign(globalThis, {nbsp: s => String(s).replace(/ /g, '&nbsp;'), xh: s => String(s).replace('{Gọi}', 'Bạn'), ngay: String, gio: String}); globalThis.location = new URL(" + json.dumps(diachi) + "); globalThis.D = {nguon: " + json.dumps(n) + "};" + khoi +
                        "veNguon(); console.log(JSON.stringify(O.innerHTML.replace(/<svg[^]*?<\\/svg>/g, '').replace(/&nbsp;|\\u00a0/g, ' ')));")

    def test_ly_do_va_nut(self):
        h = self.the("https://igm.vidu.vn/", {"trangthai": "ngung", "loi": V5["phien"]})
        self.assertIn(V5["phien"], h)
        self.assertRegex(h, r"data-ng-noi>[^<]*Kết nối lại</button>")   # câu dặn "Bấm Kết nối lại" thì nút phải đúng tên đó
        self.assertIn("ng-ma-ud", h)
        h = self.the("https://igm.vidu.vn/", {"trangthai": None, "loi": None})
        self.assertRegex(h, r"data-ng-noi>[^<]*Kết nối</button>")
        self.assertNotIn("Google cần", h)
        self.assertNotIn(V5["phien"], self.the("https://igm.vidu.vn/", {"trangthai": "ngung", "loi": V5["phien"]}, chu=False))   # chỉ Chủ bấm được nên chỉ Chủ thấy

    def test_bao_truoc_dia_chi(self):
        so, http = "Đang mở bằng địa chỉ dạng số. Google cần tên miền có https.", "Địa chỉ đang mở chưa có https. Google cần địa chỉ có https."
        for diachi, dung in (("http://" + ".".join(("10", "0", "0", "8")) + ":8360/", so), ("https://" + ".".join(("10", "0", "0", "8")) + "/", so), ("http://[fd00::1]/", so),
                             ("http://igm.vidu.vn/", http), ("https://igm.vidu.vn/", None), ("http://localhost:8360/", None),
                             ("http://" + ".".join(("127", "0", "0", "1")) + ":8360/", None), ("http://[::1]:8360/", None)):
            with self.subTest(diachi):
                h = self.the(diachi, {"trangthai": None, "loi": None})
                self.assertEqual((so in h, http in h), (dung == so, dung == http))
                self.assertNotIn("Google cần", self.the(diachi, {"trangthai": None}, chu=False))


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemKhongRaMa(unittest.TestCase):
    def rong(self, **o):
        m = ("const esc = s => String(s), cum = esc, bmcI = n => '[' + n + ']';\nconst BMC = " + json.dumps(o, ensure_ascii=False) + ";\n"
             + _dong("const bmcNb = ") + "\n" + _dong("const bmcChu = ") + "\n" + _dong("const CHU_BMC_RONG = ") + "\n" + _ham("bmcKhongRa") + "console.log(JSON.stringify(bmcKhongRa()));")
        h = json.loads(_node(m)).replace("\u00a0", " ")
        return re.search(r"\[([\w-]+)\]", h).group(1), re.search(r'<div class="t16 b7">(.*?)</div>', h).group(1), re.search(r"<button[^>]*(data-bmc-[\w-]+)[^>]*>\[([\w-]+)\](.*?)</button>", h).groups()

    def test_cau_va_nut(self):
        xoa, tim, xem = ("data-bmc-xoatim", "x", "Xóa ô tìm"), ("data-bmc-tatca", "list", "Tìm trong tất cả"), ("data-bmc-tatca", "list", "Xem tất cả")
        for o, dung in (
                ({"dm": "sku", "loc": "tat", "tim": " 00099 "}, ("search", "Không có mã nào khớp “00099”.", xoa)),
                ({"dm": "barcode", "loc": "dung", "tim": "00099"}, ("search", "Không có mã nào khớp “00099”.", xoa)),   # danh mục không có bộ lọc
                ({"dm": "giavon_tam", "loc": "dung", "tim": "00099"}, ("search", "Không có mã nào khớp “00099”.", xoa)),
                ({"dm": "mangoai", "loc": "dung", "locGhep": "tat", "tim": "TT-1"}, ("search", "Không có mã nào khớp “TT-1”.", xoa)),
                ({"dm": "sku", "loc": "dung", "tim": "00005"}, ("search", "Không có mã đang dùng nào khớp “00005”.", tim)),
                ({"dm": "kho", "loc": "ngung", "tim": "00005"}, ("search", "Không có mã ngừng dùng nào khớp “00005”.", tim)),
                ({"dm": "mangoai", "loc": "dung", "locGhep": "chuaghep", "tim": "TT-1001"}, ("search", "Không có mã chưa ghép nào khớp “TT-1001”.", tim)),
                ({"dm": "sku", "loc": "ngung", "tim": ""}, ("ban", "Không có mã nào ngừng dùng.", xem)),
                ({"dm": "sku", "loc": "dung", "tim": " "}, ("circle-check", "Không có mã nào đang dùng.", xem)),
                ({"dm": "mangoai", "loc": "dung", "locGhep": "chuaghep", "tim": ""}, ("link-2", "Không còn mã ngoài nào chưa ghép.", xem))):
            with self.subTest(o):
                self.assertEqual(self.rong(**o), dung)

    def test_noi_vao_man(self):
        js = kn_node.doc("app.js")
        ve = js[js.index("function veBmc() {"):js.index("function bmcDsNhom(") if js.index("function bmcDsNhom(") > js.index("function veBmc() {") else None]
        self.assertIn("phan.length ? the1 ? the : bang : bmcKhongRa()", ve)
        self.assertIn("if ('bmcXoatim' in d)", js)
        self.assertIn("if ('bmcTatca' in d)", js)


if __name__ == "__main__":
    unittest.main()
