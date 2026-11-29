"""Bài kiểm 0.11.0 P7 – N2 (QA lượt A P7, CPO LUOTA-0110-P7-NHAN): số đếm ở màn 27 "Kỹ năng, quy tắc".

Quy chuẩn số đếm (CLAUDE.md dự án mục 4, AGENTS giaodien): số 1–9 đứng trước danh từ đếm ghi 02 chữ số; số 0 ghi "0"; số từ 10
giữ nguyên (chấm ngăn nghìn). Lỗi đã gặp (bcdcd0d): "00 tệp", "Dùng 00 lần" – hàm `hai()` đệm cả số 0.
Chạy hàm vẽ thuần `veDsKynang` / `veCtKynang` bằng node với 0, 1, 9, 10, 12.
"""
import re
import unittest

from kiemthu.ban0110.kn_node import CO_NODE, chay

SO = [0, 1, 9, 10, 12]
MONG = ["0", "01", "09", "10", "12"]


def chu(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace("&nbsp;", " ").replace(" ", " ")).strip()


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemSoDem(unittest.TestCase):
    def test_pd24_so_dem_0_1_9_10_12(self):
        ma = ("const so = " + str(SO) + ";\n"
              "const kn = n => Array.from({length: n}, (_, i) => ({ma: 'k' + i, ten: 'K' + i, ban: 1, ngay: '2026-11-27T10:00:00+07:00', so_lan_dung: 1, trangthai: 'dung'}));\n"
              "console.log(JSON.stringify({\n"
              " tep: so.map(n => veDsKynang({quytac: [], kynang: kn(n), muc_canhbao: 8000, quytac_chung: {co: false}}, null)),\n"
              " dung_ds: so.map(n => veDsKynang({quytac: [], kynang: [{ma: 'a', ten: 'A', ban: 1, ngay: '2026-11-27T10:00:00+07:00', so_lan_dung: n, trangthai: 'dung'}], muc_canhbao: 8000}, null)),\n"
              " dung_ct: so.map(n => (KN.ds = null, veCtKynang('a', {kieu: 'kynang', ten: 'A', so_lan_dung: n, trangthai: 'dung', cac_ban: []}))),\n"
              " mota: so.map(n => (KN.ds = null, veCtKynang('a', {kieu: 'kynang', ten: 'A', mota: 'x'.repeat(n), cac_ban: []}))),\n"
              " dem: so.map(n => veDsKynang({quytac: [{kieu: 'quytac_chung', ma: 'L', ten: 'L', ban: 1, ngay: '2026-11-27T10:00:00+07:00', do_dai: n, trangthai: 'dung'}], kynang: [], muc_canhbao: 8000}, null))}));")
        b = chay(ma)
        for i, (n, m) in enumerate(zip(SO, MONG)):
            with self.subTest(so=n):
                self.assertIn("Kỹ năng, quy tắc " + m + " tệp", chu(b["tep"][i]))
                self.assertIn("Dùng " + m + " lần", chu(b["dung_ds"][i]))
                self.assertIn("Số lần dùng Dùng " + m + " lần", chu(b["dung_ct"][i]))
                if n:   # mô tả rỗng thì không có mục Mô tả
                    self.assertIn("Mô tả " + m + " / 150 ký tự", chu(b["mota"][i]))
                self.assertIn(m + " / 8.000 ký tự", chu(b["dem"][i]))
        for k, ds in b.items():
            for h in ds:
                self.assertNotRegex(chu(h), r"(?<![\d.])00(?![\d.])", k)   # không còn "00"


if __name__ == "__main__":
    unittest.main()
