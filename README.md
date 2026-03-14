# Paper2Skill

Convert scientific papers into executable AI skills.

```
$ p2s paper.pdf
output/
├── SKILL.md          # Claude can use this skill
└── SUBMISSION.md     # Conference metadata
```

## Installation

```bash
pip install -e .
```

Set your Anthropic API key:
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

```bash
# From PDF
p2s paper.pdf

# From arXiv
p2s 2301.12345

# From DOI
p2s 10.1038/s41586-024-07487-w

# Skill only, no conference metadata
p2s paper.pdf --skill-only

# Focus on specific method
p2s paper.pdf --focus "the clustering algorithm"

# Custom output directory
p2s paper.pdf -o my-skill
```

## Output

- **SKILL.md** - An operational document that Claude follows to apply the paper's methodology
- **SUBMISSION.md** - Conference submission metadata (with `--skill-only` is omitted)

## Authors

Yingcheng Wu, Zhe Zhao, Xiangru Tang, Yue Xu, Jiacheng Ge, Yifan Wen, Mengdi Wang, Le Cong

## License

MIT
