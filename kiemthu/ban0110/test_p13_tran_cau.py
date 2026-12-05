"""Bài kiểm 0.11.0 P13 T3-05 bổ sung L-C3a-1 (CPO L-C3a-1-TL 30/11/2026; CDA PTD-23 mục 12 (4), (5), (6)).

- Trần (lịch sử + câu hỏi), ký tự = max(24.000; min(trần an toàn 40%; cửa sổ × 0,79 làm tròn xuống − phần chèn của ĐÚNG
  nguồn đang thử)). Phần chèn: Codex exec = phần cố định + dòng ngày giờ + chữ tệp chèn + thân kỹ năng chèn; Codex
  app-server có công cụ = cố định + ngày giờ + chữ tệp còn chèn (tệp ≤ 20.000 – cách (6)); Claude = cố định + ngày giờ.
- 01 tệp 100.000 + Codex 272K → phần lịch sử ≥ 24.000; 02 tệp → đúng sàn 24.000, bỏ lượt cũ + N18; không tệp → 81.654.
- Codex báo hết chỗ cửa sổ ("ran out of room in the model's context window") ở lượt ghim → câu báo "câu quá dài" thay câu
  báo chung (chữ TẠM – chờ CDO, CPO L-C3a-1-TL).
CLI giả, 0 lượt AI thật, 0 mạng, dữ liệu tạm. Cả 02 trạng thái cờ ở bài phụ thuộc cờ.
"""
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import NenP13, goi_mau, hai_trang_thai
from kiemthu.ban0110.test_p13_doc_tep import NenTep, chu_dai
from kiemthu.ban0110.test_p22_congcu_kynang import XONG
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, lichsu, loidan, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

SAN = 24_000
# N39 cột A (CDO Danhsach_Chu_Tam_0110 mục 1i-2) – dấu ** của bảng là chữ đậm, không phải chữ – TẠM P13-CHU (QĐ648)
N39 = ("Câu gửi quá dài cho {mohinh}: tệp đính kèm và câu hỏi dài hơn mức {cong_cu} đọc được trong 01 lượt. Bớt tệp, chia câu"
       " hỏi thành nhiều lượt, hoặc chọn mô hình khác rồi gửi lại.")
LOI_CODEX = ("Codex ran out of room in the model's context window. Start a new thread or clear earlier history before"
             " retrying.")


def mong_tran(cs: int, tru: int) -> int:
    return max(SAN, min(cs * 40 * 79 // 10000, cs * 79 // 100 - tru))


def phan_ld(dl) -> int:
    ld = loidan.ghep("trochuyen", None, dl)
    return len(ld["codinh"]) + len(ld["dong"])


def chen_that(dl, *phan) -> int:
    """N-C3b1-3 (CDA SOAT-C3b1): phần chèn THẬT đường Codex – cố định, ngày giờ, chữ tệp, thân kỹ năng, mỗi phần + 02 ký tự nối."""
    ld = loidan.ghep("trochuyen", None, dl)
    return sum(len(x) + 2 for x in (ld["codinh"], ld["dong"], *phan) if x)


class KiemCongThuc(unittest.TestCase):
    def test_tran_cau(self):
        self.assertEqual(lichsu.SAN_TRAN, SAN)
        for cs, tru in ((258_400, 0), (258_400, 100_150), (258_400, 200_300), (1_000_000, 50_000), (1_000_000, 700_000)):
            self.assertEqual(lichsu.tran_cau(cs, tru), mong_tran(cs, tru), (cs, tru))
        self.assertEqual(lichsu.tran_cau(258_400, 0), 81_654)
        self.assertEqual(lichsu.tran_cau(258_400, 300_000), SAN)                    # không âm, có sàn
        g = goi_mau(60, dai=300)
        for bat in hai_trang_thai():
            with mock.patch.object(lichsu, "NEN_BAT", bat):
                kq = lichsu.dung_lichsu(g, "goi_chatgpt", {"cua_so": 258_400}, False, tru=200_300)
                self.assertEqual((kq["tran"], kq["tru"]), (SAN, 200_300))
                self.assertLessEqual(len(kq["chu"]), SAN)
                self.assertTrue(kq["chu"].startswith(lichsu.CHU["N18"].format(n=kq["bo_den_luot"])))


class KiemCodex(NenTep):
    def tep_lon(self, so: int) -> dict:
        ds = [self.tao_tep(c * 64, f"Tệp {i + 1}.txt", chu_dai(100_000)) for i, c in enumerate("abcdef"[:so])]
        return trochuyen._chuan_bi_tep(ds, self.luot_dir)

    def test_exec_tru_tep_va_co_dinh(self):
        g = goi_mau(60, dai=300)
        for so in (0, 1, 2):
            with self.subTest(so=so), mock.patch.object(congai, "_chay", side_effect=self.chay):
                dk = self.tep_lon(so) if so else None
                g2 = {**g, "hoi": "Câu hỏi mới"}
                tok = congai._NGHE.set(None)
                try:
                    kq = congai.goi("Câu hỏi mới", loai_viec="trochuyen", ma_luot=self.ma, tep=dk, lichsu=g2,
                                    thumuc=self.dl)
                finally:
                    congai._NGHE.reset(tok)
                ls = kq["lichsu"]
                self.assertEqual(ls["cua_so"], 258_400)
                tru = chen_that(self.dl, dk["chen"] if dk else "")   # N-C3b1-3: đếm cả ký tự nối (phần chèn thật)
                self.assertEqual(ls["tru"], tru)
                self.assertEqual(ls["tran"], mong_tran(258_400, tru))
                self.assertGreaterEqual(ls["tran"], SAN)                            # phần lịch sử ≥ 24.000
                if so == 0:
                    self.assertEqual(ls["tran"], 81_654)
                if so == 2:
                    self.assertEqual(ls["tran"], SAN)
                    self.assertGreater(ls["bo_den_luot"], 0)
                    self.assertIn(lichsu.CHU["N18"].format(n=ls["bo_den_luot"]), self.vao[-1])

    def test_app_server_chi_tru_tep_con_chen(self):
        """App-server có công cụ: tệp 112.000 không chèn (N26) → chỉ trừ phần chữ tệp còn chèn (chen_cc)."""
        ds = [self.tao_tep("a" * 64, "Dài.txt", chu_dai(112_000)), self.tao_tep("c" * 64, "Vừa.txt", chu_dai(15_000))]
        dk = trochuyen._chuan_bi_tep(ds, self.luot_dir)
        kq, _, _ = self.luot_tep(dk, {"buoc": XONG}, ls={**goi_mau(2, dai=300), "hoi": "Câu hỏi về tệp"})
        self.assertEqual(kq["lichsu"]["tru"], chen_that(self.dl, dk["chen_cc"]))   # N-C3b1-3: phần chèn thật
        self.dat_kq(False)                                                          # không đạt `congcu_as` → như exec
        kq, _, _ = self.luot_tep(dk, {"buoc": XONG}, ls={**goi_mau(2, dai=300), "hoi": "Câu hỏi về tệp"})
        self.assertEqual(kq["lichsu"]["tru"], chen_that(self.dl, dk["chen"]))   # N-C3b1-3: phần chèn thật


class KiemClaude(NenP13):
    def test_claude_chi_tru_co_dinh(self):
        self.nguon_claude(1)
        dm.danh_sach()
        luot_dir = loidan.tao_thumuc(loidan.thumuc_luot("LUOTCL", self.dl))
        (luot_dir / ("a" * 64 + ".txt")).write_text(chu_dai(200_000), encoding="utf-8")
        dk = trochuyen._chuan_bi_tep([{"ma_tep": "a" * 64, "ten": "Lớn.txt", "co": 1, "tep": "a" * 64 + ".txt"}], luot_dir)
        with self.cli_gia():
            kq = congai.goi("Câu hỏi mới", loai_viec="trochuyen", ma_luot="LUOTCL", tep=dk,
                            lichsu={**goi_mau(10, dai=300), "hoi": "Câu hỏi mới"}, thumuc=self.dl)
        self.assertEqual(kq["lichsu"]["tru"], phan_ld(self.dl))                     # Claude tự mở tệp: không trừ tệp
        self.assertEqual(kq["lichsu"]["tran"], 316_000)


class KiemCauQuaDai(NenP13):
    def setUp(self):
        super().setUp()
        self.nguon_codex(1, cua_so=272_000)
        dm.danh_sach()
        cn = ketnoi.mo("Viecnen", self.dl)
        try:
            self.mh = cn.execute("SELECT id FROM mohinh_ai WHERE ma_mohinh = 'gpt-mau'").fetchone()[0]
        finally:
            cn.close()

    def test_ghim_codex_het_cua_so(self):
        def het(taikhoan, cau, mohinh, cli=None):
            raise RuntimeError("ChatGPT không trả lời được: " + LOI_CODEX)
        self.assertEqual(congai.CHU_QUA_DAI, N39)
        mong = N39.format(mohinh="gpt-mau", cong_cu="ChatGPT · Codex")
        with self.cli_gia(codex=het):
            kq = congai.goi("Câu hỏi", loai_viec="trochuyen", mohinh_id=self.mh, thumuc=self.dl)
            self.assertEqual((kq["loi"], kq.get("qua_dai")), (mong, True))
            ht, _ = self.cuoc(2, dai=300)
            trochuyen.dat_tuychon(ht, self.ng, {"mohinh_id": self.mh}, self.dl)   # T8-02 M1 A
            tl = trochuyen.gui(ht, self.ng, "Câu hỏi mới", self.dl, mohinh_id=self.mh)["tra_loi"]
        self.assertEqual((tl["vai"], tl["trangthai"], tl["noidung"]), ("hethong", "loi", mong))   # tin lượt hỏng, khuôn có sẵn
        with self.cli_gia(codex=het):                                               # không ghim: giữ chữ chung
            self.assertEqual(congai.goi("Câu hỏi", loai_viec="trochuyen", thumuc=self.dl)["loi"],
                             "Mọi nguồn AI đều chưa dùng được")

    def test_loi_khac_giu_cau_chung(self):
        def loi(taikhoan, cau, mohinh, cli=None):
            raise RuntimeError("ChatGPT không trả lời được: lỗi mạng")
        with self.cli_gia(codex=loi):
            kq = congai.goi("Câu hỏi", loai_viec="trochuyen", mohinh_id=self.mh, thumuc=self.dl)
        self.assertEqual(kq["loi"], "Mọi nguồn AI đều chưa dùng được")


if __name__ == "__main__":
    unittest.main()
