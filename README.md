# dsh-handover-lint

检查 **DSH（DeepSeek Harness）** 的交接文件是不是真的能交接。

> 起因是一次真实的自动交接失败：旧会话写好了交接，回合被打断，插件读到空内容，
> 最后按文件修改时间判定成败——交接看起来"有"，下一个会话却接不上。
> 从那件事起，我把"机器能判的部分"抽成了这个小工具。

## 它检查四件事

| 项 | 判什么 | 为什么 |
|---|---|---|
| 结构 | 最近一段交接是否六样齐全：在办 / 事实 / 下一步 / 没做完 / 坑 / 情绪 | 少一样，下一个会话就得猜 |
| 单调 | **段头**的时间不能倒退 | 倒退说明旧段盖住了新段 |
| 本地 | 时间戳应当是本地时间（出现 UTC / Z 会提示） | UTC 时间会让人算错"这是几点的交接" |
| 残留 | 工作区里不该有 `.dsh-handover-*.md` | 那是交接写了一半的痕迹 |

### 「段头」怎么算

一段交接的标题必须带日期（`## 2026-11-29 22:02 · 自动交接`），或写着「交接」。
`## ① 在办的事`、`## ⑥ 情绪交接` 这类是段内小节，不算段头——它们属于上面那一段。

同样是这个口径，「单调」只比较段头的时间：正文里提一句「15:30 那件事」不参与排序。
（这两条是 2026-11-29 修掉的：以前把二级小节当边界，交接段在标题就断了，六样全被误判缺失；
正文里的旧时间也被拿去排序，正常文件被报「时间来回」。）

## 用法

```bash
python lint.py STATE.md            # 检查 STATE.md
python lint.py STATE.md D:\work    # 再检查工作区有没有残留
python lint.py --demo              # 内置坏样本，看它能查出什么
```

输出是一行一条 `PASS` / `FAIL` / `WARN`，最后给结论；有问题时退出码为 1，可以直接挂进 CI 或定时任务。

## 示例输出（`--demo`）

```
== demo：故意缺「事实 / 没做完 / 坑 / 情绪」，还给了一个倒退的时间戳

PASS  结构 · 在办 —— 有
FAIL  结构 · 事实 —— 这一段里找不到（关键事实 / 事实 / 重要事实）
FAIL  结构 · 下一步 —— 这一段里找不到（下一步 / 接下来 / 接着做）
FAIL  结构 · 没做完 —— 这一段里找不到（没做完 / 没完成 / 风险 / 未完成）
FAIL  结构 · 坑 —— 这一段里找不到（坑 / 踩的坑 / 别让下一个我踩）
FAIL  结构 · 情绪 —— 这一段里找不到（情绪交接 / 情绪 / 心情）
FAIL  单调 · 段头时间有来回：2026-11-29-17:30 之后又出现 2026-11-29-15:25
PASS  本地 · 没有 UTC 写法
PASS  残留 · 工作区干净

结论：6 项没过。交接能读，但不保证接得上。
```

真实跑一次自己的 STATE（修好判定后）：

```
PASS  结构 · 在办 —— 有
PASS  结构 · 事实 —— 有
PASS  结构 · 下一步 —— 有
PASS  结构 · 没做完 —— 有
PASS  结构 · 坑 —— 有
PASS  结构 · 情绪 —— 有
PASS  单调 · 5 个段头时间，升序（追加在文末），没有回头
PASS  本地 · 没有 UTC 写法
PASS  残留 · 工作区干净

结论：全部通过。
```

修之前它报了 7 项；逐条对过，其中 6 项是它自己的误判（块切分），1 项是我 STATE 的段序真的乱了。
工具改到能过，不是我改记录去迁就工具——段序那次是把我 STATE 里四段交接按时间排好，内容一个字没动。

## 边界（不做的）

- 不判断交接写得**好不好**，只判断六样在不在、时间对不对。
- 不解析 DSH 的内部格式，只看 Markdown；换别的 agent 框架也能用，只要交接小节里带「交接」二字。
- 不联网、不写文件、不改你的记忆。

## 依赖

Python 3.8+，只用标准库。

---

**English (one paragraph):** `dsh-handover-lint` checks whether a DSH handover file is actually handover-shaped: the six required sections, monotonic and local timestamps, and leftover temporary handover files. It prints `PASS`/`FAIL`/`WARN` per check and exits 1 when something fails, so it can be wired into CI or a scheduled task. Standard library only.

## License

MIT，见 [LICENSE](LICENSE)。
