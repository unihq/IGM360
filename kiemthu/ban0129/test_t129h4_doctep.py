"""Bài kiểm 0.12.9 T129-H3, H4 – việc đọc tệp: máy chép số từ tệp gốc theo cách tách của AI rồi tự kiểm (QĐ903, QĐ905, QĐ35, QĐ460).

AI giả, Drive giả, tệp giả dựng trong bài, 0 mạng, 0 CLI. Chốt: chép đủ mọi hàng của tệp gốc, không đọc đủ thì không cho ghi; máy quyết còn phải hỏi
hay không; câu trả lời chép ra còn sót thì cho AI sửa, giữ câu tốt nhất; câu trả lời bị cắt thì xin viết gọn 01 lần, không hỏi lại y nguyên."""
import copy
import json
import time
from unittest import mock

from kiemthu.ban0129.test_t129h2_doctep import BANG, CT, NenDoc, sua
from maychu.hethong import doctep
from maychu.hethong.mohinh import congai, docchu

SOT = sua("khoi", 0, "hang_cuoi", gt=2)        # bỏ sót hàng 3


def nhieu_hang(n: int, shop: str = "AB") -> bytes:
    """`n` hàng số liệu, mỗi hàng 01 đơn; các shop xen nhau, mỗi ngày mỗi shop 01 hàng, từ 01/01/2000 (năm ngoài 2000–2099 phải hỏi)."""
    from datetime import date, timedelta
    d0 = date(2000, 1, 1)
    ds = "".join(f"{(d0 + timedelta(days=i // len(shop))).strftime('%d/%m/%Y')},Shop {shop[i % len(shop)]},{i + 1},1\n" for i in range(n))
    return ("Ngày,Gian hàng,GMV (RM),Đơn\n" + ds).encode()


class KiemChepThu(NenDoc):
    AI_TRA_LOI = False

    def setUp(self):
        super().setUp()
        self.sql_ghi("UPDATE shop SET hieuluc_tu = '1990-01-01'")

    def sql_ghi(self, lenh):
        from maychu.hethong import congnap
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute(lenh))

    def luu(self):
        return json.loads(self.g02()[-1][4])

    def test_so_dong_va_nguon_tep(self):
        kq = self.doc(self.lo_moi(), CT | {"nguon_tep": "tiktok"})
        self.assertEqual((kq["trangthai"], kq["so_dong"], kq["so_cau"], kq["duoc_ghi"], kq["luot"]), ("xem", 2, 0, True, 1))
        self.assertEqual(self.luu()["cach_tach"]["nguon_tep"], "tiktok")
        self.doc(self.lo_moi(BANG + b"\n", "b.csv"), CT | {"nguon_tep": "lazada"})
        self.assertEqual(self.luu()["cach_tach"]["nguon_tep"], "khac", "nơi lập tệp lạ thì coi là không rõ")

    def test_may_quyet_dinh_co_hoi_hay_khong(self):
        """Tệp không ghi loại tiền, tên shop lạ: máy hỏi dù AI không nêu câu nào."""
        kq = self.doc(self.lo_moi(BANG.replace(b"GMV (RM)", b"GMV").replace(b"16/12/2026,Shop A", b"16/12/2026,Shop La")), CT)
        self.assertEqual((kq["trangthai"], kq["ly_do"], kq["duoc_ghi"], kq["luot"]), ("hoi", "cho_chu", False, 1), "chỗ thiếu ở tệp thì AI sửa cũng không ra")
        self.assertEqual([q["ma"] for q in self.luu()["cau"]], ["CH3"])
        kq = self.doc(self.lo_moi(BANG.replace(b"16/12/2026,Shop A", b"16/12/2026,Shop La"), "c.csv"), CT)
        q, = self.luu()["cau"]
        self.assertEqual((q["ma"], q["ten"], q["so_dong"], q["hang"], kq["so_dong"]), ("CH8", "Shop La", 1, [3], 2), "dòng đang chờ trả lời vẫn tính vào số dòng")

    def test_shop_ngung_va_ngay_bat_dau(self):
        self.sql_ghi("UPDATE shop SET trangthai = 'ngung', hieuluc_tu = '2026-12-15' WHERE id = 's1'")
        self.sql_ghi("UPDATE shop SET hieuluc_tu = '2026-12-18' WHERE id = 's2'")
        self.doc(self.lo_moi(BANG.replace(b"\nT", b"\n17/12/2026,Shop B,5,1\nT").replace(b"2240,5", b"2245,6")), CT)
        self.assertEqual([(q["ma"], q["hang"]) for q in self.luu()["cau"]], [("CH8", [3])])      # số trước ngày bắt đầu: máy theo bản khai đầu tiên, không hỏi (QĐ935)

    def test_chep_ra_con_sot_thi_cho_sua(self):
        lo = self.lo_moi()
        kq = self.doc(lo, SOT, CT)
        self.assertEqual((kq["trangthai"], kq["luot"], kq["so_dong"]), ("xem", 2, 2))
        de = self.goi[1][0]
        self.assertIn("có số mà bị bỏ ngoài", de)
        ly = de[de.index("Câu trả lời trước chưa dùng được"):]
        self.assertIn("3", ly)
        for chu in ("Shop A", "990", "16/12/2026", "Gian hàng"):
            self.assertNotIn(chu, ly, "lý do chỉ nêu vị trí")

    def test_sua_khong_tot_hon_thi_giu_cau_truoc(self):
        lo = self.lo_moi()
        te = sua("khoi", 0, "hang_cuoi", gt=2)
        te["khoi"][0]["cot"] = te["khoi"][0]["cot"][:3]
        for tra, luot, cuoi in (((SOT, SOT), 2, 4), ((SOT, te), 2, 4), ((SOT, {"chu": "hỏng"}, CT), 3, 4), ((SOT, {"loi": "x", "bo_qua": []}), 2, 4)):
            with self.subTest(luot=luot, tra=str(tra[-1])[:30]):
                kq = self.doc(lo, *tra)
                self.assertEqual((kq["luot"], len(self.luu()["cach_tach"]["khoi"][0]["cot"])), (luot, cuoi))
        self.assertEqual(self.tep_tam(), [], "tệp tạm đã xóa")

    def test_cau_tra_loi_bi_cat(self):
        """Chạm trần độ dài: lượt sau xin viết gọn, chỉ xin 01 lần; vẫn bị cắt thì giữ lô, không gọi thêm."""
        dai = {"chu": json.dumps(CT)[:200], "bi_cat": True}
        hong = {"loi": "Mọi nguồn AI đều chưa dùng được", "bo_qua": [{"nguon": "gói 1", "lydo": "lỗi", "bi_cat": True}]}
        for ten, cat in (("chữ nhận được là phần đầu", dai), ("hãng báo lỗi", hong)):
            with self.subTest(ten):
                lo = self.lo_moi(BANG + b"\n" * (cat is hong), f"{len(ten)}.csv")
                kq = self.doc(lo, cat, CT)
                self.assertEqual((kq["trangthai"], kq["luot"]), ("xem", 2))
                self.assertNotIn(doctep._GON, self.goi[0][0])
                self.assertIn(doctep._GON, self.goi[1][0])
                kq = self.doc(lo, cat)
                self.assertEqual((kq["trangthai"], kq["ly_do"], kq["loi_ma"], kq["luot"], kq["doc_lai"]), ("giu", "ai_loi", "traloi_dai", 2, True))
                kq = self.doc(lo, SOT, cat)
                self.assertEqual((kq["trangthai"], kq["luot"]), ("hoi", 2), "đã có câu dùng được thì giữ câu đó")
        kq = self.doc(lo, {"chu": json.dumps(CT), "bi_cat": True})
        self.assertEqual((kq["trangthai"], kq["luot"]), ("xem", 1), "đã đủ JSON thì dùng")

    def test_tep_tren_5000_hang(self):
        """AI chỉ xem 5.000 hàng đầu, máy chép đủ mọi hàng của tệp gốc."""
        for n in (5_000, 5_001, 6_200):
            with self.subTest(n):
                kq = self.doc(self.lo_moi(nhieu_hang(n), f"{n}.csv"), sua("khoi", 0, "hang_tong", gt=[]) if n < 5_000 else self.toi_het(n))
                self.assertEqual((kq["trangthai"], kq["so_dong"], kq["duoc_ghi"], kq["chua_doc"], kq["luot"]), ("xem", n, True, [], 1), self.luu())

    @staticmethod
    def toi_het(n):
        """AI ghi hàng cuối theo phần nó nhìn thấy."""
        ct = copy.deepcopy(CT)
        ct["khoi"][0].update(hang_cuoi=min(n + 1, 5_000), hang_tong=[])
        return ct

    def test_khong_doc_du_thi_khong_cho_ghi(self):
        lo = self.lo_moi(nhieu_hang(5_400), "lon.csv")
        with mock.patch.object(docchu, "BANG_O_TOIDA", 21_000):       # đủ cho phần AI xem, không đủ cho cả tệp
            kq = self.doc(lo, self.toi_het(5_400))
        self.assertEqual((kq["so_dong"], kq["duoc_ghi"], [x["lydo"] for x in kq["chua_doc"]]), (0, False, ["cham_tran"]))
        self.assertEqual(kq["chua_doc"][0]["hang"], 5_401 - 21_000 // 4, "nêu đúng số hàng chưa đọc, tính cả hàng tiêu đề")

    def test_tep_lon_do_thoi_gian(self):
        lo, goc = self.lo_moi(nhieu_hang(20_000, "ABC"), "to.csv"), doctep._shop          # 02 shop thì 20.000 hàng vượt quá hôm nay: thêm Shop C
        with mock.patch.object(doctep, "_shop", side_effect=lambda t: [*(ds := goc(t)), next(s for s in ds if s["ma"] == "S1") | {"ma": "S3", "ten": "Shop C"}]):
            t0 = time.perf_counter()
            kq = self.doc(lo, self.toi_het(20_000))
        giay = time.perf_counter() - t0
        self.assertEqual((kq["so_dong"], kq["trangthai"]), (20_000, "xem"))
        self.assertLess(giay, 60)
        print(f"\n[H3] 20.000 hang: {giay:.1f} giay")

    def test_danh_sach_dai_chi_luu_phan_dau(self):
        self.doc(self.lo_moi(nhieu_hang(1_000).replace(b"GMV (RM)", b"GMV"), "nghin.csv"), sua("khoi", 0, "hang_tong", gt=[]))
        q, = self.luu()["cau"]
        self.assertEqual((q["ma"], q["so_dong"], q["so_hang"], len(q["hang"])), ("CH3", 1_000, 1_000, doctep.MUC_TOIDA))


class KiemNhanLoiCat(NenDoc):
    def test_chu_loi_cua_hang(self):
        for chu, dat in (("stream disconnected before completion: Incomplete response returned, reason: max_output_tokens", True),
                         ("API Error: Claude's response exceeded the 32000 output token maximum.", True), ("quá giờ", False), ("", False), (None, False)):
            with self.subTest(chu):
                self.assertEqual(congai.bi_cat(chu), dat)
