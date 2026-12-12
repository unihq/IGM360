"""Bài kiểm 0.12.4 T124-11 – trang Tự học: 04 số, lần ghi sổ, nhật ký học, hoàn tác lần học gần nhất (QĐ837, QĐ838, QĐ469,
QĐ474, QĐ499 (4), QĐ483; CDA phiếu 24 mục 6.37.9, 6.37.11, 6.37.51 H1–H10). Lượt AI giả (0 CLI thật, 0 mạng), git thật
trong thư mục tạm.
"""
import unittest

from kiemthu.ban0124.test_t12402_me_hoc import NenHoc, ket, muc
from maychu.dulieu import bonao, muigio
from maychu.hethong.mohinh import hoc, sotrithuc

H = {"X-IGM360": "1"}
HONG = "em không trả JSON được"


class NenTuHoc(NenHoc):
    def me_xong(self, noidung="Không bán dưới giá vốn từ tháng 01/2027"):
        ht = self.cuoc()
        _, b = self.luot(ht)
        self.sv("anh_thich", "tinnhan", b)
        self.tra = ket(quyet_dinh=[muc(noidung, dotin=3)])
        kq = hoc.me("chung", self.dl)
        self.assertEqual(kq["kq"], "xong", kq)
        return kq, hoc.doc_nhatky("chung", self.dl)[-1][0]

    def me_hong(self):
        ht = self.cuoc()
        _, b = self.luot(ht)
        self.sv("anh_thich", "tinnhan", b)
        self.tra = HONG
        return hoc.me("chung", self.dl)

    def loi(self, ham, *a):
        with self.assertRaises(hoc.LoiHoc) as e:
            ham(*a)
        return e.exception.http, e.exception.ma


class KiemTongQuan(NenTuHoc):
    # 04 số (6.37.9): mục hiệu lực, mẻ hôm nay (H8 không đếm hoc_lai / hoan_tac), lần ghi sổ hoc:; lần ghi ≤ 12; nhật ký
    def test_tong_quan(self):
        kq, tep = self.me_xong()
        self.me_hong()
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual(t["so"]["muc"], 1)
        self.assertEqual(t["so"]["me_hom_nay"], 2)
        self.assertEqual(t["so"]["lan_ghi"], 1)
        self.assertEqual([(x["loai"], x["tep"]) for x in t["lan_ghi"]], [("me", ["quyetdinh.md"])])
        self.assertEqual(t["lan_ghi"][0]["moi"], 1)
        self.assertTrue(kq["commit"].startswith(t["lan_ghi"][0]["commit"]))
        nk = t["nhat_ky"]
        self.assertEqual([(x["kq"], x["me"]) for x in nk], [("json_hong", "hoc"), ("xong", "hoc")])   # mới trước
        self.assertEqual(nk[1]["tep"], tep)
        self.assertEqual(nk[1]["luc"], tep[:10] + "T" + tep[11:13] + ":" + tep[13:15] + ":" + tep[15:17])
        self.assertEqual(t["hoan_tac"], {"tep": tep, "dang": False})

    # H5: không trả mã T01 / mã dòng / mã mới; chỉ số, ngày, commit ngắn, tóm tắt
    def test_khong_tra_ma(self):
        self.me_xong()
        self.me_hong()
        for _ in range(hoc.LOI_TOIDA - 1):                             # cùng tập sự việc → lần 03 bỏ qua
            hoc.me("chung", self.dl)
        t = hoc.tong_quan("chung", "chu", self.dl)
        for x in t["nhat_ky"]:
            self.assertFalse({"ma_suviec", "ma_dong", "ma_moi"} & set(x), x)
        self.assertEqual(t["nhat_ky"][0]["bo_qua"], 1)
        self.assertNotIn("chu_de", t["lan_ghi"][0])

    # Rỗng: bộ não chưa có lần học nào
    def test_rong(self):
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual((t["so"]["me_hom_nay"], t["so"]["lan_ghi"], t["lan_ghi"], t["nhat_ky"]), (0, 0, [], []))
        self.assertEqual(t["so"]["luot_ai"], 0)   # CDO SOAT 233fbef: 04 ô đều hiện số ở trạng thái rỗng
        self.assertEqual(t["hoan_tac"], {"tep": None, "dang": False})

    # Lần ghi sổ phân loại: người dùng sửa / gỡ trên màn sổ; ≤ 12 dòng
    def test_lan_ghi_loai(self):
        kq, _ = self.me_xong()
        p = {"vaitro": "chu", "nguoidung_id": self.ng}
        moi = sotrithuc.sua("chung", kq["ma_moi"][0], "Không bán dưới giá vốn từ tháng 02/2027", None, p, self.dl)["ma_moi"]
        sotrithuc.go("chung", moi, None, p, self.dl)
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual([x["loai"] for x in t["lan_ghi"]], ["go", "sua", "me"])
        self.assertEqual(t["so"]["lan_ghi"], 3)
        for i in range(hoc.SO_HIEN):
            self.me_xong("Mục số " + str(i))
        self.assertEqual(len(hoc.tong_quan("chung", "chu", self.dl)["lan_ghi"]), hoc.SO_HIEN)

    # T8-12 (CPO HOI-T12411-1 chốt A): nhật ký mẻ có số cuộc trò chuyện + lượt AI; mẻ AI trả chữ hỏng vẫn tính 01 lượt
    def test_cuoc_luot_ai(self):
        self.me_xong()
        self.me_hong()
        d = [x for _, x in hoc.doc_nhatky("chung", self.dl)]
        self.assertEqual([(x["kq"], x.get("cuoc"), x["luot_ai"]) for x in d], [("xong", 1, 1), ("json_hong", None, 1)])
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual(t["so"]["luot_ai"], 2)
        self.assertEqual((t["nhat_ky"][1]["cuoc"], t["nhat_ky"][1]["luot_ai"]), (1, 1))

    # T8-31…T8-35 (CDO HOI-T12411-2): ưu tiên, khóa, hoàn tác thao tác, hết hiệu lực do gỡ nguồn, ghi chú thư mục (tên thư mục
    # còn → tên, đã xóa → None), hoàn tác mẻ (giờ của mẻ bị hoàn tác)
    def test_lan_ghi_05_loai(self):
        kq, tep = self.me_xong()
        p = {"vaitro": "chu", "nguoidung_id": self.ng}
        m = kq["ma_moi"][0]
        sotrithuc.luon_gui("chung", m, True, p, self.dl)
        sotrithuc.luon_gui("chung", m, False, p, self.dl)
        sotrithuc.khoa("chung", m, True, p, self.dl)
        sotrithuc.khoa("chung", m, False, p, self.dl)
        sotrithuc.hoan_tac("chung", sotrithuc.khoa("chung", m, True, p, self.dl)["commit"], p, self.dl)
        from maychu.hethong.mohinh import khungthumuc
        from maychu.hethong.mohinh import trochuyen
        tm = trochuyen.tao_nhom(self.ng, "Kho Dĩ An <b>", thumuc=self.dl)["nhom"]["id"]
        khungthumuc.them_ghichu(tm, p, "suthat", "Kho mở cửa 07 giờ", self.dl)
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual([x["loai"] for x in t["lan_ghi"]][:8],
                         ["ghichu", "hoantac_tt", "khoa", "mo_khoa", "khoa", "bo_uutien", "uutien", "me"])
        self.assertEqual(t["lan_ghi"][0]["thumuc_ten"], "Kho Dĩ An <b>")
        self.assertNotIn("thumuc", t["lan_ghi"][0])
        c = self.khach("chu")
        self.assertEqual(c.post(f"/api/nhomtc/{tm}/xoa", headers=H).status_code, 200)
        self.assertIsNone(hoc.tong_quan("chung", "chu", self.dl)["lan_ghi"][0]["thumuc_ten"])

    def test_lan_ghi_het_nguon_hoantac_me(self):
        kq, tep = self.me_xong()
        from maychu.dulieu import trithuc
        trithuc.ap_dung("chung", [{"go": kq["ma_moi"][0]}], muigio.hom_nay(self.dl), "hoc: hết hiệu lực – nguồn đã gỡ (thử)", self.dl)
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual(t["lan_ghi"][0]["loai"], "het_nguon")
        _, tep2 = self.me_xong("Phí ship nội thành 30.000 đồng")
        hoc.hoan_tac_me("chung", tep2, "chu", self.dl)
        x = hoc.tong_quan("chung", "chu", self.dl)["lan_ghi"][0]
        self.assertEqual((x["loai"], x["gio_me"]), ("hoantac_me", hoc._luc_tep(tep2)))


class KiemHoanTac(NenTuHoc):
    def test_hoan_tac(self):
        _, tep = self.me_xong()
        self.assertIn("Không bán dưới giá vốn", self.tep("quyetdinh"))
        kq = hoc.hoan_tac_me("chung", tep, "chu", self.dl)
        self.assertTrue(kq["commit"])
        self.assertNotIn("Không bán dưới giá vốn", self.tep("quyetdinh"))
        self.assertTrue(self.chu_de().startswith("hoc: hoàn tác mẻ "))
        ten, d = hoc.doc_nhatky("chung", self.dl)[-1]
        self.assertEqual((d["kq"], d["me"], d["xu_ly"]), ("hoan_tac", "hoantac", [tep]))   # H6
        t = hoc.tong_quan("chung", "chu", self.dl)
        self.assertEqual(t["hoan_tac"]["tep"], None)
        self.assertEqual(t["so"]["me_hom_nay"], 1)                                          # H8: tệp hoàn tác không đếm
        self.assertEqual(t["so"]["muc"], 0)                                                  # chỉ mục cập nhật
        self.assertTrue([x for x in t["nhat_ky"] if x["tep"] == tep][0]["da_hoan_tac"])
        self.assertNotIn(ten, [x["tep"] for x in t["nhat_ky"]])

    # H1: bấm 02 lần → lần 2 hoàn tác mẻ trước đó (không đảo lần hoàn tác); hết mẻ → 409; tệp cũ → 409
    def test_hai_lan(self):
        _, y = self.me_xong("Điều Y")
        _, x = self.me_xong("Điều X")
        hoc.hoan_tac_me("chung", x, "chu", self.dl)
        self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", x, "chu", self.dl), (409, "khong_con"))
        self.assertEqual(hoc.tong_quan("chung", "chu", self.dl)["hoan_tac"]["tep"], y)
        hoc.hoan_tac_me("chung", y, "chu", self.dl)
        self.assertNotIn("Điều Y", self.tep("quyetdinh"))
        self.assertNotIn("Điều X", self.tep("quyetdinh"))
        self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", y, "chu", self.dl), (409, "khong_con"))

    # H2: sổ đổi sau mẻ (người dùng sửa) → 409 da_doi, tệp không đổi
    def test_da_doi(self):
        kq, tep = self.me_xong()
        p = {"vaitro": "chu", "nguoidung_id": self.ng}
        sotrithuc.sua("chung", kq["ma_moi"][0], "Không bán dưới giá vốn từ tháng 03/2027", None, p, self.dl)
        truoc = self.tep("quyetdinh")
        self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", tep, "chu", self.dl), (409, "da_doi"))
        self.assertEqual(self.tep("quyetdinh"), truoc)

    # H3: mẻ đang chạy (giữ khóa bộ não) → 409 dang_hoc, không chờ; trang biết đang học
    def test_dang_hoc(self):
        _, tep = self.me_xong()
        k = hoc.khoa_bonao("chung")
        k.acquire()
        try:
            self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", tep, "chu", self.dl), (409, "dang_hoc"))
            self.assertTrue(hoc.tong_quan("chung", "chu", self.dl)["hoan_tac"]["dang"])
        finally:
            k.release()
        self.assertIn("Không bán dưới giá vốn", self.tep("quyetdinh"))

    # H1 (6.37.11): tệp mẻ trỏ commit không phải mẻ học / mẻ rà → từ chối
    def test_khong_phai_me(self):
        kq = bonao.ghi_va_commit("chung", ("ghichu.md",), "x", "kho: thêm ghi chú", thumuc_dl=self.dl)
        hoc._ghi_nhatky("chung", {"ngay": muigio.hom_nay(self.dl), "kq": "xong", "commit": kq["commit"]}, self.dl)
        tep = hoc.doc_nhatky("chung", self.dl)[-1][0]
        self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", tep, "chu", self.dl), (409, "khong_con"))
        self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", "../x.md", "chu", self.dl), (400, "sai"))

    # H4: chỉ Chủ – hàm và đường gọi thật
    def test_chi_chu(self):
        _, tep = self.me_xong()
        self.assertEqual(self.loi(hoc.tong_quan, "chung", "nhanvien", self.dl), (403, "chi_chu"))
        self.assertEqual(self.loi(hoc.hoan_tac_me, "chung", tep, "nhanvien", self.dl), (403, "chi_chu"))
        k = self.khach("nhanvien")
        self.assertEqual(k.get("/api/bonao/chung/hoc").status_code, 403)
        self.assertEqual(k.post("/api/bonao/chung/hoc/hoantac", json={"tep": tep}, headers=H).status_code, 403)
        self.assertIn("Không bán dưới giá vốn", self.tep("quyetdinh"))
        c = self.khach("chu")
        r = c.get("/api/bonao/chung/hoc")
        self.assertEqual((r.status_code, r.json()["hoan_tac"]["tep"]), (200, tep))
        self.assertEqual(c.get("/api/bonao/..%2Fx/hoc").status_code, 404)
        r = c.post("/api/bonao/chung/hoc/hoantac", json={"tep": tep}, headers=H)
        self.assertEqual(r.status_code, 200)
        r = c.post("/api/bonao/chung/hoc/hoantac", json={"tep": tep}, headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"ma": "khong_con"}))

    # CDA 6.37.51: tệp hoàn tác nằm giữa 02 mẻ hỏng không cắt chuỗi đếm 03 lần (H6 me = hoantac)
    def test_chuoi_hong(self):
        _, tep = self.me_xong()
        ht = self.cuoc()
        _, b = self.luot(ht)
        self.sv("anh_thich", "tinnhan", b)
        self.tra = HONG
        kq = [hoc.me("chung", self.dl)["boqua"]]
        hoc.hoan_tac_me("chung", tep, "chu", self.dl)
        kq += [hoc.me("chung", self.dl)["boqua"] for _ in range(hoc.LOI_TOIDA - 1)]
        self.assertEqual(kq, [False, False, True])


if __name__ == "__main__":
    unittest.main()
