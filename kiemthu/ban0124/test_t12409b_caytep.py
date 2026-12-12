"""Bài kiểm 0.12.4 T124-09 phần 2 – cây tệp bộ não (QĐ834 "B. Cả cây tệp"; CDA phiếu 24 mục 6.37.6): danh sách, đọc, tạo tệp /
thư mục, ghi, đổi tên, xóa = 01 commit hoàn tác được, tải nén; vùng cấm (`sources/`, 04 tệp tri thức, tên bắt đầu `_` / `.`)
chỉ đọc / ẩn; chỉ Chủ (QĐ483). Đường gọi thật `/api/bonao/{ma}/tep…` (0 mạng, 0 CLI, dữ liệu tạm).
"""
import io
import os
import unittest
import zipfile

from kiemthu.ban0110.khung_p7 import NenP7
from maychu.dulieu import bonao, caytep, trithuc

H = {"X-IGM360": "1"}


class KiemT12409b(NenP7):
    def setUp(self):
        super().setUp()
        self.can_git()
        self.c = self.khach("chu")
        self.goc = self.dl / "bonao" / "chung"

    def get(self, duoi, **ts):
        return self.c.get(f"/api/bonao/chung/tep{duoi}", params=ts)

    def post(self, duoi, body, c=None):
        return (c or self.c).post(f"/api/bonao/chung/tep{duoi}", json=body, headers=H)

    def log(self):
        return self.git("-C", "chung", "log", "--format=%s").splitlines()

    def ten(self, r):
        return [(x["ten"], x["loai"], x["chi_doc"]) for x in r.json()["muc"]]

    # Danh sách: thư mục trước, ẩn tên bắt đầu ".", vùng cấm đánh dấu chỉ đọc
    def test_danh_sach(self):
        (self.goc / "sources").mkdir(exist_ok=True)
        (self.goc / "_nhatky-hoc").mkdir(exist_ok=True)
        (self.goc / trithuc.TEP["trithuc"]).write_text("x", encoding="utf-8")
        (self.goc / "GhiChu.md").write_text("a", encoding="utf-8")
        r = self.get("")
        self.assertEqual(r.status_code, 200, r.text)
        ds = self.ten(r)
        self.assertNotIn(".git", [x[0] for x in ds])
        self.assertIn(("sources", "thumuc", True), ds)
        self.assertIn(("_nhatky-hoc", "thumuc", True), ds)
        self.assertIn((trithuc.TEP["trithuc"], "tep", True), ds)
        self.assertIn(("GhiChu.md", "tep", False), ds)
        self.assertLess([x[0] for x in ds].index("sources"), [x[0] for x in ds].index("GhiChu.md"))

    # Tạo tệp = 01 commit tep:; ghi lại = 01 commit; đọc trả chữ; tạo thư mục rỗng = 0 commit
    def test_tao_ghi_doc(self):
        truoc = self.log()
        r = self.post("/tao", {"duong": "", "ten": "KeHoach", "loai": "tep"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["duong"], "KeHoach.md")
        self.assertEqual(self.log()[0], "tep: tạo KeHoach.md")
        r = self.post("/ghi", {"duong": "KeHoach.md", "chu": "# Kế hoạch\nBán hàng"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.get("/doc", duong="KeHoach.md").json()["chu"], "# Kế hoạch\nBán hàng")
        self.assertEqual(len(self.log()) - len(truoc), 2)
        r = self.post("/tao", {"duong": "", "ten": "DuAn", "loai": "thumuc"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue((self.goc / "DuAn").is_dir())
        self.assertEqual(len(self.log()) - len(truoc), 2)
        self.assertEqual(self.post("/tao", {"duong": "DuAn", "ten": "Ghi.txt", "loai": "tep"}).json()["duong"], "DuAn/Ghi.txt")
        self.assertEqual(self.post("/tao", {"duong": "", "ten": "KeHoach.md", "loai": "tep"}).status_code, 409)   # đã có

    # Tên sai, đuôi ngoài .md / .txt, đường ra ngoài → 400; 0 commit
    def test_ten_sai(self):
        truoc = self.log()
        for ten in ("../x", "_an", ".an", "a/b", "Báo cáo", "", "x" * 101):
            self.assertEqual(self.post("/tao", {"duong": "", "ten": ten, "loai": "tep"}).status_code, 400, ten)
        self.assertEqual(self.post("/tao", {"duong": "", "ten": "x.py", "loai": "tep"}).status_code, 400)
        for d in ("../", "/etc", "a/../..", "a//b"):
            self.assertEqual(self.get("/doc", duong=d).status_code, 400, d)
        self.assertEqual(self.log(), truoc)

    # Vùng cấm: không tạo / ghi / đổi tên / xóa; đọc được; .git không đọc
    def test_vung_cam(self):
        (self.goc / "sources" / "h15").mkdir(parents=True, exist_ok=True)
        (self.goc / "sources" / "h15" / "a.md").write_text("tài liệu", encoding="utf-8")
        (self.goc / trithuc.TEP["suthat"]).write_text("st", encoding="utf-8")
        truoc = self.log()
        self.assertEqual(self.post("/tao", {"duong": "sources", "ten": "x", "loai": "tep"}).status_code, 403)
        self.assertEqual(self.post("/ghi", {"duong": trithuc.TEP["suthat"], "chu": "y"}).status_code, 403)
        self.assertEqual(self.post("/xoa", {"duong": "sources"}).status_code, 403)
        self.assertEqual(self.post("/xoa", {"duong": trithuc.TEP["suthat"]}).status_code, 403)
        self.assertEqual(self.post("/doiten", {"duong": "sources", "ten": "khac"}).status_code, 403)
        self.post("/tao", {"duong": "", "ten": "A", "loai": "thumuc"})
        self.assertEqual(self.post("/doiten", {"duong": "A", "ten": "sources"}).status_code, 403)   # đổi thành vùng cấm
        self.assertEqual(self.post("/xoa", {"duong": ""}).status_code, 403)                          # gốc bộ não
        self.assertEqual(self.post("/tao", {"duong": "", "ten": "Sources", "loai": "thumuc"}).status_code, 403)   # hoa thường
        self.assertEqual(self.post("/doiten", {"duong": "A", "ten": trithuc.TEP["trithuc"].upper()}).status_code, 403)
        self.assertEqual(self.get("/doc", duong="sources/h15/a.md").json()["chi_doc"], True)
        self.assertEqual(self.get("/doc", duong=".git/config").status_code, 400)
        self.assertEqual(self.log(), truoc)

    # Xóa thư mục = 01 commit tep:; hoàn tác lấy lại đủ; chỉ hoàn tác commit tep:
    def test_xoa_hoan_tac(self):
        self.post("/tao", {"duong": "", "ten": "DuAn", "loai": "thumuc"})
        self.post("/tao", {"duong": "DuAn", "ten": "A", "loai": "tep"})
        self.post("/ghi", {"duong": "DuAn/A.md", "chu": "nội dung A"})
        (self.goc / "DuAn" / "B.md").write_text("chưa commit", encoding="utf-8")   # tệp chưa vào git vẫn lấy lại được
        r = self.post("/xoa", {"duong": "DuAn"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertFalse((self.goc / "DuAn").exists())
        self.assertEqual(self.log()[0], "tep: xóa DuAn")
        r = self.post("/hoantac", {"commit": r.json()["commit"]})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual((self.goc / "DuAn" / "A.md").read_text(encoding="utf-8"), "nội dung A")
        self.assertEqual((self.goc / "DuAn" / "B.md").read_text(encoding="utf-8"), "chưa commit")
        kho = self.git("-C", "chung", "log", "--format=%h", "--grep", "^khoitao:").split()[0]
        self.assertEqual(self.post("/hoantac", {"commit": kho}).status_code, 409)              # không phải commit tep:
        self.assertEqual(self.post("/hoantac", {"commit": "zz"}).status_code, 400)

    # Đổi tên thư mục = 01 commit; hoàn tác về tên cũ
    def test_doi_ten(self):
        self.post("/tao", {"duong": "", "ten": "Cu", "loai": "thumuc"})
        self.post("/tao", {"duong": "Cu", "ten": "A", "loai": "tep"})
        r = self.post("/doiten", {"duong": "Cu", "ten": "Moi"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["duong"], "Moi")
        self.assertTrue((self.goc / "Moi" / "A.md").is_file())
        self.assertEqual(self.log()[0], "tep: đổi tên Cu → Moi")
        self.post("/hoantac", {"commit": r.json()["commit"]})
        self.assertTrue((self.goc / "Cu" / "A.md").is_file())
        self.assertFalse((self.goc / "Moi" / "A.md").exists())

    # Đổi tên tệp / thư mục chưa vào git (anh chép thẳng vào thư mục): không 500; commit đổi tên là đổi tên thật,
    # hoàn tác trả về tên cũ đủ byte (QA KD-0124 98dc626, CDA phiếu 24 mục 6.37.42)
    def test_doi_ten_chua_git(self):
        byte = "dòng 1\r\nđúng byte ✓".encode("utf-8")
        (self.goc / "Chep.md").write_bytes(byte)                                   # tệp chưa vào git
        (self.goc / "ThuMucChep").mkdir()
        (self.goc / "ThuMucChep" / "X.md").write_bytes(byte)                       # thư mục chưa vào git
        self.post("/tao", {"duong": "", "ten": "Lan", "loai": "thumuc"})
        self.post("/tao", {"duong": "Lan", "ten": "Co", "loai": "tep"})
        (self.goc / "Lan" / "Them.md").write_bytes(byte)                           # đã vào git, lẫn tệp chưa vào git
        for cu, moi, tep in (("Chep.md", "Chep2", None), ("ThuMucChep", "ThuMucMoi", "X.md"), ("Lan", "Lan2", "Them.md")):
            with self.subTest(cu=cu):
                r = self.post("/doiten", {"duong": cu, "ten": moi})
                self.assertEqual(r.status_code, 200, r.text)
                dich = self.goc / r.json()["duong"]
                self.assertEqual((dich / tep if tep else dich).read_bytes(), byte)
                self.assertTrue(self.log()[0].startswith(f"tep: đổi tên {cu} → "), self.log()[:2])
                self.assertEqual(self.log()[1], f"tep: lưu {cu} trước khi đổi tên")
                h = self.post("/hoantac", {"commit": r.json()["commit"]})
                self.assertEqual(h.status_code, 200, h.text)
                self.assertEqual((self.goc / cu / tep if tep else self.goc / cu).read_bytes(), byte)
                self.assertFalse(dich.exists())
        self.assertTrue((self.goc / "Lan" / "Co.md").is_file())

    # Hoàn tác đổi tên trả đủ trạng thái (CPO 12/12, QĐ834): ghim / mở sẵn (_caytep.json) đi theo tên mới rồi về tên cũ;
    # thư mục con rỗng về tên cũ, không để lại thư mục tên mới rỗng
    def test_doi_ten_ghim_hoan_tac(self):
        self.post("/tao", {"duong": "", "ten": "Tm", "loai": "thumuc"})
        self.post("/tao", {"duong": "Tm", "ten": "A", "loai": "tep"})
        self.post("/tao", {"duong": "Tm", "ten": "Rong", "loai": "thumuc"})
        r = self.post("/ghim", {"ghim": ["Tm"], "mo": ["Tm", "Tm/Rong"]})
        self.assertEqual(r.status_code, 200, r.text)
        r = self.post("/doiten", {"duong": "Tm", "ten": "Tm2"})
        self.assertEqual(r.status_code, 200, r.text)
        g = self.get("/ghim").json()
        self.assertEqual((g["ghim"], g["mo"]), (["Tm2"], ["Tm2", "Tm2/Rong"]))
        h = self.post("/hoantac", {"commit": r.json()["commit"]})
        self.assertEqual(h.status_code, 200, h.text)
        g = self.get("/ghim").json()
        self.assertEqual((g["ghim"], g["mo"]), (["Tm"], ["Tm", "Tm/Rong"]))
        self.assertTrue((self.goc / "Tm" / "A.md").is_file())
        self.assertTrue((self.goc / "Tm" / "Rong").is_dir())
        self.assertFalse((self.goc / "Tm2").exists())

    # Lỗi giữa chừng: commit đổi tên hỏng → tên cũ, git, ghim như trước; commit "lưu" hỏng → không để dấu "A" ở chỉ mục
    def test_doi_ten_loi_giua_chung(self):
        from unittest import mock
        goc_commit = caytep._commit
        self.post("/tao", {"duong": "", "ten": "Tm", "loai": "thumuc"})
        self.post("/tao", {"duong": "Tm", "ten": "A", "loai": "tep"})
        self.post("/ghim", {"ghim": ["Tm"], "mo": []})
        (self.goc / "Chep.md").write_text("chưa vào git", encoding="utf-8")
        trangthai = lambda: self.git("-C", "chung", "status", "--porcelain")
        for loai, duong, moi in (("đổi tên", "Tm", "Tm2"), ("lưu", "Chep.md", "Chep2")):
            with self.subTest(hong=loai):
                truoc, log_truoc = trangthai(), self.log()
                def hong(goc, thongdiep, rels, _l=loai):
                    if thongdiep.startswith(f"tep: {_l} "):
                        raise caytep.LoiCay(500, "loi_ghi")
                    return goc_commit(goc, thongdiep, rels)
                with mock.patch.object(caytep, "_commit", side_effect=hong):
                    r = self.post("/doiten", {"duong": duong, "ten": moi})
                self.assertEqual(r.status_code, 500, r.text)
                self.assertTrue((self.goc / duong).exists())
                self.assertFalse(any((self.goc / x).exists() for x in (moi, moi + ".md")))
                self.assertEqual(trangthai(), truoc)
                self.assertNotIn("A  ", trangthai())
                self.assertEqual(self.get("/ghim").json()["ghim"], ["Tm"])
                if loai == "đổi tên":   # commit lưu (tệp đã vào git) không có gì đổi → lịch sử như cũ
                    self.assertEqual(self.log(), log_truoc)

    # Tải nén: bỏ .git và tên bắt đầu "."; đo trước
    def test_nen(self):
        self.post("/tao", {"duong": "", "ten": "DuAn", "loai": "thumuc"})
        self.post("/tao", {"duong": "DuAn", "ten": "A", "loai": "tep"})
        (self.goc / "DuAn" / ".an.md").write_text("ẩn", encoding="utf-8")
        do = self.get("/nen", duong="DuAn", do=1)
        self.assertEqual((do.status_code, do.json()["so_tep"]), (200, 1))
        r = self.get("/nen", duong="")
        self.assertEqual(r.status_code, 200)
        ten = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
        self.assertIn("DuAn/A.md", ten)
        self.assertFalse([x for x in ten if x.startswith(".git") or "/.an" in x])
        self.assertFalse(list((self.dl / caytep.THUMUC_TAM).glob("*")) if (self.dl / caytep.THUMUC_TAM).exists() else [])

    # Chỉ Chủ (QĐ483): vai khác 403 ở mọi đường; bộ não không có → 404
    def test_chi_chu(self):
        k = self.khach("nhanvien")
        self.assertEqual(k.get("/api/bonao/chung/tep").status_code, 403)
        self.assertEqual(self.post("/tao", {"duong": "", "ten": "X", "loai": "tep"}, c=k).status_code, 403)
        self.c = self.khach("chu")
        self.assertEqual(self.c.get("/api/bonao/khong-co/tep").status_code, 404)
        self.assertEqual(self.c.get("/api/bonao/..%2F..%2Fetc/tep").status_code, 404)

    # Liên kết tượng trưng ra ngoài bộ não: không đọc, không theo
    @unittest.skipIf(os.name == "nt", "tạo liên kết tượng trưng cần quyền trên Windows")
    def test_lien_ket(self):
        (self.dl / "ngoai.md").write_text("bí mật", encoding="utf-8")
        os.symlink(self.dl / "ngoai.md", self.goc / "LienKet.md")
        self.assertEqual(self.get("/doc", duong="LienKet.md").status_code, 400)
        self.assertNotIn("LienKet.md", [x[0] for x in self.ten(self.get(""))])

    # P12 (CPO tự quyết QĐ723: QĐ469, QĐ841): ghim / mở sẵn lưu `_caytep.json` trong bộ não, 0 commit, ẩn khỏi cây và tệp nén
    def test_ghim_mo(self):
        for d in ("A", "B", "B/C"):
            (self.goc / d).mkdir()
        truoc = self.log()
        r = self.c.post("/api/bonao/chung/tep/ghim", json={"ghim": ["A", "/A/", "../x", ".git", "a\\b", "Khong"],
                                                            "mo": ["B/C"]}, headers=H)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), {"ghim": ["A", "Khong"], "mo": ["B/C"]})
        self.assertEqual(self.c.get("/api/bonao/chung/tep/ghim").json(), {"ghim": ["A"], "mo": ["B/C"]})   # chưa có → không trả
        self.assertTrue((self.goc / caytep.TEP_CAYTEP).is_file())
        self.assertEqual(self.log(), truoc)
        self.assertNotIn(caytep.TEP_CAYTEP, [x[0] for x in self.ten(self.get(""))])
        ten = zipfile.ZipFile(io.BytesIO(self.get("/nen", duong="").content)).namelist()
        self.assertNotIn(caytep.TEP_CAYTEP, ten)
        r = self.c.post("/api/bonao/chung/tep/ghim", json={"ghim": [f"D{i}" for i in range(80)], "mo": []}, headers=H)
        self.assertEqual(len(r.json()["ghim"]), caytep.GHIM_TOIDA)
        self.assertEqual(self.post("/ghi", {"duong": caytep.TEP_CAYTEP, "chu": "{}"}).status_code, 403)   # vùng "_"

    # Đổi tên / xóa thư mục qua cây tệp: mục ghim / mở đi theo (cả thư mục con), xóa thì bỏ
    def test_ghim_theo(self):
        self.post("/tao", {"duong": "", "ten": "Cu", "loai": "thumuc"})
        self.post("/tao", {"duong": "Cu", "ten": "Nho", "loai": "thumuc"})
        self.post("/tao", {"duong": "Cu/Nho", "ten": "A", "loai": "tep"})
        self.post("/tao", {"duong": "", "ten": "Khac", "loai": "thumuc"})
        self.c.post("/api/bonao/chung/tep/ghim", json={"ghim": ["Cu", "Cu/Nho"], "mo": ["Cu/Nho", "Khac"]}, headers=H)
        self.assertEqual(self.post("/doiten", {"duong": "Cu", "ten": "Moi"}).status_code, 200)
        self.assertEqual(self.c.get("/api/bonao/chung/tep/ghim").json(), {"ghim": ["Moi", "Moi/Nho"], "mo": ["Moi/Nho", "Khac"]})
        self.assertEqual(self.post("/xoa", {"duong": "Moi"}).status_code, 200)
        self.assertEqual(self.c.get("/api/bonao/chung/tep/ghim").json(), {"ghim": [], "mo": ["Khac"]})

    # Tên dành riêng của Windows (tải nén về máy Windows phải giải nén được): chặn khi tạo / đổi tên, mọi kiểu hoa thường,
    # cả khi có đuôi; tên chỉ chứa các chữ đó như một phần (Console, CONx) vẫn tạo được
    def test_ten_danh_rieng_windows(self):
        self.post("/tao", {"duong": "", "ten": "Goc", "loai": "thumuc"})
        for ten, loai in (("CON", "thumuc"), ("con", "tep"), ("Con.md", "tep"), ("nul.txt", "tep"), ("Aux", "thumuc"),
                          ("PRN.ghi.md", "tep"), ("com1", "thumuc"), ("COM9.md", "tep"), ("lpt1", "tep"), ("LPT9", "thumuc")):
            r = self.post("/tao", {"duong": "", "ten": ten, "loai": loai})
            self.assertEqual((r.status_code, r.json().get("detail")), (400, {"ma": "ten_danh_rieng"}), ten)
            r = self.post("/doiten", {"duong": "Goc", "ten": ten})
            self.assertEqual(r.status_code, 400, ten)
        for ten in ("Console", "CONx", "com10", "lpt0", "Auxin.md", "nul_x"):
            self.assertEqual(self.post("/tao", {"duong": "", "ten": ten, "loai": "thumuc"}).status_code, 200, ten)

    # _caytep.json ghi vào .git/info/exclude của bộ não (cục bộ, 0 commit): git status không hiện tệp này
    def test_caytep_khong_hien_git(self):
        self.c.post("/api/bonao/chung/tep/ghim", json={"ghim": [], "mo": []}, headers=H)
        self.assertIn("/" + caytep.TEP_CAYTEP, (self.goc / ".git" / "info" / "exclude").read_text(encoding="utf-8").split())
        r = bonao.chay_git(self.goc, "status", "--porcelain")
        self.assertNotIn(caytep.TEP_CAYTEP, r.stdout)
        self.c.post("/api/bonao/chung/tep/ghim", json={"ghim": [], "mo": []}, headers=H)
        self.assertEqual((self.goc / ".git" / "info" / "exclude").read_text(encoding="utf-8").split().count(
            "/" + caytep.TEP_CAYTEP), 1)

    # Tệp hỏng → danh sách rỗng, không lỗi; chỉ Chủ
    def test_ghim_hong_va_quyen(self):
        (self.goc / caytep.TEP_CAYTEP).write_text("{hỏng", encoding="utf-8")
        self.assertEqual(self.c.get("/api/bonao/chung/tep/ghim").json(), {"ghim": [], "mo": []})
        k = self.khach("nhanvien")
        self.assertEqual(k.get("/api/bonao/chung/tep/ghim").status_code, 403)
        self.assertEqual(k.post("/api/bonao/chung/tep/ghim", json={"ghim": [], "mo": []}, headers=H).status_code, 403)


if __name__ == "__main__":
    unittest.main()
