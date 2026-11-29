"""Khung dùng chung của bài kiểm 0.11.0 P8 (PD31–PD34): 03 kỹ năng mẫu viết riêng cho bài kiểm (chữ giả, không chép tài
liệu thiết kế nội bộ), 01 kỹ năng đã ngừng; tải lên qua `kynang.tai_len` như màn 27. Dòng stream-json giả của Claude."""
import json

from kiemthu.ban0110.khung_p7 import NenP7, tep_kynang

MAU = (
    ("phan-tich-du-lieu-nghiep-vu", "Phân tích dữ liệu nghiệp vụ",
     "Phân tích số liệu bán hàng, chi phí, dòng tiền; tách nguyên nhân chênh lệch, nêu việc cần làm.",
     "Hành động – phân tích, so sánh, tìm nguyên nhân · Đối tượng – doanh thu, lợi nhuận, chi phí, dòng tiền, quảng cáo"
     " · Cách làm – số kỳ này so kỳ trước và kế hoạch"),
    ("viet-quy-trinh-cong-viec", "Viết quy trình công việc",
     "Viết, chuẩn hóa, soát quy trình công việc: rõ người, việc, hạn, ngoại lệ.",
     "Hành động – viết, lập, chuẩn hóa, soát quy trình · Đối tượng – đơn hàng, hoàn hủy, nhập hàng, kho · Cách làm – từng"
     " bước, ai làm, bao lâu, biểu mẫu"),
    ("bao-cao-tu-duy-ceo", "Báo cáo theo tư duy CEO",
     "Viết báo cáo cho chủ công ty: kết luận trước, số liệu sau, đề xuất có người, có hạn.",
     "Hành động – báo cáo, tóm tắt, trình bày · Đối tượng – tình hình kinh doanh, kết quả tuần, giám đốc · Cách làm –"
     " kết luận trước, bảng số"),
)
NGUNG = ("ke-hoach-quang-cao", "Kế hoạch quảng cáo", "Lập kế hoạch quảng cáo trên sàn.",
         "Hành động – lập kế hoạch · Đối tượng – quảng cáo · Cách làm – ngân sách theo tuần")


def than(ma: str) -> str:
    return f"# Thân {ma}\n\nBước 1 của {ma}.\n"


class NenP8(NenP7):
    def nap_mau(self, co_ngung: bool = True) -> None:
        from maychu.hethong.mohinh import kynang
        for ma, ten, mota, khinao in MAU + ((NGUNG,) if co_ngung else ()):
            kq = kynang.tai_len(tep_kynang(ma=ma, ten=ten, mota=mota, khinao=khinao, than=than(ma)).encode(), self.ng, self.dl)
            self.assertNotIn("loi", kq, kq)
        if co_ngung:
            self.assertEqual(kynang.ngung(NGUNG[0], self.ng, self.dl), {"trangthai": "ngung"})


def dong_read(id_: str, duong: str, ok: bool = True, co_ket_qua: bool = True) -> list[str]:
    """02 dòng stream-json của Claude: khối `tool_use` Read + (tùy) `tool_result` cùng `tool_use_id`."""
    ra = [json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": id_, "name": "Read", "input": {"file_path": duong}}]}})]
    if co_ket_qua:
        ra.append(json.dumps({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": id_, "content": "nội dung" if ok else "lỗi", "is_error": not ok}]}}))
    return ra


def dong_ket(chu: str = "ok") -> str:
    return json.dumps({"type": "result", "subtype": "success", "result": chu, "usage": {"input_tokens": 1, "output_tokens": 1}})
