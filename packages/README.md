# 下载与校验

[下载八项完整技能包](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-skills.zip) · [完整源码与案例](https://github.com/mik0yan/mech-skill/archive/refs/heads/main.zip) · [安装指南](../docs/guide.md) · [校验清单](SHA256SUMS)

使用总流程请选择 `mech-skills.zip`。解压到空目录，将八个 `mech-*` 子目录放到客户端的技能目录下，保持同级。Codex 默认用户目录为 `~/.agents/skills/`。下列分包已包含在整套包中。

| 单项下载 | 用途 | 源文件 |
| --- | --- | --- |
| [mech-drawing.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-drawing.zip) | 读图与换版 | [检查内容](../skills/mech-drawing/) |
| [mech-process.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-process.zip) | 工序与设备 | [检查内容](../skills/mech-process/) |
| [mech-fixture.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-fixture.zip) | 夹具和支承 | [检查内容](../skills/mech-fixture/) |
| [mech-handbook.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-handbook.zip) | 工艺参数复算 | [检查内容](../skills/mech-handbook/) |
| [mech-cards.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-cards.zip) | 工艺卡与 Word | [检查内容](../skills/mech-cards/) |
| [mech-quote.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-quote.zip) | 批量成本与报价 | [检查内容](../skills/mech-quote/) |
| [mech-fai.zip](https://raw.githubusercontent.com/mik0yan/mech-skill/main/packages/mech-fai.zip) | 气泡标注与首件记录 | [检查内容](../skills/mech-fai/) |

每个包内含对应的技能文档、提示配置、参考资料、脚本及 MIT 许可证。只下载技能包时，原图和办公样表可另见[应用示例](../examples/README.md)。

## 核对下载

在含有八个 ZIP 和 `SHA256SUMS` 的目录里运行 `sha256sum -c SHA256SUMS`。macOS 可以用 `shasum -a 256 -c SHA256SUMS`。Windows PowerShell 可运行 `Get-FileHash .\mech-skills.zip -Algorithm SHA256`，与清单同名行比对。

若所在网络无法访问直链，可在 GitHub 打开本目录下对应的 ZIP 文件并选择 **Download raw file**，或从完整源码本地运行 `python tools/package.py --out build/packages`。
