"""Bài kiểm 0.12.5 T125-01 – lệnh `/memory` (QĐ546 (8) "/memory nối bộ não"; QĐ483 chỉ Chủ): mục lục sổ tri thức của bộ
não đang chọn – bộ não của cuộc đang mở (thư mục có bộ não → bộ não đó, không → chung), không có cuộc → chung. Chỉ mục còn
hiệu lực, "luôn gửi" trước, mỗi loại tối đa 20 mục. Chỉ đọc: 0 commit, 0 F04. 02 vai: Chủ, nhân viên. Đường gọi thật
`GET /api/bonao/mucluc` (0 mạng, 0 CLI, dữ liệu tạm).
"""
import unittest

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao, ketnoi, maso, muigio, trithuc
from maychu.hethong.mohinh import sotrithuc


class KiemT12501(NenP7):
    def setUp(self):
        super().setUp()
        self.can_git()
        self.c = self.khach("chu")
        self.ngay = muigio.hom_nay(self.dl)
        kq = trithuc.ap_dung("chung", [
            {"them": {"loai": "trithuc", "noidung": "Hóa đơn từ 5 triệu phải chuyển khoản", "nguon": "người dùng ghi", "dotin": 2}},
            {"them": {"loai": "trithuc", "noidung": "Phí sàn tăng từ tháng sau", "nguon": "người dùng ghi", "dotin": 2}},
            {"them": {"loai": "suthat", "noidung": "Kho nghỉ <b>chủ nhật</b>", "nguon": "x", "dotin": 2}}],
            self.ngay, "hoc: mẫu", self.dl)
        self.m1, self.m2, self.m3 = kq["ma_moi"]

    def sql(self, cau, *ts):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute(cau, ts).fetchall()
        finally:
            cn.close()

    def cuoc(self, nguoi=None, nhom=None):
        ma = maso.tao()
        self.sql("INSERT INTO hoithoai (id, nguoidung_id, nhom_id, trangthai, loai) VALUES (?, ?, ?, 'dung', 'troly')", ma, nguoi or self.ng, nhom)
        return ma

    def log(self, ma="chung"):
        return self.git("-C", ma, "log", "--format=%s").splitlines()

    def get(self, c=None, **ts):
        return (c or self.c).get("/api/bonao/mucluc", params=ts)

    # Không có cuộc → bộ não chung; đủ 04 loại theo thứ tự sổ; chỉ đếm loại có mục; chữ của tệp giữ nguyên (trang thoát HTML)
    def test_chung(self):
        r = self.get()
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual((d["ten_bonao"], d["so"]), ("Bộ não chung", 3))
        self.assertEqual([g["loai"] for g in d["loai"]], list(trithuc.LOAI))
        g = {x["loai"]: x for x in d["loai"]}
        self.assertEqual((g["trithuc"]["so"], g["suthat"]["so"], g["quyetdinh"]["so"], g["cauhoi"]["so"]), (2, 1, 0, 0))
        self.assertEqual(g["suthat"]["muc"], [{"noidung": "Kho nghỉ <b>chủ nhật</b>", "luongui": False, "khoa": False}])
        self.assertEqual(g["trithuc"]["cat"], 0)

    # "Luôn gửi" đứng đầu; mục đã gỡ (hết hiệu lực) không hiện; khóa có dấu
    def test_thu_tu_het_hieu_luc(self):
        p = {"vaitro": "chu", "nguoidung_id": self.ng}
        sotrithuc.luon_gui("chung", self.m1, True, p, self.dl)
        sotrithuc.khoa("chung", self.m2, True, p, self.dl)
        sotrithuc.go("chung", self.m3, None, p, self.dl)
        d = self.get().json()
        g = {x["loai"]: x for x in d["loai"]}
        self.assertEqual([m["noidung"] for m in g["trithuc"]["muc"]], ["Hóa đơn từ 5 triệu phải chuyển khoản", "Phí sàn tăng từ tháng sau"])
        self.assertEqual([(m["luongui"], m["khoa"]) for m in g["trithuc"]["muc"]], [(True, False), (False, True)])
        self.assertEqual((g["suthat"]["so"], d["so"]), (0, 2))

    # Tối đa 20 mục / loại, `cat` = số còn lại; nội dung dài cắt 200 ký tự
    def test_cat(self):
        trithuc.ap_dung("chung", [{"them": {"loai": "cauhoi", "noidung": f"Câu hỏi số {i:02d} " + "x" * 300, "nguon": "x", "dotin": 2}}
                                  for i in range(23)], self.ngay, "hoc: mẫu", self.dl)
        g = {x["loai"]: x for x in self.get().json()["loai"]}["cauhoi"]
        self.assertEqual((g["so"], len(g["muc"]), g["cat"]), (23, 20, 3))
        self.assertTrue(all(len(m["noidung"]) <= 200 and m["noidung"].endswith("…") for m in g["muc"]))

    # Cuộc trong thư mục có bộ não riêng → bộ não đó; cuộc ngoài thư mục → chung
    def test_bonao_theo_cuoc(self):
        self.assertEqual(bonao.tao_bonao("bn-t12501", self.dl), "moi")
        h15 = maso.tao()
        self.sql("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai, bonao) VALUES (?, 'Kế toán', ?, 'dung', 'bn-t12501')", h15, self.ng)
        trithuc.ap_dung("bn-t12501", [{"them": {"loai": "quyetdinh", "noidung": "Chốt sổ ngày 05", "nguon": "x", "dotin": 2}}],
                        self.ngay, "hoc: mẫu", self.dl)
        d = self.get(hoithoai_id=self.cuoc(nhom=h15)).json()
        self.assertEqual((d["ten_bonao"], d["so"]), ("Kế toán", 1))
        self.assertEqual({x["loai"]: x for x in d["loai"]}["quyetdinh"]["muc"][0]["noidung"], "Chốt sổ ngày 05")
        self.assertEqual(self.get(hoithoai_id=self.cuoc()).json()["ten_bonao"], "Bộ não chung")

    # Bộ não của thư mục chưa có tệp sổ → 0 mục (bong bóng hiện câu rỗng)
    def test_rong(self):
        self.assertEqual(bonao.tao_bonao("bn-rong", self.dl), "moi")
        h15 = maso.tao()
        self.sql("INSERT INTO nhom_trochuyen (id, ten, nguoidung_id, trangthai, bonao) VALUES (?, 'Rỗng', ?, 'dung', 'bn-rong')", h15, self.ng)
        d = self.get(hoithoai_id=self.cuoc(nhom=h15)).json()
        self.assertEqual((d["so"], [g["muc"] for g in d["loai"]]), (0, [[], [], [], []]))

    # 02 vai (QĐ483): nhân viên 403 chi_chu, không lộ tên bộ não, không lộ mục
    def test_chi_chu(self):
        r = self.get(c=self.khach("nhanvien"))
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["detail"], {"ma": "chi_chu"})
        self.assertNotIn("Hóa đơn", r.text)

    # Cuộc của người khác / không có / không phải Trợ lý → 404 khong_co_cuoc (người ngoài không biết cuộc có hay không)
    def test_cuoc_nguoi_khac(self):
        for ma in (self.cuoc(nguoi="nguoi-khac"), "khong-co", ""):
            r = self.get(hoithoai_id=ma)
            self.assertEqual((r.status_code, r.json()["detail"]), (404, {"ma": "khong_co_cuoc"}), ma)
            self.assertNotIn("Hóa đơn", r.text)
        cb = maso.tao()
        self.sql("INSERT INTO hoithoai (id, nguoidung_id, trangthai, loai) VALUES (?, ?, 'dung', 'chatbot')", cb, self.ng)
        self.assertEqual(self.get(hoithoai_id=cb).status_code, 404)

    # Chỉ đọc: 0 commit, 0 dòng F04
    def test_chi_doc(self):
        truoc, f04 = self.log(), len(self.f04())
        for _ in range(2):
            self.assertEqual(self.get().status_code, 200)
        self.assertEqual((self.log(), len(self.f04())), (truoc, f04))


if __name__ == "__main__":
    unittest.main()
