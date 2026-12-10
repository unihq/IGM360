"""Bài kiểm 0.12.1b T121b-05 – khôi phục bản cũ từ tệp gốc trên Drive (QĐ504, QĐ506, QĐ813; CDA phiếu 24 mục 6.12 P6).

`drive.tai_tep` chạy trên httpx MockTransport (0 mạng thật): tải `alt=media` theo khối, 404 → không còn trên Drive, dừng khi
vượt trần. Đường gọi thật `POST /api/nhomtc/{H15}/kho/{H16}/khoiphuc` (Drive giả): bản cũ thành bản đang dùng (01 lần thay),
bản cũ chỉ gỡ → nạp lại; Drive lỗi / tệp bị anh xóa tay → báo, bản hiện tại giữ; 0 đẩy Drive lần 2 (B02 sẵn).
"""
from pathlib import Path
from unittest import mock

import httpx

from kiemthu.ban0110.test_p6_thumuc_luot import pdf_mau
from kiemthu.ban0121.test_t121a06_kho import H, NenKho
from maychu.dulieu import chimuc, kho, maso
from maychu.ketnoi import drive


class KiemTaiTep(NenKho):
    """Hàm `drive.tai_tep` – thay mạng bằng MockTransport."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(drive, "_ma", return_value="tok"))

    def chay(self, xu_ly, ma="1AbCdEfGhIjKlMnOp"):
        khoi = []
        c = httpx.Client(transport=httpx.MockTransport(xu_ly))
        drive.tai_tep(ma, khoi.append, self.dl, client=c)
        return khoi

    def test_tai_theo_khoi(self):
        goi = []

        def xu_ly(req):
            goi.append(req)
            return httpx.Response(200, content=b"x" * 200_000)
        khoi = self.chay(xu_ly)
        self.assertEqual(sum(map(len, khoi)), 200_000)
        self.assertGreater(len(khoi), 1)                                                     # nhiều khối, không 01 lần
        self.assertTrue(all(len(k) <= 65536 for k in khoi))
        self.assertEqual(goi[0].url.params["alt"], "media")
        self.assertEqual(goi[0].url.path, "/drive/v3/files/1AbCdEfGhIjKlMnOp")
        self.assertEqual(goi[0].headers["authorization"], "Bearer tok")

    def test_404_khong_con(self):
        with self.assertRaises(FileNotFoundError):
            self.chay(lambda req: httpx.Response(404))

    def test_loi_khac_nem(self):
        with self.assertRaises(httpx.HTTPStatusError):
            self.chay(lambda req: httpx.Response(500))

    def test_ma_sai_tu_choi(self):
        for ma in ("../x", "a/b", "", "abc?x=1", None):
            with self.subTest(ma=ma), self.assertRaises(ValueError):
                self.chay(lambda req: httpx.Response(200), ma)

    def test_chua_noi(self):
        self.noi.return_value = False
        with self.assertRaises(LookupError):
            self.chay(lambda req: httpx.Response(200))

    def test_tran_300mb_dung_som(self):                                                     # QĐ813: không đọc cả tệp vào bộ nhớ
        sinh = {"khoi": 0}

        def dong():
            for _ in range(10_000):
                sinh["khoi"] += 1
                yield b"y" * 65536
        w = kho.TepNhan(".pdf", self.dl)
        with mock.patch.object(kho, "TRAN_TEP", 300_000):
            with self.assertRaises(kho.LoiKho) as e:
                drive.tai_tep("1AbCdEfGhIjKlMnOp", w.ghi, self.dl,
                              client=httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, content=dong()))))
        self.assertEqual(e.exception.ma, "qua_lon")
        self.assertLess(sinh["khoi"], 10)
        self.assertEqual(self.tep_tam(), [])


class KiemKhoiPhuc(NenKho):
    def setUp(self):
        super().setUp()
        self.drive_tep = {}                                                                   # mã Drive → byte (Drive giả)

        def day(tep, ten, h15, thumuc=None, client=None):
            ma = self.gia(tep, ten, h15)
            self.drive_tep[ma] = Path(tep).read_bytes()
            return ma
        self.enterContext(mock.patch.object(drive, "day_tep_kho", side_effect=day))
        self.tai = mock.patch.object(drive, "tai_tep", side_effect=self.tai_gia)
        self.tai.start()
        self.addCleanup(self.tai.stop)

    def tai_gia(self, ma, ghi, thumuc=None, client=None):
        if ma not in self.drive_tep:
            raise FileNotFoundError(ma)
        than = self.drive_tep[ma]
        for i in range(0, len(than), 65536):
            ghi(than[i:i + 65536])

    def nap_xong(self, chu, ten="BaoCao.pdf"):
        return self.nap(ten, pdf_mau([chu])).json()["tailieu_id"]

    def thay(self, h16, chu, ten="BaoCao_v2.pdf"):
        from urllib.parse import quote
        r = self.c.post(f"/api/nhomtc/{self.h15}/kho/{h16}/thay", content=pdf_mau([chu]), headers={**H, "x-ten-tep": quote(ten)})
        kho.cho_nen(30)
        return r.json()["tailieu_id"]

    def khoi_phuc(self, h16):
        r = self.c.post(f"/api/nhomtc/{self.h15}/kho/{h16}/khoiphuc", headers=H)
        kho.cho_nen(30)
        return r

    def dong(self, h16):
        return self.sql("Bot", "SELECT boc_trangthai, go_luc, thay_cho_id FROM tailieu_gan WHERE id = ?", h16)[0]

    def tim(self, cau):
        return [d["h16"] for d in chimuc.tim("chung", cau, [self.h15], thumuc=self.dl)["doan"]]

    def test_khoi_phuc_ban_bi_thay(self):
        cu = self.nap_xong("Doanh thu thang mot ban goc")
        moi = self.thay(cu, "Doanh thu thang hai ban moi")
        r = self.khoi_phuc(cu)
        self.assertEqual((r.status_code, r.json()["ketqua"]), (200, "dang_nap"), r.text)
        kp = r.json()["tailieu_id"]
        self.assertEqual(self.dong(kp), ("xong", None, moi))                                 # 01 lần thay bản đang dùng
        self.assertIsNotNone(self.dong(moi)[1])
        self.assertEqual(self.tim("ban goc"), [kp])
        self.assertEqual(self.md(), [f"{self.h15}/{kp}.md"])
        self.assertEqual(len(self.gia.goi), 2)                                               # 0 đẩy Drive lần 2 (B02 sẵn)
        self.assertEqual(self.commit_kho()[0], f"kho: thay {moi} bằng {kp}")

    def test_khoi_phuc_ban_da_go(self):                                                     # không còn bản thay → nạp lại
        cu = self.nap_xong("Doanh thu thang mot")
        self.c.delete(f"/api/nhomtc/{self.h15}/kho/{cu}", headers=H)
        r = self.khoi_phuc(cu)
        kp = r.json()["tailieu_id"]
        self.assertEqual(self.dong(kp), ("xong", None, None))
        self.assertEqual(self.tim("doanh thu thang mot"), [kp])
        self.assertEqual(len(self.gia.goi), 1)

    def test_ban_dang_dung(self):
        cu = self.nap_xong("Doanh thu")
        r = self.khoi_phuc(cu)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "dang_dung"))

    def test_tep_da_xoa_tren_drive(self):                                                   # QĐ504: anh tự xóa tay trên Drive
        cu = self.nap_xong("Doanh thu thang mot")
        moi = self.thay(cu, "Doanh thu thang hai")
        self.drive_tep.clear()
        r = self.khoi_phuc(cu)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "mat_tep_drive"))
        self.assertEqual(r.json()["detail"]["chu"], kho.CHU["mat_tep_drive"].format(ten="BaoCao.pdf"))
        self.assertEqual(self.dong(moi)[:2], ("xong", None))                                  # bản hiện tại giữ
        self.assertEqual(len(self.h16()), 2)
        self.assertEqual(self.tep_tam(), [])

    def test_tep_drive_bi_sua_lech_bam(self):                                               # CDA M9 (QĐ504, QĐ506)
        cu = self.nap_xong("Doanh thu thang mot ban goc")
        moi = self.thay(cu, "Doanh thu thang hai")
        for ma in self.drive_tep:
            self.drive_tep[ma] += b"%% sua tren Drive"
        so_h16 = len(self.h16())
        r = self.khoi_phuc(cu)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "lech_bam"))
        self.assertEqual(r.json()["detail"]["chu"], kho.CHU["lech_bam"].format(ten="BaoCao.pdf"))
        self.assertEqual(self.dong(moi)[:2], ("xong", None))                                  # bản hiện tại giữ
        self.assertEqual(len(self.h16()), so_h16)                                             # 0 nạp
        self.assertEqual(self.tep_tam(), [])
        self.assertEqual(self.tim("ban goc"), [])

    def test_drive_loi(self):
        cu = self.nap_xong("Doanh thu thang mot")
        moi = self.thay(cu, "Doanh thu thang hai")
        self.tai.stop()
        with mock.patch.object(drive, "tai_tep", side_effect=httpx.ConnectError("mạng giả")):
            r = self.khoi_phuc(cu)
        self.tai.start()
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (502, "loi_drive"))
        self.assertEqual(self.dong(moi)[:2], ("xong", None))
        self.assertEqual(self.tep_tam(), [])

    def test_qua_300mb(self):
        cu = self.nap_xong("Doanh thu thang mot")
        self.thay(cu, "Doanh thu thang hai")
        with mock.patch.object(kho, "TRAN_TEP", 100):
            r = self.khoi_phuc(cu)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (413, "qua_lon"))
        self.assertIn("300", r.json()["detail"]["chu"])
        self.assertEqual(self.tep_tam(), [])

    def test_ban_hien_dang_boc(self):
        cu = self.nap_xong("Doanh thu thang mot")
        moi = self.thay(cu, "Doanh thu thang hai")
        self.sql("Bot", "INSERT INTO tailieu_gan (id, nhom_id, loai, mota, boc_trangthai, them_luc, thay_cho_id)"
                        " VALUES (?, ?, 'kho', 'x.pdf', 'dang', '2026-12-11', ?)", maso.tao(), self.h15, moi)
        r = self.khoi_phuc(cu)
        self.assertEqual((r.status_code, r.json()["detail"]["ma"]), (409, "dang_thay"))

    def test_nguoi_khac_404(self):
        cu = self.nap_xong("Doanh thu")
        self.c.delete(f"/api/nhomtc/{self.h15}/kho/{cu}", headers=H)
        ng, self.ng = self.ng, maso.tao()
        r = self.khoi_phuc(cu)
        self.ng = ng
        self.assertEqual(r.status_code, 404)
