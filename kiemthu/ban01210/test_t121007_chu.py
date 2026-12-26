"""T1210-07 (QĐ1035, QĐ1091): 19 câu chữ cũ đã thay đúng cột Đề xuất; câu cũ không còn ở phần mềm. Vế sau của câu "Rút thân" giữ theo QĐ645."""
import unittest
from pathlib import Path

from maychu.hethong.caidat import thongso
from maychu.hethong.mohinh import docchu, quytac

MAYCHU = Path(quytac.__file__).resolve().parents[2]
CHU = {
    "kieu_gan": 'Máy đổi loại tệp (kieu) "{gt}" thành "{k}".',
    "kieu_la": "Sửa loại tệp (kieu) thành 01 trong 04 loại trên.",
    "ten_tu_than": 'Máy lấy dòng tiêu đề trong tệp làm tên (ten): "{ten}".',
    "thieu_ten": "Thêm dòng tên (ten) vào đầu tệp.",
    "thieu_ma": "Thêm dòng mã (ma) vào đầu tệp.",
    "tieu_de": 'Máy thêm dòng tiêu đề "# {td}" vào đầu thân.',
    "thieu_moc": 'Thêm dòng "## Phần 1." trước phần gửi AI rồi tải lại.',
    "khong_khoi_dau": "Thêm vào đầu tệp: dòng ---, loại tệp (kieu), mã (ma), tên (ten), mô tả (mota), khi nào dùng (khinao), rồi dòng ---.",
    "thieu_mota": "Thêm dòng mô tả (mota), tối đa 150 ký tự.",
    "khinao": "Viết khi nào dùng (khinao) đủ 03 phần: Hành động – … · Đối tượng – … · Cách làm – …",
    "khong_doc_duoc": "Lưu lại tệp dạng UTF-8 rồi tải lên.",
    "than_dai_som": "Rút thân còn dưới {toida} ký tự. Thân là cách làm của Chủ – người sửa, AI không rút.",
    "ly_do_than": "bản viết lại đổi cả phần phải giữ nguyên",
    "ly_do_khuon": "bản viết lại sai khuôn ở tên, mô tả hoặc khi nào dùng",
    "ly_do_loi": "bản viết lại vẫn còn lỗi ({loi})",
}
CU = ("04 giá trị trên", 'từ dòng "# " đầu thân', "vào khối đầu tệp.", 'Thêm mốc "## Phần 1."', "Thêm khối đầu tệp:", "Thêm dòng mota", '"Viết đủ 03 phần', "Lưu tệp theo mã UTF-8", "Rút thân xuống dưới",
      "tách các mục dài sang phụ lục", "Rút gọn các mục không gửi AI", '"bản AI viết', "MB đầu sau khi giải nén", "đổi được giọng đọc")


class KiemMuoiChinCau(unittest.TestCase):
    def test_dung_chu_da_duyet(self):
        self.assertEqual({k: quytac.CHU_SUA_TAM[k] for k in CHU}, CHU)
        self.assertEqual(thongso.CHU_QUYTAC_TAM["Q24_sua"], "Tách mục dài sang phụ lục rồi tải lại. AI đọc phụ lục khi cần.")
        self.assertEqual(thongso.CHU_QUYTAC_TAM["Q25_som_sua"], "Rút gọn mục Cách dùng, Lịch sử rồi tải lại. 02 mục này không gửi AI.")
        self.assertEqual(docchu.CHU_DINHKEM["cat_giainen"], "{ten}: tệp quá lớn, chỉ đọc {n} MB nội dung đầu.")
        self.assertIn("khoa: 'Chỉ tài khoản Chủ đổi giọng đọc',", (MAYCHU / "web/giaodien/app.js").read_text(encoding="utf-8"))

    def test_loi_khuon_ghi_dung_loai(self):
        """QĐ781: dòng lỗi thiếu tên ghi rõ loại tệp; thiếu mục Khi nào dùng gọi đúng tên mục."""
        def chu(kieu):
            return [x["chu"] for x in quytac.kiem_khuon(f"---\nkieu: {kieu}\nma: thu-mau\nmota: Mô tả mẫu\n---\n# Mẫu\n\n## Phần 1. Mẫu\n")]
        for kieu, loai in (("kynang", "kỹ năng"), ("phuluc", "phụ lục"), ("quytac_chung", "bộ quy tắc chung"), ("quytac_hoc", "bản nền quy tắc học")):
            self.assertIn(f"Đầu tệp · Thiếu tên {loai} (ten)", chu(kieu))
            self.assertEqual("Đầu tệp · Thiếu mục Khi nào dùng (khinao)" in chu(kieu), kieu in ("kynang", "phuluc"), kieu)

    def test_khong_con_cau_cu(self):
        con = [(p.name, c) for p in MAYCHU.rglob("*") if p.suffix in (".py", ".js", ".html") for t in [p.read_text(encoding="utf-8")] for c in CU if c in t]
        self.assertEqual(con, [])


if __name__ == "__main__":
    unittest.main()
