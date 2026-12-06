"""Bài kiểm 0.11.0 T10-07 – menu linh vật, phần máy chủ (QĐ428, QĐ454, QĐ546 (9), QĐ692; CDA PTD-23 mục 81, 84 (5),
90.1 M1–M17, 94.1 H1–H9, 94.2 G1–G17; hợp đồng 02 đầu Dauvao_Cum10_CTO mục 2.2; CPO HC-C10-14, HC-C10-12 A).

Đường: GET /api/linhvat/menu → {"menu": {"trangthai", "rev", "muc"}} · POST /api/linhvat/menu {"muc", "rev_goc"} →
{"menu", "doi"}; lỗi {"detail": {"ma", "o"?, "menu"?}}: 409 lech_rev · 400 sai_loai | thieu_truong | qua_nhieu | qua_lon |
trung · 403 chi_chu. P01 `menu_linhvat` chỉ đổi qua đường riêng; F04 01 dòng / lần lưu có đổi.
"""
import json
import os
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, khoitao, maso
from maychu.hethong import capnhat
from maychu.hethong.caidat import menu_linhvat as ml
from maychu.hethong.caidat import thongso

H = {"X-IGM360": "1"}
GOC = Path(__file__).resolve().parents[2]
MA_LOI = {"lech_rev", "sai_loai", "thieu_truong", "qua_nhieu", "qua_lon", "trung"}


class NenMenu(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name)
        self.enterContext(mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"}))
        khoitao.tao_het(self.dl)
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))
        self.ng = maso.tao()

    def api(self, vaitro="chu", dang_nhap=True):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        if dang_nhap:
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
                "nguoidung_id": self.ng, "phien_id": "p1", "het_luc": "2026-12-29T10:00:00+07:00", "vaitro": vaitro}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        return TestClient(khoidong.app)

    def gui(self, than, vaitro="chu"):
        b = than if isinstance(than, bytes) else json.dumps(than, ensure_ascii=False).encode("utf-8")
        return self.api(vaitro).post("/api/linhvat/menu", content=b, headers={**H, "Content-Type": "application/json"})

    def doc(self):
        return self.api().get("/api/linhvat/menu").json()["menu"]

    def dong_p01(self):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return cn.execute("SELECT giatri FROM thongso WHERE ten = 'menu_linhvat' ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def f04(self):
        cn = ketnoi.mo("Nhatky", self.dl)
        try:
            return cn.execute("SELECT lenhcon, thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'linhvat' AND lenhcon = 'luu_menu'"
                              " ORDER BY rowid").fetchall()
        finally:
            cn.close()

    def dat_tho(self, gt):   # ghi thẳng 01 giá trị P01 (giả lập giá trị hỏng / bản cũ)
        thongso.ghi_doc_sua("menu_linhvat", lambda _c: gt, self.ng, "bài kiểm", self.dl)

    def loi(self, r, ma, ma_http=400, o=None):
        self.assertEqual(r.status_code, ma_http, r.text)
        d = r.json()["detail"]
        self.assertEqual(d["ma"], ma, d)
        self.assertNotIn("loi", d)                                       # G14: mã không nằm ở `loi` (M15)
        if o is not None:
            self.assertEqual(d.get("o"), o, d)
        return d


class KiemP01Rieng(NenMenu):
    def test_g1_p01_rieng(self):   # M1
        self.assertIn("menu_linhvat", thongso.AN_O_THONGSO)
        self.assertIn("menu_linhvat", thongso.CHI_DUONG_RIENG)
        self.assertIsNone(thongso.THEO_TEN["menu_linhvat"][5])
        self.assertIn("loi", thongso.dat("menu_linhvat", "{}", "2030-01-01", nguoi=self.ng, thumuc=self.dl))
        r = self.api().post("/api/thongso/menu_linhvat", json={"giatri": "{}", "hieuluc_tu": "2030-01-01"}, headers=H)
        self.assertGreaterEqual(r.status_code, 400)
        self.assertNotIn("menu_linhvat", str(self.api().get("/api/thongso").json()))
        self.assertEqual(self.dong_p01(), [])
        with self.assertRaises(ValueError):
            thongso.ghi_doc_sua("goiy_cautiep_khong_co", lambda c: "1", self.ng, "x", self.dl)

    def test_g7_mac_dinh(self):   # M8, H2: QĐ428 05 mục; khai 01 chỗ, qua được hàm kiểm
        self.assertEqual(ml.kiem_menu(list(ml.MAC_DINH), 0, []), [dict(m) for m in ml.MAC_DINH])
        self.assertEqual([(m["loai"], m["ma"]) for m in ml.MAC_DINH],
                         [("man", "08"), ("hanhdong", "thong_bao"), ("man", "13"), ("hanhdong", "caidat_linhvat"),
                          ("hanhdong", "tat_linhvat")])
        self.assertEqual(self.doc(), {"trangthai": "macdinh", "rev": 0, "muc": [dict(m) for m in ml.MAC_DINH]})

    def test_man_co_khop_index(self):   # MAN_CO = các màn id="pNN" có trong giao diện (trừ 01, 02 đăng nhập)
        s = (GOC / "maychu/web/giaodien/index.html").read_text(encoding="utf-8")
        self.assertEqual(sorted(ml.MAN_CO), sorted(set(re.findall(r'id="p([0-9]{2})"', s)) - {"01", "02"}))
        for ma in ml.HANHDONG_CO:
            self.assertRegex(ma, r"\A[a-z0-9_]{1,32}\Z")

    def test_can_dang_nhap_dau_va_chi_chu(self):   # CPO HC-C10-12 A: lưu chỉ Chủ (403 trước khi đọc thân); đọc mọi vai trò
        c = self.api(dang_nhap=False)
        self.assertEqual(c.get("/api/linhvat/menu").status_code, 401)
        self.assertEqual(c.post("/api/linhvat/menu", json={"muc": [], "rev_goc": 0}).status_code, 403)
        for vt in ("nhanvien", "quanly", "", None):
            r = self.gui({"muc": [], "rev_goc": 0}, vaitro=vt)
            self.assertEqual(r.status_code, 403, (vt, r.text))
            self.assertEqual(r.json()["detail"], {"ma": "chi_chu"})
            r = self.gui(b"x" * (ml.TOIDA_THAN + 10), vaitro=vt)                     # kiểm vai trò trước thân
            self.assertEqual(r.status_code, 403, (vt, r.text))
            self.assertEqual(self.api(vt).get("/api/linhvat/menu").json()["menu"]["trangthai"], "macdinh")
        self.assertEqual(self.dong_p01(), [])
        self.assertEqual(self.f04(), [])


class KiemLuu(NenMenu):
    def test_04_loai_va_vong_doi(self):
        muc = [{"loai": "man", "ma": "08"}, {"loai": "hanhdong", "ma": "tc_moi"},
               {"loai": "cauhoi", "nhan": "Lô lỗi hôm qua", "chu": "Hôm qua có lô nạp nào bị lỗi?\nLỗi gì, cách sửa?"},
               {"loai": "cauhoi", "nhan": "Gửi ngay", "chu": "Tóm tắt hôm nay", "cach": "gui"},
               {"loai": "loitat", "nhan": "Chờ duyệt quá hạn", "man": "05", "boloc": {"trangthai": "qua_han", "so": 3}},
               {"loai": "loitat", "nhan": "Mô hình", "man": "13"}]
        r = self.gui({"muc": muc, "rev_goc": 0})
        self.assertEqual(r.status_code, 200, r.text)
        mong = [dict(m) for m in muc]
        mong[2]["cach"] = "dien"                                                       # vắng → lưu tường minh "dien"
        self.assertEqual(r.json(), {"menu": {"trangthai": "rieng", "rev": 1, "muc": mong}, "doi": True})
        self.assertEqual(self.doc(), {"trangthai": "rieng", "rev": 1, "muc": mong})
        gt = self.dong_p01()[-1][0]
        self.assertEqual(json.loads(gt), {"phienban": 1, "rev": 1, "muc": mong})
        self.assertEqual(gt, json.dumps({"phienban": 1, "rev": 1, "muc": mong}, ensure_ascii=False, separators=(",", ":")))
        self.assertEqual(self.f04(), [("luu_menu", "lưu menu linh vật (6 mục)")])
        r = self.gui({"muc": [], "rev_goc": 1})                                       # M12: menu rỗng hợp lệ
        self.assertEqual(r.json(), {"menu": {"trangthai": "rieng", "rev": 2, "muc": []}, "doi": True})
        self.assertEqual(self.doc(), {"trangthai": "rieng", "rev": 2, "muc": []})

    def test_g3a_lech_rev_tuan_tu(self):   # M4 (a): 409 kèm đúng menu đang lưu (cùng dạng GET – G15)
        a = self.gui({"muc": [{"loai": "man", "ma": "08"}], "rev_goc": 0})
        self.assertEqual(a.status_code, 200)
        b = self.gui({"muc": [{"loai": "man", "ma": "13"}], "rev_goc": 0})
        d = self.loi(b, "lech_rev", 409)
        self.assertEqual(d["menu"], self.doc())
        self.assertEqual(d["menu"], {"trangthai": "rieng", "rev": 1, "muc": [{"loai": "man", "ma": "08"}]})
        self.assertEqual(len(self.dong_p01()), 1)
        d = self.loi(self.gui({"muc": [{"loai": "man", "ma": "08"}], "rev_goc": 0}), "lech_rev", 409)   # y nguyên mà rev cũ vẫn 409
        self.assertEqual(set(d), {"ma", "menu"})

    def test_g3b_hai_luong_that(self):   # M4 (b): chặn giữa "đọc rev" và "ghi" – đúng 01 thành công, 01 lệch rev, 0 lỗi khóa
        a_doc, b_bat = threading.Event(), threading.Event()
        that = ml._menu_tu_p01
        dem = {"n": 0}

        def cham(gt):
            kq = that(gt)
            dem["n"] += 1
            if dem["n"] == 1:                                         # luồng đầu: đã đọc rev trong giao dịch → dừng
                a_doc.set()
                b_bat.wait(1.5)
            return kq
        ketqua, loi = [], []

        def chay(ma):
            try:
                ketqua.append(ml.luu([{"loai": "man", "ma": ma}], 0, self.ng, self.dl)["menu"]["rev"])
            except ml.LoiMenu as e:
                ketqua.append(e.ma)
            except Exception as e:   # noqa: BLE001
                loi.append(repr(e))

        with mock.patch.object(ml, "_menu_tu_p01", side_effect=cham):
            ta = threading.Thread(target=chay, args=("08",))
            ta.start()
            self.assertTrue(a_doc.wait(10))
            tb = threading.Thread(target=lambda: (b_bat.set(), chay("13")))
            tb.start()
            ta.join(15)
            tb.join(15)
        self.assertEqual(loi, [])
        self.assertEqual(sorted(map(str, ketqua)), ["1", "lech_rev"])
        self.assertEqual(len(self.dong_p01()), 1)

    def test_g4_rev_goc_so_nguyen_that(self):   # M5, H6
        self.dat_tho(json.dumps({"phienban": 1, "rev": 1, "muc": []}))
        for than in ({"muc": [], "rev_goc": True}, {"muc": [], "rev_goc": "1"}, {"muc": [], "rev_goc": 1.0},
                     {"muc": [], "rev_goc": -1}, {"muc": []}, {"rev_goc": 1}, {"muc": [], "rev_goc": None},
                     {"muc": [], "rev_goc": 1, "them": 1}, {"muc": {}, "rev_goc": 1}, [], "x"):
            d = self.loi(self.gui(than), "sai_loai")
            self.assertNotIn("o", d)
        for b in (b"{", b"\xff\xfe", b"", b"null", b'{"muc": [], "rev_goc": 1e0}'):
            self.loi(self.gui(b), "sai_loai")
        self.assertEqual(len(self.dong_p01()), 1)
        self.assertEqual(self.gui({"muc": [], "rev_goc": 1}).status_code, 200)

    def test_g5_luu_y_nguyen(self):   # M6, H4: so danh sách mục đã chuẩn hóa – 0 dòng P01, 0 dòng F04
        muc = [{"loai": "cauhoi", "nhan": "A", "chu": "b"}]
        self.assertEqual(self.gui({"muc": muc, "rev_goc": 0}).json()["doi"], True)
        r = self.gui({"muc": muc, "rev_goc": 1})                                     # gửi không `cach` lần 2: vẫn y nguyên
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"menu": {"trangthai": "rieng", "rev": 1,
                                             "muc": [{"loai": "cauhoi", "nhan": "A", "chu": "b", "cach": "dien"}]}, "doi": False})
        r = self.gui({"muc": [{**muc[0], "cach": "dien"}], "rev_goc": 1})
        self.assertEqual(r.json()["doi"], False)
        self.assertEqual(len(self.dong_p01()), 1)
        self.assertEqual(len(self.f04()), 1)
        r = self.gui({"muc": [dict(m) for m in ml.MAC_DINH], "rev_goc": 1})          # về đúng mặc định khi đang "rieng": ghi
        self.assertEqual(r.json()["menu"]["rev"], 2)

    def test_macdinh_gui_dung_mac_dinh(self):   # H4: chưa lưu mà gửi đúng MAC_DINH → giữ "macdinh", 0 dòng
        r = self.gui({"muc": [dict(m) for m in ml.MAC_DINH], "rev_goc": 0})
        self.assertEqual(r.json(), {"menu": {"trangthai": "macdinh", "rev": 0, "muc": [dict(m) for m in ml.MAC_DINH]},
                                    "doi": False})
        self.assertEqual(self.dong_p01(), [])
        self.assertEqual(self.f04(), [])

    def test_g6_p01_hong(self):   # M7, H3: 07+ giá trị hỏng → GET 200 "hong" + mặc định; POST rev GET trả → 200 "rieng"
        hong = ["không phải JSON", "[1, 2]", json.dumps({"phienban": 2, "rev": 4, "muc": []}),
                json.dumps({"phienban": 1, "rev": True, "muc": []}), json.dumps({"phienban": 1, "rev": -3, "muc": []}),
                json.dumps({"phienban": 1, "rev": "4", "muc": []}), json.dumps({"phienban": 1, "rev": 4, "muc": {}}),
                json.dumps({"phienban": 1, "rev": 4, "muc": [{"loai": "man", "ma": "8"}]}),
                '{"phienban":1,"rev":4,"muc":[{"loai":"loitat","nhan":"a","man":"05","boloc":{"a":NaN}}]}',
                json.dumps({"phienban": True, "rev": 4, "muc": []}), json.dumps({"phienban": 1, "rev": 4, "muc": [], "x": 1}),
                "[" * 5000]
        for i, gt in enumerate(hong):
            self.dat_tho(gt)
            m = self.doc()
            self.assertEqual(m["trangthai"], "hong", gt[:60])
            self.assertEqual(m["muc"], [dict(x) for x in ml.MAC_DINH])
            self.assertEqual(m["rev"], 4 if '"rev":4' in gt.replace(" ", "") else 0, gt[:60])
            r = self.gui({"muc": [{"loai": "man", "ma": "08"}], "rev_goc": m["rev"]})
            self.assertEqual(r.status_code, 200, (gt[:60], r.text))
            self.assertEqual(r.json()["menu"]["trangthai"], "rieng")
            self.assertEqual(self.doc()["trangthai"], "rieng")

    def test_g8_khuon_tung_muc(self):   # M9, H8; hợp đồng 2.2
        dung = {"loai": "cauhoi", "nhan": "a", "chu": "b"}
        sai = [
            ({"loai": "lienket", "ma": "x"}, "sai_loai"), ({"loai": "man", "ma": "08\n"}, "sai_loai"),
            ({"loai": "man", "ma": 8}, "sai_loai"), ({"loai": "man", "ma": "8"}, "sai_loai"),
            ({"loai": "man", "ma": "08", "x": 1}, "sai_loai"), ({"loai": "man"}, "thieu_truong"),
            ({"loai": "hanhdong", "ma": "Tc_moi"}, "sai_loai"), ({"loai": "hanhdong", "ma": "a" * 33}, "sai_loai"),
            ({"loai": "hanhdong", "ma": "tc_moi\n"}, "sai_loai"), ({"ma": "08"}, "sai_loai"), ("man", "sai_loai"),
            ({"loai": "cauhoi", "nhan": "a"}, "thieu_truong"), ({**dung, "cach": "khac"}, "sai_loai"),
            ({**dung, "cach": ["dien"]}, "sai_loai"), ({**dung, "chu": "x" * 2001}, "sai_loai"),
            ({**dung, "nhan": "ệ" * 41}, "sai_loai"), ({**dung, "nhan": "a\nb"}, "sai_loai"), ({**dung, "nhan": ""}, "sai_loai"),
            ({**dung, "nhan": "   "}, "sai_loai"), ({**dung, "nhan": 5}, "sai_loai"), ({**dung, "chu": "a\x00b"}, "sai_loai"),
            ({**dung, "chu": None}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "url": "http://x"}, "sai_loai"),   # chữ thử không tên miền (CDA 107 N1, quét 683)
            ({"loai": "loitat", "nhan": "a", "man": "05", "duong": "/p05"}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"u": "http://x"}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"u": "javascript:alert(1)"}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {f"k{i}": "v" for i in range(9)}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"k": "v" * 65}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"k": True}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"k": None}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"k": 1.5}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"k": {"a": 1}}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": {"K": "v"}}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "05", "boloc": []}, "sai_loai"),
            ({"loai": "loitat", "nhan": "a", "man": "5"}, "sai_loai"), ({"loai": "loitat", "nhan": "a"}, "thieu_truong"),
        ]
        for m, ma in sai:
            self.loi(self.gui({"muc": [{"loai": "man", "ma": "08"}, m], "rev_goc": 0}), ma, o=1)
        dat = [{**dung, "nhan": "ệ" * 40, "chu": "ệ\n\t" * 666}, {"loai": "loitat", "nhan": "b", "man": "05",
               "boloc": {f"k{i}": ("v" * 64 if i % 2 else i) for i in range(8)}}]
        self.assertEqual(self.gui({"muc": dat, "rev_goc": 0}).status_code, 200)
        self.assertEqual(len(self.dong_p01()), 1)

    def test_ma_moi_phai_da_biet(self):   # CPO HC-C10-14 (QĐ428 "mục thêm được chỉ là màn đã có"; pet_menu.py 101)
        for m in ({"loai": "man", "ma": "99"}, {"loai": "hanhdong", "ma": "chua_co"}, {"loai": "loitat", "nhan": "a", "man": "01"}):
            self.loi(self.gui({"muc": [m], "rev_goc": 0}), "sai_loai", o=0)
        self.assertEqual(self.dong_p01(), [])
        self.dat_tho(json.dumps({"phienban": 1, "rev": 3, "muc": [{"loai": "hanhdong", "ma": "ban_cu_bo"}, {"loai": "man", "ma": "98"}]}))
        self.assertEqual(self.doc()["trangthai"], "rieng")                           # mã cũ không còn biết vẫn đọc được
        r = self.gui({"muc": [{"loai": "man", "ma": "98"}, {"loai": "hanhdong", "ma": "ban_cu_bo"}, {"loai": "man", "ma": "08"}], "rev_goc": 3})
        self.assertEqual(r.status_code, 200, r.text)                                 # mã đã lưu thì giữ, sắp lại được
        self.loi(self.gui({"muc": [{"loai": "man", "ma": "97"}], "rev_goc": 4}), "sai_loai", o=0)

    def test_g9_so_khong_huu_han_va_chuoi_hong(self):   # M10, H9
        cs = ['{"muc":[{"loai":"loitat","nhan":"a","man":"05","boloc":{"a":NaN}}],"rev_goc":0}',
              '{"muc":[{"loai":"loitat","nhan":"a","man":"05","boloc":{"a":Infinity}}],"rev_goc":0}',
              '{"muc":[{"loai":"loitat","nhan":"a","man":"05","boloc":{"a":-Infinity}}],"rev_goc":0}',
              '{"muc":[{"loai":"loitat","nhan":"a","man":"05","boloc":{"a":1e400}}],"rev_goc":0}',
              '{"muc":[],"rev_goc":1e400}',
              '{"muc":[{"loai":"cauhoi","nhan":"a\\ud800","chu":"b"}],"rev_goc":0}',
              '{"muc":[{"loai":"cauhoi","nhan":"a","chu":"b\\udfff"}],"rev_goc":0}',
              '{"muc":[{"loai":"loitat","nhan":"a","man":"05","boloc":{"a":"\\ud800"}}],"rev_goc":0}']
        for s in cs:
            r = self.gui(s.encode("utf-8"))
            self.loi(r, "sai_loai")
        self.assertEqual(self.dong_p01(), [])
        with self.assertRaises(ml.LoiMenu):
            ml.doc_than(b'{"muc":[],"rev_goc":0,"x":1e400}')
        for t in ("1e400", "-1e400"):
            with self.assertRaises(ml.LoiMenu):
                ml._so_thuc(t)                                                       # M10: số không hữu hạn
        with self.assertRaises(ValueError):
            ml._chuoi_luu(1, [{"x": float("nan")}])                                  # ghi bằng allow_nan=False

    def test_g10_tran_than_tho(self):   # M11, H5: thân 1 MB → 400 qua_lon trước khi phân tích, 0 dòng
        with mock.patch.object(ml.json, "loads", side_effect=AssertionError("không được phân tích thân quá trần")):
            r = self.gui(b'{"muc":[' + b" " * (1024 * 1024) + b'],"rev_goc":0}')
        self.loi(r, "qua_lon")
        self.assertEqual(self.dong_p01(), [])
        from maychu.web import api
        import inspect
        nguon = inspect.getsource(api.linhvat_luu_menu)
        self.assertIn("request.stream()", nguon)
        self.assertNotIn("request.json()", nguon)
        self.assertNotIn("request.body()", nguon)

    def test_g10b_dung_doc_khi_qua_tran(self):   # M11 (CDA 107 N2): đếm byte máy chủ THẬT đã đọc ≤ TOIDA_THAN + 01 khối
        # TestClient gom cả thân trước khi gửi nên gọi thẳng ứng dụng ASGI, phát thân 1 MB thành khối 16 KB, đếm khối đã lấy
        import asyncio
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {
            "nguoidung_id": self.ng, "phien_id": "p1", "het_luc": "2026-12-29T10:00:00+07:00", "vaitro": "chu"}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        KHOI, TONG = 16 * 1024, 1024 * 1024
        da_doc, kq = [0], {}

        async def nhan():
            if da_doc[0] >= TONG:
                return {"type": "http.disconnect"}
            da_doc[0] += KHOI
            return {"type": "http.request", "body": b" " * KHOI, "more_body": da_doc[0] < TONG}

        async def gui(m):
            if m["type"] == "http.response.start":
                kq["ma"] = m["status"]
            elif m["type"] == "http.response.body":
                kq["than"] = kq.get("than", b"") + m.get("body", b"")

        pham_vi = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
                   "path": "/api/linhvat/menu", "raw_path": b"/api/linhvat/menu", "root_path": "", "query_string": b"",
                   "headers": [(b"host", b"testserver"), (b"content-type", b"application/json"), (b"x-igm360", b"1")],
                   "client": ("testclient", 50000), "server": ("testserver", 80)}
        asyncio.run(khoidong.app(pham_vi, nhan, gui))
        self.assertEqual(kq.get("ma"), 400, kq)
        self.assertEqual(json.loads(kq["than"])["detail"]["ma"], "qua_lon")
        self.assertLessEqual(da_doc[0], ml.TOIDA_THAN + KHOI)                     # dừng ngay khi vượt trần, không đọc hết 1 MB
        self.assertLess(da_doc[0], TONG)
        self.assertEqual(self.dong_p01(), [])

    def test_g11_tran_noi_dung(self):   # M2, M12: đo trên chuỗi lưu ensure_ascii=False mã UTF-8
        muc = [{"loai": "cauhoi", "nhan": f"Câu {i:02d}", "chu": f"{i:02d}" + "ệ" * 1998, "cach": "dien"} for i in range(30)]
        self.assertEqual(self.gui({"muc": muc, "rev_goc": 0}).status_code, 200)     # 30 × 2.000 ký tự có dấu (≈ 180 KB)
        self.loi(self.gui({"muc": muc + [{"loai": "man", "ma": "08"}], "rev_goc": 1}), "qua_nhieu")
        # dựng đúng trần: 30 câu chữ "a" (1 byte), rồi đổi dần "a" → "😀" (+03 byte), phần lẻ "a" → "é" (+01 byte)
        lon = [{"loai": "cauhoi", "nhan": f"C{i:02d}", "chu": f"{i:02d}" + "a" * 1998, "cach": "dien"} for i in range(30)]
        thieu = ml.TOIDA_BYTE - len(ml._chuoi_luu(2, lon).encode("utf-8"))
        for m in lon:
            n = min(1998, thieu // 3)
            m["chu"] = m["chu"][:2] + "😀" * n + "a" * (1998 - n)
            thieu -= 3 * n
        lon[-1]["chu"] = lon[-1]["chu"][:-thieu] + "é" * thieu if thieu else lon[-1]["chu"]
        self.assertEqual(len(ml._chuoi_luu(2, lon).encode("utf-8")), ml.TOIDA_BYTE)
        self.assertEqual(self.gui({"muc": lon, "rev_goc": 1}).status_code, 200)     # đúng trần: lưu được
        lon[1]["nhan"] = lon[1]["nhan"] + "x"                                        # vượt 01 byte
        self.loi(self.gui({"muc": lon, "rev_goc": 2}), "qua_lon")
        self.assertEqual(len(self.dong_p01()), 2)

    def test_g12_trung(self):   # M13, H7; CPO HC-C10-14: o = chỉ số mục trùng thứ 02, đếm từ 0
        ca = [
            [{"loai": "man", "ma": "08"}, {"loai": "man", "ma": "08"}],
            [{"loai": "hanhdong", "ma": "tc_moi"}, {"loai": "hanhdong", "ma": "tc_moi"}],
            [{"loai": "cauhoi", "nhan": "Lô lỗi", "chu": "a"}, {"loai": "cauhoi", "nhan": " lô LỖI ", "chu": "b"}],
            [{"loai": "cauhoi", "nhan": "A", "chu": "cùng nội dung"}, {"loai": "cauhoi", "nhan": "B", "chu": "cùng nội dung"}],
            [{"loai": "loitat", "nhan": "Chờ", "man": "03"}, {"loai": "loitat", "nhan": " CHỜ ", "man": "05"}],   # cùng loại cùng nhãn
            [{"loai": "loitat", "nhan": "A", "man": "05", "boloc": {"x": 1, "y": "2"}},
             {"loai": "loitat", "nhan": "B", "man": "05", "boloc": {"y": "2", "x": 1}}],
        ]
        for ds in ca:
            self.loi(self.gui({"muc": [{"loai": "man", "ma": "13"}] + ds, "rev_goc": 0}), "trung", o=2)
        khac = [{"loai": "man", "ma": "05"}, {"loai": "loitat", "nhan": "Chờ quá hạn", "man": "05", "boloc": {"x": 1}},
                {"loai": "loitat", "nhan": "Chờ hôm nay", "man": "05", "boloc": {"x": 2}}]
        self.assertEqual(self.gui({"muc": khac, "rev_goc": 0}).status_code, 200)
        # khác loại cùng nhãn → 02 mục khác nhau, không chặn (CPO O3 22:31, QĐ723 điểm 7; QĐ428 + mã gốc 44–50; CDA 107 N3)
        hai = [{"loai": "cauhoi", "nhan": "Chờ", "chu": "a"}, {"loai": "loitat", "nhan": "chờ", "man": "05"}]
        r = self.gui({"muc": hai, "rev_goc": 1})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual([m["loai"] for m in r.json()["menu"]["muc"]], ["cauhoi", "loitat"])

    def test_g13_f04(self):   # M14: 01 dòng / lần đổi, không chứa nội dung; aibam.kiem
        bimat = "Doanh thu SKU bí mật"
        self.gui({"muc": [{"loai": "cauhoi", "nhan": "Nhãn riêng", "chu": bimat},
                          {"loai": "loitat", "nhan": "Lọc riêng", "man": "05", "boloc": {"sku": "SKU-BI-MAT"}}], "rev_goc": 0})
        ds = self.f04()
        self.assertEqual(ds, [("luu_menu", "lưu menu linh vật (2 mục)")])
        for x in (bimat, "Nhãn riêng", "SKU-BI-MAT", "Lọc riêng"):
            self.assertNotIn(x, str(ds))
        with self.assertRaises(ValueError) as c:
            ml.luu([], 1, "khong-phai-ma", self.dl)       # đúng rev: lỗi phải đến từ aibam.kiem
        self.assertNotIsInstance(c.exception, ml.LoiMenu)
        self.assertEqual(len(self.dong_p01()), 1)

    def test_g14_ma_loi_khoa_ma(self):   # M15: mọi ca lỗi trả {"ma"} thuộc tập đã khai, không có "loi"
        ca = [({"muc": [], "rev_goc": 5}, "lech_rev", 409), ({"muc": [{"loai": "x"}], "rev_goc": 0}, "sai_loai", 400),
              ({"muc": [{"loai": "man"}], "rev_goc": 0}, "thieu_truong", 400),
              ({"muc": [{"loai": "man", "ma": "08"}] * 31, "rev_goc": 0}, "qua_nhieu", 400),
              ({"muc": [{"loai": "man", "ma": "08"}] * 2, "rev_goc": 0}, "trung", 400)]
        for than, ma, http in ca:
            self.assertIn(ma, MA_LOI)
            self.loi(self.gui(than), ma, http)
        self.loi(self.gui(b"x" * (ml.TOIDA_THAN + 1)), "qua_lon")

    def test_g16_khong_dung_phan_khac(self):   # G16: P01 khác không đổi; ảnh riêng T10-05 giữ đường cũ
        self.gui({"muc": [], "rev_goc": 0})
        self.assertEqual(thongso.doc_mot("linhvat_anh", "", self.dl) or "", "")
        self.assertEqual(thongso.doc_mot("goiy_cautiep", "0", self.dl), "0")
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            ten = [r[0] for r in cn.execute("SELECT DISTINCT ten FROM thongso WHERE nguoi_dat = ?", (self.ng,))]
        finally:
            cn.close()
        self.assertEqual(ten, ["menu_linhvat"])

    def test_ma_nguon_va_chu_cam(self):   # ghi nguồn bên thứ ba; tên mã gốc không vào maychu (AGENTS.md gốc kho)
        s = (GOC / "maychu/hethong/caidat/menu_linhvat.py").read_text(encoding="utf-8")
        self.assertIn("Phần lấy từ mã nguồn bên thứ ba (commit 40774792", s)
        self.assertIn("MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md", s)
        self.assertNotIn(".match(", s)                                               # mẫu dùng .fullmatch (CDA M9: "08\n")
        self.assertIn("mau.fullmatch(x)", s)


if __name__ == "__main__":
    unittest.main()
