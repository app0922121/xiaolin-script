"""python3 -m unittest discover tests   口播稿检查脚本的回归测试，只用标准库。"""
import os, shutil, subprocess, sys, tempfile, unittest

PY = os.environ.get("CHECK_SCRIPT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "check_script.py")
BODY = "你猜这家店为什么关门？老板算了一笔账。\n房租涨了，客人没涨，他撑不住了。\n"


def doc(body=BODY, tail=""):
    return "# 题\n\n## 树干\n- 主问题：为什么\n\n## 口播稿\n\n### 1 开头\n" + body + "\n" + tail


class T(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(prefix="稿 子[1] ")
    def tearDown(self): shutil.rmtree(self.d)

    def w(self, name, s, enc="utf-8"):
        p = os.path.join(self.d, name)
        with open(p, "wb") as f: f.write(s if isinstance(s, bytes) else s.encode(enc))
        return p

    def run_(self, s, *a, enc="utf-8"):
        r = subprocess.run([sys.executable, PY, self.w("d.md", s, enc), *a], capture_output=True, text=True)
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout + r.stderr

    def count(self, s):
        return int(self.run_(s)[1].split("口播 ")[1].split(" ")[0])

    def test_clean(self): self.assertEqual(self.run_(doc())[0], 0)
    def test_too_short(self): self.assertEqual(self.run_(doc(), "--minutes", "8")[0], 1)
    def test_crlf_same_count(self): self.assertEqual(self.count(doc()), self.count(doc().replace("\n", "\r\n")))

    def test_bom(self): self.assertEqual(self.count("\ufeff## 口播稿\n" + BODY + "## 待核清单\n很多很多别的字"), self.count("## 口播稿\n" + BODY))
    def test_heading_space_and_level(self):
        for h in ("##口播稿", "# 口播稿", "### 口播稿", "## 二、口播稿"):
            s = "## 树干\n这里是树干不该算进去\n" + h + "\n" + BODY + "## 待核清单\n这里也不该算\n"
            self.assertEqual(self.count(s), self.count(doc()), h)
    def test_no_section_is_said(self): self.assertIn("没有找到「口播稿」", self.run_(BODY)[1])
    def test_inline_and_multiline_cue(self):
        s = doc("你猜这家店为什么关门？〔画面〕一家空店\n老板算了一笔账。\n〔画面：账本，\n红字慢慢出现〕\n房租涨了，客人没涨，他撑不住了。\n")
        self.assertEqual(self.count(s), self.count(doc()))
    def test_gbk(self): self.assertEqual(self.run_(doc(), enc="gb18030")[0], 0)
    def test_binary(self): self.assertEqual(self.run_(b"PK\x03\x04\x00" + bytes(range(256)))[0], 2)
    def test_bad_minutes(self):
        for m in ("0", "-3", "nan"): self.assertEqual(self.run_(doc(), "--minutes", m)[0], 2, m)

    def test_words(self):
        self.assertEqual(self.run_(doc(), "--words", "30")[0], 0); self.assertEqual(self.run_(doc(), "--words", "300")[0], 1)
        self.assertEqual(self.run_(doc(), "--words", "30", "--minutes", "1")[0], 2)
    def test_year_in_mark_is_not_a_number(self):
        self.assertNotIn("清单里没有", self.run_(doc("房租涨了三成【待核：2012年数据】，对吧？\n"))[1])

    def test_impersonation(self):
        for s in ("大家好，我是小Lin。", "哈喽，这里是小Lin说。"): self.assertEqual(self.run_(doc(s + BODY))[0], 1, s)
    def test_citing_her_is_not_error(self):
        c, o = self.run_(doc("这个例子小Lin说那期也讲过。" + BODY)); self.assertEqual(c, 0); self.assertIn("小Lin", o)

    def test_corpus_hit(self):
        c = os.path.join(self.d, "语料[a]"); os.mkdir(c)
        shutil.copy(self.w("a.txt", BODY), c)
        self.assertEqual(self.run_(doc(), "--corpus", c)[0], 1)
    def test_empty_corpus_is_not_pass(self):
        c = os.path.join(self.d, "空"); os.mkdir(c); self.assertEqual(self.run_(doc(), "--corpus", c)[0], 2)

    def test_pending_without_entry(self):
        o = self.run_(doc("房租涨了三成【待核1】，客人少了一半【待核2】，对吧？\n", "## 待核清单\n| 编号 | 说法 |\n|---|---|\n| 1 | 房租 |\n"))[1]
        self.assertIn("待核 2 处", o); self.assertIn("清单里没有：2", o)
    def test_pending_complete(self):
        o = self.run_(doc("房租涨了三成【待核1】【待核2】，对吧？\n", "## 待核清单\n| 编号 | 说法 |\n|---|---|\n| 待核1 | 房租 |\n| 【待核2】 | 客人 |\n"))[1]
        self.assertNotIn("清单里没有", o)


if __name__ == "__main__":
    unittest.main()
