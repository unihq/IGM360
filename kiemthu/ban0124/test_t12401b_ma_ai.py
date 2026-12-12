"""Bài kiểm 0.12.4 T124-01(b) – mã mục AI trả kèm dấu neo "^" (chạy AI thật 12/12/2026, ca G5: câu gửi AI ghi
"[Mục ^tt-00008 …]", Claude trả "ma":"^tt-00008" → mẻ rà QĐ507 bỏ cả mẻ). CPO duyệt sửa (QĐ723, phạm vi QĐ507 / QĐ601):
bỏ "^" đầu mã tại chỗ đọc – mẻ rà `chon_ra`, mẻ học `chon_thao_tac` (trung_voi, thay_cho, mau_thuan_voi, lien_ket).
Cả 02 dạng có / không "^" cho cùng kết quả. Gọi hàm thật, dữ liệu trong bộ nhớ; 0 mạng, 0 CLI, 0 tệp.
"""
import unittest
from types import SimpleNamespace

from maychu.hethong.mohinh import hoc

NGAY = "2026-12-12"


def g_ra():
    doan = ["Phi san Shopee thang 12 la 8 phan tram", "Gia si ao thun la 90000 dong"]
    hoi = [{"ma": m, "loai": "trithuc", "noidung": nd, "nguon_moi": "tài liệu B (bản mới)", "doan": doan, "nhan": [],
            "lienket": [], "dotin": 2}
           for m, nd in (("tt-00008", "Phí sàn Shopee 8%"), ("tt-00009", "Giá sỉ áo thun 85.000 đ"),
                         ("tt-00010", "Kho Bình Dương nghỉ chủ nhật"))]
    return {"hoi": hoi, "khong_ai": [], "con": 0}


def kq_ra(dau):
    return {"ket_qua": [
        {"ma": dau + "tt-00008", "viec": "giu", "trich": "Phi san Shopee thang 12 la 8 phan tram"},
        {"ma": dau + "tt-00009", "viec": "sua", "noidung_moi": "Giá sỉ áo thun là 90.000 đ",
         "trich": "Gia si ao thun la 90000 dong"},
        {"ma": dau + "tt-00010", "viec": "het"}]}


def hien():
    m = lambda ma, nd: SimpleNamespace(ma=ma, loai="trithuc", noidung=nd, den=None, khoa=False, thay=None)   # noqa: E731
    return {"tt-00001": m("tt-00001", "Kho chính ở Dĩ An"), "tt-00002": m("tt-00002", "Phí ship nội thành 30.000 đồng"),
            "tt-00003": m("tt-00003", "Giá bán tối thiểu bằng giá vốn"), "tt-00004": m("tt-00004", "Shop nghỉ Tết 05 ngày")}


def kq_hoc(dau):
    return {"quyet_dinh": [
        {"noidung": "Kho chính ở Dĩ An", "trich": "kho chính ở dĩ an", "trung_voi": dau + "tt-00001"},
        {"noidung": "Phí ship nội thành 35.000 đồng", "trich": "phí ship nội thành tăng 35.000", "thay_cho": dau + "tt-00002"},
        {"noidung": "Giá bán tối thiểu bằng giá vốn cộng 10%", "trich": "giá bán tối thiểu cộng 10%",
         "mau_thuan_voi": dau + "tt-00003"},
        {"noidung": "Nghỉ Tết từ 28 tháng Chạp", "trich": "nghỉ tết từ 28 tháng chạp", "lien_ket": dau + "tt-00004"}]}


G_HOC = {"anh": ["kho chính ở dĩ an nhé", "phí ship nội thành tăng 35.000 từ tháng sau", "giá bán tối thiểu cộng 10% nhé",
                 "nghỉ tết từ 28 tháng chạp"], "co_bam": set()}


class KiemMaAi(unittest.TestCase):
    def test_ma_ai(self):
        for vao, ra in (("^tt-00008", "tt-00008"), ("tt-00008", "tt-00008"), (" ^ tt-00008 ", "tt-00008"),
                        ("^^tt-00008", "^tt-00008"), (None, None), (7, 7), ("", "")):
            self.assertEqual(hoc._ma_ai(vao), ra, vao)

    # Mẻ rà: có / không "^" → cùng thao tác (giữ đổi nguồn, sửa, hết)
    def test_me_ra_hai_dang(self):
        kq = {dau: hoc.chon_ra(kq_ra(dau), g_ra()) for dau in ("", "^")}
        self.assertEqual(kq[""], kq["^"])
        tt, dem = kq["^"]
        self.assertEqual(dem, {"giu": 1, "sua": 1, "het": 1})
        self.assertEqual([next(iter(x)) for x in tt], ["doi_nguon", "sua", "go"])
        self.assertEqual((tt[0]["doi_nguon"], tt[1]["sua"], tt[2]["go"]), ("tt-00008", "tt-00009", "tt-00010"))

    # Mã lạ vẫn bị loại; 01 mã gửi 02 lần (có và không "^") chỉ tính 01 lần
    def test_me_ra_ma_la(self):
        d = {"ket_qua": [{"ma": "^tt-99999", "viec": "het"}, {"ma": "tt-00010", "viec": "het"}, {"ma": "^tt-00010", "viec": "het"},
                         {"ma": ["tt-00008"], "viec": "het"}, "tt-00009"]}
        tt, dem = hoc.chon_ra(d, g_ra())
        self.assertEqual(tt, [{"go": "tt-00010"}])
        self.assertEqual(dem["het"], 1)

    # Mẻ học: trung_voi / thay_cho / mau_thuan_voi / lien_ket có / không "^" → cùng thao tác, mã ghi không kèm "^"
    def test_me_hoc_hai_dang(self):
        kq = {dau: hoc.chon_thao_tac(kq_hoc(dau), G_HOC, hien(), set(), NGAY) for dau in ("", "^")}
        self.assertEqual(kq[""], kq["^"])
        tt, dem = kq["^"]
        self.assertEqual((dem["gop"], dem["sua"], dem["mt"]), (1, 1, 1))
        self.assertEqual(tt[0]["sua"], "tt-00002")
        self.assertEqual(tt[1]["them"]["lienket"], ["trithuc#^tt-00003"])
        self.assertIn("tt-00003", tt[2]["them"]["noidung"])
        self.assertNotIn("^tt-00003", tt[2]["them"]["noidung"].replace("#^tt-00003", ""))
        self.assertEqual(tt[3]["them"]["lienket"], ["trithuc#^tt-00004"])
        self.assertEqual(len(tt), 4)


class KiemDoanDau(unittest.TestCase):
    """chimuc.tim `doan_dau=False` (mẻ rà): tài liệu ưu tiên không có đoạn khớp → không lấy đoạn đầu; mặc định (đường ghim
    của trò chuyện, T124-12) giữ nguyên. Giả lập ứng viên như bài T124-12 – 0 chỉ mục thật."""

    def test_doan_dau(self):
        from unittest import mock
        from maychu.dulieu import chimuc

        def r(i, h16, nd):
            return (i, h16, "N", "", 1, 2, nd, 0)
        ung = [r(1, "A", "doanh thu shop"), r(4, "C", "doanh thu shop")]
        with mock.patch.object(chimuc, "_h16_hop_le", return_value=["A", "C", "D"]), \
                mock.patch.object(chimuc, "_ung_vien", return_value=ung), \
                mock.patch.object(chimuc, "_doan_dau", return_value=[r(9, "D", "đầu tệp")]) as dd:
            mac = chimuc.tim("chung", "doanh thu shop", ["N"], toi_da=3, uu_tien={"D"})
            ra = chimuc.tim("chung", "doanh thu shop", ["N"], toi_da=3, uu_tien={"D"}, doan_dau=False)
        self.assertIn(9, [d["id"] for d in mac["doan"]])
        self.assertNotIn(9, [d["id"] for d in ra["doan"]])
        self.assertEqual([d["h16"] for d in ra["doan"] if d["h16"] == "D"], [])
        self.assertEqual(dd.call_count, 1)


if __name__ == "__main__":
    unittest.main()
