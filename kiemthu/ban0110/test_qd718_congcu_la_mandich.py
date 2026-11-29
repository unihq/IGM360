"""Bài kiểm 0.11.0 – QĐ718 (anh "Duyệt cột A"; CPO LUOTA-0110-P8-LOI; CDA L-P8-1-CDA): chuông `congcu_la`.

- Tên loại "Chặn công cụ lạ" (F05-12), mức đỏ "Cần xử lý ngay", luôn báo, không tắt được (F05-13), icon `ban` (F05-14).
- Màn đích (F05-15): lượt trong cuộc (`bang_nguon` 'hoithoai') → mở đúng cuộc ở màn 08 (mã `dong_nguon_id`); lượt việc
  nền → tin CHỈ ĐỌC, 0 nút mở. Mã cuộc ra danh sách QUA `loc_quyen`: cuộc của người khác → không lộ mã, không nút.
  Cuộc đã xóa (`trangthai` 'daxoa' hoặc không còn dòng H07) → bấm thì báo nhẹ, không lỗi trang. 0 bảng, 0 cột.
- 0 chữ "TẠM" ở các dòng của F05-12…F05-15 (thongbao.py, app.js)."""
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.kn_node import CO_NODE, NODE, doc
from maychu.dulieu import ketnoi, khoitao
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao

GOC = Path(__file__).resolve().parents[2]


class NenQD718(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.dl = Path(self.tam.name) / "dulieu"
        bien = mock.patch.dict(os.environ, {"IGM360_THUMUC_DULIEU": str(self.dl), "IGM360_LICH": "tat"})
        bien.start()
        self.addCleanup(bien.stop)
        khoitao.tao_het(self.dl)
        thongso.khoi_tao(self.dl)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            cn.executemany("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc) VALUES (?, 'troly', ?, ?, ?,"
                           " '2026-11-29T10:00:00+07:00')",
                           [("HT01", "ND01", "Cuộc của ND01", "dung"), ("HT02", "ND02", "Cuộc của ND02", "dung"),
                            ("HT03", "ND01", "Cuộc đã xóa", "daxoa")])
            cn.commit()
        finally:
            cn.close()
        # 01 tin / công cụ (cùng công cụ thì dòng cũ đóng "lần chặn mới" – PD35)
        for ten, ma, bang, dong in (("Bash", "G1", "hoithoai", "HT01"), ("PowerShell", "G2", "hoithoai", "HT02"),
                                    ("Task", "G3", "hoithoai", "HT03"), ("Shell", "G4", "hoithoai", "HT99"),
                                    ("Agent", "G5", "viecnen", "VN01")):
            thongbao.bao_su_kien("congcu_la", ma, self.dl, nhom=ten, bang=bang, dong_id=dong, lydo_dong="lần chặn mới")

    def tin(self, nguoi):
        ds = [x for x in thongbao.danh_sach(nguoi, self.dl)["ds"] if x["loai"] == "congcu_la"]
        return {re.search(r"công cụ (\S+)", x["chu"]).group(1): x for x in ds}


class KiemMayChu(NenQD718):
    def test_man_dich_theo_nguon(self):
        t = self.tin("ND01")
        self.assertEqual(len(t), 5)
        rut = lambda x: (x["di"], x.get("cuoc"), x.get("cuoc_xoa", False), x["noi"])   # noqa: E731
        self.assertEqual(rut(t["Bash"]), ("08", "HT01", False, "Trò chuyện AI"))     # mở đúng cuộc ở màn 08
        self.assertEqual(rut(t["Agent"]), (None, None, False, None))                 # việc nền: chỉ đọc
        self.assertEqual(rut(t["Task"]), ("08", None, True, "Trò chuyện AI"))       # cuộc đã xóa: bấm báo nhẹ, không mã
        self.assertEqual(rut(t["Shell"]), ("08", None, True, "Trò chuyện AI"))      # không còn dòng H07
        for x in t.values():
            self.assertEqual((x["muc"], x["icon"]), ("do", "ban"))
        self.assertNotIn("VN01", json.dumps(t["Agent"]))

    def test_cuoc_nguoi_khac_khong_lo_ma_qua_loc_quyen(self):
        t = self.tin("ND01")
        self.assertEqual((t["PowerShell"]["di"], t["PowerShell"].get("cuoc")), (None, None))   # không nút
        self.assertNotIn("HT02", json.dumps(t, ensure_ascii=False))                            # không lộ mã
        self.assertEqual(self.tin("ND02")["PowerShell"].get("cuoc"), "HT02")                    # chủ cuộc thấy mã
        self.assertIsNone(self.tin("ND02")["Bash"].get("cuoc"))
        with mock.patch.object(thongbao, "loc_quyen", side_effect=lambda n, ds: ds) as m:    # mã đi QUA loc_quyen
            self.assertEqual(self.tin("ND01")["PowerShell"].get("cuoc"), "HT02")
        m.assert_called_once()
        ds = [{"id": "x"}]
        self.assertIs(thongbao.loc_quyen("chu", ds), ds)                                       # GĐ 1 vẫn trả hết (QĐ141)

    def test_muc_do_luon_bao_khong_tat_duoc(self):
        self.assertEqual(thongbao.LOAI["congcu_la"][:2], ("do", "ban"))
        self.assertEqual(thongso.dat_loai_tat("congcu_la", False, "hethong", self.dl), {"loi": thongso.CHU_LUON_BAO})
        self.assertEqual(thongso.doc_loai_tat(self.dl), set())
        from maychu.web import api
        with mock.patch.object(thongso, "doc_loai_tat", return_value={"congcu_la"}), \
                mock.patch.object(thongso, "cong_tac_bat", return_value=False):
            x = next(k for k in api.loai_thong_bao(p={})["ds"] if k["loai"] == "congcu_la")
            self.assertEqual((x["luon"], x["tat"]), (True, False))
            self.assertTrue(all(not k["tat"] for k in thongbao.danh_sach("ND01", self.dl)["ds"] if k["loai"] == "congcu_la"))

    def test_khong_con_tam_o_f05_12_15(self):
        for tep in ("maychu/hethong/giamsat/thongbao.py", "maychu/web/giaodien/app.js"):
            for so, dong in enumerate((GOC / tep).read_text(encoding="utf-8").split("\n"), 1):
                if "congcu_la" in dong or re.search(r"F05-1[2-5]", dong):
                    self.assertNotIn("TẠM", dong, f"{tep}:{so}")
        js = doc("app.js")
        self.assertIn("congcu_la: 'Chặn công cụ lạ'", js)                     # F05-12 cột A
        i = js.index("const CHU_TBL = {")
        self.assertIn("QĐ718", js[i:js.index("\n", js.index("}};", i))])   # dòng cuối khối tên loại (có congcu_la) ghi QĐ718


def doan_chuong(js: str) -> str:
    """Đoạn chuông như bài ban079 test_y38 (từ `const MAU_TB =` tới trước `function veChuong(`) + định dạng đầu app.js."""
    d = js.split("\n")
    f = lambda p: next(i for i, x in enumerate(d) if x.startswith(p))   # noqa: E731
    return "\n".join(d[f("const esc ="):f("const cau =") + 1] + d[f("const MAU_TB ="):f("function veChuong(")])


@unittest.skipUnless(CO_NODE, "chưa có node")
class KiemGiaoDien(unittest.TestCase):
    def chay(self, sau: str):
        ma = ("const document = {querySelectorAll() { return []; }};\n"
              "const ICON = new Proxy({}, {get: () => '<svg/>'}); const gio = s => s; const homNay = () => '2026-11-29'; const hien = s => s;\n"
              + doan_chuong(doc("app.js")) + "\n" + sau)
        with tempfile.TemporaryDirectory() as tm:
            p = Path(tm) / "qd718.js"
            p.write_text(ma, encoding="utf-8")
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout)

    def test_dong_tin_hoithoai_co_nut_viecnen_khong(self):
        chu = "Đã dừng 01 lượt AI: AI gọi công cụ Bash ngoài danh sách được cấp."
        h = self.chay("const x = {chu: " + json.dumps(chu, ensure_ascii=False) + ", muc: 'do', icon: 'ban', luc: '2026-11-29T10:05:00', moi: true};\n"
                      "console.log(JSON.stringify([dongTb({...x, di: '08', noi: 'Trò chuyện AI', cuoc: 'HT01'}),"
                      " dongTb({...x, di: null, noi: null}), dongTb({...x, di: '08', noi: 'Trò chuyện AI', cuoc_xoa: true})]));")
        self.assertIn('data-di="08"', h[0])
        self.assertIn('data-cuoc="HT01"', h[0])
        self.assertTrue(h[0].startswith("<button"))
        self.assertNotIn("<button", h[1])                     # việc nền: 0 nút mở
        self.assertNotIn("data-di", h[1])
        self.assertNotIn("null", h[1])
        self.assertIn("Bash", h[1])
        self.assertIn("data-cuocxoa", h[2])
        self.assertNotIn("data-cuoc=", h[2])

    def test_bam_mo_dung_cuoc_cuoc_xoa_bao_nhe(self):
        kq = self.chay(
            "const S = {trang: '03'}, GOI = [], BAO = [];\n"
            "const bao = (t, l) => BAO.push([t, l]), moHt = async m => GOI.push('moHt:' + m), napTroChuyen = async () => GOI.push('nap08');\n"
            "const api = async d => { GOI.push('api:' + d); if (d !== '/trochuyen/HT01') { const e = new Error('Không có cuộc trò chuyện này'); e.status = 404; throw e; } return {}; };\n"
            "(async () => { const ra = [];\n"
            "  await moCuocTb('HT01'); ra.push([S.trang, GOI.splice(0), BAO.splice(0)]); S.trang = '03';\n"
            "  await moCuocTb('HT03'); ra.push([S.trang, GOI.splice(0), BAO.splice(0)]);\n"
            "  await moCuocTb(undefined); ra.push([S.trang, GOI.splice(0), BAO.splice(0)]);\n"
            "  console.log(JSON.stringify(ra)); })();")
        self.assertEqual(kq[0][:2], ["08", ["api:/trochuyen/HT01", "nap08", "moHt:HT01"]])
        self.assertEqual(kq[0][2], [])
        self.assertEqual(kq[1][:2], ["03", ["api:/trochuyen/HT03"]])     # cuộc đã xóa: giữ màn, không mở
        self.assertEqual([x[1] for x in kq[1][2]], ["thongtin"])          # báo nhẹ (hộp báo thông tin), không lỗi trang
        self.assertEqual(kq[2][:2], ["03", []])
        self.assertEqual([x[1] for x in kq[2][2]], ["thongtin"])

    def test_nhanh_bam_dat_truoc_nhanh_chung(self):
        d = doc("app.js").split("\n")
        i = next(k for k, x in enumerate(d) if x.startswith("  else if (d.di === '08' && ('cuoc' in d || 'cuocxoa' in d))"))
        a = next(k for k, x in enumerate(d) if x.startswith("  else if (d.di && D.anToan"))
        c = next(k for k, x in enumerate(d) if x.startswith("  else if (d.di) {"))
        self.assertLess(a, i)                                  # chế độ an toàn vẫn chặn trước (QĐ218 dòng 37)
        self.assertLess(i, c)
        self.assertIn("await moCuocTb(d.cuoc)", d[i])


if __name__ == "__main__":
    unittest.main()
