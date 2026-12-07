"""Bài kiểm 0.11.1 SUA-T1013: chỉ Chủ đổi mức suy nghĩ theo loại việc (QĐ789) + khổ 360 nhãn giữa không tràn hộp.

Căn cứ: QĐ789 (anh 07/12/2026 16:38 "Đồng ý": chỉ Chủ đổi mức suy nghĩ theo loại việc) – CPO SUA-T1013 bổ sung: máy chủ 403
chi_chu với người không phải Chủ, cột chỉ đọc + dòng khóa theo mẫu "Chỉ tài khoản Chủ đổi …" (HC-C10-12 A, chữ TẠM), GET mọi
người đã đăng nhập, F04 giữ. CDO SOAT-0111-CDO-T1013 (QĐ777 bản vẽ A "0 tràn", QĐ678): khổ 360 nhãn giữa hộp xuống 02 dòng.
"""
import json
import unittest

from maychu.hethong.caidat import thongso
from kiemthu.ban0111.test_t1013_mucsuynghi_loaiviec import H, NenMuc
from kiemthu.ban0111 import test_t1013_mucsuynghi_giaodien as g13

KHOA = "Chỉ tài khoản Chủ đổi mức suy nghĩ"


class KiemApiChiChu(NenMuc):
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        self.app, self.api = khoidong.app, api
        self.addCleanup(self.app.dependency_overrides.clear)
        self.c = TestClient(self.app)

    def vao(self, vt):
        self.app.dependency_overrides[self.api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng, "vaitro": vt}

    def test_khong_phai_chu_403(self):   # QĐ789: kiểm vai trước khi đọc thân – thân sai vẫn 403, 0 ghi P01, 0 dòng F04
        for vt in ("nhanvien", "quanly", "", None):
            self.vao(vt)
            for than in (json.dumps({"loai_viec": "dexuat", "muc": "high"}).encode(), b"khong-json"):
                with self.subTest(vt=vt, than=than[:12]):
                    r = self.c.post("/api/mohinh/mucsuynghi", content=than, headers=H)
                    self.assertEqual((r.status_code, r.json()["ma"]), (403, "chi_chu"))
        self.assertIsNone(thongso.doc_mot("mucsuynghi_loaiviec", None, self.dl))
        self.assertEqual(self.f04(), [])

    def test_doc_moi_vai(self):   # GET mọi người đã đăng nhập
        self.vao("chu")
        self.c.post("/api/mohinh/mucsuynghi", json={"loai_viec": "dexuat", "muc": "low"}, headers=H)
        self.vao("nhanvien")
        r = self.c.get("/api/mohinh/mucsuynghi")
        self.assertEqual((r.status_code, r.json()), (200, {"muc": {"dexuat": "low"}}))
        self.assertEqual(len(self.f04()), 1)


@unittest.skipUnless(g13.CO_NODE, "chưa có node")
class KiemGiaoDien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = g13.doc("app.js")
        cls.js = js
        nen = (g13.DUNG.replace("__NHOM__", json.dumps(g13.NHOM, ensure_ascii=False)) + g13.chu_tc(js) + "\nconst TT_THU = [];\n"
               + g13.phan_hd(js) + "\n" + g13.cat(js, "function veHangDuoi() {", "function hdKeo(") + "\n" + g13.khoi_muclv(js) + "\n"
               + "let LA_CHU = false; const laChuTk = () => LA_CHU;\n")
        kich = """
(async () => {
const a = {};
MD = {dexuat: 'goi_claude|opus', baocaosang: 'goi_chatgpt|gpt-x'}; D.mucLv = {dexuat: 'high'};
a.nv = mdlvO('dexuat'); MDLV.mo = 'dexuat'; a.nv_mo = mdlvO('dexuat'); a.nv_codex = mdlvO('baocaosang');
D.md = {}; EL['#ds-mohinh'] = {}; API_TRA = {muc: {dexuat: 'max'}}; await mdlvChon('dexuat', 'max'); a.nv_chon = [API.length, D.mucLv];
LA_CHU = true; a.chu_mo = mdlvO('dexuat'); await mdlvChon('dexuat', 'max'); a.chu_chon = [API.length, D.mucLv];
console.log(JSON.stringify(a)); })().catch(e => { console.error(e && e.stack || e); process.exit(3); });
"""
        cls.a = g13.chay_node(nen + kich)

    def test_khong_phai_chu_chi_doc(self):
        a = self.a
        self.assertIn('data-lvmuc="dexuat" aria-disabled="true" title="' + KHOA + '" aria-label="Mức suy nghĩ: Cao">Cao', a["nv"])   # mức vẫn hiện
        self.assertNotIn("aria-expanded", a["nv"])
        self.assertNotIn("muc-noi", a["nv_mo"])                                     # không mở hộp
        self.assertIn('title="Mô hình này chưa báo các mức suy nghĩ.', a["nv_codex"])   # "Theo hãng" giữ chữ cũ
        self.assertEqual(a["nv_chon"], [0, {"dexuat": "high"}])                      # 0 lời gọi, bảng giữ nguyên

    def test_chu_doi_duoc(self):
        self.assertIn('aria-expanded="true"', self.a["chu_mo"])
        self.assertIn("muc-noi", self.a["chu_mo"])
        self.assertEqual(self.a["chu_chon"], [1, {"dexuat": "max"}])

    def test_dong_khoa_mau_co_san(self):   # mẫu CHU_LVANH.khoa (HC-C10-12 A), 01 chỗ TẠM
        js = self.js
        self.assertIn("const CHU_MDLV_KHOA = '" + KHOA + "';   // TẠM (QĐ648) – QĐ789", js)
        self.assertIn("khoa: 'Chỉ tài khoản Chủ đổi hình linh vật'", js)
        self.assertIn("+ (typeof mdlvChiXem === 'function' && mdlvChiXem() ? '<div class=\"tm-k2 mdlv-khoa\">' + icoMau(ICON.lock, 'var(--phu)', 14)"
                      " + '<span>' + esc(CHU_MDLV_KHOA) + '</span></div>' : '');", js)

    def test_css_360(self):   # CDO SOAT-0111-CDO-T1013: nhãn giữa xuống 02 dòng, 0 tràn (CDO đo trên trình duyệt)
        ix = g13.doc("index.html")
        self.assertIn(".mb .mdlv-o .muc-nhan b{white-space:normal;text-align:center;flex:1;min-width:0}", ix)
        self.assertIn(".muc-nhan b{color:var(--chu);font-weight:600;white-space:nowrap}", ix)   # khổ rộng giữ 01 dòng
        self.assertIn(".mdlv-khoa{margin-top:0;padding:12px 18px;border-top:1px solid var(--ke)}", ix)   # CDO SUA1013 (b): thẳng chữ dòng
        self.assertIn(".mb .mdlv-khoa{padding:14px 16px}", ix)


if __name__ == "__main__":
    unittest.main()
