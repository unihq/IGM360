"""Bài kiểm KQ-296 (CPO chọn A, 06/12/2026): tên bài hỏng thành chú thích công khai của việc kiemthu (dongimage.yml).

Lỗi gặp: lượt #296 (t807 0f1077f) "Ran 2288 tests … FAILED (failures=2)" – nhật ký job cần đăng nhập (API trả 403 "Must have admin
rights"), chú thích công khai chỉ có dòng tổng kết → không biết 02 bài nào hỏng; mọi hộp Docker trên máy anh đều đạt 2.288.
Sửa: bước "Chạy bài kiểm" ghi thêm chú thích "Bai hong" gồm tối đa 10 dòng "FAIL: …" / "ERROR: …" của unittest (chỉ tên bài +
lớp, ≤ 200 ký tự / dòng, bỏ "::"), 0 bài hỏng thì không ghi; đặt TRƯỚC ::stop-commands::. Bước chạy bằng bash -eo pipefail
(mặc định `shell: bash` của GitHub) nên grep không thấy dòng nào không được làm đỏ bước – bài chạy thật đoạn lệnh bằng bash.
"""
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
LUONG = GOC / ".github" / "workflows" / "dongimage.yml"
BASH = shutil.which("bash")


def buoc():
    import yaml
    wf = yaml.safe_load(LUONG.read_text(encoding="utf-8"))
    return next(b for b in wf["jobs"]["kiemthu"]["steps"] if b.get("name") == "Chạy bài kiểm")["run"]


def doan_hong(run):
    """02 dòng lệnh của phần KQ-296 (gán `hong` + ghi chú thích)."""
    ds = run.splitlines()
    i = next(k for k, d in enumerate(ds) if d.startswith('hong="$('))
    assert ds[i + 1].startswith('if [ -n "$hong" ]'), ds[i + 1]
    return "\n".join(ds[i:i + 2])


class KiemThuTu(unittest.TestCase):
    def test_chu_thich_truoc_khoa_lenh(self):
        r = buoc()
        vi = {k: r.index(k) for k in ("unittest discover", "::notice title=Ket qua bai kiem::", "::notice title=Bai hong::",
                                      'echo "::stop-commands::', "cat /tmp/in_ra_kiem.txt /tmp/ketqua_kiem.txt", 'exit "$ma"')}
        self.assertEqual(sorted(vi, key=vi.get), list(vi))
        self.assertEqual(r.count("::notice title=Bai hong::"), 1)
        self.assertIn("title=Ket qua bai kiem", r)                       # tugop.yml đọc chú thích theo tiêu đề cũ – không đổi

    def test_chi_doc_tep_tong_ket(self):
        d = doan_hong(buoc())
        self.assertIn("/tmp/ketqua_kiem.txt", d)
        self.assertNotIn("in_ra_kiem", d)                                 # print() của bài kiểm không vào chú thích
        self.assertNotIn("$GITHUB", d)
        self.assertNotIn("env", d)


@unittest.skipUnless(BASH, "máy không có bash")
class KiemChayThat(unittest.TestCase):
    def chay(self, noi_dung, thu_muc=""):
        with tempfile.TemporaryDirectory() as tm:
            noi = Path(tm) / thu_muc if thu_muc else Path(tm)
            noi.mkdir(exist_ok=True)
            tep = noi / "ketqua_kiem.txt"
            tep.write_bytes(noi_dung.encode("utf-8"))
            # SUA-KQ296-NHAY (CPO QĐ723; QĐ681 (4); Tasklist 06/12 16:12, 19:54; QA bản đồ KQ-1..KQ-7): đường tệp tạm đi vào bash -c
            # phải nằm trong nháy đủ kiểu (shlex.quote) – TEMP có dấu cách, $, ', ( từng làm 02–03 bài ĐỎ; nháy kép trần vẫn hỏng với $
            lenh = doan_hong(buoc()).replace("/tmp/ketqua_kiem.txt", shlex.quote(tep.as_posix()))
            return subprocess.run([BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", lenh], capture_output=True, text=True,
                                  encoding="utf-8", timeout=60)

    def test_khong_bai_hong_khong_ghi_va_khong_do_buoc(self):
        r = self.chay("test_a (kiemthu.x.K.test_a) ... ok\n\n----\nRan 1 test in 0.1s\n\nOK\n")
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_toi_da_10_dong_chi_ten_bai(self):
        ds = [f"FAIL: test_{i:02d} (kiemthu.ban0110.test_x.K.test_{i:02d})" for i in range(8)]
        ds += ["ERROR: test_e (kiemthu.y.K.test_e)", "ERROR: test_dai (" + "k" * 300 + ")", "FAIL: test_11 (a.b)", "FAIL: test_12 (a.b)"]
        noi = "\n".join(["test_00 (kiemthu.ban0110.test_x.K.test_00) ... FAIL", "======", ds[0], "------", "Traceback …",
                         "  FAIL: thụt lề không tính", "::error::giả lệnh trong chữ bài"] + ds[1:] + ["", "Ran 12 tests in 1s", "", "FAILED (failures=10, errors=2)"])
        r = self.chay(noi)
        self.assertEqual(r.returncode, 0, r.stderr)
        dong = r.stdout.strip().splitlines()
        self.assertEqual(len(dong), 1)                                    # 01 chú thích
        self.assertTrue(dong[0].startswith("::notice title=Bai hong::"))
        than = dong[0][len("::notice title=Bai hong::"):]
        muc = [x for x in than.split(";") if x]
        self.assertEqual(len(muc), 10)                                    # tối đa 10 dòng
        self.assertEqual(muc[0], "FAIL: test_00 (kiemthu.ban0110.test_x.K.test_00)")
        self.assertEqual(muc[8], "ERROR: test_e (kiemthu.y.K.test_e)")
        self.assertEqual(len(muc[9]), 200)                                # cắt 200 ký tự
        self.assertNotIn("::", than)
        self.assertNotIn("Traceback", than)
        self.assertNotIn("thụt lề", than)

    def test_duong_tep_ky_tu_la(self):
        """SUA-KQ296-NHAY: thư mục tạm chứa 04 loại ký tự từng làm bài ĐỎ (dấu cách, $, ', () – kết quả phải y như đường thường."""
        for ten in ("thu muc co cach", "dola$x", "nhay'don", "ngoac(a)", "tron $x 'y' (z)"):
            with self.subTest(thu_muc=ten):
                r = self.chay("FAIL: test_x (a.K.test_x)\n", ten)
                self.assertEqual((r.returncode, r.stdout.strip()), (0, "::notice title=Bai hong::FAIL: test_x (a.K.test_x);"), r.stderr)
                r = self.chay("Ran 1 test in 0.1s\n\nOK\n", ten)
                self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_bo_dau_lenh_trong_ten(self):
        r = self.chay("FAIL: test_x (a::b.K.test_x)\n")
        self.assertEqual(r.stdout.strip(), "::notice title=Bai hong::FAIL: test_x (a b.K.test_x);")


if __name__ == "__main__":
    unittest.main()
