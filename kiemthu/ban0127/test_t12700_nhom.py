"""0.12.7 T127-00 – màn 06 Bộ mã chung: tiêu đề nhóm cột trái thành nút mở / thu như nhóm thanh trái.

Căn cứ: QĐ881 (tiêu đề nhóm như nhóm thanh trái: rê chuột đổi hiệu ứng, mũi tên mở / thu), QĐ882 (bỏ nhóm "06 · Tỷ giá",
đánh số lại 01–07), QĐ883 (bản vẽ 561: chữ thường như hiện tại 12/600 --phu, rê chuột --chu; mũi tên QĐ331 › thu / ˅ mở 14 px
thẳng cột số đếm; mở 01 nhóm thì nhóm khác thu; nhóm chứa danh mục đang chọn tự mở). Áp cả máy tính và hộp Danh mục điện thoại.
Bài đọc mã + chạy hàm thật của app.js bằng node (giả lập DOM tối thiểu). 0 mạng, 0 trình duyệt.
"""
import json
import re
import unittest

from kiemthu.ban0126.test_t12602_giaodien import APP, BMC, HTML, _node

TEN_NHOM = ['01 · Công ty, kênh, shop', '02 · Kho', '03 · SKU', '04 · Combo', '05 · Ghép mã ngoài, tài khoản',
            '06 · Danh mục khác', '07 · Khu vực']


def _dong(dau: str) -> str:
    return next(x for x in APP.split("\n") if x.startswith(dau))


def _ham(ten: str) -> str:
    # hàm của khối BMC: dòng đầu không thụt lề, thân thụt lề; lấy tới dòng kế tiếp không thụt lề
    dong, ra = BMC[BMC.index("function " + ten + "("):].split("\n"), []
    for k, x in enumerate(dong):
        if k and x and not x.startswith(" "):
            break
        ra.append(x)
    return "\n".join(ra) + "\n"


NEN = (
    "const ICON = {'chevron-down': '<svg width=\"24\" height=\"24\" style=\"color:red\">D</svg>',"
    " 'chevron-right': '<svg width=\"24\" height=\"24\" style=\"color:red\">R</svg>'};\n"
    "const esc = s => String(s), hai = n => (n < 10 ? '0' : '') + n, bmcIco = () => '<i></i>', bmcTen = k => 'T_' + k;\n"
)


def chay(ma_them: str) -> object:
    i = APP.index("const muiTen = ")
    ma = (NEN + "\n".join(APP[i:].split("\n")[:2]) + "\n"   # muiTen thật của thanh trái (02 dòng, QĐ331)
          + re.search(r"const BMC_NHOM = \[.*?\]\];\n", BMC, re.S).group(0)
          + "const BMC = {dm: 'barcode', th: {so: {sku: 30, barcode: 29, giavon_tam: 3, kho: 2}}};\n"
          + _dong("const bmcNhomCua = ") + "\n" + _ham("bmcDsNhom") + ma_them)
    return json.loads(_node(ma))


DOC = ("const doc = h => ({nhom: [...h.matchAll(/<button type=\"button\" class=\"bmv-nh\" data-bmc-nhom=\"(\\d+)\" aria-expanded=\"(\\w+)\">"
       "<span>([^<]*)<\\/span>(<svg[^>]*>)(\\w)<\\/svg><\\/button>/g)].map(m => [m[3], m[2], m[5], m[4]]),"
       " dm: [...h.matchAll(/data-bmc-dm=\"(\\w+)\"/g)].map(m => m[1]), on: [...h.matchAll(/bmv-dm on\" data-bmc-dm=\"(\\w+)\" aria-current/g)].map(m => m[1])});\n")


class KiemNhomTrai(unittest.TestCase):
    def test_bo_nhom_ty_gia_danh_so_01_07(self):   # QĐ882
        nhom = re.findall(r"\['(\d\d · [^']*)', \[", re.search(r"const BMC_NHOM = \[.*?\]\];\n", BMC, re.S).group(0))
        self.assertEqual(nhom, TEN_NHOM)
        self.assertNotIn("_tygia", APP)
        self.assertNotIn("06 · Tỷ giá", APP)
        self.assertNotIn("08 · Khu vực", APP)

    def test_mo_dung_nhom_chua_danh_muc_dang_chon(self):   # QĐ883: nhóm chứa danh mục đang chọn tự mở, nhóm khác thu
        kq = chay(DOC + "console.log(JSON.stringify(doc(bmcDsNhom())));")
        self.assertEqual([n[0] for n in kq["nhom"]], TEN_NHOM)
        self.assertEqual([n[1] for n in kq["nhom"]], ["false", "false", "true", "false", "false", "false", "false"])
        self.assertEqual([n[2] for n in kq["nhom"]], ["R", "R", "D", "R", "R", "R", "R"])   # QĐ331: › thu, ˅ mở
        self.assertTrue(all('width="14"' in n[3] and 'height="14"' in n[3] and "var(--phu)" in n[3] for n in kq["nhom"]))
        self.assertEqual(kq["dm"], ["sku", "barcode", "giavon_tam"])   # nhóm thu không vẽ danh mục con
        self.assertEqual(kq["on"], ["barcode"])

    def test_mo_01_nhom_thi_nhom_khac_thu(self):   # QĐ883 (L1 A như thanh trái)
        kq = chay(DOC + "const ra = [];\n"
                  "bmcDsNhom(); BMC.moNhom = 0; ra.push(doc(bmcDsNhom()));\n"   # bấm nhóm 01
                  "BMC.moNhom = -1; ra.push(doc(bmcDsNhom()));\n"   # bấm lại nhóm đang mở: thu hết
                  "BMC.dm = 'khuvuc'; ra.push(doc(bmcDsNhom()));\n"   # đổi danh mục: nhóm 07 tự mở
                  "console.log(JSON.stringify(ra));")
        self.assertEqual([n[1] for n in kq[0]["nhom"]].count("true"), 1)
        self.assertEqual(kq[0]["nhom"][0][1], "true")
        self.assertEqual(kq[0]["dm"], ["congty", "kenh", "shop", "lydo_shopchet"])
        self.assertEqual([n[1] for n in kq[1]["nhom"]].count("true"), 0)
        self.assertEqual(kq[1]["dm"], [])
        self.assertEqual([n[1] for n in kq[2]["nhom"]], ["false"] * 6 + ["true"])
        self.assertEqual(kq[2]["on"], ["khuvuc"])

    def test_bam_tieu_de_doi_nhom_mo(self):   # nút bấm → bmcBatNhom; bấm nhóm đang mở thì thu
        ma = (DOC + "let ve = 0; const $$ = () => [{innerHTML: ''}]; const bmcCao = () => { ve++; };\n"
              + _ham("bmcBatNhom")
              + "bmcDsNhom(); bmcBatNhom(4); const a = BMC.moNhom; bmcBatNhom(4); const b = BMC.moNhom; bmcBatNhom(1);\n"
              "console.log(JSON.stringify([a, b, BMC.moNhom, ve]));")
        self.assertEqual(chay(ma), [4, -1, 1, 3])

    def test_may_tinh_va_dien_thoai_dung_chung(self):   # QĐ883: cả máy tính và bảng Danh mục điện thoại
        ve = BMC[BMC.index("function veBmc("):BMC.index("function bmcCao(")]
        self.assertIn('<div class="the bmv-trai" data-bmc-dsnhom>${bmcDsNhom()}</div>', ve)
        nut = BMC[BMC.index("async function nutBmc("):]
        nut = nut[:nut.index("\n}")] if "\n}" in nut else nut
        self.assertIn("data-bmc-dsnhom>${bmcDsNhom()}</div>", nut)   # hộp Danh mục điện thoại
        self.assertIn("if ('bmcNhom' in d) { bmcBatNhom(+d.bmcNhom, t); return true; }", nut)
        self.assertNotIn('class="bmv-nh">', BMC)   # không còn tiêu đề tĩnh

    def test_css_chu_thuong_re_chuot_thang_cot_so(self):   # QĐ883: 12/600 --phu, rê chuột --chu; QĐ575 không vạch mép trái
        nh = re.search(r"\.bmv-nh\{([^}]*)\}", HTML).group(1)
        dm = re.search(r"\.bmv-dm\{([^}]*)\}", HTML).group(1)
        for c in ("font-size:12px", "font-weight:600", "color:var(--phu)", "margin:0 8px", "width:calc(100% - 16px)", "cursor:pointer"):
            self.assertIn(c, nh)
        self.assertIn("margin:0 8px", dm)
        self.assertIn("padding:0 12px", dm)
        self.assertRegex(nh, r"padding:\d+px 12px \d+px \d+px")   # mép phải mũi tên = mép phải số đếm (12 + 8)
        # CDO SOAT-T127-00 (bản vẽ 561, QĐ678): chữ tiêu đề thẳng cột icon danh mục (lề trái 8 + 12 như .bmv-dm), cao 36
        self.assertIn("padding:14px 12px 4px 12px", nh)
        self.assertNotIn("uppercase", nh)
        self.assertNotIn("border-left", nh)
        self.assertIn(".bmv-nh:hover{color:var(--chu)}", HTML)
        self.assertIn(".bmv-sheet .bmv-nh{min-height:44px}", HTML)   # Quychuan: điện thoại mọi nút ≥ 44 px

    def test_giu_con_tro_phim_sau_khi_bam(self):   # Tab / Enter: vẽ lại xong con trỏ phím ở lại tiêu đề vừa bấm
        h = _ham("bmcBatNhom")
        self.assertIn("document.activeElement === nut", h)
        self.assertIn(".focus()", h)


if __name__ == "__main__":
    unittest.main()
