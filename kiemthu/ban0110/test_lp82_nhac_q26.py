"""Bài kiểm 0.11.0 – L-P8-2 (QA lượt A P8; CPO LUOTA-0110-P8-LOI): dòng nhắc Q26 hiện ở màn Thông số.

QĐ717 – Q26 (chữ `thongso.CHU_QUYTAC_TAM["Q26"]`, CDO Danhsach_Chu_Tam_0110 mục 1h: "chữ 12 dưới 02 dòng, icon
`triangle-alert` (có sẵn), không chặn lưu"). Máy chủ trả khóa `nhac_quytac` ở `GET /api/thongso` và `POST /api/thongso/{ten}`
khi mức báo > mức không nhận; trước bản sửa giao diện (64c4777) `veThongSo` và hộp "Sửa" không đọc khóa này.
Chạy hàm vẽ thật của app.js bằng node với dữ liệu khuôn thật (`thongso.doc_het` trên thư mục dữ liệu tạm), không máy chủ,
không trình duyệt; `$` là bản giả giữ phần tử theo bộ chọn."""
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.kn_node import CO_NODE, NODE, dau_app, doc
from maychu.dulieu import khoitao
from maychu.hethong.caidat import thongso

Q26 = thongso.CHU_QUYTAC_TAM["Q26"].format(canh="60.000", chan="50.000")
HAI_DONG = ("quytac_chung_muc_canhbao", "quytac_chung_muc_chan")


def khoi_thongso(js: str) -> str:
    """Từ `const NHOM_ICO` tới trước "// ---- Màn 09 ngăn Tài khoản": veThongSo, veCongTac, napThongSo, moSua, luuSua."""
    return js[js.index("const NHOM_ICO = "):js.index("// ---- Màn 09 ngăn Tài khoản")]


def dong_icon(js: str) -> str:
    """svgLucide (03 dòng) + dòng thêm icon triangle-alert nếu có (mã cũ không có → ICON['triangle-alert'] chưa có)."""
    d = js.split("\n")
    i = next(k for k, x in enumerate(d) if x.startswith("const svgLucide = "))
    them = [x for x in d if x.startswith("ICON['triangle-alert'] = ")]
    return "\n".join(d[i:i + 3] + them) + "\n"


def thuan(h: str) -> str:
    """Bỏ thẻ, đổi dấu cách không ngắt về dấu cách – để so chữ."""
    return re.sub(r"<[^>]+>", "", h).replace("&nbsp;", " ").replace(" ", " ")


class KiemLP82(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tam = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tam.cleanup)
        dl = Path(tam.name) / "dulieu"
        with mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(dl), "IGM360_LICH": "tat"}):
            khoitao.tao_het(dl)
            thongso.khoi_tao(dl)
            cls.ts = thongso.doc_het(dl)   # khuôn thật của GET /api/thongso (chưa có khóa nhac_quytac)
        cls.js = doc("app.js")

    def chay(self, sau: str) -> dict:
        js = self.js
        ma = ("const document = {addEventListener() {}, createElement() { return {}; }, body: {}, querySelectorAll() { return []; }};\n"
              + doc("icon.js") + "\n" + dau_app(js) + dong_icon(js)
              + "const _o = {}; const $ = q => (_o[q] = _o[q] || {innerHTML: '', textContent: '', value: '', hidden: false, style: {}, placeholder: ''});\n"
              + "const S = {nhom: 'AI'}, D = {}, BAO = [];\n"
              + "const NHOM_CD = ['Tài chính', 'Máy chủ, sao lưu', 'AI', 'Báo cáo, dữ liệu'];\n"
              + "const veMenuCd = () => {}, dongHop = () => {}, mo = () => {}, bao = (t, l) => BAO.push([t, l]);\n"
              + khoi_thongso(js) + "\nconst TS = " + json.dumps(self.ts, ensure_ascii=False) + ", Q26 = " + json.dumps(Q26, ensure_ascii=False) + ";\n"
              + sau)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "q26.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout)

    def test_khuon_that_co_02_dong_muc_o_nhom_ai(self):
        ten = [t["ten"] for t in self.ts["thongso"] if t["nhom"] == "AI"]
        for k in HAI_DONG:
            self.assertIn(k, ten)
        self.assertLess(ten.index(HAI_DONG[0]), ten.index(HAI_DONG[1]))

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_co_nhac_thi_hien_q26_va_icon_duoi_02_dong(self):
        kq = self.chay("D.thongso = {...TS, nhac_quytac: Q26}; veThongSo();\n"
                       "const b = {...TS}; delete b.nhac_quytac; D.thongso = b; veThongSo(); const h0 = $('#ds-thongso').innerHTML;\n"
                       "D.thongso = {...TS, nhac_quytac: Q26}; veThongSo();\n"
                       "console.log(JSON.stringify({co: $('#ds-thongso').innerHTML, khong: h0}));")
        co, khong = kq["co"], kq["khong"]
        self.assertIn(Q26, thuan(co))                                  # nguyên chữ máy chủ trả (qua cum: chỉ thêm dấu cách không ngắt)
        self.assertEqual(co.count("lucide-triangle-alert"), 1)        # icon triangle-alert (Lucide), 01 lần
        i = co.index('class="q26-nhac')
        self.assertLess(co.index('data-sua="' + HAI_DONG[1] + '"'), i)   # dưới 02 dòng mức (sau dòng mức không nhận)
        self.assertLess(co.index('data-sua="' + HAI_DONG[0] + '"'), i)
        self.assertNotIn("<button", co[i:co.index("</div>", i)])     # dòng nhắc không có nút, không chặn lưu
        # không có khóa → 0 câu Q26, 0 icon
        self.assertNotIn("q26-nhac", khong)
        self.assertNotIn("lucide-triangle-alert", khong)
        self.assertNotIn(thuan(Q26)[:20], thuan(khong))

    @unittest.skipUnless(CO_NODE, "chưa có node")
    def test_sau_khi_luu_dung_dau_ra_post(self):
        kq = self.chay(
            "const GOI = [];\n"
            "const api = async (duong, than) => { GOI.push([duong, than === undefined ? 'GET' : 'POST']);\n"
            "  if (than === undefined) { const b = {...TS}; delete b.nhac_quytac; return b; }\n"   # GET chưa kịp có khóa
            "  return {doi: true, nhac_quytac: Q26}; };\n"
            "(async () => { D.thongso = TS; D.suaK = 'quytac_chung_muc_canhbao';\n"
            "  $('#sua-gt').value = '60000'; $('#sua-tu').value = '29/11/2026';\n"
            "  await luuSua();\n"
            "  console.log(JSON.stringify({h: $('#ds-thongso').innerHTML, bao: BAO, goi: GOI})); })();")
        self.assertEqual(kq["goi"][0], ["/thongso/quytac_chung_muc_canhbao", "POST"])
        self.assertEqual([x[1] for x in kq["bao"]], ["xong"])        # lưu được – không chặn lưu
        self.assertIn(Q26, thuan(kq["h"]))
        self.assertEqual(kq["h"].count("lucide-triangle-alert"), 1)

    def test_lop_css_moi_khong_trung_va_tuong_phan(self):
        html = doc("index.html")
        self.assertEqual(len(re.findall(r"\.q26-nhac\{", html)), 1)                 # 01 quy tắc gốc, tiền tố riêng (G12)
        self.assertEqual(len(re.findall(r"\bq26-", self.js.split("// ---- Màn 09 ngăn Tài khoản")[1])), 0)   # chỉ dùng ở khối Thông số
        than = re.search(r"\.q26-nhac\{([^}]*)\}", html).group(1)
        self.assertNotIn("border-left", than)                                       # QĐ575: không vạch màu mép trái
        self.assertIn("color:var(--xem)", than)                                     # #8F5F00 trên trắng 5,52:1; tối #E0A63A trên #1F2125 7,44:1


if __name__ == "__main__":
    unittest.main()
