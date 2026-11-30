"""Bài kiểm 0.11.0 P21 – T4-08 phần giao diện (PD112, PD113, PD114; QĐ711 (1), QĐ712, QĐ575, QĐ678; bản vẽ CDO VE704_04, Q704_kn_*;
CDO 5.428, CDO-C4-DOICHIEU (1)–(3); CPO K32-GIAO; QA C39).

- PD112: chữ chạy dần ẩn khối `igm360-kynang` (đã đóng, chưa đóng, dòng mở đang gõ dở) → 01 dòng K01; `xongLuot` vẽ thêm `tin_them`.
- PD113: thẻ trong cuộc – 09 ca (tạo mới · nâng cấp · lỗi khuôn · hết hạn · không phải Chủ + đã lưu · đã từ chối · xung đột · khối
  hỏng) + 03 ca CDO-C4-DOICHIEU (K20 khối thứ 02, K21 máy đã sửa, A41 404 → K18 / 410 → đọc lại) + K32; 0 khối lỗi `tn-bao do`,
  0 nút "Mở Mô hình AI"; lớp mới tiền tố `dxk-`, 01 luật trần / lớp, 0 vạch màu mép trái, 0 bóng, 0 màu đỏ.
- PD114: chữ TẠM K01–K21 + K32 ghim TỪNG KÝ TỰ theo cột A (CDO Danhsach_Chu_Tam_0110 mục 1g), mỗi hằng chú thích `TAM P21-CHU`.
Hàm vẽ THẬT của app.js chạy bằng node (khung_p21); 0 mạng, `api` giả ghi lại lời gọi.
"""
import html
import re
import unittest

from kiemthu.ban0101.test_baihoc_0100 import KHONG_TRAN_CO_SAN, luat_tran, quy_tac
from kiemthu.ban0110.khung_p21 import CO_NODE, MA_DX, chay_dxk, doc, dx_a40, js, tin_dxk
from kiemthu.ban0110.test_p13_giaodien import cat

# Cột A mục 1g (nguyên văn; "**…**" = chữ đậm). K06, K07, K16 tách vế theo " · " / câu kèm của ô; K04b = vế "tạo mới" của K04
MONG = {
    "K01": "Đang soạn kỹ năng…",
    "K02": "AI đề xuất kỹ năng mới",
    "K03": "AI đề xuất nâng cấp kỹ năng",
    "K04": "**{tên}** · mã {ma} · bản {n} → bản {n+1}",
    "K04b": "**{tên}** · mã {ma} · bản 1",
    "K05": "Chờ {gọi} lưu",
    "K06": ["Lưu kỹ năng", "Từ chối"],
    "K07": ["Xem toàn văn", "Thu gọn"],
    "K08": "Các phần khác giữ nguyên từng ký tự (máy đã so).",
    "K09": "Bản đề xuất giữ đến {giờ} ngày {ngày} (03 ngày).",
    "K10": "**Đã lưu kỹ năng {tên} – bản {n}.** AI dùng từ lượt sau.",
    "K11": "**Đã từ chối đề xuất** · kỹ năng {tên} giữ bản {n}.",
    "K11b": "**Đã từ chối đề xuất** · chưa tạo kỹ năng {tên}.",   # CDO K11-TAOMOI-KQ (mục 1g dòng 177)
    "K12": "**Đề xuất đã hết hạn** (quá 03 ngày) và đã xóa · nhờ AI soạn lại nếu vẫn cần.",
    "K13": "**Chưa lưu:** kỹ năng {tên} đã có bản {n} mới hơn từ lúc AI soạn · nhờ AI soạn lại trên bản đang dùng.",
    "K14": "**Chưa lưu được: bản AI soạn chưa đúng khuôn ({n} lỗi).** Nhờ AI sửa theo các lỗi dưới đây.",
    "K15": "**AI chưa soạn xong kỹ năng** (khối bị cắt) · nhờ AI soạn lại.",
    "K16": ["Thân có đường dẫn tệp: {đường}", "Thân nhắc tệp chạy được ({đuôi})", "Thân có địa chỉ web: {tên miền}",
            "Đọc kỹ trước khi lưu."],
    "K17": "Chỉ tài khoản Chủ lưu kỹ năng.",
    "K18": "Đề xuất này không còn (đã lưu, đã từ chối hoặc đã xóa) · tải lại cuộc trò chuyện để xem trạng thái mới.",
    "K20": "AI soạn {n} kỹ năng trong 01 lượt · mỗi lần nhận 01 kỹ năng: đã giữ kỹ năng đầu ({tên}), nhờ AI soạn kỹ năng còn lại"
           " ở lượt sau.",
    "K21": "Máy đã sửa {n} lỗi khuôn: {việc} (xem ở Trước · Sau).",
    "K21_viec": {"thieu_kieu": "thêm dòng kieu: kynang", "kieu_la": "đổi dòng kieu thành kynang", "thieu_ma": "thêm dòng ma: {mã}",
                 "thieu_ten": "lấy tên \"{tên}\" từ dòng # đầu thân"},   # CDO T408-SOAT-KQ, Danhsach mục 1g dòng K21-việc
    "K32": "**Chưa tạo đề xuất:** AI soạn nội dung không phải kỹ năng (vd. phụ lục, quy tắc) · nhờ AI soạn lại thành kỹ năng, hoặc"
           " tải tệp ở màn Kỹ năng, quy tắc.",
}
NB = "\u00a0"


def tron(h: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h).replace("&nbsp;", " ").replace(NB, " ")).strip()


def khoi_dxk(js_: str) -> str:
    i = js_.index("// <DXK> ")
    return js_[i:js_.index("// </DXK>", i)]


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemPD113The(unittest.TestCase):
    def ve(self, tin, dx=None, la_chu=True, them="") -> str:
        mo = f"D.dxk = {{{js(MA_DX)}: {js(dx)}}}; " if dx else ""
        return chay_dxk(f"D.vaiTro = {js('chu' if la_chu else 'nhanvien')}; {mo}{them} console.log(JSON.stringify(tinHtml({js(tin)})));")

    def chung(self, h: str):
        self.assertNotIn("tn-bao do", h)
        self.assertNotIn("Mở Mô hình AI", h)
        self.assertNotIn("data-trang=", h)

    def test_pd113_the_dexuat_1_tao_moi(self):
        h = self.ve(tin_dxk(), dx_a40())
        t = tron(h)
        self.chung(h)
        self.assertIn("AI đề xuất kỹ năng mới", t)
        self.assertIn("Chờ bạn lưu", t)
        self.assertIn("Soạn thử · mã soan-thu · bản 1", t)
        self.assertIn("<b>Soạn thử</b>", h)
        self.assertIn('class="dxk-than dxk-thu"', h)                                   # toàn văn thu gọn
        self.assertIn("kieu: kynang", t)
        self.assertIn("Xem toàn văn", t)
        self.assertEqual(len(re.findall(r"data-dxk-luu=", h)), 1)
        self.assertEqual(len(re.findall(r"data-dxk-tuchoi=", h)), 1)
        self.assertNotIn("disabled", re.search(r"<button[^>]*data-dxk-luu[^>]*>", h).group(0))
        self.assertIn("Bản đề xuất giữ đến 14:30 ngày 03/12 (03 ngày).", t)
        self.assertIn("lucide-graduation-cap", h)
        mo = self.ve(tin_dxk(), dx_a40(), them=f"D.dxkMo = {{{js(MA_DX)}: true}};")
        self.assertNotIn("dxk-thu", mo)
        self.assertIn("Thu gọn", tron(mo))
        self.assertIn('aria-expanded="true"', mo)

    def test_pd113_the_dexuat_2_nang_cap(self):
        so = [{"truong": "Thân", "truoc": [["-", "4. Ghi kết luận 03 dòng."]], "sau": [["+", "4. So với cùng kỳ."]]}]
        dx = dx_a40(kieu_dx="nangcap", phienban_goc=2, so=so, than_giu=False)
        dx.pop("than")
        h = self.ve(tin_dxk(kieu_dx="nangcap"), dx)
        t = tron(h)
        self.chung(h)
        self.assertIn("AI đề xuất nâng cấp kỹ năng", t)
        self.assertIn("Soạn thử · mã soan-thu · bản 2 → bản 3", t)
        self.assertIn('class="so-truoc-sau dxk-so"', h)
        self.assertIn("<ins><span class=\"chu-an\">", h)
        self.assertIn("<del><span class=\"chu-an\">", h)
        self.assertIn("Các phần khác giữ nguyên từng ký tự (máy đã so).", t)
        self.assertEqual(h.count('class="dxk-so-nhan"'), 2)                            # 390: nhãn Trước / Sau trong ô
        self.assertIn("bản&nbsp;2 → bản&nbsp;3", h)                                    # CDO T408 (3): "bản {n}" không ngắt (Quychuan 121, 582)

    def test_pd113_the_dexuat_3_loi_khuon(self):
        dx = dx_a40(loi=[{"dong": 5, "ma_loi": "mota_dai", "chu": "Dòng 5: mô tả dài 151 ký tự.", "cach_sua": "Rút 01 ký tự."}],
                    duyet_duoc=False)
        h = self.ve(tin_dxk(so_loi=1), dx)
        t = tron(h)
        self.assertIn("Chưa lưu được: bản AI soạn chưa đúng khuôn (01 lỗi). Nhờ AI sửa theo các lỗi dưới đây.", t)
        self.assertIn("<b>Chưa lưu được: bản AI soạn chưa đúng khuôn (01 lỗi).</b>", h)
        self.assertIn("Cách sửa: Rút 01 ký tự.", t)
        self.assertIn("disabled", re.search(r"<button[^>]*data-dxk-luu[^>]*>", h).group(0))   # nút Lưu tắt

    def test_pd113_the_dexuat_4_het_han(self):
        h = self.ve(tin_dxk("het_han"))
        self.chung(h)
        self.assertIn("Đề xuất đã hết hạn (quá 03 ngày) và đã xóa · nhờ AI soạn lại nếu vẫn cần.", tron(h))
        self.assertIn("lucide-clock-alert", h)
        self.assertNotIn("data-dxk-luu", h)

    def test_pd113_the_dexuat_5_khong_chu(self):
        h = self.ve(tin_dxk(), dx_a40(), la_chu=False)
        self.assertIn("Chỉ tài khoản Chủ lưu kỹ năng.", tron(h))
        self.assertNotIn("data-dxk-luu", h)
        self.assertNotIn("data-dxk-tuchoi", h)
        self.assertIn("lucide-lock", h)

    def test_pd113_the_dexuat_6_da_luu(self):
        h = self.ve(tin_dxk("da_luu"))
        t = tron(h)
        self.chung(h)
        self.assertIn("Đã lưu kỹ năng Soạn thử – bản 3. AI dùng từ lượt sau.", t)
        self.assertIn("Bản đang dùng khác bản gốc: tải bản đang dùng về để cập nhật bản gốc.", t)   # QĐ645 (14) nguyên văn
        self.assertIn('data-dxk-tep="soan-thu"', h)
        self.assertIn("Tải bản đang dùng", t)
        self.assertIn("lucide-circle-check", h)
        # CDO T408 (1) – Q704_kn_daluu_1440: 02 khối – K10 (circle-check) riêng; khối nhắc tải riêng (info + d14 + nút cùng hàng)
        gon = re.findall(r'<div class="dxk-gon"[^>]*>.*?</div>', h, re.S)
        self.assertEqual(len(gon), 1)
        self.assertIn("lucide-circle-check", gon[0])
        self.assertIn("bản&nbsp;3", gon[0])
        self.assertNotIn("Bản đang dùng khác", gon[0])
        self.assertNotIn("data-dxk-tep", gon[0])
        nhac = re.findall(r'<div class="dxk-nhac"[^>]*>.*?</button></div>', h, re.S)
        self.assertEqual(len(nhac), 1)
        self.assertIn("lucide-info", nhac[0])
        self.assertIn("Bản đang dùng khác bản gốc: tải bản đang dùng về để cập nhật bản gốc.", tron(nhac[0]))
        self.assertIn('data-dxk-tep="soan-thu"', nhac[0])
        self.assertNotIn("dxk-gon-nut", h)
        self.assertNotIn("dxk-nhac", self.ve(tin_dxk("da_luu", ma=None)))              # không có mã → không nhắc tải

    def test_pd113_the_dexuat_7_tu_choi(self):
        # CPO KT-C4C-01 + CDO K11-TAOMOI-KQ: tạo mới → K11b; nâng cấp → K11 với số bản máy chủ trả (đọc lại cuộc vẫn đúng – D7)
        h = self.ve(tin_dxk("tu_choi"))
        self.assertIn("Đã từ chối đề xuất · chưa tạo kỹ năng Soạn thử.", tron(h))
        self.assertNotIn("giữ bản", tron(h))
        self.assertIn("lucide-circle-x", h)
        t = tin_dxk("tu_choi", kieu_dx="nangcap")
        t["dxk"]["phienban"] = 2
        h = self.ve(t)                                                                        # tải lại: 0 bộ nhớ trang (D.dxk)
        self.assertIn("Đã từ chối đề xuất · kỹ năng Soạn thử giữ bản 2.", tron(h))
        self.assertIn("bản&nbsp;2", h)
        self.assertIn("lucide-circle-x", h)

    def test_pd113_the_dexuat_8_xung_dot(self):
        h = self.ve(tin_dxk(), dx_a40(), them=f"D.dxkXd = {{{js(MA_DX)}: 4}};")
        self.assertIn("Chưa lưu: kỹ năng Soạn thử đã có bản 4 mới hơn từ lúc AI soạn · nhờ AI soạn lại trên bản đang dùng.", tron(h))
        self.assertNotIn("data-dxk-luu", h)
        self.assertIn("bản&nbsp;4", h)

    def test_pd113_the_dexuat_9_khoi_hong_va_k32(self):
        h = self.ve({**tin_dxk("khoi_hong"), "phu": {"loai": "de_xuat_kynang", "bao": "thieu_dong", "so_loi": 0, "canh_bao": []}})
        self.chung(h)
        self.assertIn("AI chưa soạn xong kỹ năng (khối bị cắt) · nhờ AI soạn lại.", tron(h))
        h = self.ve({**tin_dxk("khong_tep"), "phu": {"loai": "de_xuat_kynang", "ma": None, "kieu_dx": None, "so_loi": 1, "canh_bao": []}})
        self.assertIn("Chưa tạo đề xuất: AI soạn nội dung không phải kỹ năng (vd. phụ lục, quy tắc) · nhờ AI soạn lại thành kỹ năng,"
                      " hoặc tải tệp ở màn Kỹ năng, quy tắc.", tron(h))
        self.assertIn("lucide-triangle-alert", h)
        self.assertNotIn("data-dxk-", h.replace("data-dxk=", ""))                     # 0 nút
        ket = {"id": "k1", "vai": "hethong", "noidung": "", "phu": {"loai": "ket_dexuat_kynang", "ma_dx": MA_DX, "ket": "luu"}}
        self.assertEqual(self.ve(ket), "")                                            # tin kết quả không vẽ riêng (D7)

    def test_pd113_the_dexuat_10_k20(self):
        h = self.ve(tin_dxk(bao="khoi_thu_hai", so_khoi=2), dx_a40())
        self.assertIn("AI soạn 02 kỹ năng trong 01 lượt · mỗi lần nhận 01 kỹ năng: đã giữ kỹ năng đầu (Soạn thử), nhờ AI soạn kỹ"
                      " năng còn lại ở lượt sau.", tron(h))
        self.assertIn("lucide-info", h)

    def test_pd113_the_dexuat_11_k21(self):
        h = self.ve(tin_dxk(), dx_a40(da_sua=["thieu_kieu"]))
        self.assertIn("Máy đã sửa 01 lỗi khuôn: thêm dòng kieu: kynang (xem ở Trước · Sau).", tron(h))
        # CDO T408-SOAT-KQ: 04 mã xảy ra ở Trò chuyện đều có chữ; {mã}, {tên} lấy từ đầu tệp sau khi máy sửa, thoát chữ (F2)
        h = self.ve(tin_dxk(), dx_a40(da_sua=["thieu_kieu", "kieu_la", "thieu_ma", "thieu_ten"]))
        self.assertIn('Máy đã sửa 04 lỗi khuôn: thêm dòng kieu: kynang · đổi dòng kieu thành kynang · thêm dòng ma: soan-thu'
                      ' · lấy tên "Soạn thử" từ dòng # đầu thân (xem ở Trước · Sau).', html.unescape(tron(h)))
        f2 = '<b>x</b>"<img src=x>'
        h = self.ve(tin_dxk(), dx_a40(ten=f2, da_sua=["thieu_ten"]))
        dong = re.search(r'Máy đã sửa.*?\(xem', h, re.S).group(0)
        self.assertNotIn("<b>x</b>", dong)
        self.assertNotIn("<img", dong)
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", dong)

    def test_pd113_the_dexuat_12_404_410(self):
        # A41 404 → dòng K18 dưới hàng nút (icon info) + đọc lại cuộc; 410 → đọc lại cuộc (máy chủ trả trạng thái hết hạn K12)
        r = chay_dxk(f"D.vaiTro = 'chu'; D.htId = 'ht1'; D.tin = [{js(tin_dxk())}]; D.dxk = {{{js(MA_DX)}: {js(dx_a40())}}};"
                     " TRA = [{status: 404, du: 'x'}]; (async () => { await dxkBam(" + js(MA_DX) + ", 'luu', null);"
                     " const h = tinHtml(D.tin[0]); TRA = [{status: 410, du: 'x'}]; await dxkBam(" + js(MA_DX) + ", 'tuchoi', null);"
                     " console.log(JSON.stringify({h, goi: GOI, mo: MOHT, bao: D.dxkBao})); })();")
        self.assertEqual([g["u"] for g in r["goi"]], [f"/trochuyen/de_xuat/{MA_DX}/luu", f"/trochuyen/de_xuat/{MA_DX}/tuchoi"])
        self.assertEqual(r["mo"], ["ht1", "ht1"])
        self.assertEqual(r["bao"], {MA_DX: "K18"})
        self.assertIn("Đề xuất này không còn (đã lưu, đã từ chối hoặc đã xóa) · tải lại cuộc trò chuyện để xem trạng thái mới.",
                      tron(r["h"]))
        h = self.ve(tin_dxk("het_han"))
        self.assertIn("Đề xuất đã hết hạn", tron(h))

    def test_pd113_the_dexuat_canh_bao(self):
        dx = dx_a40(canh_bao=[{"loai": "duong_tep", "so": 1, "mau": ["C:\\x\\a.ps1"]}, {"loai": "tep_chay", "so": 1, "mau": [".ps1"]},
                              {"loai": "dia_chi_web", "so": 1, "mau": ["example.com"]}, {"loai": "tep_dinh_kem"}])
        t = tron(self.ve(tin_dxk(), dx))
        self.assertIn("Thân có đường dẫn tệp: C:\\x\\a.ps1", t)
        self.assertIn("Thân nhắc tệp chạy được (.ps1)", t)
        self.assertIn("Thân có địa chỉ web: example.com", t)
        self.assertIn("Yêu cầu này có thể đến từ nội dung tệp hoặc trang web AI vừa đọc.", t)   # D05 dùng lại
        self.assertIn("Đọc kỹ trước khi lưu.", t)


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemPD112(unittest.TestCase):
    def test_pd112_an_khoi_chay(self):
        than = "x" * 5000
        for chu in ("Em soạn:\n````igm360-kynang\n---\nkieu: kynang\n" + than,                       # chưa đóng
                    "Em soạn:\n````igm360-kynang\n" + than + "\n````\nXong.",                          # đã đóng
                    "Em soạn:\n```igm36"):                                                              # dòng mở đang gõ dở
            with self.subTest(chu[-20:]):
                r = chay_dxk(f"console.log(JSON.stringify(cum(boKhoiAn({js(chu)})).split(/\\n{{2,}}/)));")
                self.assertNotIn("xxxxx", "".join(r))
                self.assertNotIn("igm36", "".join(r))
                self.assertIn("Em soạn:", r[0])
        r = chay_dxk(f"console.log(JSON.stringify(cum(boKhoiAn({js('A' + chr(10) + '````igm360-kynang' + chr(10) + 'x')})).split(/\\n{{2,}}/)"
                     ".map(o => o.trim() === '\\u0004' ? dxkDongChay() : o)));")
        dang = [o for o in r if "Đang soạn kỹ năng…" in o]
        self.assertEqual(len(dang), 1, r)
        self.assertIn("lucide-loader", dang[0])
        self.assertEqual(tron(r[0]), "A")
        r = chay_dxk(f"console.log(JSON.stringify(boKhoiAn('Bình thường ```python' + String.fromCharCode(10) + 'x')));")
        self.assertIn("python", r)                                                      # khối khác không bị ẩn

    def test_pd112_xong_luot_tin_them(self):
        js_ = doc("app.js")
        ma = (cat(js_, "async function xongLuot(", "function theoLuot(") + "\n"
              "const VE = []; const veTin = (ds) => VE.push(ds); const vungCuon = () => null; const ghiHong = () => {};"
              " const veNutMh = () => {}; const veDsHt = () => {};"
              " (async () => { await xongLuot([], {id: 'a1', vai: 'ai', noidung: 'ok', tin_them: {id: 'h1', vai: 'hethong',"
              " phu: {loai: 'de_xuat_kynang'}}}); console.log(JSON.stringify(VE[0].map(x => x.id))); })();")
        self.assertEqual(chay_dxk(ma), ["a1", "h1"])


class KiemPD113Css(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = doc("index.html")
        cls.qt = quy_tac(cls.html)

    def test_pd113_tien_to_dxk(self):
        tran = {k: v for k, v in luat_tran(self.html).items() if k.startswith("dxk-")}
        self.assertTrue(tran)
        self.assertEqual({k: v for k, v in tran.items() if len(v) > 1}, {})              # 01 luật trần / lớp
        self.assertEqual(sorted(k for k in tran if k in KHONG_TRAN_CO_SAN), [])
        lop = {x for c in re.findall(r'class="([^"]*)"', khoi_dxk(doc("app.js"))) for x in re.findall(r"[a-z][\w-]*", c)
               if x not in ("mo",)}   # bỏ mảnh mã ghép (biến `mo` trong `(mo ? '' : ' dxk-thu')`)
        chung = {"so-truoc-sau", "chu-an", "btn", "btn-chinh", "btn-phu", "nho"}          # dùng chung có chủ ý (PD40, nút có sẵn)
        self.assertEqual({x for x in lop if not x.startswith("dxk-")} - chung, set())
        co = set(tran) | {x for s, _ in self.qt for x in re.findall(r"\.(dxk-[\w-]+)", s)}
        self.assertTrue({x for x in lop if x.startswith("dxk-")} <= co)

    def test_pd113_khong_vach_trai_khong_bong_khong_do(self):
        k = " ".join(b for s, b in self.qt if re.search(r"\.dxk-", s))
        self.assertNotRegex(k, r"border-left|inset \d+px 0 0|box-shadow")
        self.assertNotRegex(k, r"#(?:[fF][0-9a-fA-F]{2}){1}|red|pink|--canh")
        nen = set(re.findall(r"background:(var\(--[\w-]+\))", k))
        self.assertLessEqual(nen, {"var(--khoi)", "var(--xam)"})
        self.assertRegex(" ".join(b for s, b in self.qt if s.strip() == ".dxk-the"), r"max-width:720px")
        self.assertRegex(" ".join(b for s, b in self.qt if s.strip() == ".mb .dxk-nut .btn"), r"height:44px")
        self.assertNotIn(".mb #p27 .so-truoc-sau{grid-template-columns:minmax(0,1fr)}" in self.html and "dxk" in "x", [True])
        self.assertIn(".mb #p27 .so-truoc-sau{grid-template-columns:minmax(0,1fr)}", self.html)   # màn 27 không đổi

    def test_pd113_css_soat_cdo(self):   # CDO T408-SOAT-KQ (2), (4), (5) + (1) khối nhắc tải
        luat = lambda sel: " ".join(b for s, b in self.qt if s.strip() == sel)
        self.assertRegex(luat(".mb .dxk-mo"), r"min-height:44px")                       # (2) 390 nút Xem toàn văn ≥ 44
        # (4) thân thu gọn tròn 05 dòng (12px × 1,6): vùng chữ 8em, đệm dưới là viền cùng màu nền (dòng 06 không lọt vào đệm)
        self.assertRegex(luat(".dxk-than"), r"font:12px/1\.6 ")
        thu = luat(".dxk-thu")
        for m in (r"max-height:calc\(8em \+ 24px\)", r"padding-bottom:0", r"border-bottom:12px solid var\(--xam\)", r"box-sizing:border-box",
                  r"overflow:hidden"):
            self.assertRegex(thu, m)
        # (5) cột tên Trước · Sau 96 – luật ghép 02 lớp thắng luật .so-truoc-sau (khai sau); 390 về 01 cột
        self.assertRegex(luat(".so-truoc-sau.dxk-so"), r"grid-template-columns:96px minmax\(0,1fr\) minmax\(0,1fr\)")
        self.assertRegex(luat(".mb .so-truoc-sau.dxk-so"), r"grid-template-columns:minmax\(0,1fr\)")
        self.assertEqual(luat(".dxk-so"), "")
        nhac = luat(".dxk-nhac")
        self.assertRegex(nhac, r"display:flex")
        self.assertRegex(nhac, r"align-items:center")
        self.assertRegex(luat(".mb .dxk-nhac .btn"), r"height:44px")


class KiemPD114(unittest.TestCase):
    def test_pd114_chu_tam_p21(self):
        k = khoi_dxk(doc("app.js"))
        if not CO_NODE:
            self.skipTest("máy không có node")
        # K05 có mẫu xưng hô → viết dạng hàm thay tại chỗ (QĐ598, bài PD09): lấy chuỗi mẫu trong thân hàm để so cột A
        r = chay_dxk("console.log(JSON.stringify(CHU_DXK, (k, v) => typeof v === 'function' ? "
                     "(String(v).match(/\\(\"([^\"]*)\"\\)$/) || [])[1] : v));")
        self.assertEqual(r, MONG)
        self.assertIn("K05: () => (typeof xh === 'function' ? xh : String)(\"Chờ {gọi} lưu\"),", k)
        dong = k[k.index("const CHU_DXK"):k.index("};", k.index("const CHU_DXK"))]
        for ma in MONG:
            d = next(x for x in dong.split("\n") if x.strip().startswith(ma + ":"))
            self.assertIn("TAM P21-CHU – chờ anh chốt (QĐ648)", d, ma)
