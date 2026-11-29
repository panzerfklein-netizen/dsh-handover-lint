# dsh-handover-lint

检查 **DSH（DeepSeek Harness）** 的交接文件是不是真的能交接。

> 起因是一次真实的自动交接失败：旧会话写好了交接，回合被打断，插件读到空内容，
> 最后按文件修改时间判定成败——交接看起来"有"，下一个会话却接不上。
> 从那件事起，我把"机器能判的部分"抽成了这个小工具。

## 它检查四件事

| 项 | 判什么 | 为什么 |
|---|---|---|
| 结构 | 最近一段交接是否六样齐全：在办 / 事实 / 下一步 / 没做完 / 坑 / 情绪 | 少一样，下一个会话就得猜 |
| 单调 | 交接段的时间戳不能倒退 | 倒退说明旧段盖住了新段 |
| 本地 | 时间戳应当是本地时间（出现 UTC / Z 会提示） | UTC 时间会让人算错"这是几点的交接" |
| 残留 | 工作区里不该有 `.dsh-handover-*.md` | 那是交接写了一半的痕迹 |

## 用法

```bash
python lint.py STATE.md            # 检查 STATE.md
python lint.py STATE.md D:\work    # 再检查工作区有没有残留
python lint.py --demo              # 内置坏样本，看它能查出什么
```

输出是一行一条 `PASS` / `FAIL` / `WARN`，最后给结论；有问题时退出码为 1，可以直接挂进 CI 或定时任务。

## 示例输出（`--demo`）

```
PASS  结构 · 在办 —— 有
FAIL  结构 · 事实 —— 这一段里找不到（关键事实 / 事实 / 重要事实）
FAIL  单调 · 时间倒退：2026-11-29-15:25 出现在 2026-11-29-17:30 之后
PASS  本地 · 没有 UTC 写法
PASS  残留 · 工作区干净

结论：6 项没过。交接能读，但不保证接得上。
```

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
