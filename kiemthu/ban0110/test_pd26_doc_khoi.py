"""Bài kiểm 0.11.0 P7 sửa theo CDA SOAT-P7-MA-KQ + CPO SOAT-P7-MA-KQ-NHAN (phiếu dựng PD24, PD26, PD29):
(2) A13 đọc tệp tải lên theo khối – CDA DOC-KHOI-TIEUCHI: K-a giải mã UTF-8 tăng dần, đếm ký tự thân như `kiem_khuon`;
K-b dừng ngay khi thân > 12.000 (kỹ năng, phụ lục, bản nền quy tắc học), không giữ phần còn lại, không ghi đĩa / git;
K-d tệp 12.000 / 12.001 ký tự có chữ có dấu ở biên khối, tệp vài trăm MB sinh bằng luồng → dừng sớm, bộ nhớ không tăng
theo cỡ tệp. Lõi giữ trần kỹ thuật 1 MB như cfbee6e (K-c chờ chốt TRAN-LOI).
(3) N1 `GIT_OPTIONAL_LOCKS=0`; N2 `la_kho_git`, `git init chung/` qua `chay_git` / `KHOA_GIT`.
"""
import ast
import os
import tracemalloc
import unittest
from pathlib import Path

from kiemthu.ban0110.khung_p7 import NenP7, tep_hoc, tep_kynang, tep_loi
from maychu.dulieu import bonao
from maychu.hethong.mohinh import quytac

GOC = Path(__file__).resolve().parents[2]
H = {"X-IGM360": "1"}


def doc_khoi(du_lieu: bytes, co: int) -> tuple[dict, int]:
    """Đưa `du_lieu` vào `DocTaiLen` từng khối `co` byte; trả (kết quả, số byte đã đưa vào lúc dừng)."""
    d, da = quytac.DocTaiLen(), 0
    for i in range(0, len(du_lieu), co):
        da += len(du_lieu[i:i + co])
        kq = d.them(du_lieu[i:i + co])
        if kq is not None:
            return kq, da
    return d.xong(), da


def than_dau(n: int) -> str:
    """Thân đúng `n` ký tự, toàn chữ có dấu nhiều byte ("ệ" = 3 byte UTF-8)."""
    return "ệ" * n


class KiemDocKhoi(unittest.TestCase):
    def test_ka_bien_khoi_va_dem_nhu_kiem_khuon(self):
        for n, dat in ((12_000, True), (12_001, False)):
            chu = tep_kynang(than=than_dau(n))
            self.assertEqual(len(quytac.doc_dau_tep(chu)["than"]), n)
            for co in (1, 2, 7, 64 * 1024):   # mọi kiểu cắt biên khối, kể cả giữa 01 ký tự 3 byte
                kq, _ = doc_khoi(("﻿" + chu).replace("\n", "\r\n").encode("utf-8"), co)
                if dat:
                    self.assertEqual(kq, {"chu": chu}, co)                              # đúng từng ký tự sau chuẩn hóa
                    self.assertEqual(quytac.kiem_khuon(kq["chu"]), [])
                else:
                    self.assertEqual(kq["loi"], [{"dong": "Thân", "ma_loi": "than_dai",
                                                  "chu": "Thân · Dài quá 12.000 ký tự"}], co)   # K-SOM (CPO CHU-DUNGSOM-NHAN)
                    self.assertTrue(kq["dung_som"])

    def test_kb_loai_co_tran(self):
        """Phụ lục, bản nền quy tắc học cũng dừng ở 12.000; lỗi khác của khối đầu tệp vẫn báo cùng lúc."""
        for chu in (tep_hoc(than="x" * 12_001), tep_kynang(mota="m" * 151, than="x" * 13_000)):
            kq, _ = doc_khoi(chu.encode(), 4096)
            self.assertIn("than_dai", [x["ma_loi"] for x in kq["loi"]])
        self.assertEqual([x["ma_loi"] for x in quytac.kiem_khuon(tep_hoc(than="x" * 12_001))], ["than_dai"])
        kq, _ = doc_khoi(tep_kynang(mota="m" * 151, than="x" * 13_000).encode(), 4096)
        self.assertEqual([x["ma_loi"] for x in kq["loi"]], ["mota_dai", "than_dai"])

    def test_kb_kd_tep_rat_lon_dung_som(self):
        """Tệp kỹ năng ~300 MB sinh bằng luồng: đọc ≤ vài khối rồi dừng, đỉnh bộ nhớ không theo cỡ tệp."""
        dau = tep_kynang(than="").encode()
        khoi = ("ệ" * 21_845 + "a").encode()          # 65.536 byte / khối
        tong = 300 * 1024 * 1024 // len(khoi)

        def luong():
            yield dau
            for _ in range(tong):
                yield khoi
        tracemalloc.start()
        try:
            d, so_khoi = quytac.DocTaiLen(), 0
            for k in luong():
                so_khoi += 1
                kq = d.them(k)
                if kq is not None:
                    break
            _, dinh = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(kq["loi"][0]["ma_loi"], "than_dai")
        self.assertLessEqual(so_khoi, 3)                                              # dừng sớm: 01 khối đầu + 01 khối thân
        self.assertLess(dinh, 2 * 1024 * 1024)                                        # < 2 MB với tệp 300 MB

    def test_khong_khoi_dau_va_byte_la_dung_ngay(self):
        kq, da = doc_khoi(b"# Ti\xc3\xaau \xc4\x91\xe1\xbb\x81\n" + b"x" * 5_000_000, 1024)
        self.assertEqual([x["ma_loi"] for x in kq["loi"]], ["khong_khoi_dau"])
        self.assertLessEqual(da, 1024)
        kq, da = doc_khoi(b"---\nkieu: kynang\n\xff\xfe" + b"x" * 5_000_000, 1024)
        self.assertEqual([x["ma_loi"] for x in kq["loi"]], ["khong_doc_duoc"])
        self.assertLessEqual(da, 1024)
        kq, _ = doc_khoi(b"---\nkieu: kynang\nma: a\n---\nthan \xe1\xbb", 3)          # cắt giữa ký tự ở cuối tệp
        self.assertEqual([x["ma_loi"] for x in kq["loi"]], ["khong_doc_duoc"])

    def test_kc_loi_khong_tran_12000(self):
        """Lõi bộ quy tắc chung: không trần 12.000 (QĐ617) – 16.000+ ký tự nhận, chỉ cảnh báo; trần lõi là QĐ717
        (bài `test_pd26_qd717.py`)."""
        vua = tep_loi(than_phan=[f"## Phần {i}. Mục {i}\n\n" + "x" * 2_000 + "\n" for i in range(1, 9)])
        self.assertEqual(doc_khoi(vua.encode(), 1000)[0], {"chu": vua})


class KiemDocKhoiA13(NenP7):
    def test_a13_kynang_2mb_bao_12000_khong_ghi(self):
        c = self.khach("chu")
        r = c.post("/api/kynang/tai_len", content=tep_kynang(than="x" * 2_000_000).encode(), headers=H)
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["detail"]["loi"][0]["chu"], "Thân · Dài quá 12.000 ký tự")   # K-SOM
        self.assertEqual(self.g13("phan-tich-thu"), [])                               # không ghi G13
        self.assertEqual(self.f04(), [])
        r = c.post("/api/kynang/tai_len", content=tep_kynang().encode(), headers=H)
        self.assertEqual((r.status_code, r.json()["ban"]), (200, 1))

    def test_a13_quytac_hoc_qua_12000_khong_ghi_git(self):
        self.can_git()
        c = self.khach("chu")
        r = c.post("/api/kynang/tai_len", content=tep_hoc(than="x" * 12_001).encode(), headers=H)
        self.assertEqual((r.status_code, r.json()["detail"]["loi"][0]["ma_loi"]), (422, "than_dai"))
        self.assertFalse((self.dl / "bonao" / bonao.TEP_HOC).exists())
        self.assertNotEqual(bonao.chay_git(self.dl / "bonao", "rev-parse", "--verify", "HEAD").returncode, 0)   # 0 commit


class KiemGitN1N2(NenP7):
    def test_n1_n2(self):
        self.assertEqual(bonao._moi_truong_git()["GIT_OPTIONAL_LOCKS"], "0")
        nguon = (GOC / "maychu/dulieu/bonao.py").read_text(encoding="utf-8")
        cay = ast.parse(nguon)
        goi = [n for n in ast.walk(cay) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "run"]
        self.assertEqual(len(goi), 1)                                                  # 01 chỗ chạy git: `chay_git`
        ham = {n.name: ast.get_source_segment(nguon, n) for n in cay.body if isinstance(n, ast.FunctionDef)}
        self.assertIn("chay_git(noi,", ham["la_kho_git"])
        self.assertIn("with KHOA_GIT:", ham["khoi_tao"])
        self.assertIn('chay_git(chung, "init"', ham["khoi_tao"])
        self.assertIn("--workers", nguon[nguon.index("KHOA_GIT = "):nguon.index("TEP_LOI = ")])   # N3
        self.assertTrue(bonao.la_kho_git(self.dl / "bonao" / "chung") or not bonao._git())
        _ = os


if __name__ == "__main__":
    unittest.main()
