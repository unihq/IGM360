"""Bài kiểm 0.12.8 T128-02 – Cổng nạp, phần máy chủ: nhận mọi loại tệp, Hồ thô, lô nạp (QĐ812, QĐ813, QĐ887, QĐ897; phiếu tác động
D2–D4, D9, D10, S1, S5, S6, S8, K1–K4, 15d.2). Drive giả, 0 mạng, 0 CLI; đường gọi thật qua TestClient; số giả, tên giả."""
import contextlib
import hashlib
import io
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from kiemthu.ban0110.khung_p7 import NenP7
from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from kiemthu.ban0128.test_t12801_bang import KIEU, xlsx
from kiemthu.ban0128.test_t12802_loaitep import pdf_khoa
from maychu.dulieu import ketnoi, khoitao, kho, muigio
from maychu.hethong import capnhat, congnap
from maychu.ketnoi import drive

H = {"X-IGM360": "1"}
KHOA_LO = {"lonap_id", "ten_hienthi", "co_byte", "trangthai", "nhom", "dinhdang", "loai_byte", "tao_luc", "nguoi", "trangthai_day", "doc"}


class DriveGia:
    def __init__(self):
        self.tep, self.goi, self.loi, self.cho = {}, [], 0, None

    def day(self, tep, ten, tm, thumuc=None, client=None):
        if self.cho:
            self.cho.wait(20)
        self.goi.append((ten, tm))
        if self.loi:
            self.loi -= 1
            raise OSError("mạng giả lỗi")
        ma = f"drive-gia-{len(self.goi):03d}"
        self.tep[ma] = Path(tep).read_bytes()
        return ma

    def tai(self, ma, ghi, thumuc=None, client=None):
        if ma not in self.tep:
            raise FileNotFoundError
        ghi(self.tep[ma])


class NenNap(NenP7):
    def setUp(self):
        super().setUp()
        self.gia = DriveGia()
        self.enterContext(mock.patch("maychu.hethong.caidat.thongso.drive_bat", return_value=True))
        self.noi = self.enterContext(mock.patch.object(drive, "dang_noi", return_value=True))
        self.enterContext(mock.patch.object(drive, "day_tep_kho", side_effect=lambda *a, **k: self.gia.day(*a, **k)))
        self.enterContext(mock.patch.object(drive, "tai_tep", side_effect=lambda *a, **k: self.gia.tai(*a, **k)))
        self.enterContext(mock.patch.object(kho, "_o_trong", return_value=50 * kho.GB))
        self.enterContext(mock.patch.object(capnhat, "dang_cho", return_value=False))   # cờ còn sót của bài khác
        self.addCleanup(congnap.cho_nen, 30)
        self.c = self.khach("chu")

    def nap(self, ten, than: bytes, c=None, cho=True):
        r = (c or self.c).post("/api/congnap/tep", content=than, headers={**H, "x-ten-tep": quote(ten)})
        if cho:
            congnap.cho_nen(30)
        return r

    def lo(self, trang=None):
        return self.c.get("/api/congnap/lo" + (f"?trang={trang}" if trang else "")).json()

    def sql(self, ten, cau, *ts):
        cn = ketnoi.mo(ten, self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def b02(self):
        return self.sql("Hotho", "SELECT id, lonap_id, ten_file, dinhdang, noi_luu, drive_file_id, trangthai_day, dungluong_byte FROM filegoc ORDER BY rowid")

    def b01(self):
        return self.sql("Dulieu_Chinh", "SELECT id, loai_dulieu, nguon, khuon_id, nguoi_nap, trangthai, khoa_chongtrung FROM lonap ORDER BY rowid")

    def tep_tam(self):
        p = self.dl / kho.THUMUC_TAM
        return [x.name for x in p.iterdir()] if p.is_dir() else []

    def xlsx(self, hang, **k) -> bytes:
        return xlsx(self.dl / "thu.xlsx", [("Đơn", hang), ("Trống", "")], **k).read_bytes()


class KiemNhan(NenNap):
    def test_nhan_moi_loai(self):
        ca = [("x.pdf", b"MZ\0\1 gia", "exe", "c"), ("a.xlsx", self.xlsx('<row r="1"><c r="A1" t="inlineStr"><is><t>Mật khẩu</t></is></c></row>'), "xlsx", "a"),
              ("khoa.pdf", pdf_khoa("mk"), "pdfkhoa", "c"), ("../../a<b>.pdf", pdf_mau(["Trang mot"]), "pdf", "b"), ("khongduoi", b"", None, "c"),
              ("anh.png", b"\x89PNG\r\n\x1a\n", "png", "b"), ("so.csv", "Mã,Số\n1,2\n".encode(), "csv", "a")]
        for ten, than, loai, nhom in ca:
            with self.subTest(ten):
                r = self.nap(ten, than)
                self.assertEqual(r.status_code, 200, r.text)
                kq = r.json()
                self.assertEqual({k: kq[k] for k in ("trung", "trangthai", "nhom", "trangthai_day")},
                                 {"trung": False, "trangthai": "moi", "nhom": nhom, "trangthai_day": "cho_day"})
                lo, b01, b02 = self.lo()["ds"][0], self.b01()[-1], self.b02()[-1]
                self.assertEqual(set(lo), KHOA_LO)
                self.assertEqual(lo["doc"], {"trangthai": "chua_doc", "ly_do": None, "so_cau": 0})
                self.assertEqual((lo["lonap_id"], lo["nhom"], lo["dinhdang"], lo["co_byte"], lo["trangthai_day"]), (kq["lonap_id"], nhom, loai, len(than), "da_day"))
                self.assertEqual(b01, (kq["lonap_id"], None, "file", None, "anh", "moi", hashlib.sha256(than).hexdigest()))
                self.assertEqual(b02[1:5] + b02[6:], (kq["lonap_id"], ten.split("/")[-1], loai, "drive", "da_day", len(than)))
                self.assertEqual(self.gia.tep[b02[5]], than, "bản gốc nguyên byte")
        self.assertEqual(self.lo()["tong"], len(ca))
        self.assertEqual(self.tep_tam(), [])
        self.assertEqual({tm for _, tm in self.gia.goi}, {congnap.THUMUC_DRIVE})
        so = self.sql("Hotho", "SELECT count(*) FROM banghigoc")[0][0]
        self.assertEqual(so, 0, "0.12.8 chưa ghi B03")
        chu = " ".join(str(x) for x in self.f04("congnap"))
        for ten, *_ in ca:
            self.assertNotIn(ten, chu, "S8: F04 không ghi tên tệp")
        self.assertEqual(sum(1 for x in self.f04("congnap") if x[1] == "nap"), len(ca))

    def test_trung_tra_lo_cu(self):
        a = self.nap("a.txt", b"mot").json()
        b = self.nap("ten khac.txt", b"mot").json()
        self.assertEqual((b["lonap_id"], b["trung"], b["trangthai_day"]), (a["lonap_id"], True, "da_day"))
        self.assertEqual((len(self.b01()), len(self.b02()), len(self.gia.goi), self.tep_tam()), (1, 1, 1, []))

    def test_hai_luong_cung_luc(self):
        self.gia.cho = threading.Event()
        kq = []
        ds = [threading.Thread(target=lambda: kq.append(self.nap("a.txt", b"hai luong", cho=False).json())) for _ in range(4)]
        for t in ds:
            t.start()
        for t in ds:
            t.join(15)
        self.gia.cho.set()
        congnap.cho_nen(30)
        self.assertEqual((len(kq), len({x["lonap_id"] for x in kq}), sum(not x["trung"] for x in kq)), (4, 1, 1))
        self.assertEqual((len(self.b01()), len(self.b02()), len(self.gia.goi), self.tep_tam()), (1, 1, 1, []))

    def test_tu_choi(self):
        with mock.patch.object(kho, "TRAN_TEP", 1000):
            r = self.nap("a.txt", b"x" * 1001)
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (413, "qua_lon"))
        with mock.patch.object(kho, "_o_trong", return_value=int(4.9 * kho.GB)):
            r = self.nap("a.txt", b"x")
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (507, "het_cho"))
        self.noi.return_value = False
        r = self.nap("a.txt", b"x")
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "chua_noi_drive"))
        self.assertEqual((self.b01(), self.b02(), self.tep_tam(), self.gia.goi, kho.dang_nhan()), ([], [], [], [], 0))
        self.assertEqual(self.c.post("/api/congnap/tep", content=b"x", headers=H).json()["detail"]["loi"], "thieu_ten")

    def test_quyen(self):
        ma = self.nap("bi-mat.txt", b"x").json()["lonap_id"]
        c = self.khach("nhanvien")
        for r in (self.nap("a.txt", b"y", c=c), c.get("/api/congnap/lo"), c.get(f"/api/congnap/lo/{ma}/xemtruoc"), c.get(f"/api/congnap/lo/{ma}/tai")):
            self.assertEqual((r.status_code, r.json()["detail"]), (403, {"loi": "khong_quyen"}))
        # D9, Q2: khi vai trò khác được cấp quyền (GĐ 2) – không phải Chủ thì chỉ thấy lô của mình
        with mock.patch("maychu.hethong.taikhoan.quyen.duoc_phep", return_value=True):
            self.assertEqual(c.get("/api/congnap/lo").json(), {"ds": [], "tong": 0, "dem": {"a": 0, "b": 0, "c": 0}, "drive": True})
            for duong in ("xemtruoc", "tai"):
                r = c.get(f"/api/congnap/lo/{ma}/{duong}")
                self.assertEqual((r.status_code, r.json()["detail"]), (404, {"loi": "khong_co"}))
            r = self.nap("toi-nap.txt", b"x", c=c).json()
            self.assertNotIn("bi-mat", str(r))

    def test_dem_va_loc_nhom(self):
        """CPO 12:43: `dem` đủ 03 nhóm của mọi lô được xem (không theo bộ lọc, không theo trang); `nhom=` lọc và đếm trang theo nhóm."""
        for i in range(22):
            self.nap(f"b{i:02d}.txt", f"chữ {i}".encode())
        for i in range(3):
            self.nap(f"a{i}.csv", f"a,{i}\n".encode())
        self.nap("c.exe", b"MZ\0\1")
        dem = {"a": 3, "b": 22, "c": 1}
        moi = self.lo()
        self.assertEqual((moi["dem"], moi["tong"], len(moi["ds"])), (dem, 26, 20))
        g = lambda q: self.c.get("/api/congnap/lo?" + q)   # noqa: E731
        a, b2 = g("nhom=a").json(), g("nhom=b&trang=2").json()
        self.assertEqual((a["dem"], a["tong"], [x["ten_hienthi"] for x in a["ds"]]), (dem, 3, ["a2.csv", "a1.csv", "a0.csv"]))
        self.assertEqual((b2["dem"], b2["tong"], [x["ten_hienthi"] for x in b2["ds"]]), (dem, 22, ["b01.txt", "b00.txt"]))
        self.assertEqual(g("nhom=d").status_code, 422)
        self.gia.loi = 1
        self.nap("loi.csv", b"x,1\n")
        self.assertEqual(self.lo()["dem"]["a"], 4, "lô chưa lên được Drive vẫn tính")

    def test_trung_tra_gio_nap_khi_duoc_xem(self):
        """CPO 12:43 (Q2, D9): `tao_luc` chỉ khi người nạp được xem lô cũ; người khác chỉ biết tệp đã có."""
        a = self.nap("a.txt", b"x").json()
        self.assertNotIn("tao_luc", a)
        self.assertEqual(self.nap("a.txt", b"x").json()["tao_luc"], self.lo()["ds"][0]["tao_luc"])
        with mock.patch("maychu.hethong.taikhoan.quyen.duoc_phep", return_value=True):
            kq = self.nap("a.txt", b"x", c=self.khach("nhanvien")).json()
        self.assertTrue(kq["trung"])
        self.assertNotIn("tao_luc", kq)

    def test_trung_tra_du_dong_lo_cu(self):
        """Lô cũ nằm ngoài các lô đã tải vẫn xem được đúng tên, cỡ, người nạp; người không được xem lô thì không nhận."""
        self.nap("Cu.txt", b"xyz")
        kq = self.nap("Moi_dat_ten.txt", b"xyz").json()
        self.assertEqual(kq["lo_cu"], self.lo()["ds"][0])
        self.assertEqual((kq["lo_cu"]["ten_hienthi"], kq["lo_cu"]["co_byte"]), ("Cu.txt", 3))
        with mock.patch("maychu.hethong.taikhoan.quyen.duoc_phep", return_value=True):
            self.assertNotIn("lo_cu", self.nap("Cu.txt", b"xyz", c=self.khach("nhanvien")).json())

    def test_phan_trang(self):
        for i in range(23):
            self.nap(f"{i}.txt", str(i).encode(), cho=False)
        congnap.cho_nen(30)
        a, b, d = self.lo(), self.lo(2), self.lo(9)
        self.assertEqual((len(a["ds"]), a["tong"], len(b["ds"]), d["ds"]), (20, 23, 3, []))
        self.assertEqual([x["ten_hienthi"] for x in a["ds"] + b["ds"]], [f"{i}.txt" for i in reversed(range(23))], "mới nhất trước")
        self.assertEqual(self.c.get("/api/congnap/lo?trang=0").status_code, 200)


class KiemDriveLoi(NenNap):
    def test_loi_giu_lo_roi_chua_dung_dong(self):
        self.gia.loi = kho.SO_LAN_DAY
        a = self.nap("a.csv", b"a,b\n1,2\n").json()
        (fg, lo, ten, loai, noi, ma, tt, _), = self.b02()
        self.assertEqual((lo, noi, ma, tt, loai), (a["lonap_id"], None, None, "loi", "csv"))
        self.assertEqual((self.lo()["ds"][0]["trangthai_day"], self.tep_tam()), ("loi", []))
        for duong in ("xemtruoc", "tai"):
            r = self.c.get(f"/api/congnap/lo/{lo}/{duong}")
            self.assertEqual((r.status_code, r.json()["detail"]), (409, {"loi": "chua_co_bangoc"}))
        self.assertTrue(any("loi" in str(x) or "chưa đẩy" in x[2] for x in self.f04("congnap")))
        b = self.nap("a.csv", b"a,b\n1,2\n").json()
        self.assertEqual((b["lonap_id"], b["trung"], b["trangthai_day"]), (a["lonap_id"], False, "cho_day"), "nạp lại: đẩy lại, không bỏ tệp")
        (fg2, lo2, _, _, noi, ma, tt, _), = self.b02()
        self.assertEqual((fg2, lo2, noi, tt, len(self.b01())), (fg, lo, "drive", "da_day", 1))
        self.assertIn(ma, self.gia.tep)

    def test_khoi_dong_lai(self):
        ma = self.nap("a.txt", b"x").json()["lonap_id"]
        for ten, cau in (("Dulieu_Chinh", "UPDATE lonap SET trangthai = 'dangdoc'"),
                         ("Hotho", "UPDATE filegoc SET trangthai_day = 'cho_day', drive_file_id = NULL, noi_luu = NULL")):
            cn = ketnoi.mo(ten, self.dl)
            cn.execute(cau)
            cn.close()
        self.assertEqual(muigio.ly_do_ban(self.dl), muigio.CHU_BAN["nap"].format(lo="01 lô"))
        self.assertEqual(congnap.don_khoi_dong(self.dl), {"lo": 1, "tep": 1})
        self.assertEqual((self.b01()[0][0], self.b01()[0][5], self.b02()[0][6]), (ma, "moi", "loi"))
        self.assertIsNone(muigio.ly_do_ban(self.dl))
        self.assertEqual(congnap.don_khoi_dong(self.dl), {"lo": 0, "tep": 0})


class KiemSoatCDA(NenNap):
    """CDA soát ec06a3b (19/12)."""

    def test_xem_truoc_co_tran_ca_tep(self):
        """Nhiều trang tính cùng trỏ 01 chuỗi dài: số trang, tổng ký tự trả về có trần, phần bị cắt được báo."""
        import json
        hang = "".join(f'<row r="{i}">' + "".join(f'<c r="{c}{i}" t="s"><v>0</v></c>' for c in ("A", "B", "C", "D")) + "</row>" for i in range(1, 21))
        p = xlsx(self.dl / "m.xlsx", [(f"T{i}", hang) for i in range(120)], ["<t>" + "y" * 5_000 + "</t>"])
        ma = self.nap("m.xlsx", p.read_bytes()).json()["lonap_id"]
        with mock.patch.object(congnap, "XEM_KYTU_TOIDA", 60_000):
            kq = self.c.get(f"/api/congnap/lo/{ma}/xemtruoc").json()
        self.assertEqual((len(kq["sheet"]), kq["tong_sheet"], kq["cat_xem"]), (congnap.XEM_SHEET_TOIDA, 120, True))
        self.assertLess(len(json.dumps(kq)), 60_000 + 100 * 300)
        self.assertEqual([(len(t["hang"]), t["cat_xem"]) for t in kq["sheet"][:4]], [(20, False), (20, False), (10, True), (0, True)])
        kq = self.c.get(f"/api/congnap/lo/{self.nap('n.csv', b'a,1').json()['lonap_id']}/xemtruoc").json()
        self.assertEqual((kq["tong_sheet"], kq["cat_xem"], kq["sheet"][0]["cat_xem"]), (1, False, False))

    def test_mat_ban_goc_nap_lai_thi_chua(self):
        for ten, hong, loi in (("a.txt", lambda ma: self.gia.tep.pop(ma), "mat_tep_drive"),
                               ("b.txt", lambda ma: self.gia.tep.update({ma: b"khac"}), "lech_bam")):
            with self.subTest(loi):
                than = ten.encode()
                lo = self.nap(ten, than).json()["lonap_id"]
                hong(self.b02()[-1][5])
                r = self.c.get(f"/api/congnap/lo/{lo}/tai")
                self.assertEqual((r.status_code, r.json()["detail"]), (409, {"loi": loi}))
                self.assertEqual(self.b02()[-1][6], "loi")
                b = self.nap(ten, than).json()
                self.assertEqual((b["lonap_id"], b["trung"]), (lo, False))
                self.assertEqual(self.c.get(f"/api/congnap/lo/{lo}/tai").content, than)

    def test_lech_bam_01_lan_thi_tai_lai(self):
        """Tải bị đứt giữa chừng 01 lần không được coi là bản gốc hỏng."""
        lo = self.nap("a.txt", b"du noi dung").json()["lonap_id"]
        dut = [b"du noi"]
        with mock.patch.object(drive, "tai_tep", side_effect=lambda ma, ghi, *a, **k: ghi(dut.pop() if dut else self.gia.tep[ma])):
            self.assertEqual(self.c.get(f"/api/congnap/lo/{lo}/tai").content, b"du noi dung")
        self.assertEqual((self.b02()[0][6], self.tep_tam()), ("da_day", []))

    def test_dung_giua_chung_truoc_khi_noi_lo(self):
        lo = self.nap("a.txt", b"x").json()["lonap_id"]
        cn = ketnoi.mo("Hotho", self.dl)
        cn.execute("UPDATE filegoc SET lonap_id = NULL")
        cn.close()
        self.assertEqual(self.lo()["dem"], {"a": 0, "b": 1, "c": 0}, "lô chưa nối Hồ thô vẫn đúng nhóm")
        b = self.nap("a.txt", b"x").json()
        self.assertEqual((b["lonap_id"], b["trung"], self.b02()[0][1], len(self.gia.goi)), (lo, True, lo, 1))

    def test_khong_mo_duoc_luong(self):
        w = congnap.tep_nhan(self.dl)
        w.ghi(b"x")
        tep, bam, co = w.xong()
        p = {"nguoidung_id": self.ng, "vaitro": "chu"}
        with mock.patch.object(threading.Thread, "start", side_effect=RuntimeError("hết luồng")):
            a = congnap.bat_dau(p, "a.txt", tep, bam, co, self.dl)
        self.assertEqual((a["trung"], a["trangthai_day"], self.b02()[0][6], self.tep_tam()), (False, "loi", "loi", []))
        self.assertNotIn(bam, congnap._DANG_DAY)
        b = self.nap("a.txt", b"x").json()
        self.assertEqual((b["lonap_id"], b["trung"], self.b02()[0][6]), (a["lonap_id"], False, "da_day"))

    def test_tai_ve_luon_xoa_tep_tam(self):
        """Đầu Range sai dạng, quá cỡ, hoặc người dùng ngắt lúc đang tải về: 0 tệp tạm còn lại."""
        import asyncio
        from maychu.web import api
        than = b"0123456789" * 30_000
        lo = self.nap("a.bin", than).json()["lonap_id"]
        for dau, ma in (("bytes=abc", 400), ("bytes=9999999-", 416), ("bytes=0-9", 206)):
            with self.subTest(dau):
                r = self.c.get(f"/api/congnap/lo/{lo}/tai", headers={"Range": dau})
                self.assertEqual((r.status_code, self.tep_tam()), (ma, []))

        async def ngat(tin):
            if tin["type"] == "http.response.body":
                raise OSError("khách ngắt")
        tl = api.nap_tai(lo, {"nguoidung_id": self.ng, "vaitro": "chu"})
        self.assertEqual(len(self.tep_tam()), 1)
        with contextlib.suppress(Exception):
            asyncio.run(tl({"type": "http", "method": "GET", "headers": []}, None, ngat))
        self.assertEqual(self.tep_tam(), [])

    def test_ngat_tai_giua_chung(self):
        import asyncio
        from types import SimpleNamespace
        from maychu.web import api

        async def luong():
            yield b"nua dau"
            raise RuntimeError("khách ngắt")
        yc = SimpleNamespace(headers={"x-ten-tep": "a.bin"}, stream=luong)
        with self.assertRaises(RuntimeError):
            asyncio.run(api.nap_tep(yc, {"nguoidung_id": self.ng, "vaitro": "chu"}))
        self.assertEqual((self.tep_tam(), self.b01(), kho.dang_nhan()), ([], [], 0))


class KiemKhoChung(NenNap):
    def nap_kho(self, than):
        from maychu.dulieu import maso
        h15 = maso.tao()
        cn = ketnoi.mo("Bot", self.dl)
        cn.execute("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai) VALUES (?, 'P', ?, 'dung')", (h15, self.ng))
        cn.close()
        r = self.c.post(f"/api/nhomtc/{h15}/kho", content=than, headers={**H, "x-ten-tep": "Kho.pdf"})
        kho.cho_nen(30)
        self.assertEqual(r.status_code, 200, r.text)
        return h15, r.json()["tailieu_id"]

    def test_dung_lai_dong_kho_va_go_kho(self):
        self.can_git()
        than = pdf_mau(["Doanh thu thang mot"])
        h15, h16 = self.nap_kho(than)
        (fg, lo, *_), = self.b02()
        self.assertIsNone(lo)
        a = self.nap("ban-sao.pdf", than).json()
        self.assertEqual((a["trung"], a["trangthai_day"], len(self.gia.goi)), (False, "da_day", 1), "không đẩy Drive lần 2")
        self.assertEqual(self.b02()[0][:2], (fg, a["lonap_id"]))
        self.assertEqual(self.lo()["ds"][0]["ten_hienthi"], "ban-sao.pdf", "tên vừa nạp, không phải tên trong kho")
        self.assertEqual(self.c.delete(f"/api/nhomtc/{h15}/kho/{h16}", headers=H).status_code, 200)
        self.assertEqual(self.b02()[0][:2], (fg, a["lonap_id"]))
        self.assertEqual(self.c.get(f"/api/congnap/lo/{a['lonap_id']}/tai").content, than)

    def test_kho_khong_dung_dong_chua_co_ban_goc(self):
        """15d.2 (1): cổng nạp đẩy Drive lỗi, sau đó nạp cùng tệp vào kho → kho phải đẩy Drive rồi điền vào dòng cũ."""
        self.can_git()
        than = pdf_mau(["Doanh thu thang hai"])
        self.gia.loi = kho.SO_LAN_DAY
        lo = self.nap("a.pdf", than).json()["lonap_id"]
        fg = self.b02()[0][0]
        self.nap_kho(than)
        (fg2, lo2, _, _, noi, ma, tt, _), = self.b02()
        self.assertEqual((fg2, lo2, noi, tt), (fg, lo, "drive", "da_day"))
        self.assertEqual(self.gia.tep[ma], than)
        self.assertEqual(self.sql("Bot", "SELECT filegoc_id, boc_trangthai FROM tailieu_gan WHERE loai = 'kho'"), [(fg, "xong")])

    def test_loi_kho_giu_gioi_han_loai(self):
        r = self.c.post("/api/nhomtc/KHONGCO/kho", content=b"x", headers={**H, "x-ten-tep": "a.png"})
        self.assertEqual(r.status_code, 404)


class KiemDoc(NenNap):
    def xem(self, ten, than):
        ma = self.nap(ten, than).json()["lonap_id"]
        r = self.c.get(f"/api/congnap/lo/{ma}/xemtruoc")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.tep_tam(), [])
        return r.json()

    def test_xem_truoc_bang(self):
        hang = "".join(f'<row r="{i + (i > 1)}"><c r="A{i}"><v>{i}</v></c><c r="C{i}" s="1"><v>45000</v></c></row>' for i in range(1, 26))
        kq = self.xem("gia.pdf", self.xlsx(hang + '<row r="40"><c r="B40" t="e"><v>#N/A</v></c></row>'))
        self.assertEqual(kq["nhom"], "a")
        self.assertNotIn("loi_tep", kq)
        t, trong = kq["sheet"]
        self.assertEqual((t["ten"], len(t["hang"]), t["hang"][0], t["so_hang"][:3], t["tong_hang"]),
                         ("Đơn", 20, ["1", "", "2023-03-15"], [1, 3, 4], 26))
        self.assertEqual(t["loi"], [{"hang": 40, "cot": "B", "lydo": "loi_congthuc"}], "lỗi đọc của cả trang tính, không chỉ 20 hàng đầu")
        self.assertEqual((trong["ten"], trong["hang"], trong["loi"]), ("Trống", [], []))

    def test_xem_truoc_rong_ngang(self):
        kq = self.xem("a.csv", (",".join(["x" * 900] * 300) + "\n").encode())
        t = kq["sheet"][0]
        self.assertEqual((len(t["hang"][0]), len(t["hang"][0][0]), t["cat_cot"], t["so_cot"]), (congnap.COT_XEM, congnap.CHU_XEM, True, 300))

    def test_xem_truoc_tep_loi(self):
        b02 = None
        for ten, than, ma in (("dtd.xlsx", self.xlsx("", kieu="<!DOCTYPE x>" + KIEU), "khong_an_toan"),
                              ("hong.csv", b"a,b\n" + b"c" * 70_000 + b"\0", "loi_doc")):
            with self.subTest(ten):
                kq = self.xem(ten, than)
                from maychu.hethong.mohinh import docchu
                self.assertEqual(kq, {"nhom": "a", "sheet": [], "loi_tep": docchu.CHU_DINHKEM[ma].format(ten=ten)})
                b02 = self.b02()[-1]
                self.assertEqual((b02[3], b02[6]), (ten.split(".")[1], "da_day"), "không đổi nhóm, không sửa B02")

    def test_xem_truoc_b_c(self):
        kq = self.xem("a.pdf", pdf_mau(["Mot", "Hai", None]))
        self.assertEqual((kq["nhom"], kq["so_trang"], set(kq)), ("b", 3, {"nhom", "loai_byte", "co_byte", "so_trang", "chi_hinh", "co_so"}))   # 0.12.9 (QĐ971): thêm 02 dấu cho câu báo ở màn 04
        self.assertIsNone(self.xem("a.zip", b"PK\x03\x04")["so_trang"])
        self.assertIsNone(self.xem("hong.pdf", b"%PDF-1.4 hong")["so_trang"], "đếm trang lỗi: để trống, không 500")

    def test_trong_tep_co_gi(self):
        """0.12.9 (QĐ971): PDF chỉ có hình, PDF có chữ và số, Word có bảng số; không đọc được thì cả hai dấu là None, loại khác không có dấu."""
        W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

        def word(than):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr("[Content_Types].xml", "<Types/>")
                z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body>{than}</w:body></w:document>')
            return b.getvalue()
        p = lambda x: f"<w:p><w:r><w:t>{x}</w:t></w:r></w:p>"
        bang = lambda *o: "<w:tbl><w:tr>" + "".join(f"<w:tc>{p(x)}</w:tc>" for x in o) + "</w:tr></w:tbl>"
        for ten, than, mong in (("quet.pdf", pdf_mau([None, None]), (True, False)), ("soquet.pdf", pdf_mau(["1", "2"]), (True, False)), ("so.pdf", pdf_mau([None, "Doanh thu shop A 1200"]), (False, True)),
                                ("chu.pdf", pdf_mau(["Noi dung khong co con so nao"]), (False, False)), ("hong.pdf", b"%PDF-1.4 hong", (None, None)),
                                ("bang.docx", word(p("Doanh thu") + bang("Shop A", "1.200,50")), (False, True)), ("long.docx", word(bang("x</w:t></w:r></w:p>" + bang("RM 45") + "<w:p><w:r><w:t>")), (False, True)),
                                ("van.docx", word(p("Hop dong nam 2026, 12 thang") + bang("Ben A", "Ben B")), (False, False)), ("hong.docx", word("<w:p>"), (None, None))):
            with self.subTest(ten):
                kq = self.xem(ten, than)
                self.assertEqual((kq["nhom"], kq["chi_hinh"], kq["co_so"]), ("b", *mong))
        self.assertNotIn("co_so", self.xem("a.zip", b"PK\x03\x04"))
        self.gia.tep.clear()
        ma = self.c.get("/api/congnap/lo").json()["ds"][-1]["lonap_id"]
        r = self.c.get(f"/api/congnap/lo/{ma}/xemtruoc")
        self.assertEqual((r.status_code, r.json()["co_so"], r.json()["so_trang"]), (200, None, None), "bản gốc không tải được: vẫn xem được thông tin tệp")

    def test_tai_ban_goc(self):
        than = b"<html><script>alert(1)</script></html>"
        ma = self.nap("trang \"x\".html", than).json()["lonap_id"]
        r = self.c.get(f"/api/congnap/lo/{ma}/tai")
        self.assertEqual((r.status_code, r.content, self.tep_tam()), (200, than, []))
        self.assertEqual({k: r.headers[k] for k in ("content-type", "x-content-type-options", "content-security-policy", "cache-control")},
                         {"content-type": "application/octet-stream", "x-content-type-options": "nosniff", "content-security-policy": "sandbox",
                          "cache-control": "no-store"})
        self.assertEqual(r.headers["content-disposition"], "attachment; filename*=UTF-8''trang%20x.html")
        (ma_drive,) = self.gia.tep
        self.gia.tep[ma_drive] = b"da bi sua"
        for duong in ("tai",):
            r = self.c.get(f"/api/congnap/lo/{ma}/{duong}")
            self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "lech_bam"))
        self.nap("x.html", than)   # bản gốc hỏng: nạp lại thì đẩy lại (CDA 19/12)
        self.gia.tep.clear()
        r = self.c.get(f"/api/congnap/lo/{ma}/tai")
        self.assertEqual((r.status_code, r.json()["detail"]["loi"]), (409, "mat_tep_drive"))
        self.nap("x.html", than)
        with mock.patch.object(drive, "tai_tep", side_effect=OSError("mạng giả lỗi")):
            r = self.c.get(f"/api/congnap/lo/{ma}/tai")
        self.assertEqual((r.status_code, r.json()["detail"]["loi"], self.tep_tam()), (502, "drive_loi", []))
        self.assertEqual(self.c.get("/api/congnap/lo/KHONGCO/tai").status_code, 404)


class KiemKhoiTao(NenNap):
    def test_18_loai_du_lieu(self):
        ds = self.sql("Dulieu_Chinh", "SELECT ma, ten, module_soluong, module_giatri, duong_vao, phienban, trangthai FROM loai_module ORDER BY ma")
        self.assertEqual([d[0] for d in ds], [f"LD{i:02d}" for i in range(1, 19)])
        self.assertEqual({d[5:] for d in ds}, {(1, "dung")})
        self.assertEqual("".join(d[4] for d in ds), "AAAAAAAA" + "BBBBBBB" + "CC" + "D")
        b = {d[0]: d[1:4] for d in ds}
        self.assertEqual((b["LD01"], b["LD11"], b["LD13"]), (("Đơn hàng", "4", "4"), ("Xuất kho, giá vốn", "3", "6.2"), ("Đơn đặt hàng nhà cung cấp", "2", "2")))
        khoitao.tao_het(self.dl)
        self.assertEqual(self.sql("Dulieu_Chinh", "SELECT count(*) FROM loai_module"), [(18,)], "chạy lại không thêm")


if __name__ == "__main__":
    unittest.main()
