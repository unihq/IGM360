"""Bài kiểm 0.12.4 T124-04 – 03 điểm kích hoạt mẻ học (QĐ804 anh "Chọn B": "mẻ học chạy khi anh nhắn lại sau lúc nghỉ (học
cuộc trước), trò chuyện liền thì 02 giờ học 01 lần, câu 'ghi nhớ giúp' thì học ngay; không ai nhắn thì không gọi AI để học
… Giữ: thông số P01 (15 / 120 / 90)"; CDA phiếu 24 mục 6.37.1 dòng Kích hoạt). Mẻ giả (0 lượt AI), 0 mạng.
"""
from datetime import timedelta
from unittest import mock

from kiemthu.ban0124.test_t12402_me_hoc import NenHoc
from maychu.dulieu import ketnoi, muigio
from maychu.hethong.caidat import thongso
from maychu.hethong.mohinh import hoc, trochuyen

DAI = "Em ghi nhớ giúp: từ tháng 01/2027 shop không bán dưới giá vốn nữa nhé"


class KiemKichHoat(NenHoc):
    def setUp(self):
        super().setUp()
        for x in (hoc._LAN_CUOI, hoc._DANG, hoc._CHO):
            x.clear()
        self.bat, self.hen = [], []
        p = mock.patch.object(hoc, "_bat", side_effect=lambda ma, thumuc: self.bat.append(ma) or hoc._DANG.discard(ma))
        p.start()
        self.addCleanup(p.stop)
        p2 = mock.patch.object(hoc, "_hen_gio", side_effect=lambda giay, ma: self.hen.append((round(giay), ma)))
        p2.start()
        self.addCleanup(p2.stop)

    def lenh_hoc(self):
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            return [r[0] for r in cn.execute("SELECT dong_nguon_id FROM bn_suviec WHERE loai = 'lenh_hoc'")]
        finally:
            cn.close()

    def truoc(self, phut):
        return muigio.gio_luu(muigio.bay() - timedelta(minutes=phut))

    # (3) câu có lệnh nhớ → 01 dòng T01 lenh_hoc + học ngay, kể cả câu ngắn, câu mở bằng lời chào (CDA SOAT-0124 (8) (3));
    # câu chào / câu thường không có lệnh nhớ → không
    def test_ghi_nho(self):
        ht = self.cuoc()
        a, _ = self.luot(ht, hoi=DAI)
        self.assertEqual(hoc.xet(ht, a, DAI, self.truoc(1), self.dl), {"kq": "ghi_nho"})
        self.assertEqual((self.lenh_hoc(), self.bat), ([a], ["chung"]))
        for chu in ("Nhớ giúp anh: shop nghỉ Tết từ 25/1", "Ok, ghi nhớ giúp em giá vốn mới nhé"):
            hoc._LAN_CUOI.clear()
            self.assertEqual(hoc.xet(ht, a, chu, self.truoc(1), self.dl), {"kq": "ghi_nho"}, chu)
        hoc._LAN_CUOI.clear()
        for chu in ("Ok em, cảm ơn nhé", "Bảng giá tháng này có gì thay đổi so với tháng trước không em?"):
            self.assertEqual(hoc.xet(ht, a, chu, self.truoc(1), self.dl), {"kq": "khong"}, chu)
        self.assertEqual(len(self.lenh_hoc()), 1)   # cùng tin a → khóa chống trùng, 01 dòng

    # CDA SOAT-0124 (8) (4): lệnh nhớ trong 90 giây sau mẻ trước / lúc mẻ đang chạy → giữ cờ, chạy khi hết hạn / mẻ xong
    def test_giu_co_cho(self):
        ht = self.cuoc()
        self.assertEqual(hoc.xet(ht, "x", "Doanh thu?", self.truoc(20), self.dl)["kq"], "nghi")
        self.assertEqual(hoc.xet(ht, "x", DAI, self.truoc(1), self.dl), {"kq": "cho", "ly": "ghi_nho"})
        self.assertEqual((self.bat, list(hoc._CHO), [m for _, m in self.hen]), (["chung"], ["chung"], ["chung"]))
        self.assertEqual(hoc.xet(ht, "x", DAI, self.truoc(1), self.dl)["kq"], "cho")
        self.assertEqual(len(self.hen), 1)                       # 01 lần hẹn giờ cho 01 bộ não
        hoc._LAN_CUOI["chung"] -= 91                             # hết 90 giây → lần hoãn chạy
        hoc._xet_cho("chung")
        self.assertEqual((self.bat, hoc._CHO), (["chung", "chung"], {}))
        # mẻ đang chạy (mở từ kích hoạt): tin mới → giữ cờ; mẻ xong → chạy lần hoãn ngay khi đã quá 90 giây
        hoc._DANG.add("chung")
        hoc._LAN_CUOI["chung"] -= 91
        self.assertEqual(hoc.xet(ht, "x", DAI, self.truoc(1), self.dl)["kq"], "cho")
        with mock.patch.object(hoc, "chay", return_value={"ra": {"kq": "trong"}, "hoc": {"kq": "xong"}}):
            hoc._chay_nen("chung", self.dl)
        self.assertEqual((self.bat, hoc._CHO, hoc._DANG), (["chung"] * 3, {}, set()))
        # mẻ do đường khác đang giữ khóa ("dang_hoc") → giữ cờ, hẹn lại
        hoc._DANG.add("chung")
        with mock.patch.object(hoc, "chay", return_value={"ra": {"kq": "dang_hoc"}, "hoc": {"kq": "dang_hoc"}}):
            hoc._chay_nen("chung", self.dl)
        self.assertIn("chung", hoc._CHO)

    # (1) nhắn lại sau ≥ 15 phút nghỉ → học; 14 phút → không; tin đầu cuộc (không có tin trước) → không theo điểm (1)
    def test_nghi(self):
        ht = self.cuoc()
        self.assertEqual(hoc.xet(ht, "x", "Doanh thu hôm nay thế nào em?", self.truoc(14), self.dl), {"kq": "khong"})
        self.assertEqual(hoc.xet(ht, "x", "Doanh thu hôm nay thế nào em?", None, self.dl), {"kq": "khong"})
        self.assertEqual(hoc.xet(ht, "x", "Doanh thu hôm nay thế nào em?", self.truoc(16), self.dl), {"kq": "nghi"})
        self.assertEqual(self.bat, ["chung"])

    # (2) chat liền: có T01 moi và mốc (lần xử lý gần nhất, chưa có thì T01 moi cũ nhất) ≥ 120 phút → học; không có T01 moi → không
    def test_lien(self):
        ht = self.cuoc()
        _, b = self.luot(ht)
        self.assertEqual(hoc.xet(ht, "x", "Tiếp tục nhé", self.truoc(1), self.dl), {"kq": "khong"})
        self.sv("anh_thich", "tinnhan", b)
        self.assertEqual(hoc.xet(ht, "x", "Tiếp tục nhé", self.truoc(1), self.dl), {"kq": "khong"})
        sau = muigio.bay() + timedelta(minutes=121)
        with mock.patch.object(hoc, "_bay", return_value=sau):
            self.assertEqual(hoc.xet(ht, "x", "Tiếp tục nhé", muigio.gio_luu(sau - timedelta(minutes=1)), self.dl),
                             {"kq": "lien"})

    # 01 mẻ / bộ não: cách lần mở trước < 90 giây → chờ (không mở thêm); P01 đổi số → theo P01
    def test_cach_va_p01(self):
        ht = self.cuoc()
        self.assertEqual(hoc.xet(ht, "x", "Doanh thu?", self.truoc(20), self.dl)["kq"], "nghi")
        self.assertEqual(hoc.xet(ht, "x", "Doanh thu?", self.truoc(20), self.dl), {"kq": "cho", "ly": "nghi"})
        self.assertEqual(self.bat, ["chung"])
        for x in (hoc._LAN_CUOI, hoc._CHO):
            x.clear()
        so = {"bonao_hoc_nghi_phut": "5", "bonao_hoc_cach_giay": "0"}
        with mock.patch.object(thongso, "doc_mot", side_effect=lambda ten, md=None, thumuc=None: so.get(ten)):
            self.assertEqual(hoc.muc_p01_hoc(self.dl), {"bonao_hoc_nghi_phut": 5, "bonao_hoc_lien_phut": 120,
                                                        "bonao_hoc_cach_giay": 0})
            self.assertEqual(hoc.xet(ht, "x", "Doanh thu?", self.truoc(6), self.dl)["kq"], "nghi")
            self.assertEqual(hoc.xet(ht, "x", "Doanh thu?", self.truoc(6), self.dl)["kq"], "nghi")
        for sai in ("-1", "abc", "1.5", "99999999"):
            with mock.patch.object(thongso, "doc_mot", side_effect=lambda ten, md=None, thumuc=None, s=sai: s):
                self.assertEqual(hoc.muc_p01_hoc(self.dl)["bonao_hoc_nghi_phut"], 15, sai)

    # Cuộc không phải Trợ lý → None, 0 ghi, 0 mẻ (QĐ481)
    def test_cuoc_khac(self):
        ht = self.cuoc(loai="chatbot")
        self.assertIsNone(hoc.xet(ht, "x", DAI, self.truoc(30), self.dl))
        self.assertEqual((self.lenh_hoc(), self.bat), ([], []))

    # Gắn ở chỗ nhận tin: bat_luot gọi xet sau khi ghi tin, có lúc tin trước của cuộc; lỗi xet không làm hỏng lượt
    def test_gan_bat_luot(self):
        goi = []
        with mock.patch.object(trochuyen, "_chay_luot", lambda *a, **k: None), \
                mock.patch.object(hoc, "xet", side_effect=lambda *a: goi.append(a)):
            kq = trochuyen.bat_luot(None, self.ng, DAI, self.dl, nghe=False)
        self.assertEqual(len(goi), 1)
        ht, tin, chu, luc, _tm = goi[0]
        self.assertEqual((ht, tin, chu, luc), (kq["hoithoai_id"], kq["hoi"]["id"], DAI, None))
        with mock.patch.object(trochuyen, "_chay_luot", lambda *a, **k: None), \
                mock.patch.object(hoc, "xet", side_effect=RuntimeError("hỏng")):
            kq2 = trochuyen.bat_luot(None, self.ng, "Câu thứ hai", self.dl, nghe=False)
        self.assertTrue(kq2["luot_id"])

    # Chạy: mẻ rà rồi mẻ học; 01 mẻ lỗi không chặn mẻ kia
    def test_chay(self):
        thu = []
        with mock.patch.object(hoc, "me_ra", side_effect=lambda ma, tm: thu.append("ra") or {"kq": "trong"}), \
                mock.patch.object(hoc, "me", side_effect=lambda ma, tm: thu.append("hoc") or {"kq": "trong"}):
            self.assertEqual(hoc.chay("chung", self.dl), {"ra": {"kq": "trong"}, "hoc": {"kq": "trong"}})
        self.assertEqual(thu, ["ra", "hoc"])
        with mock.patch.object(hoc, "me_ra", side_effect=RuntimeError("x")), \
                mock.patch.object(hoc, "me", return_value={"kq": "trong"}):
            self.assertEqual(hoc.chay("chung", self.dl), {"ra": {"kq": "loi"}, "hoc": {"kq": "trong"}})


if __name__ == "__main__":
    import unittest
    unittest.main()
