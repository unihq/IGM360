"""Câu đã nhớ ở tệp trước không làm tắt phép so lệch 30 lần (KT-0129-162; QĐ990, QĐ931, QĐ1019): 09 kiểu nhớ × tệp sau hợp cỡ, lệch cỡ × shop chưa có số cũ, có 3 ngày,
16 ngày. Hợp cỡ: 0 câu, đúng số. Lệch cỡ: phải hỏi. Tiêu đề tự ghi "nghìn" mà shop chưa có số cũ: theo tiêu đề, không hỏi (QĐ935)."""
from datetime import date, timedelta
from kiemthu.ban0129.test_t129m4_bangy import NenBang, NGAY
O, K = dict(gmv="GMV (RM)"), dict(gmv="GMV (RM, nghìn)")
# tên: (tệp 1, cột, mã câu, câu trả lời, tệp sau hợp cỡ, số đúng, tệp sau lệch cỡ)
KIEU = {
 "o:so":    ((94, "95k", 96), O, "CH14", 1, (93, "94k", 97), (93, 94, 97), (94000, "95k", 96000)),
 "o:chu":   ((94000, "95k", 96000), O, "CH14", "theo_o", (93000, "94k", 97000), (93000, 94000, 97000), (94, "95k", 96)),
 "cham":    ((94000, "95.000", 96000), O, "CH4", "cham", (93000, "94.000", 97000), (93000, 94000, 97000), (94, "95.000", 96)),
 "phay":    ((94, "95.000", 96), O, "CH4", "phay", (93, "94.000", 97), (93, 94, 97), (94000, "95.000", 96000)),
 "cham2":   (("94.000", "95.000", "96.000"), O, "CH4", "cham", ("93.000", "94.000", "97.000"), (93000, 94000, 97000), (94, "95.000", 96)),
 "phay2":   (("94.000", "95.000", "96.000"), O, "CH4", "phay", ("93.000", "94.000", "97.000"), (93, 94, 97), (94000, "95.000", 96000)),
 "o:so2":   (("94k", "95k", "96k"), O, "CH14", 1, ("93k", "94k", "97k"), (93, 94, 97), (94000, "95k", 96000)),
 "nghin":   ((94, 95, 96), K, "CH14", 1000, (93, 94, 97), (93000, 94000, 97000), (94000, 95000, 96000)),
 "ghidu":   ((94000, 95000, 96000), K, "CH14", 1, (93000, 94000, 97000), (93000, 94000, 97000), (94, 95, 96)),
}
class KiemNhoVaSo(NenBang):
    def test_nho_va_so(self):
        for ten, (g1, cot, ma, tl, hop, dung, lech) in KIEU.items():
            for n in (3, 16):
                self.doCleanups(); self.setUp()
                ds = [str(date(2026, 12, 13) - timedelta(i)) for i in range(n)][::-1]
                a = self.nap_bang([[d, "Shop A", g1[i % 3], 5, 5] for i, d in enumerate(ds)], nho=False, ten="a.csv", **cot)
                for _ in range(4):
                    if h := self.hoi(self.xem(a)): self.tra(a, h[0], tl if h[0].startswith(ma) else "dung")
                self.ghi(a)
                for shop in ("Shop A", "Shop B") if n == 3 else ("Shop A",):
                    for loai, g in (("hop", hop), ("lech", lech)):
                        m = self.xem(self.nap_bang([[d, shop, x, 5, 5] for d, x in zip(NGAY, g)], nho=True, ten=f"{loai}{shop[-1]}.csv", **cot))
                        h, so = [i.split(":")[0] for i in self.hoi(m)], sum((y["gmv"] or {}).get("so") or 0 for y in m["theo_shop"] or ())
                        with self.subTest(kieu=ten, so_ngay=n if shop == "Shop A" else 0, tep=loai):
                            if loai == "hop":
                                self.assertEqual((h, so), ([], sum(dung) * 100))
                            elif shop == "Shop A" or cot is O:
                                self.assertTrue(h, f"ghi im lặng {so}")
                            else:
                                self.assertEqual(h, [])
