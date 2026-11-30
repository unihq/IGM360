"""Bài kiểm 0.11.0 P13 – CDA SOAT-C3b1 (phiếu 23 mục 13) N-C3b1-1, N-C3b1-2, N-C3b1-3 (CPO C3b1-TL, 30/11/2026).

- N-C3b1-1: `igm360_doc_lichsu` 01 lượt dài hơn 20.000 ký tự → trả THEO ĐOẠN (tham số `doan`, đầu đoạn ghi ký tự từ–đến,
  câu chỉ cách gọi đoạn kế); ghép đủ các đoạn = nguyên văn lượt (không cắt câm); đoạn sai → câu báo đoạn.
- N-C3b1-2: trần TỔNG ký tự trả qua 02 công cụ (`doc_lichsu` + `doc_tep`) / lượt = cửa sổ × 79 // 100 − độ dài câu đã gửi;
  hết trần → câu báo hết giới hạn đọc (không trả phần vượt).
- N-C3b1-3: phần trừ ở trần lịch sử (`tru`) = phần chèn THẬT (độ dài câu gửi − phần lịch sử + câu hỏi) ở 03 nhánh Codex:
  app-server có công cụ · app-server không công cụ (khai lỗi / không đạt) · exec.
Chữ đoạn lượt, hết trần ký tự: CDO CHU-C3b1-KQ N40–N43 (TẠM P13-CHU, QĐ648). 0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm.
"""
import json
import subprocess
import unittest
from unittest import mock

from kiemthu.ban0110.khung_p13 import ban_tom, goi_mau
from kiemthu.ban0110.test_p13_doc_lichsu import mong
from kiemthu.ban0110.test_p13_doc_tep import NenTep, chu_dai, goi_tep, tra_chu
from kiemthu.ban0110.test_p22_congcu_kynang import XONG
from maychu.hethong.mohinh import congai, docchu, lichsu, trochuyen

# Chữ CDO CHU-C3b1-KQ (Danhsach_Chu_Tam_0110 mục 1i-2 N40–N43 cột A) – TẠM P13-CHU (QĐ648)
N22_DOAN = "Nguyên văn lượt {tu} của cuộc này – đoạn {doan}/{tong} (ký tự {a}–{b}):"   # N40
N22_TIEP = "Lượt {tu} còn phần sau. Cần thì gọi lại với tu_luot = {tu}, den_luot = {tu}, doan = {ke}."   # N41
N22_DOAN_SAI = "Lượt {tu} có {tong} đoạn. Gọi lại với doan từ 1 đến {tong}."   # N42
N33_KYTU = ("Đã đạt giới hạn đọc của lượt này ({n} ký tự). Trả lời tiếp bằng nội dung đã có; phần chưa đọc được thì nói"
            " rõ với người dùng, không đoán.")   # N43
DOAN = 20_000


def so(x: int) -> str:
    return f"{x:,}".replace(",", ".")


class KiemDoanLuot(unittest.TestCase):
    def test_chu_tam(self):
        C = lichsu.CHU
        self.assertEqual((C["N40"], C["N41"], C["N42"], C["N43"]),
                         (N22_DOAN, N22_TIEP, N22_DOAN_SAI, N33_KYTU))
        k = lichsu.khai_doc_lichsu()["inputSchema"]
        self.assertEqual(k["properties"]["doan"], {"type": "integer", "minimum": 1, "description": "Số đoạn cần đọc, từ 1"})
        self.assertEqual(k["required"], ["tu_luot", "den_luot"])                    # doan không bắt buộc

    def test_luot_don_dai_tra_theo_doan(self):
        g = goi_mau(3, dai=25_000)                                                  # lượt 2 ≈ 50.000 ký tự
        khoi = mong(g["tin"], 2, 2).split("\n", 1)[1]                               # nguyên văn khối lượt 2
        tong = -(-len(khoi) // DOAN)
        self.assertEqual(tong, 3)
        ghep = []
        for d in range(1, tong + 1):
            thamso = {"tu_luot": 2, "den_luot": 2, **({"doan": d} if d > 1 else {})}
            kq = lichsu.doc_lichsu(g, thamso)
            a, b = (d - 1) * DOAN, min(d * DOAN, len(khoi))
            dau = N22_DOAN.format(tu=2, doan=d, tong=tong, a=so(a + 1), b=so(b))
            mong_chu = dau + "\n" + khoi[a:b] + ("\n\n" + N22_TIEP.format(tu=2, ke=d + 1) if d < tong else "")
            self.assertEqual(kq, {"ok": True, "chu": mong_chu, "tu": 2, "den": 2}, d)
            self.assertLessEqual(len(khoi[a:b]), DOAN)
            ghep.append(khoi[a:b])
        self.assertEqual("".join(ghep), khoi)                                       # đủ, không cắt câm
        for d in (0, 4, "2", True):
            self.assertEqual(lichsu.doc_lichsu(g, {"tu_luot": 2, "den_luot": 2, "doan": d}),
                             {"ok": False, "chu": N22_DOAN_SAI.format(tu=2, tong=3)}, d)

    def test_khoang_ngan_giu_nhu_cu(self):
        g = goi_mau(10, dai=200)
        self.assertEqual(lichsu.doc_lichsu(g, {"tu_luot": 3, "den_luot": 4}),
                         {"ok": True, "chu": mong(g["tin"], 3, 4), "tu": 3, "den": 4})
        self.assertEqual(lichsu.doc_lichsu(g, {"tu_luot": 3, "den_luot": 4, "doan": 1})["chu"], mong(g["tin"], 3, 4))
        self.assertEqual(lichsu.doc_lichsu(g, {"tu_luot": 3, "den_luot": 4, "doan": 2}),
                         {"ok": False, "chu": N22_DOAN_SAI.format(tu=3, tong=1)})
        self.assertIsNotNone(lichsu.khoang_luot({"tu_luot": 3, "den_luot": 4, "doan": 2}))   # chữ bước vẫn lấy số lượt


class KiemTranTong(NenTep):
    def test_tran_tong_hai_cong_cu(self):
        """Trần tổng = cửa sổ × 79 // 100 − độ dài câu đã gửi, tính chung 02 công cụ; vượt → N33 ký tự, không trả phần vượt."""
        dai = chu_dai(400_000)
        dk = trochuyen._chuan_bi_tep([self.tao_tep("a" * 64, "Lớn.txt", dai)], self.luot_dir)
        gls = goi_mau(3, dai=25_000)
        cc = congai._CongCuKn(self.dl, kn=False, lichsu=gls, tep=dk["cc"], thu_muc_luot=self.luot_dir, cua_so=258_400)
        cc.dat_cau(50_000)
        tran = 258_400 * 79 // 100 - 50_000
        self.assertEqual(cc.tran_tong, tran)
        da, kq = 0, None
        goi = [{"tool": "igm360_doc_lichsu", "arguments": {"tu_luot": 2, "den_luot": 2}}] + \
            [{"tool": "igm360_doc_tep", "arguments": {"tep": "a" * 64 + ".txt", "doan": d}} for d in range(1, 21)]
        for p in goi:
            kq = cc.xu_ly(p)
            chu, ok = kq["contentItems"][0]["text"], kq["success"]
            if not ok:
                break
            da += len(chu)
        self.assertEqual((chu, ok), (N33_KYTU.format(n=so(tran)), False))
        self.assertLessEqual(da, tran)
        self.assertGreater(da + DOAN, tran)                                         # chỉ dừng khi đoạn kế thật sự vượt
        self.assertEqual(cc.xu_ly(goi[1])["contentItems"][0]["text"], N33_KYTU.format(n=so(tran)))   # hết thì hết

    def test_duong_that_tran_theo_cau_gui(self):
        """Đường thật: trần tổng lấy độ dài câu THẬT gửi app-server (Codex 258.400)."""
        dai = chu_dai(300_000)
        dk = trochuyen._chuan_bi_tep([self.tao_tep("a" * 64, "Lớn.txt", dai)], self.luot_dir)
        self.luot_tep(dk, {"buoc": [*(goi_tep(200 + d, doan=d) for d in range(1, 16)), *XONG]},
                      ls={**goi_mau(2, dai=300), "hoi": "Câu hỏi về tệp"})
        g = self.da_ghi()
        tran = 258_400 * 79 // 100 - len(g["cau"])
        kq = [tra_chu(g, 200 + d) for d in range(1, 16)]
        dat = [c for c, ok in kq if ok]
        self.assertLessEqual(sum(len(c) for c in dat), tran)
        self.assertIn((N33_KYTU.format(n=so(tran)), False), kq)


class KiemTruThat(NenTep):
    """N-C3b1-3: `tru` = phần chèn thật ở 03 nhánh (có tệp 112.000 + tệp 15.000; có kỹ năng → K23)."""

    def setUp(self):
        super().setUp()
        self.dk = trochuyen._chuan_bi_tep([self.tao_tep("a" * 64, "Dài.txt", chu_dai(112_000)),
                                           self.tao_tep("c" * 64, "Vừa.txt", chu_dai(15_000))], self.luot_dir)
        self.gls = {**goi_mau(60, dai=300, tomtat=ban_tom(), den_luot=40), "hoi": "Câu hỏi về tệp"}

    def kiem(self, kq, cau):
        ls = kq["lichsu"]
        goc = lichsu.dung_lichsu(self.gls, "goi_chatgpt", {"cua_so": ls["cua_so"]}, ls["co_congcu"], tru=ls["tru"])["chu"]
        self.assertIn(goc, cau)
        self.assertEqual(len(cau) - len(goc), ls["tru"])                           # phần trừ = phần chèn thật

    def test_app_server_co_cong_cu(self):
        with mock.patch.object(lichsu, "NEN_BAT", True):
            kq, _, cs = self.luot_tep(self.dk, {"buoc": XONG}, ls=self.gls)
            self.assertIn("igm360_doc_tep", [k["name"] for k in self.da_ghi()["thread_start"]["dynamicTools"]])
            self.assertTrue(kq["lichsu"]["nen"] and kq["lichsu"]["tom_den_luot"] == 40)   # có bản tóm + công cụ
            self.kiem(kq, cs.call_args[0][2])

    def test_app_server_khai_loi(self):
        """`_congcu_luot` trả None (khai lỗi) mà `congcu_as` đạt: câu chèn `chen` đầy đủ → dựng lại cho khớp phần trừ."""
        for bat in (False, True):
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", bat), \
                    mock.patch.object(congai, "_congcu_luot", return_value=None):
                kq, _, cs = self.luot_tep(self.dk, {"buoc": XONG}, ls=self.gls)
                cau = cs.call_args[0][2]
                self.assertIn(chu_dai(112_000)[:100_000], cau)                     # tệp chèn đủ 100.000
                self.assertNotIn(ban_tom(), cau)                                   # không có công cụ → không bản tóm
                self.kiem(kq, cau)

    def test_app_server_khong_dat(self):
        self.dat_kq(False)
        kq, _, cs = self.luot_tep(self.dk, {"buoc": XONG}, ls=self.gls)
        self.kiem(kq, cs.call_args[0][2])

    def test_exec(self):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            kq, _, _ = self.luot_tep(self.dk, nghe=False, ls=self.gls)
        self.kiem(kq, self.vao[-1])

    def test_can_exec(self):
        ra = '{"type": "item.completed", "item": {"type": "agent_message", "text": "Từ exec"}}\n'
        vao = []

        def dan(lenh, env, cau, *a, **k):
            vao.append(cau)
            return subprocess.CompletedProcess(lenh, 0, ra, "")
        with mock.patch.object(lichsu, "NEN_BAT", True):
            kq, _, _ = self.luot_tep(self.dk, {"tu_choi_truong": True, "buoc": XONG}, chay_dan=dan, ls=self.gls)
        self.kiem(kq, vao[-1])


if __name__ == "__main__":
    unittest.main()
