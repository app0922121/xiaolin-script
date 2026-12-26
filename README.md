# xiaolin-script · 小Lin说式口播稿 skill

把财经、商业、科技、医药、历史等复杂话题，写成一环扣一环、像朋友聊天、能照着录的中文知识视频脚本。给 Claude Code 用。

> 非官方项目，与「小Lin说」及其团队无关，也未获其授权或认可。这里只有对公开视频讲法的结构分析，不含原片逐字稿。请用自己的身份出镜，不要冒充本人，也不要照搬原句。

## 安装
```bash
git clone https://github.com/app0922121/xiaolin-script.git ~/.claude/skills/xiaolin-script
```
新开一个会话即可使用。

## 怎么用
- `用小Lin说的风格写一个 8 分钟口播稿，讲讲原研药专利到期后为什么突然变便宜`
- `这份资料太干了，改成小Lin说那种讲法`（附上材料或原稿）
- `我想做一期关于黄金的，帮我想想讲什么`

交付一个 Markdown 文件：主干、口播稿（带画面提示）、待核清单、备选开头。

单独检查稿子（只需 Python 3）：
```bash
python3 scripts/check_script.py 稿子.md --minutes 8
```

## 里面有什么
| 文件 | 内容 |
|---|---|
| `SKILL.md` | 流程和铁律 |
| `references/structures.md` | 七种骨架、开头和收尾规则 |
| `references/techniques.md` | 十个手法，正反例均为原创 |
| `references/teardown.md` | 10 条公开视频的结构拆解 |
| `scripts/check_script.py` | 字数、口头禅、书面词等机械检查 |
| `explainer.html` | 图文说明页：功能、六步逻辑、七种结构（下载后用浏览器打开） |

## 已知不足
- 内部评测的评委都是 AI 模拟，不代表真人观众的反应。
- 和真实原稿盲比时，写出来的稿子偏工整、细节偏密，还不够松弛。
- 初稿常常偏短；标了【待核】的内容，核实之前不要录。

当前版本 v0.4.2（2026-12-26）
