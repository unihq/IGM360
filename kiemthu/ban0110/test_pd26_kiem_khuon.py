"""Bài kiểm 0.11.0 P7 – PD26: kiểm khuôn tệp tải lên màn 27 (QĐ623, QĐ630 + Đính chính QĐ630, QĐ639 (09)–(16) chữ cột A;
CDA SOAT-PD-0110c-CDA + CPO PD26-DIEUKIEN: luật `ma`).

Chữ lỗi QĐ639 (10)–(15) ghim TỪNG KÝ TỰ ((09), (16) là chữ giao diện) (bảng chữ Bangdulieu_Manhinh_GD2.md dòng 104). Câu chưa có ở QĐ (`CHU_KHUON_TAM`) chỉ
kiểm mã lỗi + số dòng, không ghim chữ (đổi theo QĐ sau).
"""
import unittest

from kiemthu.ban0110.khung_p7 import NenP7, tep_hoc, tep_kynang, tep_loi, tep_phuluc
from maychu.hethong.mohinh import quytac

# QĐ639 cột A – nguyên văn nhật ký chung dòng QĐ639 + bảng chữ dòng 104
Q10 = "Đầu tệp · Thiếu loại tệp (kieu)"
Q11 = "Đầu tệp · Thiếu khối khai báo mở đầu bằng dòng ---"
Q12 = 'Thân · Thiếu dòng tiêu đề "# " hoặc mốc "## Phần 1." (tệp quy tắc chung)'
Q13 = 'Dòng 2 · Loại tệp (kieu) "skill" không nhận – chỉ nhận kynang, quytac_chung, phuluc, quytac_hoc'
Q14 = 'Dòng 3 · Mã (ma) "phan-tich-thu" đã dùng cho Phụ lục'
Q15_TEN = "Dòng 4 · Thiếu tên kỹ năng (ten)"
Q15_MOTA = "Dòng 5 · Mô tả (mota) dài 176 ký tự, tối đa 150"
Q15_THAN = "Thân · Dài 12.480 ký tự, tối đa 12.000"
Q15_KHINAO = "Dòng 6 · Khi nào dùng (khinao) thiếu phần Cách làm"


def kiem(chu, ma_da_dung=None):
    return quytac.kiem_khuon(quytac.chuan_chu(chu), ma_da_dung)


class KiemPD26(unittest.TestCase):
    def test_pd26_kiem_khuon(self):
        # (11) không mở đầu bằng khối ---
        self.assertEqual([x["chu"] for x in kiem("# Tiêu đề\nthân\n")], [Q11])
        self.assertEqual([x["chu"] for x in kiem("---\nkieu: kynang\nkhông đóng khối\n")], [Q11])
        # (10) khối không có kieu
        self.assertEqual(kiem("---\nma: a\nten: b\n---\nthân"), [{"dong": "Đầu tệp", "ma_loi": "thieu_kieu", "chu": Q10}])
        # (13) kieu lạ – báo đúng dòng
        self.assertEqual(kiem("---\nkieu: skill\nma: a\n---\nthân"), [{"dong": 2, "ma_loi": "kieu_la", "chu": Q13}])
        # (12) quy tắc chung thiếu tiêu đề / mốc
        self.assertEqual([x["chu"] for x in kiem(tep_loi().replace("## Phần 1.", "## Mục 1."))], [Q12])
        # (14) ma trùng loại khác – báo đúng dòng
        self.assertEqual(kiem(tep_kynang(), {"phan-tich-thu": "phuluc"}),
                         [{"dong": 3, "ma_loi": "ma_trung", "chu": Q14}])
        self.assertEqual(kiem(tep_kynang(), {"phan-tich-thu": "kynang"}), [])   # cùng loại = bản mới, không phải trùng
        # (15) lỗi từng dòng
        self.assertEqual([x["chu"] for x in kiem(tep_kynang(ten=""))], [Q15_TEN])
        self.assertEqual([x["chu"] for x in kiem(tep_kynang(mota="m" * 176))], [Q15_MOTA])
        self.assertEqual([x["chu"] for x in kiem(tep_kynang(than="t" * 12_480))], [Q15_THAN])
        self.assertEqual(len(quytac.doc_dau_tep(tep_kynang(than="t" * 12_000))["than"]), 12_000)
        self.assertEqual(kiem(tep_kynang(than="t" * 12_000)), [])                # đúng 12.000 → nhận
        self.assertEqual(kiem(tep_kynang(mota="m" * 150)), [])
        self.assertEqual([x["chu"] for x in kiem(tep_kynang(khinao="Hành động – viết · Đối tượng – kho"))], [Q15_KHINAO])
        # 05 tệp mẫu theo khuôn QĐ630 đều đạt
        for chu in (tep_kynang(), tep_loi(), tep_phuluc(), tep_hoc()):
            self.assertEqual(kiem(chu), [], chu[:40])

    def test_pd26_kieu_vi_tri_bat_ky_truong_la_bo_qua(self):
        """Đính chính QĐ630: `kieu` ở vị trí bất kỳ trong khối (dòng 5 → nhận); trường lạ của kho tài liệu bỏ qua."""
        chu = "\n".join(["---", "ma: viet-thu", "ten: Viết thử", "mota: Mô tả.", "kieu: kynang",
                         "khinao: Hành động – viết · Đối tượng, mảng – kho · Cách làm – bước", "khoi: 2.Bonao_UNI",
                         "trang_thai: Đã duyệt", "luu_y: nội bộ", "---", "", "# Viết thử", "thân"])
        self.assertEqual(kiem(chu), [])
        d = quytac.doc_dau_tep(chu)
        self.assertEqual(d["truong"]["kieu"], ("kynang", 5))
        self.assertEqual(sorted(d["truong"]), ["khinao", "kieu", "ma", "mota", "ten"])   # chỉ đọc 05 trường
        self.assertEqual(d["than"], "\n# Viết thử\nthân")                               # khối đầu tệp bị cắt
        for bo in ("kieu:", "khoi:", "trang_thai", "luu_y", "---"):
            self.assertNotIn(bo, d["than"])

    def test_pd26_luat_ma(self):
        """CDA SOAT-PD-0110c-CDA + CPO PD26-DIEUKIEN: kỹ năng chỉ a–z 0–9 `-`; quy tắc giữ khuôn có chữ hoa; mọi loại cấm `@`."""
        for ma in ("bao-cao-tu-duy-ceo", "phan-tich-du-lieu-nghiep-vu", "viet-quy-trinh-cong-viec"):
            self.assertEqual(kiem(tep_kynang(ma=ma)), [], ma)                        # 03 kỹ năng lõi khớp
        for ma in ("phan@tich", "Phan-tich", "phan_tich", "phân-tích"):
            loi = kiem(tep_kynang(ma=ma))
            self.assertEqual([(x["dong"], x["ma_loi"]) for x in loi], [(3, "ma_sai")], ma)   # báo đúng dòng 3
        self.assertEqual(kiem(tep_loi(ma="UNI-QT-AI-10")), [])
        self.assertEqual(kiem(tep_hoc(ma="UNI-QT-HOC-10")), [])
        for chu in (tep_loi(ma="UNI@QT"), tep_hoc(ma="HOC@1"), tep_phuluc(ma="PL@1")):
            self.assertEqual([(x["dong"], x["ma_loi"]) for x in kiem(chu)], [(3, "ma_sai")])
        self.assertEqual([x["ma_loi"] for x in kiem(tep_phuluc(ma="../ra-ngoai"))], ["ma_sai"])   # tên tệp phụ lục an toàn
        self.assertEqual([x["ma_loi"] for x in kiem(tep_kynang(ma=""))], ["thieu_ma"])

    def test_pd26_chuan_hoa_va_byte_la(self):
        self.assertEqual(kiem(("﻿" + tep_kynang()).replace("\n", "\r\n")), [])   # BOM, CRLF: chuẩn hóa im lặng
        with self.assertRaises(ValueError):
            quytac.chuan_chu(b"\xff\xfe\x00k")


class KiemPD26MaTrungTrenMay(NenP7):
    def test_pd26_ma_trung_khac_loai_tren_may(self):
        """`ma` duy nhất trên cả 04 loại (QĐ630 luật 4): kỹ năng đã có → quy tắc cùng `ma` bị từ chối, báo (14)."""
        self.can_git()
        from maychu.hethong.mohinh import kynang
        self.assertNotIn("loi", kynang.tai_len(tep_kynang(ma="pl-thu").encode(), self.ng, self.dl))
        kq = kynang.tai_len(tep_phuluc(ma="pl-thu").encode(), self.ng, self.dl)
        # 0.11.0 P12 PD39 (QĐ644 (2) "máy đề xuất ma khi trùng", QĐ645 (08) + nút "Dùng mã này"): dòng lỗi thêm cách sửa
        self.assertEqual(kq["loi"], [{"dong": 3, "ma_loi": "ma_trung", "chu": 'Dòng 3 · Mã (ma) "pl-thu" đã dùng cho Kỹ năng',
                                      "cach_sua": 'Đề xuất mã chưa dùng: "pl-thu-2".', "sua": "dung_ma", "ma_de_xuat": "pl-thu-2"}])
        self.assertFalse((self.dl / "bonao" / "Quytac_Chung_AI" / "pl-thu.md").exists())


if __name__ == "__main__":
    unittest.main()
