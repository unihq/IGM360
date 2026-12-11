"""Bài kiểm 0.12.3 T123-06a – gỡ tài liệu → mục tri thức chỉ còn nguồn đã gỡ hết hiệu lực (QĐ507; CDA phiếu 24 mục
6.30.7 P4, 6.31 điểm 06-1 … 06-5). Đường gọi thật `DELETE /api/nhomtc/{H15}/kho/{H16}` (Drive giả, 0 mạng, 0 CLI).
"""
from unittest import mock

from kiemthu.ban0121.test_t121a06_kho import H, NenKho, pdf_mau
from maychu.dulieu import bonao, muigio, trithuc
from maychu.hethong.mohinh import bonao_chen, congai

NGAY = muigio.hom_nay()   # gỡ đóng hạn ngày hôm nay – mục phải có hiệu lực từ trước đó / cùng ngày


class KiemT12306a(NenKho):
    def nap_xong(self, ten="BaoCao.pdf"):
        return self.nap(ten, pdf_mau(["Doanh thu thang mot " + ten, None, "Chi phi"])).json()["tailieu_id"]   # khác nội dung: không trùng tệp

    def go(self, h16):
        return self.c.delete(f"/api/nhomtc/{self.h15}/kho/{h16}", headers=H)

    def them(self, nd, *h16, ma_bn="chung"):
        nguon = " ".join(f"[[sources/{self.h15}/{h}.md]]" for h in h16)
        return trithuc.them(ma_bn, {"loai": "trithuc", "noidung": nd, "nguon": nguon, "dotin": 2}, NGAY, self.dl)["ma_moi"][0]

    def muc(self, ma, ma_bn="chung"):
        return next(m for m in trithuc.doc_het(ma_bn, self.dl) if m.ma == ma)

    def log(self):
        return self.git("-C", "chung", "log", "--format=%s").splitlines()

    # 06-1: chỉ nguồn đã gỡ → hết hiệu lực; còn nguồn khác → giữ; không nguồn tài liệu → giữ; 0 lượt AI
    def test_het_hieu_luc(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        mot = self.them("Chỉ từ tài liệu A", a)
        hai = self.them("Từ tài liệu A và B", a, b)
        khong = self.them("Không có nguồn tài liệu")
        with mock.patch.object(congai, "goi", side_effect=AssertionError("không được gọi AI")):
            r = self.go(a)
        self.assertEqual((r.status_code, r.json()["ketqua"]), (200, "da_go"))
        self.assertIsNotNone(self.muc(mot).den)
        self.assertIsNone(self.muc(hai).den)
        self.assertIsNone(self.muc(khong).den)
        self.go(b)
        self.assertIsNotNone(self.muc(hai).den)

    # 06-2: đúng 02 commit theo thứ tự kho: rồi hoc:; hoàn tác hoc: → mục còn hiệu lực, gỡ vẫn giữ
    def test_hai_commit(self):
        a = self.nap_xong()
        m = self.them("Doanh thu tháng một", a)
        truoc = self.log()
        self.go(a)
        moi = self.log()[:len(self.log()) - len(truoc)]
        self.assertEqual(moi, [f"hoc: hết hiệu lực – nguồn đã gỡ (H16 {a})", f"kho: gỡ {a}"])
        bonao.hoan_tac_commit("chung", self.git("-C", "chung", "rev-parse", "HEAD").strip(), "hoc: hoàn tác", self.dl)
        self.assertIsNone(self.muc(m).den)
        self.assertEqual(self.md(), [])
        self.assertIsNotNone(self.sql("Bot", "SELECT go_luc FROM tailieu_gan WHERE id = ?", a)[0][0])

    # 06-3: commit hoc: lỗi → gỡ xong, go_luc, F04 01 dòng lỗi, mục không ra ở T123-04; lần gỡ sau ghi bù
    def test_hoc_loi(self):
        a, b = self.nap_xong("A.pdf"), self.nap_xong("B.pdf")
        m = self.them("Doanh thu tháng một", a)
        goc = bonao.ghi_nhieu_va_commit

        def hong(ma, cac, thongdiep, thumuc_dl=None):
            if thongdiep.startswith("hoc:"):
                raise bonao.LoiGhi("hỏng")
            return goc(ma, cac, thongdiep, thumuc_dl=thumuc_dl)
        with mock.patch.object(bonao, "ghi_nhieu_va_commit", side_effect=hong):
            r = self.go(a)
        self.assertEqual((r.status_code, r.json()["ketqua"]), (200, "da_go"))
        self.assertIsNotNone(self.sql("Bot", "SELECT go_luc FROM tailieu_gan WHERE id = ?", a)[0][0])
        loi = [t for _c, l, t, _n in self.f04("kho") if l == "go" and "chưa ghi được tri thức" in t]
        self.assertEqual(len(loi), 1)
        self.assertIsNone(self.muc(m).den)
        with mock.patch.object(bonao_chen, "muc_p01", return_value={"bonao_somuc_toida": 6, "bonao_dotin_toithieu": 0.0,
                                                                     "bonao_luongui_toida": 3, "bonao_cho_ruiro_cohoi": 2}):
            self.assertNotIn(m, [x["ma"] for x in bonao_chen.chon("chung", "doanh thu tháng một", self.dl)])
        self.go(b)                                                                          # lần gỡ sau ghi bù
        self.assertIsNotNone(self.muc(m).den)

    # 06-5: đúng bộ não; 0 mục → 0 commit hoc:
    def test_bo_nao_va_khong_muc(self):
        a = self.nap_xong()
        bonao.tao_bonao("kh01", self.dl)
        khac = self.them("Bộ não khác cùng nguồn", a, ma_bn="kh01")
        self.go(a)
        self.assertIsNone(self.muc(khac, "kh01").den)
        self.assertFalse([d for d in self.log() if d.startswith("hoc:")])
