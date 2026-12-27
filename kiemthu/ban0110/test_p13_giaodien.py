"""Bài kiểm 0.11.0 P13 T3-06 phần giao diện (QĐ725 (3); bản vẽ VE-P13; chữ TẠM N01–N11 + N38; QĐ575, QĐ678; CPO CUM3-BOSUNG).

- Chữ TẠM ghim từng ký tự (cột A bảng chữ tạm mục 1i – tài liệu thiết kế nội bộ, hỏi người giữ), chú thích "TAM P13-CHU".
- Hàm vẽ THẬT của khối `// <P13>` (app.js, chạy bằng node): dòng báo "Đã tóm", hộp bản tóm 06 mục, công tắc ở menu ⋯ của
  cuộc, dòng báo bỏ lượt cũ (N10 có nút / N11 không nút); cờ TẮT → không nút ⋯, không dòng "Đã tóm".
- Đường thật (bài học L-C1-1): dữ liệu lấy từ máy chủ thật (TestClient) → hàm giao diện thật ghi lại lời gọi `api` → gửi
  NGUYÊN lời gọi lên máy chủ thật: GET /api/trochuyen/{ma}/bantom, POST /api/trochuyen/{ma}/nen {bat}.
- CSS: lớp mới tiền tố `tg-`, 01 luật trần / lớp, 0 vạch màu mép trái, 0 bóng (không thêm chỗ có bóng – BONG 0.9.0).
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0101.test_baihoc_0100 import KHONG_TRAN_CO_SAN, luat_tran, quy_tac
from kiemthu.ban0110.kn_node import CO_NODE, NODE, dau_app, doc
from kiemthu.ban0110.test_p13_dongbao_tatnen import TOM_MAU, NenDongBao
from maychu.hethong.mohinh import lichsu

# Bảng chữ tạm mục 1i cột A (nguyên văn; "**…**" = chữ đậm, tách thành vế; " · " của ô tách thành mục)
MONG = {
    "N01": ["Đã tóm lượt 1–{n}", "AI đọc bản tóm và {k} lượt gần nhất; nguyên văn vẫn lưu đủ trong cuộc."],
    "N02": "Xem bản tóm",
    "N03": "Bản tóm lượt 1–{n}",
    "N04": "Tóm lúc {giờ} · AI dùng bản này thay cho lượt 1–{n}. Cần chi tiết thì AI mở lại nguyên văn, không đoán.",
    "N05": ["Chủ đề, mục tiêu", "Quyết định đã chốt", "Số liệu", "Tệp, mã, tên riêng", "Việc dở, câu hỏi mở", "Yêu cầu của {gọi}"],
    "N06": ["Chưa có", "· lượt {số}", "Đóng"],
    "N07": "Tự tóm cuộc trò chuyện dài",
    "N08": ["Đang bật: tóm khi cuộc dài", "Đang tắt: AI đọc toàn bộ"],
    "N09": ["Đã tắt tự tóm cho cuộc này.", "Đã bật lại tự tóm cho cuộc này."],
    "N10": ["AI không đọc lượt 1–{n}", ": cuộc đã vượt mức đọc tối đa khi tắt tự tóm. Nguyên văn vẫn lưu đủ trong cuộc.",
            "Bật lại tự tóm"],
    "N11": ["AI không đọc lượt 1–{n}", ": cuộc đã vượt mức đọc tối đa của {Công cụ}. Nguyên văn vẫn lưu đủ trong cuộc."],
    "N38": "Chi tiết giữ nguyên văn",
}
NB = " "
H = {"X-IGM360": "1"}


def khoi_p13(js: str) -> str:
    i = js.index("// <P13> ")
    return js[i:js.index("// </P13>", i) + len("// </P13>")]


def cat(js: str, dau: str, cuoi: str) -> str:
    i = js.index(dau)
    return js[i:js.index(cuoi, i)]


STUB = """const D = {}; const S = {xem: 'mt'}; let BAO = []; const bao = (t, k) => BAO.push([t, k]); const VE = []; const veTin = (ds, giu) => VE.push(giu);
const MO = []; const mo = id => MO.push(id); const dongTha = () => {}; const dongHop = () => {};
const $ = q => null; const $$ = q => []; const document = {addEventListener() {}, querySelector() { return null; }, body: {}};
const GOI = []; let TRA = [];
async function api(u, b) { GOI.push({u, b: b === undefined ? null : b}); const r = TRA.shift() || {status: 200, du: {}};
  if (r.status >= 300) { const e = new Error('Có lỗi'); e.status = r.status; throw e; } return r.du; }
const xdHtml = () => 'XD'; const xdChip = () => ''; const nhanTraLoi = () => ''; const tieuTraLoi = () => ''; const chuGhimHong = () => '';
"""


def chay(ma_sau: str):
    """icon.js + phần định dạng đầu app.js + svgLucide + tên nguồn + tinHtml + khối P13 thật + `ma_sau` (console.log 01 JSON)."""
    js = doc("app.js")
    ma = (STUB + doc("icon.js") + "\n" + dau_app(js) + cat(js, "const svgLucide = ", "ICON['cloud-check']") + "\n"
          + cat(js, "const NB = '", "// Y31c S3") + "\n" + cat(js, "function tinHtml(x)", "function veTin(") + "\n"
          + khoi_p13(js) + "\n" + ma_sau)
    with tempfile.TemporaryDirectory() as tm:
        p = Path(tm) / "thu.js"
        p.write_text(ma, encoding="utf-8")
        r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().split("\n")[-1])


def js(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def chu_tron(html: str) -> str:
    return re.sub(r"[ \t\r\n]+", " ", re.sub(r"<[^>]+>", "", html)).replace("&nbsp;", NB).strip(" ")


DA_TOM = {"id": "h1", "vai": "hethong", "noidung": "", "trangthai": "xong", "luc": "2026-11-30T10:14:00+07:00",
          "phu": {"loai": "da_tom", "den_luot": 54, "giu_luot": 6}}
BAN = {"hoithoai_id": "ht1", "tom_den_luot": 54, "luc": "2026-11-30T22:14:00+07:00",
       "muc": [[{"chu": "Đối soát doanh thu tháng mẫu", "luot": "1"}], [{"chu": "Phí sàn mới", "luot": "12"}], [],
               [{"chu": "Bảng mẫu", "luot": "3"}], [{"chu": "Chờ bảng phí", "luot": ""}], [{"chu": "Trả lời ngắn", "luot": "2"}]],
       "chi_tiet": []}


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemChuTam(unittest.TestCase):
    def test_chu_tam_ghim_tung_ky_tu(self):
        mong = {**MONG, "N05": MONG["N05"][:5] + ["Yêu cầu của bạn"]}      # N05 đọc qua xh() (PD09: thay {gọi} tại chỗ, mặc định "bạn")
        self.assertEqual(chay("console.log(JSON.stringify(CHU_P13));"), mong)
        self.assertEqual(chay("XH.goi = 'anh'; console.log(JSON.stringify(CHU_P13.N05[5]));"), "Yêu cầu của anh")
        d = next(x for x in khoi_p13(doc("app.js")).split("\n") if "N05()" in x)
        self.assertIn("(typeof xh === 'function' ? xh : String)('" + MONG["N05"][5] + "')", d)   # chữ gốc cột A giữ mẫu {gọi}
        for t in MONG["N05"][:5]:
            self.assertIn("'" + t + "'", d)

    def test_chu_thich_tam(self):
        k = khoi_p13(doc("app.js"))
        dong = k[k.index("const CHU_P13"):k.index("};", k.index("const CHU_P13"))]
        for ma in MONG:
            d = next(x for x in dong.split("\n") if f"  {ma}: " in x or f" {ma}() " in x)
            self.assertIn({"N06": "// N06 – QĐ1133", "N38": "hiện làm mục 07 khi có) – QĐ1133"}.get(ma, "TAM P13-CHU – chờ anh chốt (QĐ648)"), d, ma)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemDongBao(unittest.TestCase):
    def test_dong_da_tom_co_bat(self):
        h = chay("D.nenBat = true; D.htId = 'ht1'; console.log(JSON.stringify(tinHtml(" + js(DA_TOM) + ")));")
        self.assertEqual(chu_tron(h), "Đã tóm lượt 1–54 · AI đọc bản tóm và 06 lượt gần nhất; nguyên văn vẫn lưu đủ trong cuộc. Xem bản tóm")
        self.assertIn("<b>Đã tóm lượt 1–54</b>", h)
        self.assertIn("lucide-list-collapse", h)
        self.assertIn("lucide-eye", h)
        self.assertIn('role="status"', h)
        self.assertIn("data-p13-xem", h)
        self.assertNotIn("Mở Mô hình AI", h)                       # không rơi vào nhánh tin hệ thống lỗi (QĐ350)
        self.assertNotIn("tn-bao do", h)

    def test_co_tat_khong_dong_da_tom(self):
        self.assertEqual(chay("D.nenBat = false; D.htId = 'ht1'; console.log(JSON.stringify(tinHtml(" + js(DA_TOM) + ")));"), "")

    def test_dong_bo_luot_n10_n11(self):
        ca = [({"den_luot": 18, "ly_do": "tat_nen", "loai": "goi_claude"}, True, False,
               "AI không đọc lượt 1–18: cuộc đã vượt mức đọc tối đa khi tắt tự tóm. Nguyên văn vẫn lưu đủ trong cuộc. Bật lại tự tóm"),
              ({"den_luot": 18, "ly_do": "tran", "loai": "goi_chatgpt"}, True, True,
               f"AI không đọc lượt 1–18: cuộc đã vượt mức đọc tối đa của ChatGPT{NB}·{NB}Codex. Nguyên văn vẫn lưu đủ trong cuộc."),
              ({"den_luot": 7, "ly_do": "tran", "loai": "goi_claude"}, False, True,                     # cờ TẮT vẫn báo (N11)
               f"AI không đọc lượt 1–7: cuộc đã vượt mức đọc tối đa của Claude{NB}·{NB}Code. Nguyên văn vẫn lưu đủ trong cuộc."),
              ({"den_luot": 7, "ly_do": "tran", "loai": "khoa_anthropic"}, True, True,
               "AI không đọc lượt 1–7: cuộc đã vượt mức đọc tối đa của Claude · API. Nguyên văn vẫn lưu đủ trong cuộc.")]
        for b, co, nen, mong in ca:
            with self.subTest(b=b, co=co):
                h = chay(f"D.nenBat = {js(co)}; D.htNen = {js(nen)}; console.log(JSON.stringify(p13DongBo({js(b)})));")
                self.assertEqual(chu_tron(h), mong)
                self.assertIn("<b>AI không đọc lượt 1–", h)
                self.assertIn("lucide-triangle-alert", h)
                self.assertIn("var(--xem)", h)
                self.assertEqual("data-p13-batlai" in h, b["ly_do"] == "tat_nen")
                if b["ly_do"] == "tat_nen":
                    self.assertIn("lucide-list-collapse", h)

    def test_bat_lai_roi_thi_khong_con_nut(self):
        h = chay("D.nenBat = true; D.htNen = true; console.log(JSON.stringify(p13DongBo({den_luot: 18, ly_do: 'tat_nen', loai: 'goi_claude'})));")
        self.assertNotIn("data-p13-batlai", h)
        self.assertIn("AI không đọc lượt 1–18", h)

    def test_dong_bo_luot_dat_truoc_cau_hoi_cua_luot_cuoi(self):
        b = {"den_luot": 18, "ly_do": "tran", "loai": "goi_claude"}
        ds = [{"id": "q1", "vai": "nguoi", "noidung": "a"}, {"id": "a1", "vai": "ai", "noidung": "b", "phu": {"bo_luot": b}},
              {"id": "q2", "vai": "nguoi", "noidung": "c"}, {"id": "a2", "vai": "ai", "noidung": "d", "phu": {"bo_luot": b}}]
        kq = chay("D.nenBat = true; const ds = " + js(ds) + "; console.log(JSON.stringify(ds.map(tinHtml)));")
        self.assertNotIn("AI không đọc", kq[0])                       # chỉ 01 dòng báo – trước câu hỏi của lượt cuối
        self.assertTrue(kq[2].index("AI không đọc lượt 1–18") < kq[2].index("tn toi"))
        self.assertEqual(sum("AI không đọc" in x for x in kq), 1)
        ds[3]["phu"] = None                                             # lượt cuối không bỏ lượt → không dòng báo
        kq = chay("D.nenBat = true; const ds = " + js(ds) + "; console.log(JSON.stringify(ds.map(tinHtml)));")
        self.assertEqual(sum("AI không đọc" in x for x in kq), 0)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemHopVaMenu(unittest.TestCase):
    def test_hop_ban_tom_06_muc(self):
        h = chay("console.log(JSON.stringify(p13HtmlHop(" + js(BAN) + ")));")
        t = chu_tron(h)
        self.assertIn('role="dialog"', h)
        self.assertIn('aria-modal="true"', h)
        self.assertIn("Bản tóm lượt 1–54", t)
        self.assertIn("Tóm lúc 22:14 · AI dùng bản này thay cho lượt 1–54. Cần chi tiết thì AI mở lại nguyên văn, không đoán.", t)
        tieu = re.findall(r"<h4[^>]*>(.*?)</h4>", h)
        self.assertEqual(tieu, ["Chủ đề, mục tiêu", "Quyết định đã chốt", "Số liệu", "Tệp, mã, tên riêng", "Việc dở, câu hỏi mở",
                                "Yêu cầu của bạn"])
        self.assertIn("Phí sàn mới · lượt 12", t)
        self.assertIn("Chờ bảng phí", t)
        self.assertNotIn("Chờ bảng phí ·", t)                          # ý không có số lượt: không nhãn lượt rỗng
        self.assertEqual(t.count("Chưa có"), 1)
        self.assertIn("lucide-list-collapse", h)
        self.assertEqual(h.count("data-dong"), 2)                       # ✕ + nút Đóng
        self.assertNotIn("Chi tiết giữ nguyên văn", t)
        h2 = chay("XH.goi = 'anh'; console.log(JSON.stringify(p13HtmlHop(" + js({**BAN, "chi_tiet": [{"chu": "mã mẫu", "luot": "5"}]}) + ")));")
        self.assertIn("Yêu cầu của anh", chu_tron(h2))
        self.assertIn("Chi tiết giữ nguyên văn", chu_tron(h2))
        self.assertIn("mã mẫu · lượt 5", chu_tron(h2))

    def test_hop_thoat_chu(self):
        h = chay("console.log(JSON.stringify(p13HtmlHop(" + js({**BAN, "muc": [[{"chu": "<img src=x>", "luot": "1"}]] + [[]] * 5}) + ")));")
        self.assertNotIn("<img", h)
        self.assertIn("&lt;img", h)

    def test_menu_cong_tac(self):
        for bat, phu in ((True, "Đang bật: tóm khi cuộc dài"), (False, "Đang tắt: AI đọc toàn bộ")):
            with self.subTest(bat=bat):
                h = chay(f"console.log(JSON.stringify(p13HtmlMenu({js(bat)})));")
                self.assertIn('role="menuitemcheckbox"', h)
                self.assertIn(f'aria-checked="{js(bat)}"', h)
                self.assertEqual([x for x in re.findall(r">([^<>]+)<", h) if x.strip()], ["Tự tóm cuộc trò chuyện dài", phu])   # 02 dòng chữ
                self.assertEqual(" checked" in h, bat)
                self.assertIn("lucide-list-collapse", h)

    def test_nut_ba_cham_theo_co(self):
        kq = chay("const r = []; for (const [c, h] of [[true, 'ht1'], [false, 'ht1'], [true, null]]) { D.nenBat = c; D.htId = h; r.push(p13HienNut()); }"
                  " console.log(JSON.stringify(r));")
        self.assertEqual(kq, [True, False, False])

    def test_mo_cuoc_doc_co_va_cong_tac(self):
        a = doc("app.js")
        mo = cat(a, "async function moHt(id)", "async function guiTin(")
        self.assertIn("D.nenBat = !!d.nen_bat", mo)
        self.assertIn("D.htNen = d.nen !== false", mo)
        self.assertIn("p13NutTc()", mo)
        moi = next(x for x in a.split("\n") if "else if ('tcMoi' in d)" in x)
        self.assertIn("p13NutTc()", moi)
        # cờ biết trước khi mở cuộc – P14 T5-05: napTroChuyen nạp danh sách qua napDsHt (đọc `nen_bat` từ cùng lần gọi)
        self.assertIn("await napDsHt()", cat(a, "async function napTroChuyen()", "// <LUOT>"))
        self.assertIn("D.nenBat = !!ds.nen_bat", cat(a, "async function napDsHt()", "const p14HtmlCanh"))
        self.assertIn("if (!ht0) { D.htNen = true; p13NutTc(); }", cat(a, "async function guiTin(", "catch (e) {"))   # cuộc mới: bật


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemDuongThat(NenDongBao):
    """Máy chủ thật → hàm giao diện thật (ghi lời gọi) → gửi nguyên lời gọi lên máy chủ thật (L-C1-1)."""

    def test_xem_ban_tom_duong_that(self):
        with mock.patch.object(lichsu, "NEN_BAT", True), self.cli_gia():
            self.tom_tra = [TOM_MAU]
            ht, _ = self.cuoc(40)
            self.assertEqual(lichsu.tom(ht, 50_000, self.dl), "da_tom")
            c = self.khach()
            cuoc = c.get(f"/api/trochuyen/{ht}").json()                                  # (1) dữ liệu cuộc thật
            dong = next(t for t in cuoc["tinnhan"] if (t["phu"] or {}).get("loai") == "da_tom")
            kq = chay(f"const d = {js(cuoc)}; D.htId = d.id; D.nenBat = !!d.nen_bat; D.htNen = d.nen !== false;"
                      f" const h = tinHtml({js(dong)}); (async () => {{ await p13XemTom(); console.log(JSON.stringify({{h, GOI}})); }})();")
            self.assertIn("Đã tóm lượt 1–34", chu_tron(kq["h"]))
            self.assertEqual(kq["GOI"], [{"u": f"/trochuyen/{ht}/bantom", "b": None}])    # (2) lời gọi giao diện gửi
            r = c.get("/api" + kq["GOI"][0]["u"])                                         # (3) gửi nguyên lên máy chủ thật
            self.assertEqual(r.status_code, 200, r.text)
            h = chay("console.log(JSON.stringify(p13HtmlHop(" + js(r.json()) + ")));")
            t = chu_tron(h)
            self.assertIn("Bản tóm lượt 1–34", t)
            self.assertIn("Hoàn tiền trừ vào kỳ phát sinh · lượt 3, 7", t)
            self.assertIn("Chi tiết giữ nguyên văn", t)
            kq = chay(f"D.htId = {js(ht)}; TRA = [{{status: 200, du: {js(r.json())}}}]; (async () => {{ await p13XemTom(); console.log(JSON.stringify(MO)); }})();")
            self.assertEqual(kq, ["h-bantom"])

    def test_cong_tac_duong_that(self):
        for bat in (False, True):
            with self.subTest(bat=bat), mock.patch.object(lichsu, "NEN_BAT", True):
                ht, _ = self.cuoc(3)
                c = self.khach()
                cuoc = c.get(f"/api/trochuyen/{ht}").json()
                goi = chay(f"D.htId = {js(cuoc['id'])}; D.nenBat = {js(cuoc['nen_bat'])}; D.htNen = {js(cuoc['nen'])};"
                           f" (async () => {{ await p13DatNen({js(bat)}); console.log(JSON.stringify(GOI)); }})();")
                self.assertEqual(goi, [{"u": f"/trochuyen/{ht}/nen", "b": {"bat": bat}}])
                r = c.post("/api" + goi[0]["u"], json=goi[0]["b"], headers=H)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json(), {"hoithoai_id": ht, "nen": bat})
                self.assertIs(c.get(f"/api/trochuyen/{ht}").json()["nen"], bat)
                kq = chay(f"D.htId = {js(ht)}; D.nenBat = true; D.htNen = {js(not bat)}; TRA = [{{status: 200, du: {js(r.json())}}}];"
                          f" (async () => {{ await p13DatNen({js(bat)}); console.log(JSON.stringify({{nen: D.htNen, BAO}})); }})();")
                self.assertEqual(kq["nen"], bat)
                self.assertEqual(kq["BAO"], [[MONG["N09"][1 if bat else 0], "xong"]])

    def test_cong_tac_loi_khong_doi_trang_thai(self):
        kq = chay("D.htId = 'ht1'; D.nenBat = true; D.htNen = true; TRA = [{status: 404, du: {}}];"   # CPO N-T306-1: người ngoài cuộc 404
                  " (async () => { await p13DatNen(false); console.log(JSON.stringify({nen: D.htNen, n: BAO.length, k: BAO[0] && BAO[0][1]})); })();")
        self.assertEqual(kq, {"nen": True, "n": 1, "k": "loi"})


class KiemCss(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = doc("index.html")
        cls.qt = quy_tac(cls.html)

    def test_tien_to_va_luat_tran(self):
        tran = {k: v for k, v in luat_tran(self.html).items() if k.startswith("tg-")}
        self.assertTrue(tran)
        self.assertEqual({k: v for k, v in tran.items() if len(v) > 1}, {})
        self.assertEqual(sorted(k for k in tran if k in KHONG_TRAN_CO_SAN), [])
        lop = set(re.findall(r'class="([^"]*)"', khoi_p13(doc("app.js"))))
        moi = {x for c in lop for x in c.split() if x.startswith("tg-")}
        self.assertTrue(moi <= set(tran) | {x for s, _ in self.qt for x in re.findall(r"\.(tg-[\w-]+)", s)}, moi)

    def test_khong_vach_trai_khong_bong_khong_do(self):
        k = " ".join(b for s, b in self.qt if re.search(r"\.tg-", s))
        self.assertTrue(k)
        self.assertNotRegex(k, r"border-left|inset \d+px 0 0|box-shadow")
        self.assertNotRegex(k, r"#(?:[fF][0-9a-fA-F]{2}){1}|red|pink|--canh")    # màu bằng biến, không nền đỏ / hồng


if __name__ == "__main__":
    unittest.main()
