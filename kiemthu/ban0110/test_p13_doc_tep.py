"""Bài kiểm 0.11.0 P13 T3-05 [DL] phần `doc_tep` – cách (6) (QĐ725 (5); CPO P13-C6; CDA PTD-23 mục 2 cách (6), mục 5).

- Codex app-server (bản đạt `congcu_as`): tệp của chính lượt > 20.000 ký tự KHÔNG chèn vào câu – câu N26 thay chỗ chèn;
  khai công cụ igm360_doc_tep, AI đọc theo đoạn 20.000 ký tự từ bản chữ `<băm>.chu.txt` (Word / Excel / PDF) hoặc chính
  tệp chữ; đúng đoạn → N27 + nguyên văn; đoạn sai → N29; tệp lạ / `..` / tệp lượt khác / tệp đã chèn → N28; lỗi đọc → N30;
  chữ bước N32.
- Codex exec / bản không đạt / app-server lỗi chạy lại exec: giữ chèn 100.000 ký tự + câu F05-5 như cũ. Mức QĐ460 không đổi.
- Đường thật: `trochuyen._chuan_bi_tep` (thật) → `congai.goi` (thật) → `_chay_as` (thật) → app-server giả gọi công cụ với
  tên tệp lấy từ câu N26 thật.
Chữ N23–N30, N32: CDO Danhsach_Chu_Tam_0110 mục 1i-2 cột A (N32 vế B là chữ dự phòng) – TẠM P13-CHU (QĐ648).
0 CLI thật, 0 npm, 0 mạng, dữ liệu tạm.
"""
import json
import subprocess
import unittest
from unittest import mock

from kiemthu.ban0110.test_p22_congcu_kynang import XONG, NenP22, NgheGhi
from kiemthu.ban0110.test_p6_thumuc_luot import W, docx_mau
from maychu.dulieu import maso
from maychu.hethong.mohinh import congai, docchu, loidan, trochuyen

N23 = "igm360_doc_tep"
N24 = ("Đọc chữ của 01 tệp đính kèm ở lượt này theo từng đoạn {doan} ký tự. Dùng cho tệp ghi \"đọc bằng công cụ\" trong câu"
       " hỏi. Truyền tep = tên tệp, chép đúng như trong câu; doan = số đoạn, từ 1. Đọc đoạn 1 trước; cần phần sau thì gọi"
       " đoạn kế – không đoán phần chưa đọc.")
N25 = ("Tên tệp, chép đúng như trong câu hỏi", "Số đoạn cần đọc, từ 1")
N26 = ("Tệp đính kèm {ten}: dài {n} ký tự ({tong} đoạn), không chèn vào câu. Đọc bằng công cụ igm360_doc_tep với tep = {tep},"
       " đọc các đoạn cần cho câu hỏi.")
N27 = "Tệp {ten} – đoạn {doan}/{tong} (ký tự {tu}–{den}):"
N28 = "Không có tệp này ở lượt này. Chỉ dùng tên tệp ghi trong câu hỏi."
N29 = "Tệp {ten} có {tong} đoạn. Gọi lại với doan từ 1 đến {tong}."
N30 = "Chưa đọc được chữ của tệp {ten}. Trả lời tiếp không theo tệp này và nói rõ với người dùng là chưa đọc được tệp."
N32 = ("đọc tệp {ten}", "đọc tệp")
F05_5 = "[Tệp {ten} dài hơn 100.000 ký tự, chỉ gửi 100.000 ký tự đầu.]"
DOAN = 20_000
MAU_TEP = r"tep = ([0-9a-f]{64}\.[0-9a-z]+),"


def chu_dai(n: int) -> str:
    """Chữ không lặp (mỗi vị trí 01 dấu riêng) để dò đúng đoạn."""
    s = "".join(f"[{i:07d}]" for i in range(n // 9 + 1))
    return s[:n]


def goi_tep(id_, tep=None, doan=1, **k):
    b = {"loai": "goi", "id": id_, "tool": N23, **k}
    if "arguments" not in k:
        if tep is None:
            b["arguments"], b["tu_cau"] = {"doan": doan}, {"tep": [MAU_TEP, None]}
        else:
            b["arguments"] = {"tep": tep, "doan": doan}
    return b


def tra_chu(g, id_) -> tuple:
    m = g["tra"].get(json.dumps(id_)) or {}
    r = m.get("result") or {}
    return ((r.get("contentItems") or [{}])[0].get("text"), r.get("success"))


class KiemChu(unittest.TestCase):
    def test_chu_tam_va_khai(self):
        C = docchu.CHU_DOCTEP
        self.assertEqual((C["N23"], C["N24"], C["N25_tep"], C["N25_doan"], C["N26"], C["N27"], C["N28"], C["N29"], C["N30"],
                          C["N32"]), (N23, N24, *N25, N26, N27, N28, N29, N30, N32))
        self.assertEqual((docchu.DOAN_TEP, docchu.NGUONG_CONGCU), (DOAN, 20_000))
        self.assertEqual(docchu.khai_doc_tep(), {
            "type": "function", "name": N23, "description": N24.replace("{doan}", "20.000"),
            "inputSchema": {"type": "object", "properties": {
                "tep": {"type": "string", "maxLength": 128, "description": N25[0]},
                "doan": {"type": "integer", "minimum": 1, "description": N25[1]}},
                "required": ["tep", "doan"], "additionalProperties": False},
            "deferLoading": False})

    def test_qd460_khong_doi(self):
        self.assertEqual((docchu.WORD_XML_TOIDA, docchu.EXCEL_KYTU_TOIDA, docchu.EXCEL_HANG_TOIDA, docchu.PDF_TRANG_TOIDA),
                         (20 * 1024 * 1024, 400_000, 5_000, 300))
        self.assertEqual(trochuyen.CAT_CODEX, 100_000)


class NenTep(NenP22):
    def setUp(self):
        super().setUp()
        self.ma = maso.tao()
        self.luot_dir = loidan.tao_thumuc(loidan.thumuc_luot(self.ma, self.dl))

    def tao_tep(self, bam: str, ten: str, chu: str) -> dict:
        (self.luot_dir / (bam + ".txt")).write_text(chu, encoding="utf-8", newline="")
        return {"ma_tep": bam, "ten": ten, "co": len(chu), "tep": bam + ".txt"}

    def luot_tep(self, dk, *kich_ban, nghe=True, chay_dan=None, ls=None):
        n = NgheGhi() if nghe else None
        tok = congai._NGHE.set(n)
        try:
            with mock.patch.object(congai, "_chay_as", side_effect=self.doi_as(*kich_ban)) as cs:
                if chay_dan is not None:
                    with mock.patch.object(congai, "_chay_dan", side_effect=chay_dan):
                        kq = congai.goi("Câu hỏi về tệp", loai_viec="trochuyen", ma_luot=self.ma, tep=dk, thumuc=self.dl, lichsu=ls)
                else:
                    kq = congai.goi("Câu hỏi về tệp", loai_viec="trochuyen", ma_luot=self.ma, tep=dk, thumuc=self.dl, lichsu=ls)
        finally:
            congai._NGHE.reset(tok)
        return kq, n, cs


class KiemChuanBi(NenTep):
    def test_tach_nhanh_chen(self):
        dai, vua, ngan = chu_dai(112_000), chu_dai(20_000), "ngắn"
        ds = [self.tao_tep("a" * 64, "Dài.txt", dai), self.tao_tep("b" * 64, "Vừa.txt", vua), self.tao_tep("c" * 64, "Ngắn.txt", ngan)]
        dk = trochuyen._chuan_bi_tep(ds, self.luot_dir)
        self.assertIn(dai[:100_000], dk["chen"])                                    # exec: giữ chèn 100.000 + F05-5
        self.assertNotIn(dai[:100_001], dk["chen"])
        self.assertIn(F05_5.format(ten="Dài.txt"), dk["chen"])
        self.assertEqual(dk["chen_cc"].split("\n\n")[0],
                         N26.format(ten="Dài.txt", n="112.000", tong=6, tep="a" * 64 + ".txt"))
        self.assertFalse(dai[50_000:50_050] in dk["chen_cc"])                       # 0 chữ tệp lớn trong câu
        self.assertIn(vua, dk["chen_cc"])                                           # đúng 20.000 → vẫn chèn đủ
        self.assertIn("ngắn", dk["chen_cc"])
        self.assertEqual([x["tep"] for x in dk["cc"]], ["a" * 64 + ".txt"])

    def test_docx_doc_tu_ban_chu(self):
        bam, than = "d" * 64, chu_dai(30_000)
        docx_mau(self.luot_dir / (bam + ".docx"), f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>{than}</w:t></w:r>'
                                                  '</w:p></w:body></w:document>')
        dk = trochuyen._chuan_bi_tep([{"ma_tep": bam, "ten": "Hợp đồng.docx", "co": 1, "tep": bam + ".docx"}], self.luot_dir)
        self.assertEqual(dk["cc"][0]["nguon"], bam + ".chu.txt")
        kq = docchu.doc_tep(dk["cc"], self.luot_dir, {"tep": bam + ".docx", "doan": 2})
        chu = (self.luot_dir / (bam + ".chu.txt")).read_text(encoding="utf-8")
        self.assertEqual(kq, {"ok": True, "chu": N27.format(ten="Hợp đồng.docx", doan=2, tong=2, tu="20.001",
                                                            den="30.000") + "\n" + chu[20_000:]})
        self.assertIn(than[25_000:25_100], kq["chu"])


class KiemCongCu(NenTep):
    def setUp(self):
        super().setUp()
        self.dai = chu_dai(112_000)
        self.ds = [self.tao_tep("a" * 64, "Dài.txt", self.dai), self.tao_tep("c" * 64, "Ngắn.txt", "ngắn")]
        self.dk = trochuyen._chuan_bi_tep(self.ds, self.luot_dir)

    def test_duong_that_doc_dung_doan(self):
        """Câu 0 chữ tệp lớn + N26; khai igm360_doc_tep; tên tệp lấy từ câu thật; đoạn 1–6 đúng từng ký tự; đoạn 7 → N29."""
        kq, n, _ = self.luot_tep(self.dk, {"buoc": [*(goi_tep(70 + d, doan=d) for d in range(1, 8)), *XONG]})
        self.assertEqual(kq["chu"], "ok")
        g = self.da_ghi()
        self.assertIn(N23, [k["name"] for k in g["thread_start"]["dynamicTools"]])
        self.assertIn(docchu.khai_doc_tep(), g["thread_start"]["dynamicTools"])
        self.assertIn(N26.format(ten="Dài.txt", n="112.000", tong=6, tep="a" * 64 + ".txt"), g["cau"])
        self.assertNotIn(self.dai[50_000:50_050], g["cau"])
        self.assertNotIn(self.dai[:50], g["cau"])
        self.assertIn("ngắn", g["cau"])                                              # tệp nhỏ vẫn chèn
        self.assertEqual({x["tep"] for x in g["tu_cau"]}, {"a" * 64 + ".txt"})
        for d in range(1, 7):
            a, b = (d - 1) * DOAN, min(d * DOAN, 112_000)
            tu, den = f"{a + 1:,}".replace(",", "."), f"{b:,}".replace(",", ".")
            self.assertEqual(tra_chu(g, 70 + d), (N27.format(ten="Dài.txt", doan=d, tong=6, tu=tu, den=den) + "\n"
                                                  + self.dai[a:b], True), d)
        self.assertEqual(tra_chu(g, 77), (N29.format(ten="Dài.txt", tong=6), False))
        self.assertIn(("buoc", {"ten": N32[0].format(ten="Dài.txt")}), n.su_kien)

    def test_tep_la_ngoai_luot(self):
        khac = loidan.tao_thumuc(loidan.thumuc_luot("LUOTKHAC", self.dl))
        (khac / ("e" * 64 + ".txt")).write_text(chu_dai(50_000), encoding="utf-8")
        sai = ["../LUOTKHAC/" + "e" * 64 + ".txt", "e" * 64 + ".txt", "c" * 64 + ".txt", str(self.luot_dir / ("a" * 64 + ".txt")),
               "a" * 64 + ".chu.txt", "Dài.txt", "_lichsu/hoithoai.md"]
        buoc = [goi_tep(80 + i, tep=t) for i, t in enumerate(sai)]
        buoc += [goi_tep(90, arguments={"tep": "a" * 64 + ".txt"}), goi_tep(91, arguments="tep=x"),
                 goi_tep(92, tep="a" * 64 + ".txt", doan=0), goi_tep(93, tep="a" * 64 + ".txt", doan="1"),
                 goi_tep(94, tep="a" * 64 + ".txt", doan=True)]
        _, n, _ = self.luot_tep(self.dk, {"buoc": [*buoc, *XONG]})
        g = self.da_ghi()
        for i in range(len(sai)):
            self.assertEqual(tra_chu(g, 80 + i), (N28, False), sai[i])
        self.assertEqual((tra_chu(g, 90), tra_chu(g, 91)), ((N28, False), (N28, False)))
        for i in (92, 93, 94):
            self.assertEqual(tra_chu(g, i), (N29.format(ten="Dài.txt", tong=6), False), i)
        buoc = [du["ten"] for l, du in n.su_kien if l == "buoc"]
        self.assertEqual(buoc[:len(sai)], [N32[1]] * len(sai))                       # tên lạ → vế dự phòng

    def test_loi_doc(self):
        (self.luot_dir / ("a" * 64 + ".txt")).unlink()
        self.luot_tep(self.dk, {"buoc": [goi_tep(95, tep="a" * 64 + ".txt"), *XONG]})
        self.assertEqual(tra_chu(self.da_ghi(), 95), (N30.format(ten="Dài.txt"), False))

    def test_exec_giu_chen(self):
        with mock.patch.object(congai, "_chay", side_effect=self.chay):
            _, _, cs = self.luot_tep(self.dk, nghe=False)
        cs.assert_not_called()
        vao = self.vao[-1]
        self.assertIn(self.dai[:100_000], vao)
        self.assertIn(F05_5.format(ten="Dài.txt"), vao)
        self.assertNotIn(N23, vao)

    def test_khong_dat_giu_chen(self):
        self.dat_kq(False)
        self.luot_tep(self.dk, {"buoc": XONG})
        g = self.da_ghi()
        self.assertNotIn("dynamicTools", g["thread_start"])
        self.assertIn(self.dai[:100_000], g["cau"])
        self.assertIn(F05_5.format(ten="Dài.txt"), g["cau"])
        self.assertNotIn(N23, g["cau"])

    def test_can_exec_giu_chen(self):
        ra = '{"type": "item.completed", "item": {"type": "agent_message", "text": "Từ exec"}}\n'
        vao = []

        def dan(lenh, env, cau, *a, **k):
            vao.append(cau)
            return subprocess.CompletedProcess(lenh, 0, ra, "")
        kq, _, _ = self.luot_tep(self.dk, {"tu_choi_truong": True, "buoc": XONG}, chay_dan=dan)
        self.assertEqual(kq["chu"], "Từ exec")
        self.assertIn(N23, [k["name"] for k in self.da_ghi()["thread_start"]["dynamicTools"]])
        self.assertIn(self.dai[:100_000], vao[-1])                                   # exec: chèn lại 100.000 + F05-5
        self.assertIn(F05_5.format(ten="Dài.txt"), vao[-1])
        self.assertNotIn(N23, vao[-1])


if __name__ == "__main__":
    unittest.main()
