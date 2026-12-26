"""T1210-03 (QĐ1106): gửi tin chỉ có tệp, không gõ chữ. Tin lưu chữ trống, tên cuộc mới và câu chờ lấy tên tệp đầu tiên, AI nhận câu dặn đọc tệp
rồi hỏi 01 câu kèm nút chọn nhanh; có gõ chữ thì giữ như cũ. AI giả, tệp giả, máy chủ thật trong bài."""
import unittest
from unittest import mock

from kiemthu.ban0110 import kn_node
from kiemthu.ban0110.test_pd58_giaodien import chay
from kiemthu.ban0110.test_pd62_t804_hangcho import HDR, NenT804
from kiemthu.ban087.test_n0_luot import TL
from maychu.hethong.mohinh import chiase, congai, hangcho, loidan


class KiemMayChu(NenT804):
    def setUp(self):
        super().setUp()
        self.nhan = []   # (câu gửi AI, câu chọn kỹ năng, có tệp)
        goi = congai.goi.side_effect

        def ghi(cau, **k):
            self.nhan.append((cau, k.get("cau_kn"), k.get("tep")))
            return goi(cau, **k)
        congai.goi.side_effect = ghi

    def tep(self, ten, chu=b"ngay,so\n2026-12-14,5\n"):
        r = self.api().post("/api/trochuyen/tep", content=chu, headers={**HDR, "x-ten-tep": ten})
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["ma_tep"]

    def gui(self, noidung, tep=(), ht=None):
        return self.api().post("/api/trochuyen", json={"noidung": noidung, "tep": list(tep), "hoithoai_id": ht}, headers=HDR)

    def test_cuoc_moi_chi_co_tep(self):
        r = self.gui("  ", [self.tep("So_Thu.csv"), self.tep("Kho_Thu.csv", b"ma,ton\nA1,3\n")])
        self.assertEqual(r.status_code, 200, r.text)
        kq = r.json()
        self.assertEqual((kq["hoi"]["noidung"], [t["ten"] for t in kq["hoi"]["tep"]]), ("", ["So_Thu.csv", "Kho_Thu.csv"]))
        cau, kn, tep = self.nhan[0]
        self.assertEqual((cau, kn), (loidan.CHU_DAN_TEP, ""), "chọn kỹ năng theo chữ người dùng gõ, không theo câu dặn")
        self.assertIn("2026-12-14,5", tep["chen"])
        xem = self.api().get("/api/trochuyen/" + kq["hoithoai_id"], headers=HDR).json()
        self.assertEqual((xem["tieude"], xem["tinnhan"][0]["noidung"]), ("So_Thu.csv", ""))
        self.assertNotIn(loidan.CHU_DAN_TEP, str(xem), "câu dặn không hiện trên màn")
        self.gui("Tính tổng", ht=kq["hoithoai_id"])   # lượt sau: AI vẫn biết lượt trước gửi tệp nào, không nhận lại câu dặn
        self.assertIn("(Chỉ gửi tệp: So_Thu.csv, Kho_Thu.csv)", self.nhan[1][0])
        self.assertNotIn(loidan.CHU_DAN_TEP, self.nhan[1][0])
        self.assertEqual(self.nhan[1][1], "Tính tổng")

    def test_co_go_chu_thi_nhu_cu(self):
        kq = self.gui("Tính tổng cột số", [self.tep("So_Thu.csv")]).json()
        self.assertEqual((self.nhan[0][0], self.nhan[0][1], kq["hoi"]["noidung"]), ("Tính tổng cột số",) * 3)
        self.assertEqual(self.api().get("/api/trochuyen/" + kq["hoithoai_id"], headers=HDR).json()["tieude"], "Tính tổng cột số")

    def test_trang_chia_se(self):
        """Link chia sẻ công khai của cuộc có tin chỉ có tệp: mở được, đủ câu trả lời của AI, không ô trống, không lộ tên tệp trong tin."""
        ht = self.gui("", [self.tep("So_Thu.csv")]).json()["hoithoai_id"]
        self.cho_het(ht)
        self.api().post("/api/trochuyen", json={"noidung": "Tính tổng", "hoithoai_id": ht}, headers=HDR)
        self.cho_het(ht)
        with mock.patch.object(chiase, "_duongdan", return_value="/s/x"):
            tin = chiase.trang({"id": "x", "hoithoai_id": ht, "nhan": "Cuộc thử", "moc_tin_id": self.tin()[-1][0]})
        self.assertEqual((tin.count(TL["chu"]), tin.count('class="tin hoi"'), tin.count("So_Thu.csv")), (2, 1, 0))
        self.assertNotRegex(tin, r'<div class="tin[^>]*>\s*(<div>\s*</div>)?\s*</div>')

    def test_khong_chu_khong_tep_thi_tu_choi(self):
        self.assertEqual((self.gui(" ").status_code, self.nhan), (400, []))

    def test_cau_dan(self):
        """Đủ 03 ý: nói ngắn tệp có gì, hỏi 01 câu, kèm khối nút chọn nhanh sẵn có."""
        for x in ("tóm tắt ngắn trong tệp có gì", "đúng 01 câu hỏi", "khối nút chọn nhanh 02–04 lựa chọn"):
            self.assertIn(x, loidan.CHU_DAN_TEP)
        self.assertIn("IGM360_CHONNHANH", loidan.CHU_DAN_CHONNHANH)

    def test_cau_cho_chi_co_tep(self):
        ht, _ = self.bat_dau()
        r = self.cho(ht, "", tep_ids=[self.tep("So_Thu.csv"), self.tep("Kho_Thu.csv", b"ma,ton\nA1,3\n")])
        self.assertEqual(r.status_code, 200, r.text)
        self.cho(ht, "Câu hai")
        ds = hangcho.ds(ht)
        self.assertEqual([(x["noidung_rut"], x.get("tep_ten"), x["tep_so"]) for x in ds], [("", "So_Thu.csv", 2), ("Câu hai", None, 0)])
        self.assertEqual(self.cho(ht, "").json()["ma"], "noidung_rong")
        self.mo.set()
        self.cho_het(ht)
        self.assertEqual(self.hoi_h08(ht), [self.cau_dau, "", "Câu hai"])
        self.assertTrue(self.nhan[1][0].endswith(loidan.CHU_DAN_TEP))


@unittest.skipUnless(kn_node.CO_NODE, "máy không có node")
class KiemTrang(unittest.TestCase):
    def test_hang_duoi_tin(self):
        """Chữ trống: chỉ còn giờ gửi; có chữ: đủ nút như cũ."""
        kq = chay("const gui = '2026-12-14T09:30:00+07:00'; console.log(JSON.stringify(['', 'Chào'].map(s => { const h = ttHang({id: 't1', luc: gui, noidung: s});"
                  " return [h.includes('tt-gio'), ['tua', 'trich', 'chep'].filter(k => h.includes('data-' + k + '-tin'))]; })));")
        self.assertEqual(kq, [[True, []], [True, ["tua", "trich", "chep"]]])

    def test_thanh_moc(self):
        """Mốc của tin chỉ có tệp ghi tên tệp đầu tiên."""
        kq = chay("const e = co => ({classList: {contains: () => false}, querySelector: q => co[q] ? {innerText: co[q]} : null});"
                  "console.log(JSON.stringify([ttMocTen(e({'.tk-tin b': 'So_Thu.csv'})), ttMocTen(e({'.tn-noi': 'Tính tổng', '.tk-tin b': 'So_Thu.csv'}))]));")
        self.assertEqual(kq, ["So_Thu.csv", "Tính tổng"])


if __name__ == "__main__":
    unittest.main()
