"""Bài kiểm 0.11.0 P17 – SUA-N3-T804 (CDO SOAT-T804-GD-2 @bc6ae32, 98.Soatcheo_T804 mục F – N3; CPO SUA-N3-T804, sửa trong T8-06).

N3: trang chỉ có 01 câu chờ mà máy chủ báo hàng đầy (thẻ khác vừa thêm câu). Cũ: chừa chỗ ngay theo hàng của trang → 390 cuộc ngắn
ô nhập bị đẩy 530 → 686, vòng 03 lần không hội tụ, hộp báo cách ô nhập 173, vùng chạm Hủy còn dưới hộp 08 px.
Sửa (CPO): sau 409 `hangcho_day` tải lại hàng chờ từ máy chủ (hcNap) RỒI mới báo + chừa chỗ; chừa chỗ không được làm ô nhập
dịch (QĐ681 (3) đầu màn đứng yên, không đè). 0 chữ mới, 0 bảng, 0 cột. Chạy bằng node với phần tử giả; đo Edge thật ở bam_n3.
"""
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110 import test_pd62_sua_t804_gd as sg
from kiemthu.ban0110.test_pd62_t804_giaodien import chay

DAY = {"loi": {"status": 409, "ma": "hangcho_day", "message": "hangcho_day"}}
MUOI = [{"cho_id": f"c{i}", "noidung_rut": f"Câu {i}", "tep_so": 0, "trangthai": "cho"} for i in range(1, 11)]
THU_TU = ("const SEQ = []; GOI.push = function (x) { SEQ.push('api ' + x[0]); return Array.prototype.push.call(this, x); };"
          " BAO.push = function (x) { SEQ.push('bao'); return Array.prototype.push.call(this, x); };")


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemTaiLai(unittest.TestCase):
    def test_409_tai_lai_hang_roi_moi_bao(self):
        o = chay(THU_TU + " HC.ht = 'h1'; HC.ds = [{cho_id: 'c1', noidung: 'Câu 1', trangthai: 'cho'}]; HC.theHe = 't1';"
                 " PHAN['#tc-o'].value = 'Câu 11'; await hcXep(); return SEQ;",
                 tra=[DAY, {"hang_cho": MUOI, "the_he": "t1"}])
        self.assertEqual(o["kq"], ["api /trochuyen/h1/cho", "api /trochuyen/h1", "bao"])   # tải lại TRƯỚC khi báo + chừa chỗ
        self.assertEqual([x["cho_id"] for x in o["ds"]], [f"c{i}" for i in range(1, 11)])  # hàng theo máy chủ (10 câu)
        self.assertEqual(o["o"], "Câu 11")                                                  # câu trở lại ô nhập
        self.assertEqual([b[1] for b in o["bao"]], ["loi"])                                 # đúng 01 hộp báo đầy

    def test_409_tai_lai_loi_van_bao(self):   # tải lại hỏng (mất mạng): vẫn báo đầy như cũ
        o = chay(THU_TU + " PHAN['#tc-o'].value = 'Câu 11'; await hcXep(); return SEQ;",
                 tra=[DAY, {"loi": {"status": 503, "message": "x"}}])
        self.assertEqual(o["kq"], ["api /trochuyen/h1/cho", "api /trochuyen/h1", "bao"])
        self.assertEqual(len(o["bao"]), 1)

    def test_loi_khac_khong_tai_lai(self):
        o = chay(THU_TU + " PHAN['#tc-o'].value = 'Câu'; await hcXep(); return SEQ;",
                 tra=[{"loi": {"status": 400, "ma": "noidung_rong", "message": "Câu trống"}}])
        self.assertEqual(o["kq"], ["api /trochuyen/h1/cho", "bao"])


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemDungYen(unittest.TestCase):
    """Ô nhập (`#p08 .tc-day`) đứng yên: cuộc ngắn (ô nhập đi theo nội dung) chừa chỗ sẽ đẩy ô nhập → không chừa."""
    chay = sg.KiemChuaBao.chay
    NEN = sg.KiemChuaBao.NEN
    NHAP = " const n = {getBoundingClientRect: () => ({top: 530 + (TRUOT ? d.dich : 0)})}; PHAN['#p08 .tc-day'] = n;"

    def test_cuoc_ngan_o_nhap_khong_bi_day(self):
        o = self.chay("let TRUOT = true;" + self.NEN + self.NHAP + " hcChuaBao();"
                      " console.log(JSON.stringify({pad: d.style.paddingBottom || '', top: n.getBoundingClientRect().top, mo: MO_GOI !== null}));")
        self.assertEqual(o, {"pad": "", "top": 530, "mo": False})                          # trả chỗ chừa, 0 vòng lặp thừa

    def test_cuoc_dai_o_nhap_dinh_day_van_chua(self):   # N2 cũ giữ nguyên: ô nhập dính đáy → chừa 70, ô nhập 530 trước và sau
        o = self.chay("let TRUOT = false;" + self.NEN + self.NHAP + " hcChuaBao();"
                      " console.log(JSON.stringify({pad: d.style.paddingBottom, cuoi: c.getBoundingClientRect().bottom,"
                      " top: n.getBoundingClientRect().top, cuon: CUON}));")
        self.assertEqual((o["pad"], o["top"], o["cuon"]), ("70px", 530, 1))
        self.assertLessEqual(o["cuoi"] + 8, 443)


class KiemNguonMa(unittest.TestCase):
    def test_khong_tu_tat_va_khong_bao_truoc_khi_tai(self):
        js = kn_node.doc("app.js")
        x = js[js.index("async function hcXep(chu) {"):js.index("function hcChuaBao() {")]
        self.assertIn("if (e.ma === 'hangcho_day') { await hcNap(); bao(CHU_HC.day, 'loi'); hcChuaBao(); }", x)
        self.assertEqual(x.count("bao(CHU_HC.day"), 1)


if __name__ == "__main__":
    unittest.main()
