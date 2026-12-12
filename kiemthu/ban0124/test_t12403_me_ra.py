"""Bài kiểm 0.12.4 T124-03 – mẻ rà khi thay tài liệu (QĐ507 "THAY bản: mục có nguồn là bản cũ chuyển chờ rà … vòng học kế
tiếp đọc từng mục cùng đoạn khớp của bản mới → giữ (nguồn đổi sang bản mới) / sửa (bản cũ ghi bi_thay_boi) / chuyển hết
hiệu lực"; CDA phiếu 24 mục 6.37.1, 6.37.2 S1–S5, P2 A, P3 A). Đường gọi thật thay tài liệu (Drive giả, 0 mạng), lượt AI giả.
"""
import json
import unittest
from dataclasses import replace
from unittest import mock

from kiemthu.ban0123.test_t12306a_go_trithuc import NGAY
from kiemthu.ban0124.test_t12407b_thay_roi_go import KiemT12407b
from maychu.dulieu import bonao, chimuc, muigio, trithuc
from maychu.hethong.mohinh import congai, hoc


def ket(*kq):
    return {"chu": "```json\n" + json.dumps({"ket_qua": list(kq)}, ensure_ascii=False) + "\n```"}


class KiemT12403(KiemT12407b):
    test_thay_roi_go_khac = test_thay_roi_go_ban_moi = None   # không chạy lặp bài T124-07b

    def setUp(self):
        global NGAY
        NGAY = muigio.hom_nay()   # QA 12/12: lấy ngày lúc chạy từng ca, không lúc nạp bài (chạy vắt qua nửa đêm)
        super().setUp()
        self.cau = []
        self.tra = ket()

        def gia(cau, **kw):
            self.cau.append((cau, kw))
            return self.tra(cau) if callable(self.tra) else self.tra
        p = mock.patch.object(congai, "goi", side_effect=gia)
        p.start()
        self.addCleanup(p.stop)

    def lk(self, h16):
        return f"[[sources/{self.h15}/{h16}.md]]"

    def cho_ra(self):
        chimuc.cap_nhat_trithuc("chung", self.dl)
        return {d for d, v in chimuc.nguon_dong("chung", self.dl).items() if v == "cho_ra"}

    # trithuc: thao tác mới doi_nguon – giữ mã, chữ, hiệu lực; chỉ đổi nguồn; dòng đã đóng → lỗi
    def test_doi_nguon(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        m = self.them("Doanh thu tháng một", a)
        cu = self.muc(m)
        kq = trithuc.doi_nguon("chung", m, self.lk(b), NGAY, self.dl)
        moi = self.muc(m)
        self.assertEqual((moi.ma, moi.noidung, moi.tu, moi.den, moi.dotin), (cu.ma, cu.noidung, cu.tu, None, cu.dotin))
        self.assertEqual(moi.nguon, self.lk(b))
        self.assertEqual(self.log()[0], "hoc: đổi nguồn")
        self.assertIsNotNone(kq["commit"])
        trithuc.go("chung", m, NGAY, self.dl)
        with self.assertRaises(trithuc.LoiTriThuc):
            trithuc.doi_nguon("chung", m, self.lk(a), NGAY, self.dl)

    # giữ → nguồn đổi sang bản mới, mã dòng giữ, hết chờ rà; 01 commit hoc:; lượt AI không công cụ, chữ trong khung
    def test_giu(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        a2 = self.thay(a, "Doanh thu thang hai van giu nhu cu")
        self.assertEqual(self.cho_ra(), {m})
        self.tra = ket({"ma": m, "viec": "giu", "trich": "Doanh thu thang hai van giu nhu cu"})
        truoc = len(self.log())
        kq = hoc.me_ra("chung", self.dl)
        self.assertEqual((kq["kq"], kq["giu"], kq["cho_ra_tiep"]), ("xong", 1, 0))
        x = self.muc(m)
        self.assertEqual((x.den, x.nguon), (None, self.lk(a2)))
        self.assertEqual(self.cho_ra(), set())
        self.assertEqual(self.log()[:len(self.log()) - truoc], ["hoc: mẻ rà 01 mục – tài liệu thay bản mới"])
        cau, kw = self.cau[0]
        self.assertEqual((kw["loai_viec"], kw["bo_kynang"]), (hoc.LOAI_VIEC, True))
        mo, dong = hoc.mo_dong(cau)
        self.assertTrue(mo is not None and dong is not None and mo < cau.index("Doanh thu thang hai") < dong)
        self.assertIn("^" + m, cau)

    # sửa → dòng cũ hết hạn ghi @thay mã mới, dòng mới nguồn bản mới; hết → hết hiệu lực
    def test_sua_va_het(self):
        a, c = self.nap_xong("A.pdf"), self.nap_xong("C.pdf")
        s = self.them("Doanh thu tháng một", a)
        h = self.them("Chi phí tháng một", c)
        a2 = self.thay(a, "Doanh thu thang hai giam con nua")
        c2 = self.thay(c, "Chi phi khong con muc nay", ten="C_v2.pdf")
        self.tra = ket({"ma": s, "viec": "sua", "noidung_moi": "Doanh thu giảm còn một nửa",
                        "trich": "doanh thu thang hai giam con nua"}, {"ma": h, "viec": "het"})
        kq = hoc.me_ra("chung", self.dl)
        self.assertEqual((kq["sua"], kq["het"]), (1, 1))
        cu = self.muc(s)
        self.assertIsNotNone(cu.den)
        moi = self.muc(cu.thay)
        self.assertEqual((moi.noidung, moi.nguon, moi.den), ("Doanh thu giảm còn một nửa", self.lk(a2), None))
        self.assertIsNotNone(self.muc(h).den)
        self.assertNotIn(c2, self.muc(h).nguon)

    # T124-01(b) G5 (AI thật 12/12/2026; CDA, CPO duyệt; QĐ507 "đoạn khớp của bản mới"): mục không còn trong bản mới ra
    # "[Bản mới: không có đoạn khớp]" – không gửi đoạn đầu không liên quan; AI trả mã kèm "^" vẫn áp đủ giữ / sửa / hết
    def test_g5_doan_khop_that(self):
        a = self.nap_xong("A.pdf")
        g = self.them("Phí sàn Shopee tháng 12 là 8 phần trăm", a)
        s = self.them("Giá sỉ áo thun là 85000 đồng", a)
        h = self.them("Kho Bình Dương nghỉ chủ nhật", a)
        self.thay(a, "Phi san Shopee thang 12 la 8 phan tram. Gia si ao thun la 90000 dong")
        self.tra = ket({"ma": "^" + g, "viec": "giu", "trich": "Phi san Shopee thang 12 la 8 phan tram"},
                       {"ma": "^" + s, "viec": "sua", "noidung_moi": "Giá sỉ áo thun là 90.000 đồng",
                        "trich": "Gia si ao thun la 90000 dong"},
                       {"ma": "^" + h, "viec": "het"})
        kq = hoc.me_ra("chung", self.dl)
        self.assertEqual((kq["kq"], kq["giu"], kq["sua"], kq["het"]), ("xong", 1, 1, 1))
        cau = self.cau[0][0]
        khoi = {m: cau[cau.index("[Mục ^" + m):].split("\n\n")[0] for m in (g, s, h)}
        self.assertIn(hoc.CHU_RA["khong_doan"], khoi[h])
        self.assertNotIn("Phi san", khoi[h])
        self.assertIn("Phi san Shopee", khoi[g])
        self.assertNotIn(hoc.CHU_RA["khong_doan"], khoi[g])
        self.assertIn("không có đoạn khớp", hoc.CHU_RA["viec"])
        self.assertIsNotNone(self.muc(h).den)
        self.assertIsNone(self.muc(g).den)

    # CDA SOAT-0124 (7), QĐ476: sửa giữ nhãn thư mục, độ tin, liên kết và dấu luôn gửi của dòng cũ
    def test_sua_giu_nhan_luongui(self):
        a = self.nap_xong("A.pdf")
        goc = self.them("Mục gốc để nối", a)
        nhan = "thumuc/" + "0" * 26
        m = trithuc.them("chung", {"loai": "trithuc", "noidung": "Doanh thu tháng một", "nguon": self.lk(a), "dotin": 3,
                                   "nhan": [nhan], "lienket": [f"trithuc#^{goc}"]}, NGAY, self.dl)["ma_moi"][0]
        cu = self.muc(m)
        tep = trithuc.TEP["trithuc"]
        chu = (self.dl / "bonao" / "chung" / tep).read_text(encoding="utf-8")
        bonao.ghi_va_commit("chung", (tep,), chu.replace(trithuc.viet_muc(cu), trithuc.viet_muc(replace(cu, luongui=True))),
                            "hoc: thử luôn gửi", self.dl)
        self.assertTrue(self.muc(m).luongui)
        a2 = self.thay(a, "Doanh thu thang hai giam con nua")
        self.tra = ket({"ma": m, "viec": "sua", "noidung_moi": "Doanh thu giảm còn một nửa",
                        "trich": "doanh thu thang hai giam con nua"})
        self.assertEqual(hoc.me_ra("chung", self.dl)["sua"], 1)
        moi = self.muc(self.muc(m).thay)
        self.assertEqual((moi.noidung, moi.dotin, moi.luongui, moi.nguon), ("Doanh thu giảm còn một nửa", 3, True, self.lk(a2)))
        self.assertIn(nhan, moi.nhan)
        self.assertIn(f"trithuc#^{goc}", moi.lienket)

    # QA KD10: sửa bị chặn (khóa bí mật) → sổ không ghi, không đếm "sửa", mục còn chờ rà
    def test_sua_bi_chan_khong_dem(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        self.thay(a, "Doanh thu thang hai giam con nua")
        self.tra = ket({"ma": m, "viec": "sua", "noidung_moi": "Khóa sk-ant-api03-" + "a" * 40,
                        "trich": "doanh thu thang hai giam con nua"})
        kq = hoc.me_ra("chung", self.dl)
        self.assertEqual((kq["sua"], kq["cho_ra_tiep"]), (0, 1))
        self.assertIsNone(self.muc(m).den)
        self.assertEqual(self.cho_ra(), {m})

    # CPO GIAO-0124 (a), QĐ475 ①: dòng khóa có nguồn bị thay → không chờ rà, giữ nguyên dòng, 0 lượt AI
    def test_khoa_khong_cho_ra(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        cu = self.muc(m)
        tep = trithuc.TEP[cu.loai]
        chu = (self.dl / "bonao" / "chung" / tep).read_text(encoding="utf-8")
        bonao.ghi_va_commit("chung", (tep,), chu.replace(trithuc.viet_muc(cu), trithuc.viet_muc(replace(cu, khoa=True))),
                            "hoc: thử khóa", self.dl)
        truoc = self.muc(m)
        self.thay(a, "Doanh thu thang hai giam con nua")
        self.assertNotIn(m, chimuc.nguon_dong("chung", self.dl))
        self.tra = mock.Mock(side_effect=AssertionError("không được gọi AI"))
        self.assertEqual(hoc.me_ra("chung", self.dl)["kq"], "trong")
        self.assertEqual(self.muc(m), truoc)

    # chuỗi 03 bản: A → A2 → A3, giữ → nguồn A3
    def test_chuoi_ba_ban(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        a2 = self.thay(a, "Doanh thu thang hai")
        a3 = self.thay(a2, "Doanh thu thang ba", ten="A_v3.pdf")
        self.tra = ket({"ma": m, "viec": "giu", "trich": "Doanh thu thang ba"})
        hoc.me_ra("chung", self.dl)
        self.assertEqual(self.muc(m).nguon, self.lk(a3))

    # bản mới nhất đã gỡ → 0 lượt AI: chỉ có nguồn đó → hết hiệu lực; còn nguồn khác → giữ, bỏ liên kết đã gỡ
    def test_ban_cuoi_da_go(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        mot = self.them("Chỉ từ tài liệu A", a)
        hai = self.them("Từ tài liệu A và B", a, b)
        a2 = self.thay(a, "Doanh thu thang hai")
        self.go(a2)
        self.tra = mock.Mock(side_effect=AssertionError("không được gọi AI"))
        kq = hoc.me_ra("chung", self.dl)
        self.assertEqual((kq["kq"], kq["het"], kq["giu"]), ("xong", 1, 1))
        self.assertEqual(self.cau, [])
        self.assertIsNotNone(self.muc(mot).den)
        self.assertEqual((self.muc(hai).den, self.muc(hai).nguon), (None, self.lk(b)))
        self.assertNotIn(hai, self.cho_ra())                                # dòng còn hiệu lực hết chờ rà (dòng đóng thì bộ chọn bỏ)

    # S3: giữ / sửa với câu trích không có trong đoạn bản mới → 0 ghi, còn chờ rà; mã lạ bị bỏ
    def test_trich_bia(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        self.thay(a, "Doanh thu thang hai")
        self.tra = ket({"ma": m, "viec": "giu", "trich": "câu không có trong tài liệu"},
                       {"ma": "TT-99999", "viec": "het"})
        truoc = self.log()
        kq = hoc.me_ra("chung", self.dl)
        self.assertEqual((kq["kq"], kq["cho_ra_tiep"], kq["commit"]), ("xong", 1, None))
        self.assertEqual(self.log(), truoc)
        self.assertEqual(self.cho_ra(), {m})

    # S5: JSON hỏng / hết hạn mức → 0 ghi, còn chờ rà
    def test_json_hong_het_han_muc(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Doanh thu tháng một", a)
        self.thay(a, "Doanh thu thang hai")
        self.tra = {"chu": "không phải JSON"}
        self.assertEqual(hoc.me_ra("chung", self.dl)["kq"], "json_hong")
        self.tra = {"loi": "x", "bo_qua": [{"lydo": "hết hạn mức 5 giờ"}]}
        self.assertEqual(hoc.me_ra("chung", self.dl)["kq"], "hoan")
        self.assertEqual(self.cho_ra(), {m})
        self.assertIsNone(self.muc(m).den)

    # S4: bộ não đang có mẻ học → mẻ rà không chạy; S6 bộ não CEO; không có mục chờ rà → 0 lượt AI
    def test_khoa_ceo_trong(self):
        self.assertEqual(hoc.me_ra("chung", self.dl)["kq"], "trong")
        k = hoc.khoa_bonao("chung")
        k.acquire()
        try:
            self.assertEqual(hoc.me_ra("chung", self.dl)["kq"], "dang_hoc")
        finally:
            k.release()
        self.assertEqual(hoc.me_ra(hoc.BONAO_CEO, self.dl)["kq"], "ceo")
        self.assertEqual(self.cau, [])


if __name__ == "__main__":
    unittest.main()
