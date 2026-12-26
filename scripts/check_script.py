#!/usr/bin/env python3
"""口播稿机械检查。只查能判对错的，好不好笑、讲没讲懂要人判断。

用法: python3 check_script.py 稿子.md [--minutes 8 | --words 2700] [--corpus 逐字稿目录]
只检查「## 口播稿」一节（没有这一节就检查全文）；标题行、〔画面〕提示、【待核】标记不计入口播。
参考区间来自 10 条小Lin说视频（2020-2026）的实测。
退出码: 0 无错误 / 1 有错误 / 2 没查成（用法、读文件、语料是空的）
"""
import argparse, os, re, sys

CPM = 340  # 念出来的字数/分钟，按同一折算法实测 324-380
CJK = re.compile(r"[\u4e00-\u9fff]")
QUESTION = re.compile(r"[？?]")
HEAD = re.compile(r"^(#{1,3}) *(?:[一二三四五六七八九十\d]+[、.．] *)?口播稿.*$", re.M)
CUE = re.compile(r"〔画面[^〔〕]{0,300}〕|【画面[^【】]{0,300}】")
# 词: 每千字上限（取 10 条样本里的最大值上浮一点）
DENSITY = {"你看": 3.5, "你想": 2, "其实": 5.5, "就是": 9, "我跟你说": 1, "好家伙": 0.8, "说白了": 1.5}
BOOKISH = ["综上", "值得注意的是", "不仅如此", "此外", "然而", "因此", "赋能", "闭环", "众所周知",
           "由此可见", "在此背景下", "与此同时", "至关重要", "不可忽视", "深远影响"]


def said(t):
    """念出来的长度: 汉字 1, 每位数字 1, 百分号 3, 英文词 2"""
    return (len(CJK.findall(t)) + len(re.findall(r"\d", t)) + 3 * len(re.findall(r"[%％]", t))
            + 2 * len(re.findall(r"[A-Za-z]+", t)))


def read(path):
    """认 UTF-8（带不带 BOM 都行）和 GBK；别的当读不了"""
    with open(path, "rb") as f:
        d = f.read()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            t = d.decode(enc)
        except UnicodeDecodeError:
            continue
        if "\0" not in t:
            return t.replace("\r\n", "\n").replace("\r", "\n")
    raise ValueError(f"{path} 不是文本文件，Word 请先另存为 .md 或 .txt")


def cut(md):
    """切出（口播稿一节, 其余部分）；没有这一节，第一个是 None"""
    m = HEAD.search(md)
    if not m: return None, md
    rest = md[m.end():]
    e = re.search(r"^(?:#{1,%d}(?!#)|#{1,4} *(?:待核|来源|开头备选|树干))" % len(m.group(1)), rest, re.M)
    end = e.start() if e else len(rest)
    return rest[:end], md[:m.start()] + rest[end:]


def spoken(body):
    out = []
    # 单独成行的「〔画面〕说明」整行去掉；夹在口播里的，只去掉方括号那一段和它后面同一行的说明
    body = re.sub(r"(?:〔画面〕|【画面】).*", "", body)
    for l in CUE.sub("", body).splitlines():
        s = l.strip()
        if not s or s.startswith(("#", "|", "---", "> 时长")):
            continue
        out.append(s)
    return "\n".join(out)


def sections(md):
    """口播稿里每个 ### 小节的 (标题, 字数)"""
    parts = re.split(r"^#{2,4} *(.*)$", cut(md)[0] or "", flags=re.M)
    return [(parts[i].strip(), said(re.sub(r"【待核[^】]*】", "", spoken(parts[i + 1]))))
            for i in range(1, len(parts) - 1, 2)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file"); p.add_argument("--minutes", type=float); p.add_argument("--words", type=int); p.add_argument("--corpus")
    a = p.parse_args()
    if a.minutes is not None and a.words is not None: p.error("--minutes 和 --words 只能给一个")
    if a.minutes is not None and not 0 < a.minutes < 600: p.error("--minutes 要大于 0")
    if a.words is not None and a.words <= 0: p.error("--words 要大于 0")
    try:
        md = read(a.file)
    except (OSError, ValueError) as e:
        print(f"读不了文件: {e}", file=sys.stderr); return 2
    body, other = cut(md)
    raw = spoken(md if body is None else body)
    marks = re.findall(r"【待核([^】]*)】", raw)
    nums = [re.findall(r"\d+", x) if re.fullmatch(r"[\d、,，和 ]+", x) else [] for x in marks]  # 【待核：某年…】不是编号
    pending = sum(max(1, len(x)) for x in nums)
    t = re.sub(r"【待核[^】]*】", "", raw)
    n = said(t)
    if not CJK.search(t):
        print("没有找到口播正文", file=sys.stderr); return 2
    k = n / 1000
    err, warn = [], []
    print(f"口播 {n} 字（数字英文已折算），约 {n / CPM:.1f} 分钟；待核 {pending} 处")
    if body is None: print("没有找到「口播稿」这一节，按全文算；树干、清单若在文件里也会算进字数")
    for name, c in sections(md): print(f"  {c:>5} 字  {name[:30]}")

    if a.minutes or a.words:
        want = a.words or a.minutes * CPM
        if abs(n - want) > want * 0.15:
            err.append(f"字数 {n}，要求约 {want:.0f}（±15%）")
    if re.search(r"(?:我是|我叫|这里是|欢迎来到|欢迎收看|欢迎收听)[^，。！？\n]{0,6}(?:小\s*lin|lindsay)", t, re.I):
        err.append("正文自称「小Lin / Lindsay」：不能冒充本人")
    elif re.search(r"小\s*lin|lindsay", t, re.I):
        warn.append("正文提到「小Lin / Lindsay」：确认是在引用她，不是自称")
    if body is not None:
        listed = set(re.findall(r"\d+", " ".join(
            l.strip().strip("|").split("|")[0] if l.strip().startswith("|") else l[:12] for l in
            (re.search(r"^#+ *待核.*$([\s\S]*?)(?=^#|\Z)", other, re.M) or [""] * 2)[1].splitlines())))
        lost = sorted({x for m in nums for x in m} - listed, key=int)
        if lost: warn.append("口播里标了待核、清单里没有：" + "、".join(lost))

    if a.corpus:
        if not os.path.isdir(a.corpus):
            print(f"语料目录不存在: {a.corpus}", file=sys.stderr); return 2
        clean = lambda s: "".join(CJK.findall(s))
        try:
            src = "|".join(clean(read(os.path.join(a.corpus, f))) for f in sorted(os.listdir(a.corpus)) if f.endswith(".txt"))
        except (OSError, ValueError) as e:
            print(f"语料读不了: {e}", file=sys.stderr); return 2
        if len(src) < 12:
            print(f"没查抄句：{a.corpus} 里没有可比的 .txt", file=sys.stderr); return 2
        grams = {src[i:i + 12] for i in range(len(src) - 11)}
        c = clean(t); i = 0
        while i <= len(c) - 12:
            if c[i:i + 12] in grams:
                j = i + 12
                while j < len(c) and c[j - 11:j + 1] in grams: j += 1
                err.append(f"与原片逐字稿连续重合 {j - i} 字: {c[i:j]}"); i = j
            else: i += 1

    flat = t.replace("\n", "")
    qs = [m.start() for m in QUESTION.finditer(flat)]
    if not qs or qs[0] > 160:
        warn.append("前 160 字没有问句：开头的钩子可能不够")
    pts = [0] + qs + [len(flat)]
    for x, y in zip(pts, pts[1:]):
        if y - x > 700:
            warn.append(f"有 {y - x} 字没出现问句（只供定位，靠事情往前走就不用补），从「{flat[x + 1:x + 16]}」起")
    for w, cap in DENSITY.items():
        c = t.count(w)
        if c > 2 and c / k > cap: warn.append(f"「{w}」{c} 次，每千字 {c / k:.1f}，超过 {cap}")
    strict = re.findall(r"不是[^。！？\n]{1,25}而是", t)
    if len(strict) > max(1, 0.7 * k): warn.append(f"「不是…而是」{len(strict)} 次，AI 腔重（原片每千字最多 0.7）")
    hit = [w for w in BOOKISH if w in t]
    if hit: warn.append("书面词: " + "、".join(hit))
    long = [s for s in re.split(r"[。！？!?\n]", t) if len(s) > 60]
    if long: warn.append(f"{len(long)} 个长句超过 60 字，例:「{long[0][:24]}…」")
    clause = [s for s in re.split(r"[，。！？、；：,!?\n—…]", t) if len(CJK.findall(s)) > 22]
    if clause: warn.append(f"{len(clause)} 处一口气超过 22 字，例:「{clause[0][:26]}…」")

    for e in err: print("错误  " + e)
    for w in warn: print("提醒  " + w)
    if not err and not warn: print("机械检查无问题")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
