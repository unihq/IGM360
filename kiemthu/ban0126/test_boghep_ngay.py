"""0.12.6 BOGHEP-A – ô ngày màn 06 (Bỏ ghép; mở rộng: Sửa "Thay đổi từ ngày", Giá vốn tạm tính): ngày phải sau ngày hiệu lực.

Căn cứ: quy tắc máy chủ `bomachung.bo_ghep` (ngày thôi ghép > ngày hiệu lực, khác thì 422 `tu_ngay_sai`; phiếu tác động 25
mục 9.1); màn 06 T126-02 (QĐ863, QĐ864). Lỗi cũ: ghép hôm nay rồi mở Bỏ ghép → ô ngày điền sẵn hôm nay → lưu bị từ chối.
Giao diện: ô ngày có min = ngày hiệu lực + 01 ngày, điền sẵn max(hôm nay, ngày hiệu lực + 01 ngày). Máy chủ không đổi.
"""
import json
import unittest

from kiemthu.ban0126.test_t12601_bomachung import NenBMC, U
from kiemthu.ban0126.test_t12602_giaodien import APP, BMC, _node
from maychu.dulieu import muigio


def _ham(ten: str) -> str:
    i = BMC.index("function " + ten + "(")
    return BMC[i:BMC.index("\n", BMC.index("bmcChan(", i))] + "\n"


def mo_hop(hn: str, tu: str) -> dict:
    """Chạy `bmcMoBoGhep` thật của app.js (giả lập bmcHop, hàm chữ), trả {value, min} của ô ngày."""
    dong = [x for x in BMC.split("\n") if x.startswith("const bmcNgaySau = ")]
    ma = ("const BMC = {ds: [{id: 'g1', barcode: '8934567890123', hieuluc_tu: " + json.dumps(tu) + "}]};\n"
          "const homNay = () => " + json.dumps(hn) + "; const bmcHomNay = () => homNay();\n"
          "const CHU_BMC = {boGhepTieu: 'Bỏ ghép {ma}', ghiGhep: 'x', boGhepTu: 'Thôi ghép từ ngày', boGhep: 'Bỏ ghép'};\n"
          "const esc = s => String(s), bmcNb = s => s, bmcChu = (s, o) => s.replace('{ma}', o.ma), bmcI = () => '', bmcChan = () => '';\n"
          "let than = ''; const bmcHop = (a, b, c, d) => { than = d; };\n"
          + "\n".join(dong) + "\n" + _ham("bmcMoBoGhep")
          + "bmcMoBoGhep('g1');\nconst o = than.match(/<input[^>]*data-o=\"den_ngay\"[^>]*>/)[0];\n"
          "console.log(JSON.stringify({value: (o.match(/value=\"([^\"]*)\"/) || [])[1], min: (o.match(/min=\"([^\"]*)\"/) || [])[1]}));")
    return json.loads(_node(ma))


class KiemHopBoGhep(unittest.TestCase):
    def test_ghep_hom_nay_thi_dien_ngay_mai(self):
        self.assertEqual(mo_hop("2026-12-14", "2026-12-14"), {"value": "2026-12-15", "min": "2026-12-15"})

    def test_ghep_tu_truoc_thi_dien_hom_nay(self):
        self.assertEqual(mo_hop("2026-12-14", "2026-01-01"), {"value": "2026-12-14", "min": "2026-01-02"})

    def test_ghep_tu_ngay_sau_thi_dien_ngay_hieu_luc_cong_01(self):
        self.assertEqual(mo_hop("2026-12-14", "2026-12-20"), {"value": "2026-12-21", "min": "2026-12-21"})

    def test_qua_thang_nam(self):
        self.assertEqual(mo_hop("2026-12-31", "2026-12-31")["value"], "2027-01-01")
        self.assertEqual(mo_hop("2028-02-28", "2028-02-28")["value"], "2028-02-29")   # năm nhuận


class KiemMayChuBoGhep(NenBMC):
    """Hợp đồng 02 đầu: dòng ghép trả `hieuluc_tu` cho giao diện; ngày giao diện điền sẵn thì máy chủ nhận."""

    def test_ghep_hom_nay_bo_ghep_ngay_mai_luu_duoc(self):
        hn = muigio.hom_nay()
        a = self.sku()
        g = self.post("/barcode", {"sku_id": a["id"], "barcode": "8934567890123", "hieuluc_tu": hn})
        dong = next(x for x in self.c.get(U + "/barcode").json()["ds"] if x["id"] == g["id"])
        self.assertEqual(dong["hieuluc_tu"], hn)
        self.loi(f"/barcode/{g['id']}/boghep", {"den_ngay": hn}, 422, "tu_ngay_sai")   # ngày cũ hộp điền sẵn → bị từ chối
        mai = mo_hop(hn, dong["hieuluc_tu"])["value"]
        self.assertEqual(self.post(f"/barcode/{g['id']}/boghep", {"den_ngay": mai})["kq"], "da_bo")


def mo_sua(hn: str, tu: str) -> dict:
    """Chạy `bmcMoSua` thật (giả lập ô, hộp), trả {value, min} của ô "Thay đổi từ ngày"."""
    i = BMC.index("async function bmcMoSua(")
    ham = BMC[i:BMC.index("function bmcThayDoi(", i)]
    dong = [x for x in BMC.split("\n") if x.startswith("const bmcNgaySau = ")]
    ma = ("const BMC = {dm: 'sku', ds: [{id: 's1', ma: '00001', phienban: 1, hieuluc_tu: " + json.dumps(tu) + "}]};\n"
          "const BMC_O = {sku: [['ten', 'Tên', 'chu']]}; const bmcO = async () => '<x>';\n"
          "const homNay = () => " + json.dumps(hn) + "; const bmcHomNay = () => homNay();\n"
          "const CHU_BMC = {apDung: '', kieu1: '', kieu1p: '', kieu2: '', kieu2p: '', suaTieu: '', luu: ''};\n"
          "const esc = s => String(s), bmcNb = s => s, bmcChu = s => s, bmcI = () => '', bmcChan = () => '', bmcTen = s => s,"
          " bmcLuoi = a => a.join(''), hai = n => String(n).padStart(2, '0'), bmcDinhMuc = () => {}, bmcDoiSua = () => {};\n"
          "const $ = () => ({}); let than = ''; const bmcHop = (a, b, c, d) => { than = d; };\n"
          + "\n".join(dong) + "\n" + ham
          + "bmcMoSua('s1').then(() => { const o = than.match(/<input[^>]*data-o=\"tu_ngay\"[^>]*>/)[0];\n"
          "console.log(JSON.stringify({value: (o.match(/value=\"([^\"]*)\"/) || [])[1], min: (o.match(/min=\"([^\"]*)\"/) || [])[1]})); });")
    return json.loads(_node(ma))


def chon_gia_von(hn: str, ds: list, sku: str, gt: str) -> dict:
    """Chạy `bmcGvNgay` thật: hộp thêm Giá vốn tạm tính, chọn SKU `sku`, ô ngày đang `gt` → {value, min}."""
    i = BMC.index("function bmcGvNgay(")
    ham = BMC[i:BMC.index("\n", i)] + "\n"
    dong = [x for x in BMC.split("\n") if x.startswith(("const bmcNgaySau = ", "const bmcGvMin = "))]
    ma = ("const BMC = {ds: " + json.dumps(ds) + "};\nconst homNay = () => " + json.dumps(hn) + "; const bmcHomNay = () => homNay();\n"
          "const o = {value: " + json.dumps(gt) + ", min: '', removeAttribute(k) { this[k] = ''; }}, s = {value: " + json.dumps(sku) + "};\n"
          "const $ = q => q.includes('sku_id') ? s : o;\n" + "\n".join(dong) + "\n" + ham
          + "bmcGvNgay();\nconsole.log(JSON.stringify({value: o.value, min: o.min}));")
    return json.loads(_node(ma))


class KiemHopSuaTuNgay(unittest.TestCase):   # (a) bomachung.sua: tu_ngay > hiệu lực bản đang sửa
    def test_ban_tu_hom_nay_thi_dien_ngay_mai(self):
        self.assertEqual(mo_sua("2026-12-14", "2026-12-14"), {"value": "2026-12-15", "min": "2026-12-15"})

    def test_ban_tu_truoc_thi_dien_hom_nay(self):
        self.assertEqual(mo_sua("2026-12-14", "2026-03-01"), {"value": "2026-12-14", "min": "2026-03-02"})


class KiemHopGiaVon(unittest.TestCase):   # (b) bomachung.them_giavon: hiệu lực > giá đang dùng của SKU đó
    DS = [{"sku_id": "a", "hieuluc_tu": "2026-12-01", "hieuluc_den": "2026-12-14"},
          {"sku_id": "a", "hieuluc_tu": "2026-12-14", "hieuluc_den": None},
          {"sku_id": "b", "hieuluc_tu": "2026-05-01", "hieuluc_den": None}]

    def test_sku_co_gia_tu_hom_nay_thi_dien_ngay_mai(self):
        self.assertEqual(chon_gia_von("2026-12-14", self.DS, "a", "2026-12-14"), {"value": "2026-12-15", "min": "2026-12-15"})

    def test_sku_co_gia_tu_truoc_giu_hom_nay(self):
        self.assertEqual(chon_gia_von("2026-12-14", self.DS, "b", "2026-12-14"), {"value": "2026-12-14", "min": "2026-05-02"})

    def test_sku_chua_co_gia_khong_chan(self):
        self.assertEqual(chon_gia_von("2026-12-14", self.DS, "c", "2026-12-14"), {"value": "2026-12-14", "min": ""})

    def test_doi_sku_thi_tinh_lai(self):
        js = BMC[BMC.index("async function bmcMoThem("):BMC.index("async function bmcMoSua(")]
        self.assertIn("if (dm === 'giavon_tam') { const s = $('#bmc-lop [data-o=\"sku_id\"]'); if (s) s.addEventListener('change', bmcGvNgay); }", js)


class KiemMayChuNgayMoRong(NenBMC):
    """Đường thật: ngày cũ hộp điền sẵn → 422 tu_ngay_sai; ngày hộp mới điền → máy chủ nhận."""

    def test_sua_thay_doi_tu_ngay(self):
        hn = muigio.hom_nay()
        a = self.post("/sku", {"ten": "Nho xanh", "loai": "hang", "hieuluc_tu": hn})
        dong = next(x for x in self.c.get(U + "/sku").json()["ds"] if x["id"] == a["id"])
        b = {"kieu": "tungay", "thaydoi": {"donvi": "kg"}, "phienban": 1}
        self.loi(f"/sku/{a['id']}/sua", {**b, "tu_ngay": hn}, 422, "tu_ngay_sai")
        self.post(f"/sku/{a['id']}/sua", {**b, "tu_ngay": mo_sua(hn, dong["hieuluc_tu"])["value"]})

    def test_gia_von_moi_cung_ngay(self):
        hn = muigio.hom_nay()
        a = self.sku()
        self.post("/giavon_tam", {"sku_id": a["id"], "gia_chiec": 10000, "tien_ma": "VND", "hieuluc_tu": hn})
        ds = self.c.get(U + "/giavon_tam").json()["ds"]
        self.loi("/giavon_tam", {"sku_id": a["id"], "gia_chiec": 12000, "tien_ma": "VND", "hieuluc_tu": hn}, 422, "tu_ngay_sai")
        ngay = chon_gia_von(hn, ds, a["id"], hn)["value"]
        self.post("/giavon_tam", {"sku_id": a["id"], "gia_chiec": 12000, "tien_ma": "VND", "hieuluc_tu": ngay})


def dong_ho_that(ms: int, tu: str, mui: str = "Asia/Ho_Chi_Minh", hom_nay_js: str = "") -> dict:
    """Hộp Bỏ ghép + hộp Giá vốn với `theoMui`, `homNay` THẬT của app.js; chỉ giả lập đồng hồ `Date.now() = ms`.

    `hom_nay_js` thay hàm homNay (để chứng minh bài bắt được cách lấy ngày UTC – chỉ dùng khi kiểm bài đỏ).
    """
    dau = [x for x in APP.split("\n") if x.startswith(("let MUI = ", "const theoMui = ", "const homNay = "))]
    assert len(dau) == 3, dau
    if hom_nay_js:
        dau = [hom_nay_js if x.startswith("const homNay = ") else x for x in dau]
    bmc = [x for x in BMC.split("\n") if x.startswith(("const bmcHomNay = ", "const bmcNgaySau = ", "const bmcGvMin = "))]
    i = BMC.index("function bmcGvNgay(")
    ma = ("Date.now = () => " + str(ms) + ";\n" + "\n".join(dau) + "\nMUI = " + json.dumps(mui) + ";\n" + "\n".join(bmc) + "\n"
          "const BMC = {ds: [{id: 'g1', barcode: '8934567890123', sku_id: 'a', hieuluc_tu: " + json.dumps(tu) + ", hieuluc_den: null}]};\n"
          "const CHU_BMC = {boGhepTieu: 'Bỏ ghép {ma}', ghiGhep: 'x', boGhepTu: 'Thôi ghép từ ngày', boGhep: 'Bỏ ghép'};\n"
          "const esc = s => String(s), bmcNb = s => s, bmcChu = (s, o) => s.replace('{ma}', o.ma), bmcI = () => '', bmcChan = () => '';\n"
          "let than = ''; const bmcHop = (a, b, c, d) => { than = d; };\n" + _ham("bmcMoBoGhep")
          + "const o = {value: '', min: '', removeAttribute(k) { this[k] = ''; }}, s = {value: 'a'};\n"
          "const $ = q => q.includes('sku_id') ? s : o;\n" + BMC[i:BMC.index("\n", i)] + "\n"
          "bmcMoBoGhep('g1'); bmcGvNgay();\n"
          "console.log(JSON.stringify({hom_nay: homNay(), bo_ghep: than.match(/value=\"([^\"]*)\"/)[1], gia_von: o.value}));")
    return json.loads(_node(ma))


class KiemDongHoThat(unittest.TestCase):
    """CPO (14/12/2026): "hôm nay" theo múi đã chọn (QĐ636), không theo ngày UTC – 00:00–07:00 giờ VN ngày UTC còn là hôm trước."""
    VN_0100 = 1797184800000   # 14/12/2026 01:00 giờ VN = 13/12/2026 18:00 UTC

    def test_moc_dong_ho(self):
        import datetime
        self.assertEqual(datetime.datetime.fromtimestamp(self.VN_0100 / 1000, datetime.timezone(datetime.timedelta(hours=7))).isoformat(),
                         "2026-12-14T01:00:00+07:00")

    def test_01_gio_sang_vn_dien_hom_nay_vn(self):
        self.assertEqual(dong_ho_that(self.VN_0100, "2026-12-01"), {"hom_nay": "2026-12-14", "bo_ghep": "2026-12-14", "gia_von": "2026-12-14"})

    def test_01_gio_sang_vn_hieu_luc_hom_nay_dien_mai(self):
        self.assertEqual(dong_ho_that(self.VN_0100, "2026-12-14"), {"hom_nay": "2026-12-14", "bo_ghep": "2026-12-15", "gia_von": "2026-12-15"})

    def test_mui_tokyo(self):   # 14/12 03:00 Tokyo, cùng mốc
        self.assertEqual(dong_ho_that(self.VN_0100, "2026-12-01", "Asia/Tokyo")["bo_ghep"], "2026-12-14")


class KiemCumGhiGhep(unittest.TestCase):
    """CPO (14/12/2026), CDO đo khổ 375: câu ghiGhep xuống dòng "số đã | nạp" – giữ liền "đã nạp" (Quychuan dòng 121; chữ không đổi)."""

    def test_da_nap_khong_tach(self):
        import re
        goc = re.search(r"^\s*ghiGhep: '([^']*)'", BMC, re.M).group(1)
        self.assertIn("số đã nạp giữ nguyên", goc)   # chữ đã duyệt (QĐ876) giữ nguyên trong mã
        dong = [x for x in BMC.split("\n") if x.startswith(("const BMC_CUM = ", "const bmcGiuCum = "))]
        kq = json.loads(_node("\n".join(dong) + "\nconsole.log(JSON.stringify(bmcGiuCum(" + json.dumps(goc) + ")));"))
        self.assertIn("đã\u00a0nạp", kq)
        self.assertEqual(kq.replace("\u00a0", " "), goc)   # chỉ đổi dấu cách, không đổi chữ


if __name__ == "__main__":
    unittest.main()
