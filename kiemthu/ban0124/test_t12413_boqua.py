"""Bài kiểm 0.12.4 T124-13 – nhóm sự việc bị bỏ qua sau 03 lần học hỏng (QĐ844, QĐ845, QĐ846; CDA phiếu 24 mục 6.37.22,
6.37.29): đếm từ nhật ký học (không giữ trong bộ nhớ), tệp mẻ hỏng ghi mã, 01 tin chuông / bộ não, Học lại = dòng T01 mới trỏ
mã cũ (dòng cũ giữ `boqua` – QĐ632), mẻ rà cùng luật 03 lần, chỉ Chủ. Lượt AI giả, 0 mạng, 0 CLI, dữ liệu tạm.
"""
import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.kn_node import CO_NODE, NODE
from kiemthu.ban0124.test_t12402_me_hoc import NenHoc
from kiemthu.ban0124 import test_t12403_me_ra as t03   # nạp mô-đun, không nạp lớp: tránh chạy lặp bài T124-03
from maychu.dulieu import ketnoi
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import hoc, trochuyen

H = {"X-IGM360": "1"}
HONG = "em không trả JSON được"
GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


class KiemBoquaHoc(NenHoc):
    def dong_t01(self, ma):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            cot = ("id", "loai", "bang_nguon", "dong_nguon_id", "khoa_chongtrung", "trangthai_xuly", "bonao")
            return [dict(zip(cot, r)) for r in cn.execute(
                f"SELECT {', '.join(cot)} FROM bn_suviec WHERE id = ? OR dong_nguon_id = ? ORDER BY luc, id", (ma, ma))]
        finally:
            cn.close()

    def tin(self):
        return [x for x in thongbao.danh_sach(None, self.dl)["ds"] if x["loai"] == "hoc_boqua"]

    def bo_qua_mot(self):
        ht = self.cuoc()
        _, b = self.luot(ht)
        s = self.sv("anh_thich", "tinnhan", b)
        self.tra = HONG
        kq = [hoc.me("chung", self.dl) for _ in range(hoc.LOI_TOIDA)]
        return s, kq

    # Đếm từ nhật ký học: 03 mẻ hỏng liên tiếp → bỏ qua; tệp mẻ ghi mã T01 (0 chữ tin); đếm không nằm trong bộ nhớ
    def test_dem_tu_nhatky(self):
        self.assertFalse(hasattr(hoc, "_LOI"))
        s, kq = self.bo_qua_mot()
        self.assertEqual([x["boqua"] for x in kq], [False, False, True])
        self.assertEqual(self.trangthai(s), "boqua")
        nk = hoc.doc_nhatky("chung", self.dl)
        self.assertEqual([d["ma_suviec"] for _, d in nk], [[s]] * 3)
        self.assertEqual([d["boqua_sau_3_lan"] for _, d in nk], [False, False, True])
        ds = hoc.ds_boqua("chung", self.dl)
        self.assertEqual([(g["tep"], g["me"], g["ly_do"], g["so"], g["lan"]) for g in ds],
                         [(nk[-1][0], "hoc", "json_hong", 1, 3)])

    # Mẻ hoãn vì hết hạn mức không tính, không cắt chuỗi; mẻ đạt / tập khác cắt chuỗi
    def test_hoan_khong_cat(self):
        ht = self.cuoc()
        _, b = self.luot(ht)
        s = self.sv("anh_thich", "tinnhan", b)
        het = {"loi": "x", "bo_qua": [{"lydo": "hết hạn mức 5 giờ"}]}
        kq = []
        for tra in (HONG, het, HONG, het, HONG):
            self.tra = tra
            kq.append(hoc.me("chung", self.dl)["kq"])
        self.assertEqual(kq, ["json_hong", "hoan", "json_hong", "hoan", "json_hong"])
        self.assertEqual(self.trangthai(s), "boqua")

    # 01 tin chuông / bộ não (CDA 6.37.29 (2)): Cần xem, icon brain, chữ T8-27 TẠM, số đếm 02 chữ số; Học lại → đóng
    def test_chuong(self):
        self.bo_qua_mot()
        t = self.tin()
        self.assertEqual(len(t), 1)
        x = t[0]
        self.assertEqual((x["muc"], x["icon"], x["noi"]), ("xem", "brain", "Bộ não"))
        self.assertEqual(x["chu"].replace(" ", " "), "01 nhóm sự việc bị bỏ qua sau 03 lần học hỏng")
        self.assertEqual(x["phu"], "Bộ não chung · AI chưa học được 01 sự việc")
        self.bo_qua_mot()                                              # nhóm thứ 2 → vẫn 01 tin, số cập nhật
        t = self.tin()
        self.assertEqual(len(t), 1)
        self.assertTrue(t[0]["chu"].startswith("02 nhóm"))
        hoc.hoc_lai("chung", None, "chu", self.dl)
        self.assertEqual(self.tin(), [])

    # CDA 6.37.55 (QA quan sát @ 9f49ade; QĐ844 "để người dùng biết", QĐ845 "báo CHUÔNG"): nhóm mới tới SAU khi đã đọc tin →
    # tin mới chưa đọc (dòng cũ đóng "nhom_moi"); học lại bớt nhóm → chỉ cập nhật số, không báo lại; 0 nhóm → đóng
    def test_chuong_nhom_moi(self):
        from maychu.hethong.caidat import thongso

        def dong_dong():
            cn = ketnoi.mo("Dulieu_Chinh", self.dl)
            try:
                return [r[0] for r in cn.execute("SELECT lydo_dong FROM canhbao WHERE khoa_chongtrung = 'hoc_boqua:chung'"
                                                 " AND trangthai = 'dadong' ORDER BY dong_luc")]
            finally:
                cn.close()
        thongbao.bao_hoc_boqua("chung", 2, 2, self.dl)
        a = self.tin()
        self.assertEqual([x["moi"] for x in a], [True])
        thongso.dat_moc_doc(thumuc=self.dl)
        self.assertEqual([x["moi"] for x in self.tin()], [False])
        thongbao.bao_hoc_boqua("chung", 3, 3, self.dl)                 # nhóm 03 tới sau khi đọc → tin mới
        b = self.tin()
        self.assertEqual([(x["moi"], x["chu"][:7]) for x in b], [(True, "03 nhóm")])
        self.assertNotEqual(b[0]["id"], a[0]["id"])
        self.assertEqual(dong_dong(), ["nhom_moi"])
        thongbao.bao_hoc_boqua("chung", 3, 4, self.dl)                 # cùng số nhóm → giữ tin
        self.assertEqual([x["id"] for x in self.tin()], [b[0]["id"]])
        thongso.dat_moc_doc(thumuc=self.dl)
        thongbao.bao_hoc_boqua("chung", 2, 2, self.dl)                 # học lại 01 nhóm → chỉ cập nhật số
        c = self.tin()
        self.assertEqual([(x["id"], x["moi"], x["chu"][:7]) for x in c], [(b[0]["id"], False, "02 nhóm")])
        thongbao.bao_hoc_boqua("chung", 0, 0, self.dl)                 # hết nhóm → đóng
        self.assertEqual(self.tin(), [])
        self.assertEqual(dong_dong(), ["nhom_moi", "hoc_lai"])

    # Học lại: dòng mới chép loai, trỏ mã cũ, khóa hoc_lai:<mã cũ>:<lần>; dòng cũ giữ boqua; gom đọc chữ của dòng cũ;
    # hỏng tiếp 03 lần → bỏ qua lần nữa; học lại lần 2 vẫn trỏ dòng gốc (01 bậc), lần = 2
    def test_hoc_lai(self):
        s, _ = self.bo_qua_mot()
        kq = hoc.hoc_lai("chung", None, "chu", self.dl)
        self.assertEqual(kq, {"n": 1, "nhom": 1})
        d = self.dong_t01(s)
        self.assertEqual([(x["trangthai_xuly"], x["bang_nguon"], x["loai"]) for x in d],
                         [("boqua", "tinnhan", "anh_thich"), ("moi", "bn_suviec", "anh_thich")])
        moi = d[1]
        self.assertEqual((moi["dong_nguon_id"], moi["khoa_chongtrung"]), (s, f"hoc_lai:{s}:1"))
        self.assertEqual(hoc.ds_boqua("chung", self.dl), [])
        g = hoc.gom("chung", self.dl)
        self.assertEqual(g["dung"], [moi["id"]])
        self.assertIn("không bán dưới giá vốn", "\n".join(g["phan"]))
        self.tra = HONG
        for _ in range(hoc.LOI_TOIDA):
            hoc.me("chung", self.dl)
        self.assertEqual(self.trangthai(moi["id"]), "boqua")
        hoc.hoc_lai("chung", None, "chu", self.dl)
        d = self.dong_t01(s)
        self.assertEqual(len(d), 3)
        self.assertEqual((d[2]["dong_nguon_id"], d[2]["khoa_chongtrung"]), (s, f"hoc_lai:{s}:2"))

    # Dòng học lại trỏ dòng cũ không còn hợp lệ (khác bộ não / chưa bỏ qua) → không đọc chữ, bỏ qua
    def test_tro_sai(self):
        ht = self.cuoc()
        _, b = self.luot(ht)
        s = self.sv("anh_thich", "tinnhan", b)                         # còn `moi`, chưa bỏ qua
        x = self.sv("anh_thich", "bn_suviec", s, khoa_chongtrung=f"hoc_lai:{s}:1")
        g = hoc.gom("chung", self.dl)
        self.assertIn(x, g["boqua"])
        self.assertNotIn(x, g["dung"])

    # Chỉ Chủ; tệp mẻ lạ / đã học lại → 409; mẻ đang chạy → 409 dang_hoc
    def test_quyen_va_sai(self):
        self.bo_qua_mot()
        with self.assertRaises(hoc.LoiHoc) as e:
            hoc.hoc_lai("chung", None, "nhanvien", self.dl)
        self.assertEqual((e.exception.http, e.exception.ma), (403, "chi_chu"))
        for tep in (["../x.md"], ["2026-01-01_000000_abcd.md"], [], "a"):
            with self.assertRaises(hoc.LoiHoc) as e:
                hoc.hoc_lai("chung", tep, "chu", self.dl)
            self.assertEqual(e.exception.ma, "khong_con", tep)
        k = hoc.khoa_bonao("chung")
        k.acquire()
        try:
            with self.assertRaises(hoc.LoiHoc) as e:
                hoc.hoc_lai("chung", None, "chu", self.dl)
            self.assertEqual(e.exception.ma, "dang_hoc")
        finally:
            k.release()
        tep = hoc.ds_boqua("chung", self.dl)[0]["tep"]
        self.assertEqual(hoc.hoc_lai("chung", [tep], "chu", self.dl)["n"], 1)
        with self.assertRaises(hoc.LoiHoc) as e:
            hoc.hoc_lai("chung", [tep], "chu", self.dl)
        self.assertEqual(e.exception.ma, "khong_con")

    # Đường gọi thật: GET danh sách (không lộ mã), POST học lại; nhân viên 403; bộ não sai 404
    def test_api(self):
        self.bo_qua_mot()
        c = self.khach("chu")
        r = c.get("/api/bonao/chung/hoc/boqua")
        self.assertEqual(r.status_code, 200)
        j = r.json()
        self.assertEqual((j["so_nhom"], j["so"]), (1, 1))
        self.assertEqual(set(j["nhom"][0]), {"tep", "me", "ngay", "ly_do", "so", "lan"})
        k = self.khach("nhanvien")
        self.assertEqual(k.get("/api/bonao/chung/hoc/boqua").status_code, 403)
        self.assertEqual(k.post("/api/bonao/chung/hoc/hoclai", json={}, headers=H).status_code, 403)
        c = self.khach("chu")
        self.assertEqual(c.get("/api/bonao/..%2Fx/hoc/boqua").status_code, 404)
        r = c.post("/api/bonao/chung/hoc/hoclai", json={"tep": ["khong-co.md"]}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"ma": "khong_con"}))
        r = c.post("/api/bonao/chung/hoc/hoclai", json={}, headers=H)
        self.assertEqual((r.status_code, r.json()), (200, {"n": 1, "nhom": 1}))
        self.assertEqual(c.get("/api/bonao/chung/hoc/boqua").json()["so_nhom"], 0)
        # gửi tin kèm hoc_boqua: chỉ đường nền; nhân viên 403; nhóm đã học lại 409 – trước mọi ghi
        than = {"noidung": "Nhờ AI xem", "hoc_boqua": {"bonao": "chung", "tep": ["2026-01-01_000000_abcd.md"]}}
        self.assertEqual(c.post("/api/trochuyen", json=than, headers=H).status_code, 400)
        r = c.post("/api/trochuyen", json={**than, "nen": True}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"ma": "khong_con"}))
        k = self.khach("nhanvien")                                     # phiên đăng nhập mới nhất là phiên dùng
        r = k.post("/api/trochuyen", json={**than, "nen": True}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (403, {"ma": "chi_chu"}))

    # Nhờ AI (CDA 6.37.29 (3)): khối ẩn có lý do, ngày, số; chữ lượt chỉ từ cuộc của chính người gửi; khung thẻ + câu dặn
    def test_khoi_nho_ai(self):
        self.bo_qua_mot()
        nh = hoc.ds_boqua("chung", self.dl)
        k = hoc.khoi_nho_ai("chung", nh, self.ng, "Bộ não chung", self.dl, ma_khung="0123456789abcdef")
        self.assertIn(f"Nhóm 01: 01 sự việc · ngày {nh[0]['ngay']} · lý do: AI trả lời không đúng mẫu", k)
        self.assertIn("không bán dưới giá vốn", k)
        self.assertLess(k.index(hoc.CHU_NHO["dan"]), k.index('<nhom_bo_qua ma="0123456789abcdef">'))
        self.assertTrue(k.endswith('</nhom_bo_qua ma="0123456789abcdef">'))
        k2 = hoc.khoi_nho_ai("chung", nh, "nguoi-khac", None, self.dl)
        self.assertNotIn("không bán dưới giá vốn", k2)
        self.assertIn(hoc.CHU_NHO["khac"].format(n="01"), k2)

    # Kiểm trường: chỉ Chủ; sai mẫu / bộ não khác bộ não cuộc → 400; nhóm đã học lại → 409
    def test_kiem_nho_ai(self):
        self.bo_qua_mot()
        tep = hoc.ds_boqua("chung", self.dl)[0]["tep"]
        dung = {"bonao": "chung", "tep": [tep]}
        self.assertEqual(len(hoc.kiem_nho_ai(dung, "chu", None, self.dl)), 1)
        ca = [(dung, "nhanvien", None, "chi_chu"), ({"bonao": "chung"}, "chu", None, "hoc_boqua_sai"),
              ({"bonao": "chung", "tep": ["../a.md"]}, "chu", None, "hoc_boqua_sai"),
              ({"bonao": "pj-khac", "tep": [tep]}, "chu", None, "hoc_boqua_sai"),
              (dung, "chu", self.cuoc(loai="chatbot"), "hoc_boqua_sai"),
              ({"bonao": "chung", "tep": ["2026-01-01_000000_abcd.md"]}, "chu", None, "khong_con")]
        for gt, vt, ht, ma in ca:
            with self.assertRaises(hoc.LoiHoc) as e:
                hoc.kiem_nho_ai(gt, vt, ht, self.dl)
            self.assertEqual(e.exception.ma, ma, (gt, vt))

    # Đường gửi tin thật: khối vào khung bộ não của lượt (congai.goi nhận), tin hỏi lưu đúng chữ người dùng gõ
    def test_bat_luot_kem(self):
        self.bo_qua_mot()
        tep = hoc.ds_boqua("chung", self.dl)[0]["tep"]
        xong, goc = threading.Event(), trochuyen._chay_luot

        def boc(*a, **k):
            try:
                goc(*a, **k)
            finally:
                xong.set()
        self.goi.clear()
        self.tra = "Dạ, em xem rồi."
        with mock.patch.object(trochuyen, "_chay_luot", side_effect=boc):
            kq = trochuyen.bat_luot(None, self.ng, "Nhờ AI xem nguyên nhân", self.dl, nghe=False,
                                    hoc_boqua={"bonao": "chung", "tep": [tep]}, vaitro="chu")
            self.assertTrue(xong.wait(60))
        self.assertEqual(kq["hoi"]["noidung"], "Nhờ AI xem nguyên nhân")
        kw = self.goi[-1][1]
        self.assertIn("<nhom_bo_qua ma=", kw.get("bonao") or "")
        self.assertNotIn("nhom_bo_qua", self.goi[-1][0])
        with self.assertRaises(hoc.LoiHoc):
            trochuyen.bat_luot(None, self.ng, "x", self.dl, nghe=False, hoc_boqua={"bonao": "chung", "tep": [tep]},
                               vaitro="nhanvien")


class KiemBoquaRa(t03.KiemT12403):
    """Mẻ rà: JSON hỏng 03 lần cùng tập dòng → không hỏi lại tới khi Học lại (CPO GIAO-0124 (b); CDA 6.37.29)."""
    # không chạy lặp bài T124-03
    (test_doi_nguon, test_giu, test_sua_va_het, test_sua_giu_nhan_luongui,
     test_sua_bi_chan_khong_dem, test_khoa_khong_cho_ra, test_chuoi_ba_ban, test_ban_cuoi_da_go,
     test_trich_bia, test_json_hong_het_han_muc, test_khoa_ceo_trong) = (None,) * 11

    def test_me_ra_bo_qua(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        self.thay(a, "Doanh thu thang hai")
        self.tra = {"chu": "không phải JSON"}
        kq = [hoc.me_ra("chung", self.dl) for _ in range(hoc.LOI_TOIDA)]
        self.assertEqual([x["kq"] for x in kq], ["json_hong"] * 3)
        ds = hoc.ds_boqua("chung", self.dl)
        self.assertEqual([(g["me"], g["ma"], g["ly_do"]) for g in ds], [("ra", [m], "json_hong")])
        self.assertEqual(hoc.gom_ra("chung", self.dl)["hoi"], [])
        self.assertEqual(hoc.me_ra("chung", self.dl)["kq"], "trong")    # 0 lượt AI cho dòng bị bỏ qua
        self.assertEqual(len(self.cau), 3)
        self.assertEqual(self.cho_ra(), {m})                           # dòng giữ nguyên, còn chờ rà
        self.assertEqual(hoc.hoc_lai("chung", None, "chu", self.dl), {"n": 1, "nhom": 1})
        self.assertEqual([x["ma"] for x in hoc.gom_ra("chung", self.dl)["hoi"]], [m])


class KiemChuongKhongVeLai(unittest.TestCase):
    """Quan sát QA T124-06 (M8 390): mở chuông → demSo(true) vẽ lại cả danh sách đang mở; vẽ lại chen giữa nhấn / nhả làm mất
    cú bấm tin "nhóm sự việc bị bỏ qua". CPO duyệt phòng ngừa (sửa lỗi, không đổi điều người dùng thấy): chữ không đổi → không vẽ lại.
    Chạy mã thật veChuong bằng node, hàm phụ thay bằng hàm rỗng; 0 mạng, 0 trình duyệt."""

    @classmethod
    def setUpClass(cls):
        cls.app = (GD / "app.js").read_text(encoding="utf-8")

    def test_hop_dong(self):
        self.assertIn("  if (h === D.tbVe && e.firstChild) return;\n  e.innerHTML = h; D.tbVe = h;\n}\n", self.app)
        self.assertIn("  const h = '<div class=\"tha-dau tl-dau\"><b>' + CHU_BA.thongBao", self.app)

    @unittest.skipUnless(CO_NODE, "máy không có node")
    def test_ve_lai_khi_doi(self):
        a = self.app
        ham = a[a.index("function veChuong(d) {"):a.index("// Tự cập nhật số mỗi 60 giây")]
        js = (
            "let SO_VE = 0; let RUOT = '';\n"
            "const e = {get innerHTML() { return RUOT; }, set innerHTML(v) { SO_VE++; RUOT = v; }, get firstChild() { return RUOT ? {} : null; }};\n"
            "const $ = q => q === '#tha-chuong' ? e : null; const D = {}; const canKeu = () => false, amBat = () => false, keuChuong = () => {},"
            " veBa = () => {}; const icoMau = () => '', ICON = {}, cum = x => x, hai = n => String(n), esc = x => String(x),"
            " dongTb = x => '<button data-di=\"bonao\">' + x.chu + '</button>';\n"
            "const CHU_BA = {thongBao: 'TB', moLai: 'M', tamTat: 'T', docHet: 'D', daiTat: 'DT', canXl: 'C', rong: 'R', coGiMoi: 'G', hienDoc: n => n};\n"
            + ham +
            "const tin = c => ({thongbao: [{id: 'a', chu: c, moi: true, muc: 'vang'}], so_moi: 1});\n"
            "const a = []; veChuong(tin('x')); a.push(SO_VE); veChuong(tin('x')); a.push(SO_VE); veChuong(tin('y')); a.push(SO_VE);"
            " RUOT = ''; veChuong(tin('y')); a.push(SO_VE); console.log(JSON.stringify(a));\n")
        with tempfile.TemporaryDirectory() as tm:
            f = Path(tm) / "chuong.js"
            f.write_text(js, encoding="utf-8")
            r = subprocess.run([NODE, str(f)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        # vẽ lần đầu; cùng chữ → không vẽ; chữ đổi → vẽ; ruột bị xóa → vẽ lại
        self.assertEqual(json.loads(r.stdout), [1, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
