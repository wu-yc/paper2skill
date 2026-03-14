# Paper2Skill

将科学论文转换为可执行的 AI 技能。

```
$ p2s paper.pdf
output/
├── SKILL.md          # Claude 可以使用此技能
└── SUBMISSION.md     # 会议元数据
```

## 安装

```bash
pip install -e .
```

设置 Anthropic API 密钥：
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## 使用方法

```bash
# 从 PDF
p2s paper.pdf

# 从 arXiv
p2s 2301.12345

# 从 DOI
p2s 10.1038/s41586-024-07487-w

# 仅生成技能，不含会议元数据
p2s paper.pdf --skill-only

# 聚焦于特定方法
p2s paper.pdf --focus "聚类算法"

# 自定义输出目录
p2s paper.pdf -o my-skill
```

## 输出

- **SKILL.md** - Claude 遵循的操作文档，用于应用论文的方法
- **SUBMISSION.md** - 会议提交元数据（使用 `--skill-only` 时省略）

## 作者

Yingcheng Wu, Zhe Zhao, Xiangru Tang, Yue Xu, Jiacheng Ge, Yifan Wen, Mengdi Wang, Le Cong

## 许可证

MIT
