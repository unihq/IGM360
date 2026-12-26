"""KT-01210-07 (QĐ1106): ô "Tìm cuộc trò chuyện cũ" tìm cả tên cuộc, để cuộc chỉ gửi tệp vẫn ra khi gõ tên tệp.
Kết quả tìm trong chữ của tin giữ nguyên. Tên giả, tệp giả, máy chủ thật trong bài."""
import json

from kiemthu.ban0110.test_p14_maychu import NenP14, gio
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import trochuyen


class KiemTimTen(NenP14):
    def tim(self, chu):
        return [x["hoithoai_id"] for x in trochuyen.tim(self.ng, chu, thumuc=self.dl)["ketqua"]]

    def cuoc_tep(self, ten, *tra_loi, **k):
        """Cuộc mới chỉ gửi 01 tệp: tin đầu chữ trống, tên cuộc lấy theo tên tệp như lúc gửi thật."""
        ht = self.cuoc(trochuyen._ten_tu_dat(ten), **k)
        t = self.tin(ht, "")
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.execute("UPDATE tinnhan SET tep_json = ? WHERE id = ?", (json.dumps([{"ten": ten}], ensure_ascii=False), t))
        finally:
            cn.close()
        for x in tra_loi:
            self.tin(ht, x, vai="ai")
        return ht

    def test_go_ten_tep_ra_cuoc(self):
        a = self.cuoc_tep("Đơn_hàng tuần-50.xlsx", "Tệp có 12 dòng.")
        self.cuoc("Việc khác")
        for chu in ("Đơn_hàng tuần-50.xlsx", "đơn_hàng", "don hang", "tuan 50", "hang tu", ".xlsx", "ĐƠN HÀNG"):
            with self.subTest(chu):
                self.assertEqual(self.tim(chu), [a])
        for chu in ("%", "_", "...", "don hang thang"):
            with self.subTest(chu):
                self.assertEqual(self.tim(chu), [])
        x, = trochuyen.tim(self.ng, "tuan 50", thumuc=self.dl)["ketqua"]
        self.assertEqual((x["tieude"], x["luutru"], x["doan"]), ("Đơn_hàng tuần-50.xlsx", False, "Tệp có 12 dòng."))

    def test_ten_tep_dai_bi_cat_o_ten_cuoc(self):
        ten = "Bao cao doanh thu tong hop cac shop trong thang muoi hai ban cuoi.xlsx"
        a = self.cuoc_tep(ten)
        self.assertLess(len(self.h07(a, "tieude")), len(ten))
        self.assertEqual((self.tim(ten), self.tim("ban cuoi")), ([a], [a]))
        self.dat(a, tieude="Tên mới đặt")
        self.assertEqual((self.tim("ten moi"), self.tim("ban cuoi")), ([a], []), "đã đổi tên thì tìm theo tên đang hiện")

    def test_chi_cuoc_duoc_xem_moi_cuoc_mot_lan(self):
        a = self.cuoc_tep("Kho_Thu.csv", "Đã đọc tệp Kho_Thu.csv.")
        luu = self.cuoc_tep("Kho_Thu luu.csv", trangthai="luutru", luutru_luc=gio(5))
        self.cuoc_tep("Kho_Thu xoa.csv", trangthai="daxoa", xoa_luc=gio(5))
        self.cuoc_tep("Kho_Thu khac.csv", ng=maso.tao())
        kq = trochuyen.tim(self.ng, "Kho_Thu", thumuc=self.dl)["ketqua"]
        self.assertEqual(sorted((x["hoithoai_id"], x["luutru"]) for x in kq), sorted([(a, False), (luu, True)]))

    def test_ket_qua_trong_tin_khong_mat(self):
        """Nhiều cuộc trùng tên vẫn không đẩy kết quả trong chữ của tin ra ngoài."""
        b = self.cuoc("Nhiều")
        tin = [self.tin(b, f"báo cáo tồn kho {i}") for i in range(40)]
        ten = [self.cuoc(f"Tồn kho {i}") for i in range(45)]
        kq = trochuyen.tim(self.ng, "tồn kho", thumuc=self.dl)
        self.assertEqual({x["tin_id"] for x in kq["ketqua"] if x["hoithoai_id"] == b}, set(tin))
        self.assertEqual((sum(x["hoithoai_id"] in ten for x in kq["ketqua"]), kq["con_nua"]), (40, True))


del NenP14
