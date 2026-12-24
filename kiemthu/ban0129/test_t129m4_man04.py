"""T129-M4: màn 04, trang đọc 01 tệp (QĐ921, QĐ936, QĐ939, QĐ940, QĐ941, QĐ942).

Số đi đúng đường thật: tệp giả → máy chủ đọc → `GET /api/congnap/lo/{lô}/doc` → khối `// <CNA>` của app.js chạy bằng node → soát chữ trên màn.
AI giả, Drive giả, tên giả, số giả, 0 mạng, 0 trình duyệt.
"""
import json
import re
import shutil
import subprocess
import unittest

from kiemthu.ban0129 import test_t129c1_tong as c1t
from kiemthu.ban0129 import test_t129n_luatai as n
from kiemthu.ban0129.test_t129c1_tong import T11, W49, ng
from kiemthu.ban0129 import test_t129b_tinhlai as tinhlai
from kiemthu.ban0129 import test_t129c1_trungdong as trung
from kiemthu.ban0129.test_t129h3_chepso import COT, TD, NenChep
from kiemthu.ban0129.test_t129h6_traloi import NenTraLoi
from kiemthu.ban0129.test_t129r3_man03 import APP, HTML, khoi
from maychu.hethong import doctep

CSS = khoi(HTML, "/* <CNA>", "/* </CNA> */")
HAM = ("const hai = ", "const esc = ", "const icoMau = ", "const bmcChu = ", "const ngay = ", "const tgLui = ", "const xdGio = ", "const tkAnh = ")
NHIEU_DONG = ("const soVN = ", "const xdCo = ")          # hàm dùng chung viết nhiều dòng, hết ở dòng có "};"
XAU = re.compile(r"undefined|NaN|\bnull\b|Infinity|\[object|\{[a-z]+\}")
THANG, TUAN, NGAY = ("thang", "shop", "gmv", "so_don"), ("tuan", "shop", "gmv", "so_don"), ("ngay", "shop", "gmv", "so_don")
GIA = """const svgLucide = t => '<svg data-ic="' + t + '"></svg>', ICON = new Proxy({}, {get: (o, k) => o[k] || svgLucide(k), set: (o, k, v) => { o[k] = v; return true; }});
const hien = s => String(s || ''), gio = s => hien(s).slice(11, 16), S = {xem: 'dt', trang: '04', g: '02'}, $ = () => null, $$ = () => [], homNay = () => '2026-12-22', O = {}, D = {vaiTro: 'chu'};
const window = {addEventListener() {}}, document = {addEventListener() {}}, addEventListener = () => {}, localStorage = {getItem: () => null, setItem() {}};"""
VE = """const LO = {lonap_id: 'L1', nhom: 'a', ten_hienthi: 'Tệp thử.xlsx', co_byte: 84000, tao_luc: '2026-12-22T08:12:00+07:00', trangthai_day: 'da_day', doc: {}};
CGN.d = {drive: true}; CNA.d = VAO.d; CNA.v = {...cnaV(), gon: VAO.gon, vua: VAO.gon, chu: true, ...VAO.v}; console.log(JSON.stringify(cnaThan(LO, CNA.d, CNA.v, 24)));"""

# bấm nút thật của trang: máy chủ giả trả lần lượt `VAO.v.tra`, ghi lại đường gọi, hộp hỏi, hộp báo
BAM = """const NHAT = [], TRA = VAO.v.tra, xacnhan = (tieu, chu, nut, cb) => { NHAT.push(['hop', tieu, chu, nut]); if (VAO.v.dongy) viec_ = cb; }, bao = (t, l) => NHAT.push(['bao', t]);
let viec_ = null; const api = async (d, x) => { NHAT.push(x === undefined ? ['GET', d] : ['POST', d, x]); const [ma, y] = TRA.shift(); if (ma !== 200) throw Object.assign(new Error('x'), {status: ma, ct: y}); return y; };
cnaVe = () => {}; cnaHen = () => {}; cnaBoLo = () => { CNA.lo = null; }; bdhMo = k => NHAT.push(['mo', k]);
Object.assign(CNA, {lo: 'L1', r: {lonap_id: 'L1', nhom: 'a', ten_hienthi: 'Tệp thử.xlsx'}, d: VAO.d, v: cnaV()});
(async () => { for (const n of VAO.v.nut) { await nutCna({}, {[n]: ''}); let c = viec_; viec_ = null; while (c) { await c(); c = viec_; viec_ = null; } } console.log(JSON.stringify(NHAT)); })();"""


def nen() -> str:
    dong, ra = APP.splitlines(), []
    for x in HAM:
        ra.append(next(d for d in dong if d.startswith(x)))
    for x in NHIEU_DONG:
        i = next(i for i, d in enumerate(dong) if d.startswith(x))
        ra += dong[i:next(j for j in range(i, i + 9) if re.search(r"\};\s*(//.*)?$", dong[j])) + 1]
    return "\n".join([*ra, GIA, *(f"// <{k}>" + khoi(APP, f"// <{k}>", f"// </{k}>") for k in ("BDH", "CGN", "CNA"))])


def ve(d: dict, gon=False, viec: str = VE, **v) -> str:
    """Kết quả đọc của máy chủ → HTML phần thân trang đọc tệp; `viec` = đoạn chạy khác, in ra 01 dòng JSON."""
    nd = shutil.which("node")
    if not nd:
        raise unittest.SkipTest("máy không có node")
    r = subprocess.run([nd, "-"], input=nen() + "\nconst VAO = " + json.dumps({"d": d, "gon": gon, "v": v}, ensure_ascii=False, default=str) + ";\n" + viec, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


def chu(h: str) -> list[str]:
    """HTML → các dòng chữ người dùng đọc; ô của bảng cách nhau bằng " | "."""
    for a, b in ((r"<br>", " / "), (r"</t[dh]>", " | "), (r"</(?:tr|div|table|p|em)>", "\n"), (r"</(?:b|button|span|h2|i)>", " "), (r"<[^>]+>", ""), ("\u00a0|&nbsp;", " "), ("\u2060", ""), ("&amp;", "&"), ("&quot;", '"')):
        h = re.sub(a, b, h)
    return [x for d in h.split("\n") if (x := re.sub(r"\s+", " ", d).strip(" |"))]


class KiemMan(c1t.NenTong):
    def man(self, x, co=(), khong=(), **k):
        """Soát 02 khổ; trả các dòng chữ của khổ máy tính."""
        ra = None
        for gon in (False, True):
            ds = chu(ve(x, gon, **k))
            t = "\n".join(ds)
            self.assertIsNone(XAU.search(t), t)
            if not gon:
                ra = ds
                for y in co:
                    self.assertIn(y, ds, t)
            for y in khong:
                self.assertNotIn(y, t)
        return ra

    def test_vi_sao_tong_lech(self):
        """Tệp thiếu 02 ngày: nói lấy số nào, vì sao, số nào chỉ để so; đếm chỗ phải xem lại; không khóa nút Ghi (QĐ936, QĐ939)."""
        hang = [h for h in ng(12, 1, 12, 100) if h[0][-2:] not in ("08", "09")] + ng(12, 1, 12, 33, "Shop B")
        x = self.xem(self.nap_ky((NGAY, hang), (THANG, [("12/2026", "Shop A", 1217, 22)])))
        self.man(x, co=("AI hiểu là · xem lại 01 chỗ trước khi ghi",
                        "Shop A, tổng trong tệp lệch 217,00: lấy tổng các ngày 1.000,00 Căn cứ: tệp thiếu số ngày 08/12, 09/12 của Shop A, cột tổng có thể gồm 02 ngày này",
                        "Số trong tệp là số của: từng ngày Căn cứ: cột “Ngày”, 12 ngày liền nhau 01/12–12/12",
                        "Tổng theo tháng 01 hàng Chỉ để đối chiếu Không ghi Sửa cách hiểu", "Shop A | 10 ngày, 01/12–12/12 | 10 | 1.000,00 | 20 | 50,00", "22 dòng mới · xem lại 01 chỗ"), khong=("Cần trả lời",))      # QĐ991
        self.assertTrue(x["duoc_ghi"])

    def test_du_ngay_thi_khong_ghi_tong(self):
        self.ghi_(self.ngay_(ng(11, 1, 30, 100)))
        x = self.xem(self.thang_(("11/2026", "Shop A", 3142, 60)))
        self.man(x, co=("Bán hàng theo tháng 01 hàng Chỉ để đối chiếu Không ghi Sửa cách hiểu",      # QĐ991
                        "Shop A đã đủ số 30/30 ngày của tháng 11/2026. Báo cáo dùng tổng các ngày, không ghi tổng tháng.", "3.142,00 | 3.000,00 | +142,00", "Không có dòng mới"),
                 khong=("Ghi và xem báo cáo", "Số liệu theo shop"))

    def test_tong_thang_thay_so_ngay(self):
        """Báo cáo đổi nguồn: nói số trước, số sau, vì sao, trước khi ghi (QĐ941)."""
        self.ghi_(self.ngay_(ng(11, 1, 12, 100)))
        x = self.xem(self.thang_(("11/2026", "Shop A", 3142, 60)))
        self.man(x, co=("So với số đã ghi, theo tháng", "1.200,00tổng 12/30 ngày", "+1.942,00",
                        "Tệp chỉ có tổng tháng. Số này hiện ở kỳ Tháng, không có ở kỳ ngày, kỳ tuần và biểu đồ ngày.", "Shop A | tháng 11 | 1 | 3.142,00 | 60 | 52,37"))
        t, = x["sosanh"]["thang"]
        self.assertEqual((t["co_cu"], t["them_cu"], t["phaico"], t["nguon_cu"], t["nguon"]), (12, 0, 30, "ngay", "tong"))

    def test_tong_tuan(self):
        """Tệp chỉ có tổng tuần: nhãn phần là tuần, bấm Ghi thì mở báo cáo kỳ Tuần, vì số đó không có ở kỳ Tháng."""
        lo = self.tuan_(("30/11 - 06/12/2026", "Shop A", 7000, 90))
        x = self.xem(lo)
        self.man(x, co=("Bán hàng theo tuần 01 hàng Chỉ số shop Sẽ ghi Sửa cách hiểu", "Shop A | tuần 30/11–06/12 | 1 | 7.000,00 | 90 | 77,78"))      # QĐ991
        self.assertEqual(self.goi_api(lo, "ghi", {"dau_xem": x["dau_xem"]}).json()["bao_cao"] | {"san": 0}, {"ky": W49, "shop": "S1", "san": 0})
        lo = self.thang_(("11/2026", "Shop A", 3142, 60))
        self.assertEqual(self.goi_api(lo, "ghi", {"dau_xem": self.xem(lo)["dau_xem"]}).json()["bao_cao"] | {"san": 0}, {"ky": T11, "shop": "S1", "san": 0})

    def test_tuan_lech(self):
        lo = self.tuan_(("29/11 - 05/12/2026", "Shop A", 12_000, 9), ("06/12 - 12/12/2026", "Shop A", 11_000, 8))
        x = self.xem(lo)
        self.man(x, co=("Cần trả lời 01 câu", "29/11–05/12 | 30/11–06/12 | 12.000,00", "06/12–12/12 | 07/12–13/12 | 11.000,00", "Ghi vào tuần trùng nhiều ngày nhất 02 tuần",
                        "Bán hàng theo tuần 02 hàng Chỉ số shop Chờ trả lời Sửa cách hiểu", "Còn 01 câu cần trả lời"), khong=("theo ngày",))      # QĐ991
        d = x["cau"][0]["dulieu"]
        self.assertEqual((d["trung"], d["gmv"], [(m["ky"], m["man"]["tu"], m["so_don"]) for m in d["dong_mau"]]),
                         (6, {"tien": "MYR", "so": 2_300_000}, [("2026-11-29/2026-12-05", "2026-11-30", 9), ("2026-12-06/2026-12-12", "2026-12-07", 8)]))
        self.assertIn(' disabled', [n for n in re.findall(r"<button[^>]*>", ve(x)) if "ghi" in n][-1], "còn câu hỏi thì nút Ghi mờ")

    def test_tuan_trung_khac_nhau_thi_khong_neu_so_ngay(self):
        lo = self.tuan_(("29/11 - 05/12/2026", "Shop A", 12_000, 9), ("08/12 - 14/12/2026", "Shop A", 11_000, 8))
        x = self.xem(lo)
        self.assertEqual([q["dulieu"]["trung"] for q in x["cau"] if q["ly"] == "tuan_lech"], [None])
        self.man(x)

    def test_phan_cua_kho_va_cua_tep(self):
        """Mã phần không trùng nhau, câu gõ trỏ tới phần nào cũng ra đúng phần của tệp."""
        self.ghi_(self.ngay_(ng(11, 1, 30, 100)))
        x = self.xem(self.nap_ky((NGAY, ng(12, 1, 5, 100)), (THANG, [("11/2026", "Shop A", 3000, 60), ("12/2026", "Shop A", 500, 10)])))
        ma = [p["ma"] for p in x["phan"]]
        self.assertEqual((len(set(ma)), [(p["ma"][2:], p["tinhtrang"], p["ghi_vao"], p["so_dong"], p["ky"]) for p in x["phan"][1:]]),
                         (len(ma), [("d", "khong_ghi", "doichieu", 1, "thang"), ("k", "khong_ghi", "doichieu", 1, "thang")]))
        self.assertEqual([doctep.so_phan(m) for m in ("p2", "p2q", "p2t", "p2d", "p2k", "p2qk", "p2x", "p2kq", "2", None)], [2] * 6 + [None] * 4)
        self.man(x)


class KiemHangBo(NenChep):
    """Dòng không ghi phải nêu cả số tiền (QĐ935 điểm 2); câu hỏi số lạ phải chỉ ra dòng nào."""
    chon, tra = trung.KiemTrungDong.chon, trung.KiemTrungDong.tra

    def xem(self, *trang, tl=None):
        """Như bài C1, nhưng 01 trang tính khai được nhiều phần."""
        xemso, b2 = trung.b2.xemso, trung.b2
        bang = self.bang(*{t: (t, h) for t, h, _ in trang}.values())
        self.chep(bang, *(trung.khoi(t) | k for t, _, k in trang))
        r = xemso.tinh(bang, self.ct, self.bi, b2.SHOP_DU, b2.HOM_NAY, None, tl)
        return xemso.xem(r["goi"], b2.SHOP_DU, xemso.tra_loi_may(None, r["traloi"]), b2.HOM_NAY, "so.xlsx", "xlsx", thu=r["goi_thu"]) | {"_": r}

    def chu_(self, x, gon=False):
        d = {k: v for k, v in x.items() if k != "_"} | {"trangthai": "hoi" if x["cau"] else "xem", "cau": [q | {"con_lai": q["so_dong"], "ai": None} for q in x["cau"]]}
        t = "\n".join(chu(ve(d, gon)))
        self.assertIsNone(XAU.search(t), t)
        return t

    def test_so_tien_hang_bo(self):
        ds = (("T", [TD, *(["15/12/2026", "Shop A", v, n] for v, n in ((100, 4), (20, 1), (7.5, 1)))], {}),)
        for c, tien in (("dau", "27,50"), ("cuoi", "120,00")):
            self.assertIn(f"Không ghi: 02 hàng · GMV {tien} MYR", self.chu_(self.tra(ds, c)))      # QĐ991
        self.assertNotIn("Không ghi: 0", self.chu_(self.tra(ds, "cong")))

    def test_chi_bo_quang_cao_thi_khong_neu_gmv(self):
        """GMV của các hàng đó vẫn ghi: chỉ nêu số quảng cáo bị bỏ."""
        ds = (("T", [[*TD, "GMV Max (RM)"], ["15/12/2026", "Shop A", 100, 4, 9], ["15/12/2026", "Shop A", None, None, 5]], {"cot": [*COT, trung.GMAX]}),)
        x = self.tra(ds, "dau")
        s, = x["theo_shop"]
        self.assertEqual((s["gmv"]["so"], s["quangcao"]["so"], [b["them"] for b in x["bao"] if b["ma"] == "hang_bo"]), (10000, 900, [{"gmv": [], "quangcao": [{"tien": "MYR", "so": 500}]}]))
        self.assertIn("Không ghi: 01 hàng · quảng cáo 5,00 MYR", self.chu_(x))      # QĐ991

    def test_cot_tong_quang_cao_khong_cong_doi(self):
        """Hàng bỏ có cột tổng 80, GMV Max 50, C Ads 30: quảng cáo bị bỏ là 80, không phải 160."""
        cot = [*COT, *(trung.GMAX | {"cot": c} for c in "EFG")]             # loại quảng cáo máy lấy theo tên cột
        ds = (("T", [[*TD, "Tổng quảng cáo (RM)", "GMV Max (RM)", "C Ads (RM)"], ["15/12/2026", "Shop A", 100, 4, 8, 5, 3], ["15/12/2026", "Shop A", 20, 1, 80, 50, 30]], {"cot": cot}),)
        y = self.tra(ds, "dau")
        for m in ("2 | 15/12 | 8,00", "3 | 15/12 | 80,00", "Lấy hàng cuối 80,00", "Cộng các hàng 88,00"):
            self.assertIn(m, self.chu_(y))
        self.assertIn("Không ghi: 01 hàng · quảng cáo 80,00 MYR", self.chu_(self.tra(ds, "dau", "dau")))      # QĐ991

    def test_hang_vi_du_khai_rieng(self):
        """AI khai hàng ví dụ thành phần không ghi: màn nêu số hàng chưa so được, đúng câu đã duyệt; số của các hàng đó máy vẫn giữ khi có tới 03 hàng."""
        h = [TD, *([f"{n}/12/2026", "Shop A", 10_000_000 if n == 10 else 100, 2] for n in range(10, 16))]
        mau = [{"cot": c["cot"], "truong": f"mau{i}", "kieu": c["kieu"]} | ({"kieu_ngay": c["kieu_ngay"]} if "kieu_ngay" in c else {}) for i, c in enumerate(COT)]
        for cuoi, co in ((2, True), (5, False)):
            x = self.xem(("T", h, {"khuon_dich": "doi_chieu", "hang_cuoi": cuoi, "cot": mau}), ("T", h, {"hang_dau": cuoi + 1}))
            t = self.chu_(x)
            self.assertIn(f"Chưa so được {cuoi - 1:02} hàng của ", t)
            self.assertNotIn("10.000.000", t, "câu đã duyệt không nêu số (QĐ941, QĐ988)")
            self.assertEqual([y["so_mau"] for b in x["bao"] if b["ma"] == "tonghop" for y in b["them"]["dong"]], [{"cot": TD[2], "chu": ["10000000"]} if co else None])

    def test_cau_hoi_so_la_chi_ra_dong(self):
        """Hủy lớn hơn GMV: mỗi dòng ghi shop, ngày, 02 số; tối đa 03 dòng, theo ngày."""
        cot = [*COT, {"cot": "E", "truong": "giatri_huy", "kieu": "tien"}, {"cot": "F", "truong": "giatri_hoan", "kieu": "tien"}]
        h = [[*TD, "Hủy (RM)", "Hoàn (RM)"], *([f"{n}/12/2026", "Shop A", g, 1, a, b] for n, g, a, b in ((18, 0, 26.1, None), (12, 50.8, 70, 6.2), (15, 25.4, None, 52.1), (17, 1, 2, 3), (16, 100, 1, 1)))]
        x = self.xem(("T", h, {"cot": cot}))
        q = next(q for q in x["cau"] if q["ly"] == "huy_qua_gmv")
        self.assertEqual(q["dulieu"]["dong_mau"], [{"ten": "Shop A", "ngay": f"2026-12-{n}", "so": s} for n, s in ((12, [5080, 7620]), (15, [2540, 5210]), (17, [100, 500]))])
        for gon in (False, True):
            t = self.chu_(x | {"cau": [q]}, gon)
            for y in ("Dòng | GMV | Hủy, hoàn", "Shop A · 12/12 | 50,80 | 76,20", "Shop A · 15/12 | 25,40 | 52,10", "Shop A · 17/12 | 1,00 | 5,00"):
                self.assertIn(y, t)
            self.assertNotIn("18/12 |", t)

    def test_cau_hoi_0_don(self):
        x = self.xem(("T", [TD, ["12/12/2026", "Shop A", 50, 0]], {}))
        q = next(q for q in x["cau"] if q["ly"] == "don_0")
        self.assertIn("Dòng | GMV | Số đơn\nShop A · 12/12 | 50,00 | 0", self.chu_(x | {"cau": [q]}))


class KiemDaGhi(tinhlai.NenTinhLai):
    """Tệp đã ghi: Đổi câu trả lời, Bỏ thay đổi, Loại bỏ (QĐ926, QĐ942, QĐ948)."""

    def nhan_nut(self, d, *nut, tra=(), dongy=True):
        return json.loads(json.dumps(ve(d, viec=BAM, nut=nut, tra=[list(x) for x in tra], dongy=dongy)).replace("\\u00a0", " "))

    def hop(self, lo):
        (_, tieu, h, nut), = self.nhan_nut(self.xem(lo), "cnaLoaibo", dongy=False)
        return tieu, chu(h), nut

    def test_doi_roi_bo_thay_doi(self):
        lo = self.nap_doc((15, "Shop A", 100, 4), (15, "Shop A", 30, 1))
        self.tra(lo, "CH16::hang:1", "cong")
        self.ghi(lo)
        x = self.xem(lo)
        h = ve(x)
        self.assertEqual((h.count('data-cna-bo="CH16::hang:1"'), "data-cna-loaibo" in h, "data-cna-bodoi" in h, "Tệp này đã ghi lúc" in h), (1, True, False, False), "đã ghi vẫn có nút Đổi, Loại bỏ")
        x = self.tra(lo, "CH16::hang:1", None)
        t = "\n".join(chu(ve(x)))
        self.assertRegex(t, r"Tệp này đã ghi lúc \d\d:\d\d ngày \d\d/\d\d. Báo cáo giữ số cũ tới khi bấm ghi.")
        self.assertRegex(t, "Còn 01 câu cần trả lời")
        self.assertIn("data-cna-bodoi", ve(x), "đang hỏi lại vẫn bỏ thay đổi được")
        x = self.tra(lo, "CH16::hang:1", "dau")
        t = "\n".join(chu(ve(x)))
        self.assertIsNone(XAU.search(t), t)
        self.assertIn("lấy hàng đầu 100,00 · 4 đơn Lần ghi trước: cộng các hàng 130,00 · 5 đơn", t)
        self.assertIn("01 dòng đổi số · 01 hàng không ghi Bỏ thay đổi Ghi và xem báo cáo", t.replace("\n", " "))      # QĐ991
        n = self.nhan_nut(x, "cnaBodoi", tra=[(200, self.xem(lo))])
        self.assertEqual(n, [["POST", "/congnap/lo/L1/bo_nhap", {}]])
        r = self.goi_api(lo, "bo_nhap", {}).json()
        self.assertEqual((r["nhap"], [q.get("lan_truoc") for q in r["cau"]]), (None, [None]))
        self.tra(lo, "CH16::hang:1", "dau")
        self.assertIsNone(self.tra(lo, "CH16::hang:1", "cong")["cau"][0].get("lan_truoc"))

    def test_ghi_lai_gui_dung_co(self):
        """Lô mới gửi `ghi_lai` sai, lô mở lại gửi đúng; ghi xong mở báo cáo và báo số dòng, tên tệp."""
        lo = self.nap_doc((15, "Shop A", 100, 4), (15, "Shop A", 30, 1))
        x = self.tra(lo, "CH16::hang:1", "cong")
        kq = self.goi_api(lo, "ghi", {"dau_xem": x["dau_xem"]}).json()
        cho = lambda x, co: [["POST", "/congnap/lo/L1/ghi", {"dau_xem": x["dau_xem"], "ghi_lai": co}], ["mo", kq["bao_cao"]], ["bao", "Đã ghi 01 dòng từ Tệp thử.xlsx"]]      # 02 hàng cùng shop, cùng ngày = 01 dòng (QĐ983)
        self.assertEqual(self.nhan_nut(x, "cnaGhi", tra=[(200, kq)]), cho(x, False))
        x = self.tra(lo, "CH16::hang:1", "dau")
        self.assertEqual(self.nhan_nut(x, "cnaGhi", tra=[(200, kq)]), cho(x, True))

    def test_loai_bo(self):
        a = self.nap_ghi((15, "Shop A", 100, 4), ten="a.csv")
        tieu, t, nut = self.hop(a)
        self.assertEqual((tieu, t, nut), ("Loại bỏ lần nạp này?", ["01 dòng của tệp này không còn tính vào báo cáo. Bản gốc vẫn giữ."], "Loại bỏ"))
        x = self.xem(a)
        bo, xem = ["POST", "/congnap/lo/L1/loaibo", {"sua_tay": 0}], ["GET", "/congnap/lo/L1/doc"]
        n = self.nhan_nut(x, "cnaLoaibo", tra=[(200, {"trangthai": "bo"}), (200, {"trangthai": "bo"})])
        self.assertEqual((n[0][0], n[1:]), ("hop", [bo, xem]))
        # vừa có 02 ô sửa tay: hỏi lại với số mới, đồng ý lần nữa mới bỏ
        moi = x | {"da_ghi": x["da_ghi"] | {"sua_tay": 2}}
        n = self.nhan_nut(x, "cnaLoaibo", tra=[(409, {"loi": "so_da_doi", "sua_tay": 2}), (200, moi), (200, {"trangthai": "bo"}), (200, {"trangthai": "bo"})])
        self.assertEqual((n[1:3], n[4:]), ([bo, xem], [["POST", bo[1], {"sua_tay": 2}], xem]))
        self.assertIn("02 ô sửa tay của các dòng này cũng hết hiệu lực.", n[3][2])

    def test_khong_loai_bo_duoc(self):
        a = self.nap_ghi((15, "Shop A", 100, 4), ten="a.csv")
        x = self.xem(a)
        n = self.nhan_nut(x, "cnaLoaibo", tra=[(409, {"loi": "con_lo_khac"}), (200, x), (200, {"bao_cao": {}, "da_ghi": {"so_dong": 1}})])
        self.assertEqual((n[3][1], chu(n[3][2]), n[3][3]), ("Không loại bỏ được", ["Có lần nạp khác ghi cùng các dòng này. Muốn dùng số của tệp này thì ghi lại."], "Ghi lại số này"))
        self.assertEqual(n[4], ["POST", "/congnap/lo/L1/ghi", {"dau_xem": x["dau_xem"], "ghi_lai": True}])
        n = self.nhan_nut(x | {"da_ghi": x["da_ghi"] | {"loaibo_duoc": False}}, "cnaLoaibo", dongy=False)
        self.assertEqual([y[1] for y in n], ["Không loại bỏ được"], "đã biết trước thì nói ngay, không hỏi rồi mới báo lỗi")

    def test_so_lieu_tinh_tro_lai(self):
        """QĐ948: nêu tệp, số trước, số sau theo shop và loại số; tháng hết số ghi "Chưa có số", không ghi 0."""
        a = self.nap_ghi(*tinhlai.hang(1, tinhlai.DAY, 11))
        self.nap_chon("bo", *tinhlai.hang(1, tinhlai.DAY + tinhlai.THEM), ten="b.csv")
        _, t, _ = self.hop(a)
        self.assertEqual(t[1:], ["b.csv Shop A · 10 ngày, 01/12–10/12", "Tháng | Trước | Sau", "Shop A · GMV (MYR)", "11/2026 | 5.000,00 | Chưa có số", "12/2026 | 800,00 | 5.800,00"])

    def test_nhieu_shop_nhieu_loai_tien(self):
        so = lambda m, *s: [{"tien": m, "so": x} for x in s] or None
        x = {"tien_le": {"MYR": 2, "VND": 0}, "trangthai": "da_ghi", "cau": [], "phan": [], "da_ghi": {"so_dong": 58, "luc": "2026-12-22T08:14:00+07:00", "loaibo_duoc": True, "sua_tay": 0, "ve_lai": {
            "tep": [{"lo": "b", "ten": "b.csv", "shop": "S1", "ten_shop": "Shop A", "so_ngay": 1, "tu": "2026-12-08", "den": "2026-12-08"}],
            "so": [{"shop": s, "ten": "Shop " + "AB"[s == "S2"], "ky": k, "nhom": n, "truoc": a, "sau": b} for s, k, n, a, b in (
                ("S1", "2026-12", "qc", so("MYR", 5), None), ("S1", "2026-12", "ban", so("MYR", 100) + so("VND", 7000), so("VND", 0)), ("S2", "2026-12", "ban", so(None, 12), so(None, 30)), ("S1", "2026-11", "ban", None, so("MYR", 200)))]}}}
        (_, _, h, _), = self.nhan_nut(x, "cnaLoaibo", dongy=False)
        self.assertEqual(chu(h)[1:], ["b.csv Shop A · 08/12", "Tháng | Trước | Sau", "Shop A · GMV (MYR)", "11/2026 | Chưa có số | 2,00", "12/2026 | 1,00 | Chưa có số", "Shop A · GMV (VND)", "12/2026 | 7.000 | 0",
                                      "Shop A · Quảng cáo (MYR)", "12/2026 | 0,05 | Chưa có số", "Shop B · Số đơn", "12/2026 | 12 | 30"])


class KiemTrang(NenTraLoi):
    def test_hai_trang_lech(self):
        """02 trang lệch số: chỗ lệch cạnh nhau, nút gợi ý nêu rõ và có căn cứ (QĐ942); để chờ thì chỉ 02 dòng lệch chờ (QĐ955)."""
        ds = n.ngay(9)
        self.dung(*[(t, [TD, *[[x, s, 50 + (lech if i == 4 else 0), 2] for i, x in enumerate(ds) for s in ("Shop A", "Shop B")]], {}) for t, lech in (("Tháng 12", 0), ("Tổng hợp", 7))])
        x = self.tinh({})
        x["cau"][0]["ai"] = {"chon": "p1", "chon_san": True, "can": None, "ly": "bang_lech", "can_cu": [{"o": "ten_sheet", "chu": "Tháng 12"}, {"o": "'Tháng 12'!A1", "chu": "Ngày"}]}
        for k in ("tho", "_"):
            del x[k]
        x |= {"trangthai": "hoi", "nhap": None, "da_ghi": None, "sosanh": None, "bocuc": {"kieu": "moi"}, "luot": 1, "dau_xem": "x"}
        chung = ("Lấy “Tháng 12” gợi ý · 900,00 · 36 đơn", "Lấy “Tổng hợp” 914,00 · 36 đơn", "Trả lời khác", "Ghi nhận phần đã rõ Chờ xác nhận: 02 dòng lệch số Shop A 24/11 · Shop B 24/11", "AI gợi ý lấy “Tháng 12” Căn cứ: tên trang tính “Tháng 12”, ô A1 trang này ghi “Ngày”")
        for gon, dong in ((False, "Shop A | 24/11 | 50,00 | 57,00 | −7,00"), (True, "24/11 / Shop A | 50,00 | 57,00 | −7,00")):
            t = chu(ve(x, gon))
            self.assertIsNone(XAU.search("\n".join(t)), t)
            for y in (*chung, dong, "02 trang tính lệch số ở 01 ngày. Lấy trang nào? 02 shop · 20/11–28/11 · giống 16/18 dòng, lệch 02 dòng"):
                self.assertIn(y, t)


class KiemCss(unittest.TestCase):
    def test_mau_va_vien(self):
        self.assertTrue(CSS)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b(?![^{]*\{)", CSS), "màu lấy từ biến chung")
        self.assertNotIn("border-left:", CSS)
        self.assertRegex(CSS, r"\.the\.cna-h\{[^}]*border-color")          # luật chung .the đặt màu viền bằng !important, thiếu .the thì viền vàng không hiện


if __name__ == "__main__":
    unittest.main()
