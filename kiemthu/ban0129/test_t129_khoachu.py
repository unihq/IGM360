"""KT-0129-168: mọi chỗ mã giao diện lấy chữ từ bảng CHU_… phải có chữ đó trong bảng; thiếu thì màn hiện "undefined".

Phủ: `CHU_X.a`, `CHU_X.a.b`, `CHU_X['a']`, `CHU_X[dk ? 'a' : 'b']`, và các hàm đọc bảng theo tên chữ (`const ham = (k, …) => … CHU_X[k] …`) khi tên chữ viết ngay ở chỗ gọi.
Tên chữ tính lúc chạy (biến) thì bài này không thấy: máy đo màn bắt chữ "undefined" trên màn thật.
"""
import json
import shutil
import subprocess
import unittest

from kiemthu.ban0129.test_t129m4_bangy import NenBang, bang, doc_
from kiemthu.ban0129.test_t129m4_man04 import XAU, chu, ve
from kiemthu.ban0129.test_t129r3_man03 import APP

QUET = r"""
const ma = JSON.parse(require('fs').readFileSync(0, 'utf8'));
// giá trị giả cho mọi tên ngoài bảng: gọi được, lấy trường được, ghép chữ được
const gia = new Proxy(function () {}, {get: (o, k) => k === Symbol.toPrimitive ? () => 'x' : k === Symbol.iterator ? function* () {} : k === 'length' ? 0 : gia, apply: () => gia, construct: () => gia});
const BANG = {};
const hop = new Proxy({}, {has: (o, k) => typeof k === 'string' && !(k in globalThis), get: (o, k) => k === Symbol.unscopables ? undefined : k in BANG ? BANG[k] : gia});
// biểu thức bắt đầu ở `i`: thử tới từng dấu ";" cho tới khi đọc được
const bieuthuc = i => { for (let j = ma.indexOf(';', i), n = 0; j > 0 && n < 4000; j = ma.indexOf(';', j + 1), n++) { const s = ma.slice(i, j); try { new Function('return (' + s + '\n)'); return s; } catch {} } return null; };
// phần nằm trong ngoặc mở ở `i`, tới dấu phẩy đầu tiên cùng cấp (hoặc hết ngoặc)
const trong = i => { let sau = 0, j = i; for (; j < ma.length; j++) { const c = ma[j]; if (c === "'" || c === '"' || c === '`') { for (j++; ma[j] !== c; j++) if (ma[j] === '\\') j++; continue; }
  if ('([{'.includes(c)) sau++; else if (')]}'.includes(c)) { if (!sau) break; sau--; } else if (c === ',' && !sau) break; } return ma.slice(i, j); };
const loi = [];
for (const m of ma.matchAll(/^\s*(?:const|let|var) (?:[\w$]+ = .*?, )??(CHU_[A-Z0-9_]+) = /gm)) {
  const s = /^\s*\w+ CHU_/.test(m[0]) ? bieuthuc(m.index + m[0].length) : trong(m.index + m[0].length).split(';')[0];
  if (s === null) { loi.push('không đọc được bảng ' + m[1]); continue; }
  try { BANG[m[1]] = new Function('hop', 'with (hop) { return (' + s + '\n); }')(hop); } catch (e) { loi.push('không dựng được bảng ' + m[1] + ': ' + e.message); }
}
for (const m of ma.matchAll(/\b(CHU_[A-Z0-9_]+)\.([A-Za-z_$][\w$]*) = /g)) if (BANG[m[1]]) BANG[m[1]][m[2]] ??= 'x';
// bỏ ghi chú để không đếm tên bảng nêu trong lời giải thích
const dong = i => ma.slice(0, i).split('\n').length, ghichu = i => /(^|[\s;{}])\/\/ /.test(ma.slice(ma.lastIndexOf('\n', i) + 1, i).replace(/'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|`[^`]*`/g, ''));
const co = (b, k) => b === gia || (b !== null && b !== undefined && k in Object(b));
let so = 0; const dem = {thang: 0, ham: 0, bien: 0};
const xet = (ten, bang, k, i) => { so++; if (!bang.some(b => co(b, k))) loi.push('dòng ' + dong(i) + ': ' + ten + ' không có "' + k + '"'); };
for (const m of ma.matchAll(/\b(CHU_[A-Z0-9_]+)((?:\??\.[A-Za-z_$][\w$]*)+)/g)) {
  if (ghichu(m.index)) continue; if (!(m[1] in BANG)) { loi.push('dòng ' + dong(m.index) + ': chưa thấy nơi khai bảng ' + m[1]); continue; }
  const [a, b] = m[2].split(/\??\./).slice(1), t = BANG[m[1]]; dem.thang++; xet(m[1], [t], a, m.index);
  if (b && co(t, a) && t[a] && t[a] !== gia && Object.getPrototypeOf(t[a]) === Object.prototype) xet(m[1] + '.' + a, [t[a]], b, m.index);
}
// các tên chữ mà biểu thức có thể trả về: bỏ vế so sánh và phần trong ngoặc của lời gọi khác
const tra = s => { const ra = []; let t = s.replace(/\[[^\][]*\]\.(?:includes|indexOf)\([^()]*\)/g, 'x').replace(/\+\s*\([^()]*\)/g, '+ x').replace(/[=!]==?\s*'[^']*'/g, '').replace(/'[^']*'\s*[=!]==?/g, '').replace(/[\w$.]+\((?:[^()']|'[^']*')*\)/g, 'x');
  for (const m of t.matchAll(/(\+\s*)?'([A-Za-z_$][\w$]*)'(\s*\+)?/g)) if (!m[1] && !m[3]) ra.push(m[2]); return ra; };
const doc = (ten, bang, i) => { const s = trong(i), ds = tra(s); if (!ds.length) dem.bien++; else { dem.ham++; for (const k of ds) xet(ten, bang, k, i); } };
for (const m of ma.matchAll(/\b(CHU_[A-Z0-9_]+)\[/g)) if (!ghichu(m.index)) { if (m[1] in BANG) doc(m[1], [BANG[m[1]]], m.index + m[0].length); else loi.push('dòng ' + dong(m.index) + ': chưa thấy nơi khai bảng ' + m[1]); }
const HAM = {};
for (const m of ma.matchAll(/^\s*const (\w+) = \((\w+)(?:, [^)]*)?\) => /gm)) { const i = m.index + m[0].length; if (!ma.slice(i, ma.indexOf('\n', i)).includes('CHU_')) continue; const s = bieuthuc(i) || '';
  const ds = [...s.matchAll(new RegExp('\\b(CHU_[A-Z0-9_]+)\\)?\\[' + m[2] + '\\]', 'g'))].map(x => x[1]); if (ds.length) HAM[m[1]] = ds; }
for (const m of ma.matchAll(/^\s*const (\w+) = \((\w+)(?:, [^)]*)?\) => (\w+)\(\2, \w+, (CHU_[A-Z0-9_]+)\)/gm)) if (HAM[m[3]]) HAM[m[1]] = [m[4]];
for (const [h, ds] of Object.entries(HAM)) for (const m of ma.matchAll(new RegExp('(?<![\\w$.])' + h.replace('$', '\\$') + '\\(', 'g'))) if (!ghichu(m.index)) {
  const i = m.index + m[0].length, khac = h === 'cnaC' && ma.slice(i + trong(i).length).match(/^, *(?:\{(?:[^{}]|\{[^{}]*\})*\}|\w+), *(CHU_[A-Z0-9_]+)\)/); doc(h, (khac ? [khac[1]] : ds).map(b => BANG[b]), i); }
console.log(JSON.stringify({loi, so, dem, bang: Object.keys(BANG).length, ham: Object.keys(HAM)}));
"""


def quet(ma: str) -> dict:
    nd = shutil.which("node")
    if not nd:
        raise unittest.SkipTest("máy không có node")
    r = subprocess.run([nd, "-e", QUET], input=json.dumps(ma), capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


class KiemKhoaChu(unittest.TestCase):
    def test_moi_cho_goi_deu_co_chu(self):
        r = quet(APP)
        self.assertEqual(r["loi"], [])
        self.assertGreaterEqual(r["bang"], 77)
        self.assertGreater(r["dem"]["thang"], 1300)
        self.assertGreater(r["dem"]["ham"], 400)
        self.assertLessEqual({"cnaC", "cnaH", "bdhC", "cgnD"}, {*r["ham"]})

    def test_may_quet_bat_duoc(self):
        """Máy quét phải ra đỏ ở từng kiểu gọi khi thiếu chữ, và không báo nhầm chỗ đúng."""
        dau = "const CHU_A = {a: 'x', b: {c: 'y'}, d: ['z']};\nconst CHU_B = {e: 'n'};\nconst hA = (k, o) => String(CHU_A[k], o);\n"
        for goi, so in (("CHU_A.a;", 0), ("CHU_A.sai;", 1), ("CHU_A.b.c;", 0), ("CHU_A.b.sai;", 1), ("CHU_A.d.map(x => x);", 0), ("CHU_A[k ? 'a' : 'sai'];", 1), ("CHU_A[k === 'sai' ? 'a' : 'b'];", 0),
                        ("hA('a', {x: 'sai'});", 0), ("hA('sai');", 1), ("hA(k ? 'a' : 'sai', 1);", 1), ("hA(f('sai') ? 'a' : 'b');", 0), ("hA(k);", 0), ("hA(k ? 'a' : k + (o ? '' : 'N'));", 0), ("1;   // CHU_A.sai", 0), ("CHU_B.a;", 1), ("CHU_C.a;", 1)):
            with self.subTest(goi=goi):
                self.assertEqual(len(quet(dau + goi + "\n")["loi"]), so, goi)


class KiemKyNho(NenBang):
    HOI_MOT_NGAY = True

    def test_the_ai_hieu(self):
        """Tệp sau dùng kỳ đã nhớ ở tệp trước: thẻ "AI hiểu là" nêu đúng kỳ, ở cả kết luận và căn cứ (QĐ935, QĐ901)."""
        for ky, go, sau, mong in (("tuan_dau", ("2026-11-23",), ("2026-11-30",), "cả tuần"), ("thang", ("2026-10-01",), ("2026-11-01",), "cả tháng")):
            with self.subTest(ky=ky):
                self.doCleanups()
                self.setUp()
                lo = self.nap_bang(bang("Shop A", go))
                self.ap(lo, self.go_y(lo, "là số " + mong, [doc_(ky_dai=ky)], ma="CH5"))
                self.ghi(lo)
                m = self.xem(self.nap_bang(bang("Shop A", sau), ten="sau.csv", nho=True))
                self.assertEqual(self.hoi(m), [])
                for gon in (False, True):
                    t = " ".join(chu(ve(m, gon)))
                    self.assertIsNone(XAU.search(t), t)
                    self.assertIn(f"Số trong tệp là số của: {mong}", t)
                    self.assertIn(f"Căn cứ: lần nạp trước chọn {mong}", t)


if __name__ == "__main__":
    unittest.main()
