"""Bài kiểm 0.12.4 T124-14 – dòng khóa mà mọi nguồn tài liệu đã gỡ: "chỉ nhắc" (QĐ847 anh: không dùng cho phân tích, AI
nhắc lại bối cảnh + số + nguồn đã gỡ khi câu hỏi khớp, người dùng quyết qua trò chuyện; CPO chọn cách B – CDA phiếu 24 mục
6.37.27: trong 06 mục L1, ngưỡng 0,38 (QĐ479), dấu chỉ nhắc + 01 câu dặn, tắt nhắc khi có dòng mới liên kết tới; QĐ475 ①
dòng khóa cấm đụng). Đường gọi thật gỡ / thay tài liệu (Drive giả, 0 mạng, 0 CLI).
"""
import unittest
from dataclasses import replace
from datetime import date, timedelta

from kiemthu.ban0123.test_t12306a_go_trithuc import NGAY
from kiemthu.ban0124.test_t12407b_thay_roi_go import KiemT12407b
from maychu.dulieu import bonao, chimuc, muigio, trithuc
from maychu.hethong.mohinh import bonao_chen, hoc

CAU = "Doanh thu tháng một của shop là bao nhiêu?"


class KiemT12414(KiemT12407b):
    def setUp(self):
        global NGAY
        NGAY = muigio.hom_nay()   # QA 12/12: lấy ngày lúc chạy từng ca, không lúc nạp bài (chạy vắt qua nửa đêm)
        super().setUp()

    test_thay_roi_go_khac = test_thay_roi_go_ban_moi = None   # không chạy lặp bài T124-07b

    def khoa(self, m):
        cu = self.muc(m)
        tep = trithuc.TEP[cu.loai]
        chu = (self.dl / "bonao" / "chung" / tep).read_text(encoding="utf-8")
        bonao.ghi_va_commit("chung", (tep,), chu.replace(trithuc.viet_muc(cu), trithuc.viet_muc(replace(cu, khoa=True))),
                            "hoc: thử khóa", self.dl)
        return self.muc(m)

    def chon(self, cau=CAU):
        return {x["ma"]: x for x in bonao_chen.chon("chung", cau, self.dl)}

    # Dòng khóa, nguồn đã gỡ: giữ nguyên dòng (cấm đụng), vào khung khi câu khớp, mang dấu + ngày gỡ + tên + câu dặn;
    # dòng không khóa cùng nguồn hết hiệu lực như cũ (QĐ507); câu không khớp → không vào
    def test_khoa_nguon_go(self):
        a = self.nap_xong("A.pdf")
        k = self.them("Doanh thu tháng một của shop là 500 triệu", a)
        t = self.them("Doanh thu tháng một của shop gồm cả hàng tặng", a)
        truoc = self.khoa(k)
        self.go(a)
        self.assertEqual(self.muc(k), truoc)
        self.assertIsNotNone(self.muc(t).den)
        self.assertEqual(chimuc.nguon_dong("chung", self.dl).get(k), "go")
        nhac = bonao_chen.chi_nhac("chung", self.dl)
        self.assertEqual(list(nhac), [k])
        self.assertEqual(nhac[k]["ten"], "A.pdf")
        self.assertEqual(nhac[k]["ngay"], NGAY)
        c = self.chon()
        self.assertIn(k, c)
        self.assertNotIn(t, c)
        chu = bonao_chen.dung(list(c.values()))
        self.assertIn(f"[{k}] Tri thức [chỉ nhắc – nguồn đã gỡ ngày {NGAY} – tài liệu “A.pdf”]:", chu)
        self.assertIn(bonao_chen.CHU["dan_nhac"], chu)
        self.assertNotIn(k, self.chon("Kế hoạch tuyển dụng nhân sự kho quý sau"))
        self.assertNotIn(bonao_chen.CHU["dan_nhac"], bonao_chen.dung([{"ma": "X", "loai": "trithuc", "ruiro_cohoi": None,
                                                                         "noidung": "a", "nhan": "", "diem": 1}]))

    # Chuỗi thay kết thúc ở bản đã gỡ → chỉ nhắc (tên bản cuối); bản mới còn dùng → giữ, không nhắc (CPO GIAO-0124 (a))
    def test_chuoi_thay(self):
        a = self.nap_xong("A.pdf")
        k = self.khoa(self.them("Doanh thu tháng một của shop là 500 triệu", a)).ma
        a2 = self.thay(a, "Doanh thu thang hai")
        self.assertEqual(bonao_chen.chi_nhac("chung", self.dl), {})
        self.assertNotIn("nhac", self.chon()[k])
        self.go(a2)
        nhac = bonao_chen.chi_nhac("chung", self.dl)
        self.assertEqual(list(nhac), [k])
        self.assertEqual(nhac[k]["ten"], "A_v2.pdf")
        self.assertIn("nhac", self.chon()[k])

    # Tắt nhắc: có dòng khác còn hiệu lực liên kết ^mã → không nhắc, không vào khung; dòng khóa vẫn giữ nguyên
    def test_tat_nhac(self):
        a = self.nap_xong("A.pdf")
        k = self.khoa(self.them("Doanh thu tháng một của shop là 500 triệu", a)).ma
        self.go(a)
        truoc = self.muc(k)
        trithuc.them("chung", {"loai": "quyetdinh", "noidung": "Người dùng dùng tiếp số doanh thu tháng một 500 triệu",
                               "nguon": "lời người dùng ngày " + NGAY, "dotin": 3, "lienket": [f"trithuc#^{k}"]},
                     NGAY, self.dl)
        self.assertEqual(bonao_chen.chi_nhac("chung", self.dl), {})
        self.assertNotIn(k, self.chon())
        self.assertEqual(self.muc(k), truoc)

    # CDA SOAT-0124 (8) (1): chuỗi thay kết thúc ở bản gỡ, người dùng quyết (dòng liên kết tới) → dòng khóa KHÔNG quay lại
    # khung như mục thường
    def test_chuoi_thay_quyet_roi(self):
        a = self.nap_xong("A.pdf")
        k = self.khoa(self.them("Doanh thu tháng một của shop là 500 triệu", a)).ma
        self.go(self.thay(a, "Doanh thu thang hai"))
        self.assertIn("nhac", self.chon()[k])
        trithuc.them("chung", {"loai": "quyetdinh", "noidung": "Người dùng bỏ số doanh thu tháng một 500 triệu",
                               "nguon": "lời người dùng ngày " + NGAY, "dotin": 3, "lienket": [f"trithuc#^{k}"]},
                     NGAY, self.dl)
        self.assertEqual(bonao_chen.nhac_va_tat("chung", self.dl), ({}, {k}))
        self.assertNotIn(k, self.chon())

    # CDA SOAT-0124 (8) (2): dòng liên kết có TRƯỚC ngày gỡ (câu hỏi mâu thuẫn cũ) không tắt nhắc
    def test_lien_ket_truoc_go(self):
        a = self.nap_xong("A.pdf")
        k = self.khoa(self.them("Doanh thu tháng một của shop là 500 triệu", a)).ma
        truoc = (date.fromisoformat(NGAY) - timedelta(days=1)).isoformat()
        trithuc.them("chung", {"loai": "cauhoi", "noidung": "Doanh thu tháng một 500 triệu hay 520 triệu?",
                               "nguon": "lời người dùng ngày " + truoc, "dotin": 2, "lienket": [f"trithuc#^{k}"]},
                     truoc, self.dl)
        self.go(a)
        nhac = bonao_chen.chi_nhac("chung", self.dl)
        self.assertEqual(list(nhac), [k])
        self.assertIn("nhac", self.chon()[k])

    # Mẻ học: dòng lân cận mang dấu chỉ nhắc; MỤC lien_ket trỏ dòng có thật → liên kết; mã lạ → bỏ liên kết
    def test_me_hoc(self):
        a = self.nap_xong("A.pdf")
        k = self.khoa(self.them("Doanh thu tháng một của shop là 500 triệu", a)).ma
        self.go(a)
        cau = hoc.cau("chung", {"phan": ["[NGƯỜI DÙNG] Doanh thu tháng một của shop dùng tiếp 500 triệu"]}, self.dl)
        self.assertIn(f"- ^{k} [trithuc] [chỉ nhắc – nguồn đã gỡ] Doanh thu tháng một", cau)
        self.assertIn('"lien_ket"', cau)
        hien = {x.ma: x for x in trithuc.doc_het("chung", self.dl)}
        g = {"anh": ["doanh thu tháng một dùng tiếp 500 triệu nhé"], "co_bam": set()}
        d = {"quyet_dinh": [{"noidung": "Dùng tiếp doanh thu tháng một 500 triệu", "trich": "dùng tiếp 500 triệu",
                             "lien_ket": k},
                            {"noidung": "Điều khác", "trich": "doanh thu tháng một", "lien_ket": "TT-99999"}]}
        tt, _ = hoc.chon_thao_tac(d, g, hien, set(), NGAY)
        self.assertEqual(tt[0]["them"]["lienket"], [f"trithuc#^{k}"])
        self.assertNotIn("lienket", tt[1]["them"])
        trithuc.ap_dung("chung", tt[:1], NGAY, "hoc: thử", self.dl)
        self.assertEqual(bonao_chen.chi_nhac("chung", self.dl), {})


if __name__ == "__main__":
    unittest.main()
