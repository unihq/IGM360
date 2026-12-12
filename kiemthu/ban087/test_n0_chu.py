"""Bài kiểm ghim chữ bản 0.8.7 (QĐ358, anh "Duyệt A cả 02"; bảng chữ CDO "Câu Có gì mới 0.8.7" CGM-087b và
"02 câu báo lỗi mới của N0 0.8.7"): VERSION, mục THAYDOI 0.8.7 đúng từng ký tự, 02 câu báo lỗi N2 (không dấu chấm cuối).
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from maychu.dulieu import khoitao, maso
from maychu.hethong.mohinh import trochuyen

GOC = Path(__file__).resolve().parents[2]
C1 = "AI đang trả lời câu hỏi trước. Bạn gửi câu mới khi câu trả lời xong"
C2 = "Câu trả lời này đã xong hoặc không còn chạy. Bạn mở lại cuộc trò chuyện để xem"


class KiemChu087(unittest.TestCase):
    def test_version_va_muc_087_nguyen_van_qd358(self):
        so = tuple(int(x) for x in (GOC / "VERSION").read_text(encoding="utf-8").strip().split("."))
        self.assertGreaterEqual(so, (0, 8, 7))                                    # bản sau giữ mục 0.8.7 nguyên văn (QĐ376)
        dong = (GOC / "THAYDOI.md").read_text(encoding="utf-8").splitlines()
        i = dong.index("## 0.8.7")
        self.assertEqual(dong[i:i + 8], [
            "## 0.8.7",
            "Tóm tắt: Trả lời chạy nền",
            "Nâng dữ liệu: không",
            "- Claude và ChatGPT hiện chữ chạy dần trong lúc trả lời.",
            "- Câu trả lời của AI chạy trên máy chủ: bạn tải lại hoặc đóng trang giữa chừng, câu trả lời vẫn chạy tiếp và tự lưu;"
            " mở lại hội thoại, câu trả lời hiện khi xong.",
            "- Khi phần mềm đang chờ cập nhật, câu hỏi mới chưa được nhận: khung chat báo ngay dưới câu hỏi, câu hỏi vẫn ở ô nhập"
            " để bạn gửi lại sau khi cập nhật xong.",
            "- Phần mềm khởi động lại giữa lúc AI đang trả lời thì hội thoại có tin báo câu trả lời bị ngắt để bạn gửi lại câu"
            " hỏi; tin này không có nút \"Mở Mô hình AI\".",
            "",
        ])                                                                        # QĐ358 (A), đúng từng ký tự
        self.assertEqual(dong[i + 8], "## 0.8.6")
        self.assertLess(dong.index("## 0.8.7"), dong.index("## 0.8.6"))           # mục mới ở đầu

    def test_n2_cau_1_gui_dong_bo_khi_dang_tra_loi(self):
        ma = (GOC / "maychu/hethong/mohinh/trochuyen.py").read_text(encoding="utf-8")
        from maychu.dulieu import hoso   # QĐ598 (2)
        mau = C1.replace("Bạn", "{Gọi}", 1)   # QĐ598 (2)
        self.assertIn('raise DangTraLoi(hoso.ghep_xungho("' + mau + '",', ma)   # QĐ598 (2)
        self.assertEqual(hoso.ghep_xungho(mau), C1)   # QĐ598 (2): mặc định ra đúng câu QĐ358
        self.assertFalse(C1.endswith("."))                                        # báo nổi tự thêm dấu chấm
        js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        self.assertIn("$('#ds-tin').innerHTML = cu.map(tinHtml).join(''); o.value = nd;", js)   # câu hỏi trở lại ô nhập (SUA-BT7: mọi lỗi)

    def test_n2_cau_2_luong_su_kien_khong_con(self):
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        with mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": tam.name, "IGM360_LICH": "tat"}):
            khoitao.tao_het(Path(tam.name))
            khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": maso.tao()}
            self.addCleanup(khoidong.app.dependency_overrides.clear)
            r = TestClient(khoidong.app).get("/api/trochuyen/luot/khong-co/sukien")
        self.assertEqual((r.status_code, r.json()["detail"]), (404, C2))
        self.assertFalse(C2.endswith("."))
        js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        self.assertIn("moHt(D.htId).catch(async () => {", js)                     # chỉ hiện khi tải lại hội thoại cũng lỗi
        self.assertIn("await api('/trochuyen/luot/' + encodeURIComponent(id) + '/sukien'); } catch (e) { bao(cau(e.message), 'loi'); }", js)   # 0.10.1 F8 / PD25: dấu chấm qua cau()

    def test_qd361_cau_bao_mat_ket_noi(self):
        js = (GOC / "maychu/web/giaodien/app.js").read_text(encoding="utf-8")
        cau = "Mất kết nối máy chủ, thao tác này chưa lưu được. Bạn thử lại khi đã nối lại"
        self.assertIn("} catch (e) { S.k = 'matketnoi'; ve();", js)                # dải đỏ giữ như cũ
        from maychu.dulieu import hoso   # QĐ598 (2)
        moc = "const m = new Error((typeof xh === 'function' ? xh : String)('"   # QĐ598 (2)
        i = js.index(moc) + len(moc)   # QĐ598 (2)
        nguon = js[i:js.index("')", i)]                                           # chữ trong mã, U+00A0 viết dạng mã JS
        hien = hoso.ghep_xungho(nguon.replace("\\u00a0", "\u00a0"))   # QĐ598 (2): chữ hiện = mẫu ghép mặc định
        self.assertEqual(hien.replace("\u00a0", " "), cau)                     # QĐ361 (A): đổi U+00A0 về cách thường thì đúng bảng chữ
        self.assertEqual(hien.count("\u00a0"), 1)                                # SUA-NBSP: đúng 01 chỗ
        self.assertIn("nối\u00a0lại", hien)                                     # ở cụm "nối lại" (Phần 3: không tách cụm)
        self.assertFalse(cau.endswith("."))                                         # báo nổi tự thêm dấu chấm
        self.assertEqual(js.count("bao(cau(e.message), 'loi')"), 52)   # +01 0.12.1a T121a-05 (QĐ809, CPO DEM-T121a05 10/12): ngLoi – thẻ Drive màn 11 hiện câu lỗi máy chủ trả về, 0 chữ mới (không thêm dòng 151.Chu_0121a); +01 0.12.0 T120-03 (QĐ807): nút Bật lại tài khoản Hãng khóa (tkBatlai) · +02 0.11.1 T10-12b (QĐ776, Cài đặt › Giọng nói): goiCdLive, goiCdGiong – mất kết nối khi bật Cách gọi / đổi giọng khi gọi; +01 0.11.1 T10-13 (QĐ777): mdlvChon – mất kết nối khi chọn mức suy nghĩ theo loại việc; +01 0.11.0 T10-10b (CPO DEM-087-DUYET): gdDoiGiong – mất kết nối khi đổi giọng đọc; +02 0.11.0 T10-06 (CTO SUA-T1006-CU, CPO DEM-087-DUYET): lvAnhTai, lvAnhGoc – mất kết nối khi tải / bỏ ảnh linh vật; +01 P17 T8-07 (CPO DEM-T807-DUYET): gyDat – bật / tắt gợi ý câu tiếp lỗi máy chủ; +01 P17 T8-07 (CPO DEM-T807-DUYET): /export – xuất lỗi máy chủ; +02 P17 T8-04 (CPO T804-DEM-DUYET): hcXep, hcHuy – lỗi máy chủ; +01 P17 T8-03 (mucChon – chọn mức suy nghĩ lỗi); +01 P17 T8-02 (ghimGui – chọn mô hình lỗi); +02 P15 T6-03 (p15Mo – mở hộp chia sẻ lỗi, p15Bam – thao tác link lỗi); +01 KT-0110-C5B-01 K3 (p14Them nhánh Lưu trữ / Đã xóa – tải thêm lỗi); +01 P14 T5-06 (p14GoTim – tìm máy chủ lỗi); +02 P14 T5-05 (p14Them, p14TinCu – tải thêm cuộc / tin cũ lỗi); +01 QĐ711 P21 dxkBam (Lưu / Từ chối thẻ đề xuất kỹ năng, lỗi khác 404 / 409 / 410 / 422); +01 QĐ718 moCuocTb (mở cuộc từ tin chuông, lỗi khác 404); 0.10.1 F8 / PD25 (CPO chốt): 25 chỗ cũ đổi sang cau() + 02 chỗ có sẵn (dòng 535) –                      # 18 chỗ + 03 chỗ ngăn Chung (QĐ627) + 02 chỗ ngăn Két khóa + 01 chỗ ngăn Thông báo + 01 chỗ ngăn Mức dùng (0.10.0) cùng hiện câu này; +01 QĐ752 P16-09, P16-10 (T7-07 cụm a A25, CPO T707-BAICU-DUYET): ttCx – ghi cảm xúc lỗi; +02 T7-08 PD59, PD60 – tdDung (QĐ358), tdTua (QĐ750, QĐ752)

    def test_khong_con_chu_cu(self):
        for tep in ("maychu/hethong/mohinh/trochuyen.py", "maychu/web/api.py"):
            ma = (GOC / tep).read_text(encoding="utf-8")
            self.assertNotIn("Cuộc trò chuyện đang có câu trả lời chưa xong", ma)
            self.assertNotIn("Không có lượt trả lời này", ma)
        self.assertTrue(issubclass(trochuyen.DangTraLoi, Exception))


if __name__ == "__main__":
    unittest.main()
