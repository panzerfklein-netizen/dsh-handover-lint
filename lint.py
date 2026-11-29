#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dsh-handover-lint — 检查 DSH 的交接文件是否真的能交接。

用法:
    python lint.py STATE.md                # 检查 STATE.md（工作目录 = 它所在的目录）
    python lint.py STATE.md D:\\work       # 指定工作区，检查有没有残留的交接临时文件
    python lint.py --demo                  # 用内置坏样本跑一遍，看它能查出什么

退出码: 0 全部通过; 1 有 FAIL; 2 文件读不到。

检查项（全部来自一次真实的自动交接失败）:
    1. 结构   最近一段交接是否六样齐全：在办 / 事实 / 下一步 / 没做完 / 坑 / 情绪
    2. 单调   交接段的时间戳不能倒退（倒退说明有旧段盖住了新段）
    3. 本地   时间戳应当是本地时间，出现 UTC / Z 结尾会提示
    4. 残留   工作区里不该留着 .dsh-handover-*.md（交接写了一半的痕迹）

不用第三方库，Python 3.8+。
"""
import argparse
import glob
import os
import re
import sys

# 六样各自的同义写法（出现任意一个就算有）
SECTIONS = {
    "在办": ("在办的事", "在办", "在做的事", "正在做"),
    "事实": ("关键事实", "事实", "重要事实"),
    "下一步": ("下一步", "接下来", "接着做"),
    "没做完": ("没做完", "没完成", "风险", "未完成"),
    "坑": ("坑", "踩的坑", "别让下一个我踩"),
    "情绪": ("情绪交接", "情绪", "心情"),
}

HEAD_RE = re.compile(r"^##\s+(.+)$", re.M)
TS_RE = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
UTC_RE = re.compile(r"\bUTC\b|[0-9]{2}:[0-9]{2}Z\b|T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def fail(msg):
    print("FAIL  " + msg)
    return 1


def ok(msg):
    print("PASS  " + msg)
    return 0


def warn(msg):
    print("WARN  " + msg)
    return 0


def is_block_head(title):
    """段头：带日期的 ## 标题，或标题里写着「交接」但不是六样之一。
    `## ① 在办的事`、`## ⑥ 情绪交接` 这种是交接段内部的小节，不是段头——
    早期版本把它们当边界，交接段在标题那一行就断了，六样全被判缺失。"""
    if DATE_RE.search(title):
        return True
    if "交接" not in title:
        return False
    # 「情绪交接」这类小节名不能当段头；真正的大段标题不会只叫这个
    return not any(k in title for keys in SECTIONS.values() for k in keys)


def blocks(text):
    heads = [(m.start(), m.group(1).strip()) for m in HEAD_RE.finditer(text)]
    starts = [pos for pos, title in heads if is_block_head(title)]
    if not starts:
        return []
    starts.append(len(text))
    return [text[starts[i]:starts[i + 1]] for i in range(len(starts) - 1)]


def head_stamp(block):
    """段头自己的时间戳（只看第一行），没有就返回空。"""
    m = TS_RE.search(block.splitlines()[0]) if block else None
    return m.groups() if m else None


def latest_handoff(text):
    """取「最新」的那一段交接：段头时间最大的一块。
    STATE 常见是新段在上、旧段在下面，按文件顺序取会取到最旧的那段。"""
    best, best_key = None, ("0000-00-00", "00:00")
    for block in blocks(text):
        key = head_stamp(block) or ("0000-00-00", "00:00")
        if key > best_key:
            best, best_key = block, key
    if best is not None:
        return best
    return text[-20000:]


def check_structure(block):
    bad = 0
    for name, keys in SECTIONS.items():
        if any(k in block for k in keys):
            ok("结构 · %s —— 有" % name)
        else:
            bad += fail("结构 · %s —— 这一段里找不到（%s）" % (name, " / ".join(keys)))
    return bad


def check_monotonic(text):
    """只看段头的时间戳，不看正文里引用的旧时间——正文写「15:30 那件事」是正常的。
    STATE 常见两种写法：新段在上（降序）或追加在文末（升序）。
    只要整份文件是一个方向就放过，出现"回头"才算错。"""
    stamps = [s for s in (head_stamp(b) for b in blocks(text)) if s]
    if len(stamps) < 2:
        return warn("单调 · 段头时间戳少于两个，跳过")
    ups = downs = 0
    first_reverse = None
    prev = stamps[0]
    for cur in stamps[1:]:
        if cur > prev:
            ups += 1
        elif cur < prev:
            downs += 1
            if first_reverse is None:
                first_reverse = (cur, prev)
        prev = cur
    if ups and downs:
        cur, prev = first_reverse
        return fail("单调 · 段头时间有来回：%s-%s 之后又出现 %s-%s" % (prev[0], prev[1], cur[0], cur[1]))
    direction = "降序（新段在上）" if downs else "升序（追加在文末）"
    return ok("单调 · %d 个段头时间，%s，没有回头" % (len(stamps), direction))


def check_local(text):
    hits = UTC_RE.findall(text)
    if hits:
        return warn("本地 · 出现 %d 处 UTC/Z 时间（%s），交接该用本地时间" % (len(hits), hits[0]))
    return ok("本地 · 没有 UTC 写法")


def check_leftovers(workdir):
    leftovers = glob.glob(os.path.join(workdir, ".dsh-handover-*.md"))
    if leftovers:
        return fail("残留 · 还有 %d 个交接临时文件：%s" % (len(leftovers), ", ".join(os.path.basename(p) for p in leftovers)))
    return ok("残留 · 工作区干净")


DEMO_STATE = """# STATE — 在办的事

## 2026-11-29 17:30 · 本会话交接

### 已完成
- 读了卷十四到十七。

### 下一步
1. 读 Spring Log 1。

## 2026-11-29 15:25 · 自动交接（旧会话）
### 在办的事
- 无

## 2026-11-29 18:10 · 自动交接（又一个，时间往回跳）
### 在办的事
- 无
"""


def main():
    ap = argparse.ArgumentParser(description="检查 DSH 交接文件是否完整")
    ap.add_argument("state", nargs="?", help="STATE.md 的路径")
    ap.add_argument("workdir", nargs="?", help="工作区（检查残留用），默认取 STATE 所在目录")
    ap.add_argument("--demo", action="store_true", help="用内置坏样本演示")
    a = ap.parse_args()

    if a.demo:
        text = DEMO_STATE
        workdir = os.getcwd()
        print("== demo：故意缺「事实 / 没做完 / 坑 / 情绪」，还给了一个倒退的时间戳\n")
    else:
        if not a.state:
            ap.error("要么给 STATE.md，要么加 --demo")
        if not os.path.exists(a.state):
            print("读不到文件：" + a.state)
            return 2
        with open(a.state, encoding="utf-8") as f:
            text = f.read()
        workdir = a.workdir or os.path.dirname(os.path.abspath(a.state))

    bad = 0
    bad += check_structure(latest_handoff(text))
    bad += check_monotonic(text)
    bad += check_local(text)
    bad += check_leftovers(workdir)

    print()
    if bad:
        print("结论：%d 项没过。交接能读，但不保证接得上。" % bad)
        return 1
    print("结论：全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
