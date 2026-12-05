"""Bài kiểm 0.11.0 P21 – T4-03 [DL] (PD104, PD105; QĐ711 (1); D7, D10, D12; CDA phiếu 18 mục 16.1 (1)–(5); CPO D12-CHOT;
QA C38 (7), (12)).

- PD104: sau tin AI (đã cắt khối) 01 tin 'hethong' `phu` {loai 'de_xuat_kynang', ma_dx, ma, kieu_dx, ten, so_loi, canh_bao,
  bao?, so_khoi?}, `noidung` ""; `_tra_loi` trả thêm `tin_them`; trạng thái thẻ tính khi đọc (`xem`): chờ · đã lưu bản N · đã
  từ chối · hết hạn (D7 – kết quả là tin ghi THÊM, 0 `UPDATE tinnhan`); tin báo không vào lịch sử gửi AI (CDA 16.1 (4)).
- PD105: cảnh báo thân (đường tệp, tệp chạy được, địa chỉ web) + nguồn (tệp đính kèm, công cụ tra web – Claude `tool_use`
  kể cả lượt không người nghe, Codex exec `web_search`, app-server `webSearch`); `phu` chỉ mã loại + số đếm.
- N-D12-1: tin chờ duyệt tìm theo khóa `loai` – tin đề xuất có chữ "xin_duyet" không che tin chờ duyệt thật.
- N-D12-2 (a): giao diện TẠM không vẽ hộp lỗi rỗng cho 02 loại tin P21 (T4-08 thay bằng thẻ).
CLI giả, 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import json
import re
import subprocess
import time
import unittest
from pathlib import Path
from unittest import mock

from kiemthu.ban0110.khung_p13 import TRA, NenP13
from kiemthu.ban0110.khung_p7 import tep_kynang
from kiemthu.ban0110.kn_node import CO_NODE, doc
from kiemthu.ban0110.test_p13_giaodien import chay as chay_js, js
from kiemthu.ban0110.test_p3_xungho_loidan import NenGoi
from kiemthu.ban0110.test_p6_thumuc_luot import bo_bien_dangnhap
from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, kynang, lichsu, loidan, trochuyen
from maychu.hethong.mohinh import danhmuc_mohinh as dm

GOC = Path(__file__).resolve().parents[2]
DAU = "Bước riêng-thân-zq7"


def khoi(than=None, **kw):
    return "````igm360-kynang\n" + tep_kynang(**{"ma": "soan-thu", "ten": "Soạn thử", **kw},
                                             than=than or f"# Soạn thử\n\n{DAU}.\n") + "````"


class NenTin(NenP13):
    def setUp(self):
        super().setUp()
        self.nguon_claude()
        dm.danh_sach()

    def chay(self, tra: dict, cau="Tạo giúp kỹ năng", ht=None, tep=None):
        with self.cli_gia(claude=lambda *a, **k: {**TRA, **tra}):
            return trochuyen.gui(ht, self.ng, cau, self.dl, tep=tep)

    def h08(self, ht, cot="vai, noidung, phu_json, tra_loi_cho, id"):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            return cn.execute(f"SELECT {cot} FROM tinnhan WHERE hoithoai_id = ? ORDER BY rowid", (ht,)).fetchall()
        finally:
            cn.close()

    def tin_dxk(self, ht) -> dict:
        return next(json.loads(r[2]) for r in self.h08(ht) if r[0] == "hethong")

    def ghi_ket(self, ht, ma_dx, ket, phienban=None):
        cn = ketnoi.mo("Bot", self.dl)
        try:
            trochuyen._ghi_tin(cn, ht, "hethong", "", trangthai="xong", phu={
                "loai": trochuyen.PHU_KET_DXK, "ma_dx": ma_dx, "ket": ket, **({"phienban": phienban} if phienban else {})})
        finally:
            cn.close()

    def trangthai(self, ht) -> list:
        return [t["dxk"] for t in trochuyen.xem(ht, self.ng, self.dl)["tinnhan"] if "dxk" in t]


class KiemPD104(NenTin):
    def test_pd104_tin_dexuat_thu_tu(self):
        kq = self.chay({"chu": "Em soạn xong.\n" + khoi()})
        ds = self.h08(kq["hoithoai_id"])
        self.assertEqual([r[0] for r in ds], ["nguoi", "ai", "hethong"])
        hoi_id = ds[0][4]
        self.assertEqual(ds[2][3], hoi_id)                                                   # tra_loi_cho = tin hỏi
        self.assertEqual(ds[2][1], "")
        p = json.loads(ds[2][2])
        self.assertEqual(set(p), {"loai", "ma_dx", "ma", "kieu_dx", "ten", "so_loi", "canh_bao"})   # CDA 16.1 (1)
        self.assertEqual((p["loai"], p["ma"], p["kieu_dx"], p["ten"], p["so_loi"]),
                         ("de_xuat_kynang", "soan-thu", "moi", "Soạn thử", 0))
        tl = kq["tra_loi"]
        self.assertEqual(tl["vai"], "ai")
        self.assertEqual(tl["tin_them"]["phu"]["ma_dx"], p["ma_dx"])                         # `_tra_loi` trả `tin_them`
        self.assertEqual(tl["tin_them"]["dxk"]["trangthai"], "cho")                          # T4-08 PD112: giao diện vẽ thẻ ngay
        self.assertTrue(tl["tin_them"]["dxk"]["het_han"])
        d = kynang.doc_dx_kynang(p["ma_dx"], self.dl)
        self.assertEqual(d["tin_id"], ds[1][4])                                              # đề xuất gắn đúng tin AI
        self.assertEqual(d["hoithoai_id"], kq["hoithoai_id"])
        self.assertNotIn("bao", p)

    def test_pd104_tin_dexuat_bao(self):
        # D12 – 02 ca `bao`: thiếu dấu đóng (0 ma_dx, 0 tệp) · khối thứ 02 (bao + so_khoi, đề xuất của khối đầu)
        kq = self.chay({"chu": "A\n````igm360-kynang\n" + tep_kynang(ma="do-dang")})
        p = self.tin_dxk(kq["hoithoai_id"])
        self.assertEqual(p["bao"], "thieu_dong")
        self.assertNotIn("ma_dx", p)
        kq = self.chay({"chu": "B\n" + khoi() + "\n" + khoi(ma="khoi-hai", ten="Khối hai")})
        p = self.tin_dxk(kq["hoithoai_id"])
        self.assertEqual((p["bao"], p["so_khoi"], p["ma"], p["ten"]), ("khoi_thu_hai", 2, "soan-thu", "Soạn thử"))
        self.assertTrue(p["ma_dx"])
        self.assertEqual(len(list((self.dl / "tam_luot" / loidan.DEXUAT_KYNANG).iterdir())), 1)

    def test_pd104_tin_dexuat_ten_ma_chan(self):
        # CDA 16.1 (1): `ten` ≤ 80 ký tự; `ma` không khớp luật mã → null (khối vẫn có tệp, lỗi khuôn trên thẻ)
        kq = self.chay({"chu": khoi(ma="Phan-tich", ten="T" * 120)})
        p = self.tin_dxk(kq["hoithoai_id"])
        self.assertIsNone(p["ma"])
        self.assertEqual(len(p["ten"]), 80)
        self.assertGreater(p["so_loi"], 0)

    def test_pd104_tin_dexuat_mot_tin_moi_luot(self):
        kq = self.chay({"chu": khoi()})
        self.chay({"chu": "Không có khối."}, ht=kq["hoithoai_id"])
        self.assertEqual(sum(1 for r in self.h08(kq["hoithoai_id"]) if r[0] == "hethong"), 1)

    def test_pd104_tin_dexuat_bon_trang_thai(self):
        ht = None
        ma = []
        for i in range(4):
            kq = self.chay({"chu": khoi(ma=f"ky-nang-{i}")}, ht=ht)
            ht = kq["hoithoai_id"]
            ma.append(self.tin_dxk_moi(ht))
        self.ghi_ket(ht, ma[1], "luu", phienban=3)
        self.ghi_ket(ht, ma[2], "tuchoi")
        p = kynang.thumuc_dx_kynang(self.dl) / f"{ma[3]}.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["het_han"] = "2026-01-01T00:00:00+07:00"
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tt = self.trangthai(ht)
        self.assertEqual([x["trangthai"] for x in tt], ["cho", "da_luu", "tu_choi", "het_han"])
        self.assertTrue(tt[0]["het_han"])
        self.assertEqual(tt[1]["phienban"], 3)
        # khối hỏng (thiếu dấu đóng) → 'khoi_hong'
        kq = self.chay({"chu": "````igm360-kynang\nx"})
        self.assertEqual([x["trangthai"] for x in self.trangthai(kq["hoithoai_id"])], ["khoi_hong"])

    def tin_dxk_moi(self, ht) -> str:
        return [json.loads(r[2]) for r in self.h08(ht) if r[0] == "hethong"][-1]["ma_dx"]

    def test_pd104_khong_update_tinnhan(self):
        # H08 chỉ ghi thêm (D7): mã máy chủ 0 lệnh UPDATE trên bảng H08 `tinnhan`. Mẫu như bài gác test_p19_duyet_ghitep
        # (`UPDATE\s+tinnhan\b`, re.I): không bắt bảng khác cùng tiền tố – H13 `tinnhan_dau` bỏ ghim = điền `go_luc` (0.11.0 T9-02,
        # Bot.sql 211–218; CDA phiếu 23 mục 62.4 (5), 70 S8; CPO HOI-T902-UPDATE chọn A, 05/12/2026). Ý bài giữ nguyên.
        mau = re.compile(r"UPDATE\s+tinnhan\b", re.I)
        try:
            r = subprocess.run(["git", "grep", "-n", "-i", "UPDATE", "--", "maychu"], cwd=GOC, capture_output=True, text=True,
                               encoding="utf-8")
        except FileNotFoundError:   # máy không có lệnh git (CDA SOAT-T902 NÊN (2)) → đọc thẳng cây tệp
            r = None
        if r is not None and r.returncode in (0, 1):
            self.assertEqual([d for d in r.stdout.splitlines() if mau.search(d)], [])
        else:   # bản archive không có .git (hộp Linux) / không có git: đọc thẳng cây tệp
            for p in (GOC / "maychu").rglob("*.py"):
                self.assertIsNone(mau.search(p.read_text(encoding="utf-8")), p)

    def test_pd104_khong_vao_lich_su_ai(self):
        # CDA 16.1 (4): tin báo không vào gói lịch sử gửi AI / bản tóm / `_lichsu/hoithoai.md`
        kq = self.chay({"chu": "Em soạn xong.\n" + khoi()})
        cau = []
        with self.cli_gia(claude=lambda c, *a, **k: cau.append(a[0]) or dict(TRA)):
            trochuyen.gui(kq["hoithoai_id"], self.ng, "Câu sau", self.dl)
        cn = ketnoi.mo("Bot", self.dl)
        try:
            g = lichsu.doc_goi(cn, kq["hoithoai_id"])
        finally:
            cn.close()
        self.assertEqual({t["vai"] for t in g["tin"]}, {"nguoi", "ai"})
        self.assertNotIn("de_xuat_kynang", cau[-1])
        self.assertNotIn(DAU, cau[-1])
        self.assertIn("Em soạn xong.", cau[-1])

    def test_pd104_bo_cho_duyet_theo_loai(self):
        # N-D12-1: tin xin_duyet → tin đề xuất có `ten` "xin_duyet" ghi SAU → gửi tin mới → tin chờ duyệt thật vẫn thành 'bo_qua'
        ht = self.chay({"chu": "Mở cuộc"})["hoithoai_id"]
        cn = ketnoi.mo("Bot", self.dl)
        try:
            xin = trochuyen._ghi_tin(cn, ht, "hethong", "", trangthai="dung", phu={"loai": trochuyen.PHU_XIN,
                                                                                     "luot_goc": maso.tao()})
            trochuyen._ghi_tin(cn, ht, "hethong", "", trangthai="xong", phu={"loai": "de_xuat_kynang", "ten": "xin_duyet",
                                                                               "so_loi": 0, "canh_bao": []})
        finally:
            cn.close()
        with mock.patch.object(trochuyen, "_ket_thuc_cho", return_value={"ok": 1}) as kt, \
                mock.patch.object(trochuyen, "_dong_h14"):
            trochuyen._bo_cho_duyet(ht, self.dl)
        kt.assert_called_once()
        self.assertEqual(kt.call_args[0][1], xin["id"])


class KiemPD105(NenTin):
    def canh(self, kq) -> dict:
        p = self.tin_dxk(kq["hoithoai_id"])
        return {x["loai"]: x.get("so") for x in p["canh_bao"]}, kynang.doc_dx_kynang(p["ma_dx"], self.dl)["canh_bao"]

    def test_pd105_canh_bao_duong_tep(self):
        phu, tep = self.canh(self.chay({"chu": khoi(than="# A\n\nChạy C:\\x\\a.ps1 rồi đọc skills/b/ghi.md.\n")}))
        self.assertEqual(phu, {"duong_tep": 2, "tep_chay": 1})
        d = {x["loai"]: x for x in tep}
        self.assertEqual(d["duong_tep"]["mau"], ["C:\\x\\a.ps1", "skills/b/ghi.md"])
        self.assertEqual(d["tep_chay"]["mau"], [".ps1"])
        self.assertNotIn("Chạy", json.dumps(self.tin_dxk(self.chay({"chu": khoi()})["hoithoai_id"]), ensure_ascii=False))

    def test_pd105_canh_bao_web(self):
        phu, tep = self.canh(self.chay({"chu": khoi(than="# A\n\nXem https://example.com/a/b.js?x=1 và www.example.org.\n")}))
        self.assertEqual(phu, {"dia_chi_web": 2})                                            # địa chỉ web không tính là tệp chạy
        self.assertEqual(next(x for x in tep if x["loai"] == "dia_chi_web")["mau"], ["example.com", "www.example.org"])

    def test_pd105_canh_bao_tra_web(self):
        phu, _ = self.canh(self.chay({"chu": khoi(), "congcu": ["Read", "WebSearch"]}))
        self.assertEqual(phu, {"tra_web": None})
        for ten in ("web_search", "webSearch", "WebFetch"):
            phu, _ = self.canh(self.chay({"chu": khoi(), "congcu": [ten]}))
            self.assertIn("tra_web", phu, ten)
        phu, _ = self.canh(self.chay({"chu": khoi(), "congcu": ["Read", "Grep"]}))           # D10: không đếm `Read`
        self.assertEqual(phu, {})

    def test_pd105_canh_bao_tep_dinh_kem(self):
        # D10: lượt có tệp đính kèm (`_chay_luot` truyền `co_tep` = có `ds_tep`) → cảnh báo nguồn; không tệp → 0
        ht = self.chay({"chu": "Mở cuộc"})["hoithoai_id"]
        for co, mong in ((True, [{"loai": "tep_dinh_kem"}]), (False, [])):
            cn = ketnoi.mo("Bot", self.dl)
            try:
                hoi = trochuyen._ghi_tin(cn, ht, "nguoi", "Tạo kỹ năng từ tệp")
            finally:
                cn.close()
            tl = trochuyen._tra_loi({**TRA, "chu": khoi(), "nguon": "Claude", "nhatky_ai_id": None}, ht, hoi["id"], self.dl,
                                    self.ng, co_tep=co)
            self.assertEqual(tl["tin_them"]["phu"]["canh_bao"], mong, co)
        src = (GOC / "maychu/hethong/mohinh/trochuyen.py").read_text(encoding="utf-8")
        self.assertRegex(src, r"co_tep = bool\(ds_tep\) or")
        self.assertIn("co_tep=co_tep, web_cu=web_cu", src)

    def test_pd105_canh_bao_chuoi_chi_tra_web(self):
        # N-C4a-2 (CPO SOAT-C4a-CHOT): lượt chạy tiếp sau duyệt – 02 cờ riêng; chuỗi chỉ tra web → chỉ cảnh báo web, không 'tep_dinh_kem'
        dd = loidan.tao_thumuc(self.dl / "tam_luot" / loidan.DUYET / "LUOTGOC1")
        (dd / trochuyen.FILE_NGUON).write_text(json.dumps({"tep": False, "web": True}), encoding="utf-8")
        tiep = trochuyen._nguon_chuoi(dd, {"canh_bao_nguon": True})
        self.assertEqual(tiep, {"co_tep": False, "tra_web": True})
        ht = self.chay({"chu": "Mở cuộc"})["hoithoai_id"]
        cn = ketnoi.mo("Bot", self.dl)
        try:
            hoi = trochuyen._ghi_tin(cn, ht, "nguoi", "")
        finally:
            cn.close()
        tl = trochuyen._tra_loi({**TRA, "chu": khoi(), "nguon": "Claude", "nhatky_ai_id": None}, ht, hoi["id"], self.dl, self.ng,
                                co_tep=tiep["co_tep"], web_cu=tiep["tra_web"])
        self.assertEqual(tl["tin_them"]["phu"]["canh_bao"], [{"loai": "tra_web"}])
        # có tệp + tra web → 02 cảnh báo; tệp cờ chưa có (tin xin duyệt ghi trước bản này) → theo `canh_bao_nguon` cũ
        (dd / trochuyen.FILE_NGUON).write_text(json.dumps({"tep": True, "web": True}), encoding="utf-8")
        self.assertEqual(trochuyen._nguon_chuoi(dd, {}), {"co_tep": True, "tra_web": True})
        (dd / trochuyen.FILE_NGUON).unlink()
        self.assertEqual(trochuyen._nguon_chuoi(dd, {"canh_bao_nguon": True}), {"co_tep": True, "tra_web": False})
        self.assertEqual(trochuyen._canh_bao_nguon({}, True, True), [{"loai": "tep_dinh_kem"}, {"loai": "tra_web"}])

    def test_pd105_canh_bao_than_sach(self):
        self.assertEqual(self.canh(self.chay({"chu": khoi()})), ({}, []))
        self.assertEqual(kynang.quet_than("# Sạch\n\nBước 1. Đọc bảng doanh thu.\n"), [])

    def test_pd105_nguon_ghi_dong(self):
        # QĐ721: tệp có đoạn lấy ghi dòng nguồn (tệp + commit) + 02 tệp tailieu có dòng của commit
        dong = next(x for x in (GOC / "maychu/hethong/mohinh/kynang.py").read_text(encoding="utf-8").splitlines()
                    if x.startswith("# Phần lấy từ mã nguồn bên thứ ba") and "4f7eb280" in x)
        self.assertIn("server/improvement_skill_patch.py", dong)
        self.assertIn("MIT", dong)
        sn = (GOC / "tailieu" / "Songuongoc.md").read_text(encoding="utf-8")
        self.assertTrue([x for x in sn.splitlines() if "kynang.py" in x and "4f7eb280" in x])
        self.assertIn("commit 4f7eb280 (0.11.0 P21)", (GOC / "tailieu" / "Giayphep_Benthuba.md").read_text(encoding="utf-8"))


class KiemPD105Claude(NenGoi):
    """`congcu` trên đường đọc THẬT của Claude, lượt KHÔNG người nghe (`_chay` giả) – đọc `tool_use` ở dòng `assistant`."""

    def setUp(self):
        super().setUp()
        bo_bien_dangnhap(self)
        self.nguon("goi_claude_01", "goi", 1, "anthropic")
        dm.danh_sach()

    def test_pd105_congcu_claude_khong_nguoi_nghe(self):
        dong = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebSearch", "input": {}},
                                                              {"type": "tool_use", "name": "WebSearch", "input": {}},
                                                              {"type": "tool_use", "name": "Read", "input": {}}]}},
                {"type": "result", "subtype": "success", "result": "ok", "usage": {"input_tokens": 1, "output_tokens": 1}}]

        def chay(lenh, env, vao=None, giay=None):
            return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x) for x in dong), "")
        self.assertIsNone(congai._NGHE.get())
        with mock.patch.object(congai, "_chay", side_effect=chay):
            kq = congai.goi("Tra rồi soạn kỹ năng", loai_viec="trochuyen", ma_luot=maso.tao())
        self.assertEqual(kq["congcu"], ["WebSearch", "Read"])

    def test_pd105_congcu_codex_exec(self):
        self.nguon("goi_chatgpt_01", "goi", 0, "openai")
        dm.danh_sach()
        dong = [{"type": "item.started", "item": {"type": "web_search", "query": "x"}},
                {"type": "item.completed", "item": {"type": "web_search", "query": "x"}},
                {"type": "item.completed", "item": {"type": "agent_message", "text": "ok"}},
                {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}]

        def chay(lenh, env, vao=None, giay=None):
            return subprocess.CompletedProcess(lenh, 0, "\n".join(json.dumps(x) for x in dong), "")
        with mock.patch.object(congai, "_chay", side_effect=chay), mock.patch.object(congai, "_doc_han_muc_codex", return_value={}):
            kq = congai.goi("Tra rồi soạn kỹ năng", loai_viec="trochuyen", ma_luot=maso.tao())
        self.assertEqual(kq["congcu"], ["web_search"])


@unittest.skipUnless(CO_NODE, "máy không có node")
class KiemND12Giaodien(unittest.TestCase):
    def test_nd12_2_khong_ve_hop_loi(self):
        # N-D12-2 (a): 02 loại tin P21 không vẽ hộp lỗi `tn-bao do` + nút "Mở Mô hình AI". T4-08 (PD113) thay dòng TẠM trả '' bằng
        # thẻ thật đúng kế hoạch (CPO D12-CHOT) → kiểm bằng khung có khối <DXK>: tin đề xuất vẽ thẻ dxk-, tin kết quả không vẽ riêng
        from kiemthu.ban0110.khung_p21 import chay_dxk
        for loai in ("de_xuat_kynang", "ket_dexuat_kynang"):
            x = {"id": "h1", "vai": "hethong", "noidung": "", "trangthai": "xong", "luc": "2026-11-30T10:14:00+07:00",
                 "phu": {"loai": loai, "ma_dx": "01J0000000000000000000000A", "so_loi": 0, "canh_bao": []}}
            h = chay_dxk("console.log(JSON.stringify(tinHtml(" + js(x) + ")));")
            self.assertNotIn("tn-bao do", h, loai)
            self.assertNotIn("Mở Mô hình AI", h, loai)
            self.assertEqual(h.startswith('<div class="dxk-tin"'), loai == "de_xuat_kynang", loai)
        # tin hệ thống lỗi khác vẫn vẽ hộp lỗi như cũ
        x = {"id": "h2", "vai": "hethong", "noidung": "Lỗi nguồn", "trangthai": "loi", "luc": "2026-11-30T10:14:00+07:00", "phu": None}
        self.assertIn("tn-bao do", chay_js("console.log(JSON.stringify(tinHtml(" + js(x) + ")));"))
        t = doc("app.js")
        i = t.index("function tinHtml(")
        than = t[i:t.index("\n}", i)]
        self.assertLess(than.index("'de_xuat_kynang'"), than.index("if (x.vai === 'hethong')"))
