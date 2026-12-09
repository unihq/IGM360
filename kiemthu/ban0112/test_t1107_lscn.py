"""Bài kiểm 0.11.2 T11-07 – bảng Lịch sử cập nhật (Cài đặt › Cập nhật) đọc được ở mọi khổ máy tính (QĐ678; không ngắt dòng giữa 01
cụm từ, không cắt chữ; CPO tự áp QĐ723, CDO đo: cột 120px 1fr 160px có từ 3a428df → ô Nội dung 0 px ở 900, 58 px ở 1024 / 768).

- Khung bảng hẹp dưới 600 px (máy tính, Cài đặt có cột menu): ẩn hàng tiêu đề; hàng 01 Bản | Ngày cài, hàng 02 Nội dung rộng hết hàng;
  nhãn ô lấy từ data-l sẵn có (0 chữ mới). Điện thoại (.mb) giữ cách cũ.
- Bài đo trình duyệt M35 (kiemthu/giaodien): 1280 / 1100 / 1024 / 900 / 768, ô Nội dung từ 200 px, 0 cắt, 0 bẻ tiếng.
"""
import importlib.util
import re
import subprocess
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
HTML = (GOC / "maychu" / "web" / "giaodien" / "index.html").read_text(encoding="utf-8")
CA = (GOC / "kiemthu" / "giaodien" / "ca_giaodien.mjs").read_text(encoding="utf-8")


def khoi_container():
    m = re.search(r"@container \(max-width:(\d+)px\)\{(#app:not\(\.mb\) \.ls-cn[^@]*?)\}\}", HTML)
    return (int(m.group(1)), m.group(2)) if m else (None, "")


class KiemCss(unittest.TestCase):
    def test_bang_lich_su_la_khung_do(self):
        m = re.search(r'<div class="([^"]*)"><div class="hang tieu-de" style="grid-template-columns:120px 1fr 160px"><span>Bản</span><span>Nội dung</span>'
                      r'<span>Ngày cài</span></div>\s*<div id="ls-capnhat">', HTML)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1).split(), ["bang", "ls-cn"])
        self.assertIn(".ls-cn{container-type:inline-size}", HTML)
        self.assertEqual(HTML.count("ls-cn{container-type"), 1)

    def test_nguong_va_quy_tac_hep(self):
        nguong, k = khoi_container()
        self.assertEqual(nguong, 599)   # 1280 (khung 656 px) giữ dạng bảng: Nội dung 314 px; 1100 (476 px) trở xuống xếp 02 hàng
        quy = {x.split("{")[0].strip(): x.split("{")[1] for x in k.split("}") if "{" in x}
        p = "#app:not(.mb) .ls-cn .hang"
        self.assertEqual(quy.get(p + ".tieu-de"), "display:none")
        self.assertIn("grid-template-columns:1fr 1fr!important", quy.get(p, ""))   # đè cột 120px 1fr 160px viết trong thuộc tính style
        self.assertIn("content:attr(data-l)", quy.get(p + ">[data-l]::before", ""))
        self.assertIn("grid-column:1/-1", quy.get(p + '>[data-l="Nội dung"]', ""))
        self.assertIn("order:1", quy.get(p + '>[data-l="Nội dung"]', ""))   # Ngày cài lên hàng 01 cạnh Bản
        self.assertTrue(all(x.startswith("#app:not(.mb) .ls-cn") for x in quy))   # điện thoại giữ cách cũ

    def test_app_js_ve_dung_o(self):
        app = (GOC / "maychu" / "web" / "giaodien" / "app.js").read_text(encoding="utf-8")
        self.assertIn('<span data-l="Nội dung">', app)
        self.assertIn('<span data-l="Ngày cài" class="so">', app)
        self.assertIn('<b class="so" data-l="Bản">\' + esc(x.ban)', app)   # CDO SOAT-0112-CDO-T1107: nhãn Bản – thẳng hàng Ngày cài

    def test_dien_thoai_khong_nhan_ban(self):
        self.assertIn('.mb .ls-cn .hang>[data-l="Bản"]::before{content:none}', HTML)
        self.assertIn(".mb .hang>[data-l]::before{content:attr(data-l)", HTML)   # quy tắc chung điện thoại đứng trước, nhãn Bản bị chặn sau
        self.assertLess(HTML.index(".mb .hang>[data-l]::before"), HTML.index('.mb .ls-cn .hang>[data-l="Bản"]::before'))


class KiemDoM35(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("maythu_ci_t1107", GOC / "kiemthu" / "giaodien" / "maythu_ci.py")
        cls.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.m)

    def ca(self, **them):
        h = {"ban": "9.9.3", "lech": 0, "nd_w": 364, "cat": False, "bevo": [], "ngoai": 0}
        h.update(them)
        return {"ten": "M35_lscn", "kho": "900x800", "chedo": "sang", "gt": {"hang": [dict(h), dict(h, ban="9.9.2"), dict(h, ban="9.9.1")], "cuon_ngang": False}}

    def test_cham_dat(self):
        self.assertEqual(self.m.cham("M11", self.ca()), [])

    def test_cham_bat_loi_cu(self):   # số đo thật trên 404cfac: 0 px ở 900, 58 px ở 1024 / 768, chữ bị cắt
        for nd, cat in ((0, True), (58, True), (134, False)):
            loi = self.m.cham("M11", self.ca(nd_w=nd, cat=cat))
            self.assertTrue(any("< 200" in x for x in loi), (nd, loi))
        self.assertTrue(any("bị cắt" in x for x in self.m.cham("M11", self.ca(cat=True))))
        self.assertTrue(any("bẻ" in x for x in self.m.cham("M11", self.ca(bevo=["Chuông"]))))
        self.assertTrue(any("ngoài hàng" in x for x in self.m.cham("M11", self.ca(ngoai=1))))
        for lech in (8.5, None):   # số đo CDO trên a46f892: lệch 08–09 px
            self.assertTrue(any("lệch ngày cài" in x for x in self.m.cham("M11", self.ca(lech=lech))), lech)
        self.assertEqual(self.m.cham("M11", self.ca(lech=1)), [])
        d = self.ca()
        d["gt"]["cuon_ngang"] = True
        self.assertIn("trang cuộn ngang", self.m.cham("M11", d))

    def test_ca_rong_khong_dat(self):
        d = self.ca()
        d["gt"]["hang"] = []
        self.assertTrue(self.m.cham("M11", d))
        self.assertTrue(self.m.cham("M11", {"ten": "M35_lscn", "kho": "900x800", "chedo": "sang", "gt": {"loi_man": "x"}}))

    def test_luot_va_kho(self):
        self.assertIn(("M11", {"BAI": "M11,M35", "KHO": "1440,1024"}), self.m.LUOT)
        self.assertEqual(len(self.m.LUOT), 48)
        k = re.search(r"const KHO_M35 = (\[.*?\]\]);", CA).group(1)
        self.assertEqual(re.findall(r"\[(\d+), \d+, false\]", k), ["1280", "1100", "1024", "900", "768"])
        self.assertIn("if (BAI.includes('M35')) for (const k of KHO_M35)", CA)

    def test_node_doc_duoc_ca(self):   # tệp ca vẫn nạp được, M35 ra đúng 05 ca
        r = subprocess.run(["node", "--input-type=module", "-e",
                            "const m = await import(process.argv[1]); console.log(m.CA.filter(c => c.ten === 'M35_lscn').map(c => c.kho[0]).join(','));",
                            (GOC / "kiemthu" / "giaodien" / "ca_giaodien.mjs").as_uri()], capture_output=True, text=True, encoding="utf-8",
                           env={"BAI": "M11,M35", "KHO": "1440,1024", "PATH": __import__("os").environ.get("PATH", "")}, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "1280,1100,1024,900,768")


if __name__ == "__main__":
    unittest.main()
