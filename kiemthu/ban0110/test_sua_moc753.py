"""Bài kiểm 0.11.0 P16 SUA-MOC-753 – khe bong bóng tin ↔ thanh mốc câu hỏi ở máy tính (QĐ753, anh "Chọn A" 05/12/2026 06:25,
ảnh 419: bong bóng cách vạch mốc 19 px theo ảnh duyệt TC_moc / TC_thaotac, không đè; thay khe 03 px / hộp mốc đè 01 px của T7-07).
Số khe từng khổ CDO đo trên bản vẽ duyệt VE-0110 (tc0110.js, trạng thái thaotac; khớp ảnh TC_thaotac_1440 = 19, TC_thaotac_1024 = 16):
mép phải bong bóng → vạch đang xem 1440 = 19, 1280 = 16, 1024 = 16; → vạch xám 27 / 24 / 24; → hộp mốc 15 / 12 / 12; lệch ≤ 1 px.

Cách đo như ảnh 419: từ mép phải bong bóng (= mép phải nội dung vùng tin) tới mép trái vạch mốc thấy được dài nhất (vạch câu đang
xem 20 px, canh phải trong hộp mốc đệm 04 px). Đo máy thử 8363 (26f2493): 1440 không thanh cuộn 03 px; 1280 / 1024 có thanh cuộn
12 px thì 15 px – vì hộp mốc đặt theo mép ngoài vùng tin, không trừ thanh cuộn. Bài dựng lại hình học từ CSS thật (index.html)
+ hàm đặt vạch thật (app.js, khối THAOTAC) ở 03 khổ, có / không thanh cuộn.
"""
import json
import re
import unittest

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_giaodien import chay, luat

# vùng tin (.tc-than) đo máy thử 8363 (CTO 05/12/2026): [mép trái, mép phải] – rộng 914 / 754 / 498
KHO = {1440: (517, 1431), 1280: (517, 1271), 1024: (517, 1015)}
CUON = (0, 12)          # thanh cuộn vùng tin: 0 (ít tin) / 12 px (đo 1280, 1024)
# QĐ753 + bảng CDO: khe tới vạch đang xem / vạch xám / hộp mốc
KHE = {1440: (19, 27, 15), 1280: (16, 24, 12), 1024: (16, 24, 12)}


def px(chuoi, ten):
    m = re.search(r"(?:^|;)" + ten + r":(\d+)px", chuoi)
    if not m:
        raise AssertionError("thiếu " + ten + " trong " + chuoi)
    return int(m.group(1))


def dat_vach(giua_phai, than_phai, cuon):
    """Hàm đặt vạch thật của app.js → giá trị style.right (px) của hộp mốc."""
    return chay("console.log(JSON.stringify(ttMocPhai(" + json.dumps(giua_phai) + ", " + json.dumps(than_phai)
                + ", " + json.dumps(cuon) + ")));")


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemSuaMoc753(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        html = kn_node.doc("index.html")
        co = luat(html, "#app:not(.mb) #p08 .tc-than.co-moc")
        assert len(co) == 1, co
        m = re.fullmatch(r"padding-right:max\((\d+)px,calc\(\(100% - (\d+)px\)/2 \+ (\d+)px\)\)", co[0])
        assert m, co[0]
        cls.dem = tuple(int(x) for x in m.groups())     # (tối thiểu, cột tin tối đa, cộng thêm)
        moc = luat(html, ".tt-moc")
        assert len(moc) == 1, moc
        cls.rong_hop = px(moc[0], "width")
        cls.dem_hop = int(re.search(r"padding:\d+px (\d+)px", moc[0]).group(1))
        cls.vach_dai = px(luat(html, ".tt-moc i.on")[0], "width")
        cls.vach_ngan = px(luat(html, ".tt-moc i")[0], "width")
        cls.phai = {(k, c): dat_vach(t[1], t[1], c) for k, t in KHO.items() for c in CUON}

    def hinh(self, kho, cuon):
        trai, than_phai = KHO[kho]
        toi_thieu, cot, them = self.dem
        dem_phai = max(toi_thieu, (than_phai - trai - cot) / 2 + them)      # % đệm tính theo bề rộng khối chứa = bề rộng vùng tin
        hop_phai = than_phai - self.phai[(kho, cuon)]
        return {"bong_phai": than_phai - cuon - dem_phai, "hop_trai": hop_phai - self.rong_hop, "hop_phai": hop_phai,
                "vach_trai": hop_phai - self.dem_hop - self.vach_dai, "xam_trai": hop_phai - self.dem_hop - self.vach_ngan,
                "mep_cuon": than_phai - cuon}

    def test_moc753_khe_ba_kho(self):
        """1440 / 1280 / 1024, có và không thanh cuộn: khe tới vạch đang xem 19 / 16 / 16, vạch xám 27 / 24 / 24, hộp 15 / 12 / 12 (lệch ≤ 1)."""
        for kho in KHO:
            for cuon in CUON:
                with self.subTest(kho=kho, cuon=cuon):
                    h = self.hinh(kho, cuon)
                    do = (h["vach_trai"] - h["bong_phai"], h["xam_trai"] - h["bong_phai"], h["hop_trai"] - h["bong_phai"])
                    for a, b in zip(do, KHE[kho]):
                        self.assertLessEqual(abs(a - b), 1, (do, KHE[kho], h))

    def test_moc753_khong_de(self):
        """0 đè: hộp mốc (cả vùng rê chuột) nằm trọn bên phải bong bóng, không lấn thanh cuộn."""
        for kho in KHO:
            for cuon in CUON:
                with self.subTest(kho=kho, cuon=cuon):
                    h = self.hinh(kho, cuon)
                    self.assertGreater(h["hop_trai"], h["bong_phai"], h)
                    self.assertLessEqual(h["hop_phai"], h["mep_cuon"], h)

    def test_moc753_mep_trong_vien(self):
        """Hộp mốc là khối tuyệt đối trong .tc-giua (viền 01 px): right tính từ mép TRONG viền khung giữa và mép trong thanh cuộn.
        Đo máy thử 1292438 khi còn lấy mép ngoài: khe 18 / 15 / 15 – thiếu đúng 01 px viền ở cả 03 khổ."""
        js = kn_node.doc("app.js")
        self.assertIn("v.style.right = ttMocPhai(giua.getBoundingClientRect().left + giua.clientLeft + giua.clientWidth, "
                      "than.getBoundingClientRect().right, than.offsetWidth - than.clientWidth) + 'px';", js)
        self.assertNotIn("Math.round(giua.getBoundingClientRect().right - than.getBoundingClientRect().right + 24)", js)

    def test_moc753_chi_may_tinh(self):
        """Điện thoại không đổi: lề chỉ áp #app:not(.mb); điện thoại vùng tin giữ đệm 14."""
        html = kn_node.doc("index.html")
        self.assertNotIn(".mb #p08 .tc-than.co-moc", html)
        self.assertEqual(luat(html, ".mb .tc-than"), ["padding:14px"])
