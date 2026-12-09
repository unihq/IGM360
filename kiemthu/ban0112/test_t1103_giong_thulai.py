"""Bài kiểm 0.11.2 T11-03 – giọng đọc thử lại cùng giọng, không đổi giọng giữa chừng (QĐ793, QĐ796, QĐ798; CPO tự áp
09/12/2026 09:18 – thay phần lùi giọng trình duyệt của QĐ447; CDA G1, G3).

Máy chủ (doc.py `_goi_edge`, `tong_hop`): chưa có byte âm thanh mà hỏng nhanh (< THU_LAI_NHANH) → thử lại cùng giọng, tối đa 03 lần,
nghỉ 0,3 / 0,8 giây; hỏng chậm, hỏng sau khi đã có âm thanh → 502 ngay; GIAY_CHO tính tới byte âm thanh đầu, GIAY_CA_KHUC cho cả khúc.
Giao diện (khối GIONG app.js): khúc lỗi → thử lại 01 lần cùng giọng; vẫn lỗi → dừng + báo (CHU_GD.loi), 0 lời gọi speechSynthesis.speak;
401 → màn đăng nhập, không thử lại. gdSach làm sạch gạch ngang dài, gạch đứng như máy chủ → khúc giao diện cắt luôn qua kiem_than.
Hợp đồng 02 đầu: POST /api/giong/doc {chu, giong?} → 200 audio/mpeg | 502 {"detail": {"ma": "edge_loi"}} (không đổi).
Thư viện edge_tts thay bằng gói giả – 0 lần gọi mạng.
"""
import asyncio
import json
import re
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_t1010a_giong_maychu import MP3, NenGiong, thay_edge
from kiemthu.ban0110.test_t1010b_giong_giaodien import NEN, chu_that, khoi
from maychu.hethong.giong import doc as gd

GOC = Path(__file__).resolve().parents[2]


def edge_lan(goi, kich):
    """Gói edge_tts giả theo từng lần tạo Communicate: kich[i] = ("loi", giây) hỏng sau chừng giây chưa có âm thanh ·
    ("rong",) hết luồng không âm thanh · ("ok",) đủ âm thanh · ("sau_am",) 01 khúc âm thanh rồi hỏng · ("cham", giây) khúc đầu ngay,
    các khúc sau cách nhau chừng giây · ("treo_sau",) khúc đầu ngay rồi treo · ("treo",) treo trước khúc đầu. Hết danh sách: dùng mục cuối."""
    m = types.ModuleType("edge_tts")

    class Communicate:
        def __init__(self, text, voice="x", *, rate="+0%", connect_timeout=10, receive_timeout=60, **_k):
            self.k = kich[min(len(goi), len(kich) - 1)]
            goi.append({"chu": text, "giong": voice, "nhan": receive_timeout})

        async def stream(self):
            k = self.k
            yield {"type": "SentenceBoundary", "offset": 0, "text": "mốc"}
            if k[0] == "loi":
                await asyncio.sleep(k[1])
                raise ConnectionResetError("rớt")
            if k[0] == "treo":
                await asyncio.sleep(30)
            if k[0] == "rong":
                return
            yield {"type": "audio", "data": MP3[:10]}
            if k[0] == "sau_am":
                raise ConnectionResetError("rớt giữa chừng")
            if k[0] == "treo_sau":
                await asyncio.sleep(30)
            if k[0] == "cham":
                for _ in range(3):
                    await asyncio.sleep(k[1])
                    yield {"type": "audio", "data": b"x"}
            yield {"type": "audio", "data": MP3[10:]}

    m.Communicate = Communicate
    return m


class KiemHangSo(unittest.TestCase):
    def test_hang_so(self):   # mã gốc _TTS_EDGE_RETRY_DELAYS (0.3, 0.8), _TTS_EDGE_RETRY_FAST_S 5; hạn byte đầu, trần cả khúc (số đo)
        self.assertEqual((gd.THU_LAI_NGHI, gd.THU_LAI_NHANH, gd.GIAY_CHO, gd.GIAY_CA_KHUC), ((0.3, 0.8), 5.0, 20, 60))
        self.assertGreaterEqual(gd.GIAY_CHO, gd.THU_LAI_NHANH)   # lần chờ hết hạn byte đầu không bao giờ được thử lại


class KiemMayChu(NenGiong):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(gd, "THU_LAI_NGHI", (0.01, 0.02)))
        self.enterContext(mock.patch.object(gd, "THU_LAI_NHANH", 0.3))

    def chay(self, kich, than=None):
        self.goi = []
        with thay_edge(edge_lan(self.goi, kich)):
            return self.doc(than or {"chu": "Xin chào anh", "giong": "namminh"})

    def test_loi_nhanh_01_lan_roi_duoc(self):
        r = self.chay([("loi", 0), ("ok",)])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, MP3)
        self.assertEqual(len(self.goi), 2)
        self.assertEqual({(g["chu"], g["giong"]) for g in self.goi}, {("Xin chào anh", "vi-VN-NamMinhNeural")})   # cùng giọng

    def test_rong_roi_duoc(self):   # hết luồng không âm thanh (NoAudioReceived) cũng là hỏng nhanh
        r = self.chay([("rong",), ("rong",), ("ok",)])
        self.assertEqual((r.status_code, len(self.goi)), (200, 3))

    def test_loi_nhanh_03_lan(self):
        self.loi(self.chay([("loi", 0)]), "edge_loi", 502)
        self.assertEqual(len(self.goi), 3)

    def test_loi_cham_khong_thu_lai(self):
        self.loi(self.chay([("loi", 0.4), ("ok",)]), "edge_loi", 502)
        self.assertEqual(len(self.goi), 1)

    def test_loi_sau_khi_co_am_khong_thu_lai(self):
        self.loi(self.chay([("sau_am",), ("ok",)]), "edge_loi", 502)
        self.assertEqual(len(self.goi), 1)

    def test_han_byte_dau(self):   # treo trước byte đầu quá GIAY_CHO → 502, không thử lại (chậm hơn THU_LAI_NHANH)
        with mock.patch.object(gd, "GIAY_CHO", 0.5):
            self.loi(self.chay([("treo",), ("ok",)]), "edge_loi", 502)
        self.assertEqual(len(self.goi), 1)

    def test_g3_ca_khuc_dai_hon_han_byte_dau(self):   # CDA G3: byte đầu kịp hạn, cả khúc lâu hơn GIAY_CHO vẫn 200
        with mock.patch.object(gd, "GIAY_CHO", 0.2):
            r = self.chay([("cham", 0.15)])
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, MP3[:10] + b"xxx" + MP3[10:])

    def test_tran_ca_khuc(self):
        with mock.patch.object(gd, "GIAY_CA_KHUC", 0.3):
            self.loi(self.chay([("treo_sau",)]), "edge_loi", 502)
        self.assertEqual(len(self.goi), 1)

    def test_dau_vao_sai_khong_goi_edge(self):
        self.loi(self.chay([("ok",)], {"chu": "x" * 601}), "qua_dai")
        self.loi(self.chay([("ok",)], {"chu": "x", "giong": "khac"}), "sai_giong")
        self.assertEqual(self.goi, [])

    def test_tran_phut_tinh_theo_luot(self):   # thử lại trong máy chủ không tính thêm vào 60 lần / phút
        for _ in range(gd.TOIDA_LAN_PHUT):
            self.assertEqual(self.chay([("loi", 0), ("ok",)]).status_code, 200)
        self.loi(self.chay([("ok",)]), "qua_nhieu", 429)

    def test_nhat_ky_khong_ghi_chu(self):   # điều 6: chỉ lần thử + tên lỗi
        with self.assertLogs(gd.__name__, "INFO") as nk:
            self.assertEqual(self.chay([("loi", 0), ("ok",)], {"chu": "Doanh thu bí mật Khách A"}).status_code, 200)
        chu = "\n".join(nk.output)
        self.assertIn("giong_doc thu_lai lan=1/3 loai=ConnectionResetError", chu)
        self.assertNotIn("Khách", chu)
        self.assertNotIn("rớt", chu)

    def test_thu_vien_742(self):   # QĐ796
        req = (GOC / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("\nedge-tts==7.4.2\n", req.replace("\r\n", "\n"))
        self.assertNotIn("edge-tts==7.3.1", req)
        gp = (GOC / "tailieu/Giayphep_Benthuba.md").read_text(encoding="utf-8")
        self.assertIn("| edge-tts (thư viện Python, `requirements.txt`) | 7.4.2 (PyPI) | LGPLv3", gp)
        self.assertIn("86e93eb5", gp)
        so = [d for d in (GOC / "tailieu/Songuongoc.md").read_text(encoding="utf-8").splitlines() if "T11-03" in d]
        self.assertEqual(len(so), 1)
        self.assertEqual(len(so[0].strip().strip("|").split("|")), 8)
        self.assertIn("86e93eb5", so[0])


CA = r"""
(async () => {
const a = {};
const NOIDUNG = 'Một. ' + 'Hai ba bốn năm sáu bảy tám chín mười. '.repeat(30);
const TIN = {id: 't1', vai: 'ai', noidung: NOIDUNG}; D.tin = [TIN]; const k = gdCat(NOIDUNG);
const cho = async (p) => { for (let j = 0; j < 12; j++) { await ngu(); await het(); } await ngu(20); await p; };
// khúc 02 lỗi 01 lần → thử lại đúng khúc đó cùng giọng, đọc tiếp liền mạch
lam(); BAO.length = 0; LOI = new Set([1]); let p = gdDoc('t1', NOIDUNG, 'namminh'); await cho(p);
a.mot = {goi: GOI.map(g => [g.than.chu, g.than.giong]), phat: PHAT.length, noi: NOI.length, bao: BAO.slice(), tin: GD.tin, khuc: k.length};
// khúc 02 lỗi cả 02 lần → dừng + báo, không giọng trình duyệt
for (const [ten, dat] of [['502', () => { LOI = new Set([1, 2]); MA = 502; }], ['mang', () => { MANG = new Set([1, 2]); }], ['giai', () => { GIAI = new Set([1, 2]); }]]) {
  lam(); BAO.length = 0; dat(); const h0 = HUY; p = gdDoc('t1', NOIDUNG); await cho(p);
  a['hai_' + ten] = {goi: GOI.length, phat: PHAT.slice(), noi: NOI.length, bao: BAO.slice(), tin: GD.tin, huy: HUY - h0}; }
// khúc đầu lỗi 02 lần
lam(); BAO.length = 0; LOI = new Set([0, 1]); MA = 502; await gdDoc('t1', NOIDUNG); a.dau = {goi: GOI.length, phat: PHAT.length, noi: NOI.length, bao: BAO.length, tin: GD.tin};
// 401 → màn đăng nhập, không thử lại, không báo
lam(); BAO.length = 0; LOI = new Set([0]); MA = 401; S.g = '08'; S.dn = null; await gdDoc('t1', NOIDUNG); a.l401 = [GOI.length, S.g, S.dn, BAO.length, NOI.length];
// bấm dừng trong lúc khúc đang lỗi chờ thử lại → không thử lại, không báo
lam(); BAO.length = 0; LOI = new Set([0]); MA = 502; p = gdDoc('t1', NOIDUNG); gdDung(); await ngu(); await p; a.dung = [GOI.length, BAO.length];
// Thử loa lỗi 02 lần → báo, nút về Thử loa
EL['[data-gdgiong]'] = {value: 'hoaimy'}; lam(); BAO.length = 0; LOI = new Set([0, 1]); MA = 502; gdThu(); await ngu(); a.thu = [GOI.length, BAO.length, GD.tin, NOI.length];
// CDA G1: khúc giao diện cắt từ chữ nhiều gạch ngang dài, gạch đứng
a.sach = gdSach('Doanh thu–chi phí — lãi | lỗ |x|y a—b');
const G1 = ('Mục A–B ' + 'chữ '.repeat(3)).repeat(40) + 'x | y — z '.repeat(30);
a.g1 = gdCat(G1);
a.kho = typeof gdTrinhDuyet;
console.log(JSON.stringify(a));
})().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""


@unittest.skipUnless(kn_node.CO_NODE, "không có node")
class KiemGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = kn_node.doc("app.js")
        cls.app = app
        g6, g7, t11 = chu_that(app)
        chu = ("const CHU_G1 = {'6': " + json.dumps(g6, ensure_ascii=False) + ", '7': " + json.dumps(g7, ensure_ascii=False) + "};\n"
               + "const CHU_TC = {'11': " + json.dumps(t11, ensure_ascii=False) + "};\n"
               + "const CHU_GOI_CD = {dungThu: 'Dừng thử'};\n")
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "thu.js"
            p.write_text(NEN + "ICON.loader = '<svg loader/>';\n" + chu + khoi(app) + "\n" + CA, encoding="utf-8")
            r = subprocess.run([kn_node.NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.a = json.loads(r.stdout)
        cls.loi = re.search(r"const CHU_GD = \{[^}]*?loi: '([^']+)'", app).group(1).replace(chr(92) + "u00a0", chr(0xA0))   # chữ nguồn ghi mã thoát \u00a0 như dòng khác

    def test_chu_tam(self):   # R2 cột A (QĐ800 anh duyệt)
        self.assertEqual(self.loi.replace("\u00a0", " "), "Giọng đọc đã chọn chưa phát được. Bấm thử lại sau ít phút.")
        # CDO soát lần 02: không ngắt dòng giữa cụm "phát được", "thử lại", "ít phút" (hộp báo đặt textContent)
        for c in ("phát\u00a0được", "Bấm\u00a0thử\u00a0lại", "sau\u00a0ít\u00a0phút"):   # CDO soát lần 03
            self.assertIn(c, self.loi)

    def test_loi_01_lan_doc_tiep_cung_giong(self):
        m = self.a["mot"]
        self.assertEqual(len(m["goi"]), m["khuc"] + 1)
        self.assertEqual(m["goi"][1], m["goi"][2])   # khúc 02 gửi lại đúng chữ, đúng giọng
        self.assertEqual({g[1] for g in m["goi"]}, {"namminh"})
        self.assertEqual((m["phat"], m["noi"], m["bao"], m["tin"]), (m["khuc"], 0, [], None))

    def test_loi_02_lan_dung_va_bao(self):
        for ten in ("502", "mang", "giai"):
            h = self.a["hai_" + ten]
            self.assertEqual(h["goi"], 3, ten)
            self.assertEqual(h["phat"], ["mp3-0"], ten)
            self.assertEqual(h["noi"], 0, ten)   # không đổi sang giọng trình duyệt
            self.assertEqual(h["bao"], [[self.loi, "loi"]], ten)
            self.assertIsNone(h["tin"], ten)

    def test_khuc_dau_loi(self):
        self.assertEqual(self.a["dau"], {"goi": 2, "phat": 0, "noi": 0, "bao": 1, "tin": None})

    def test_401(self):
        self.assertEqual(self.a["l401"], [1, "01", "hethan", 0, 0])

    def test_dung_giua_chung(self):
        self.assertEqual(self.a["dung"], [1, 0])

    def test_thu_loa(self):
        self.assertEqual(self.a["thu"], [2, 1, None, 0])

    def test_bo_giong_trinh_duyet(self):   # V5: hàm lùi giọng đã bỏ
        self.assertEqual(self.a["kho"], "undefined")
        self.assertNotIn("speechSynthesis.speak", self.app)
        self.assertNotIn("SpeechSynthesisUtterance", self.app)

    def test_g1_sach_nhu_may_chu(self):
        self.assertEqual(self.a["sach"], "Doanh thu, chi phí, lãi, lỗ, x, y a, b")
        self.assertEqual(gd.lam_sach("Doanh thu–chi phí — lãi | lỗ |x|y a—b"), self.a["sach"])
        self.assertGreater(len(self.a["g1"]), 1)
        for k in self.a["g1"]:   # mọi khúc giao diện cắt đều qua kiểm thân của máy chủ (không 400 qua_dai)
            chu, _ = gd.kiem_than(json.dumps({"chu": k}, ensure_ascii=False).encode("utf-8"))
            self.assertLessEqual(len(chu), gd.TOIDA_KYTU)


if __name__ == "__main__":
    unittest.main()
