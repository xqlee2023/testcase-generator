# testcase-generator

> Codex skill: 从需求文档和 Swagger/OpenAPI 规范自动生成测试用例。

## 功能

- 需求文档 (.md/.txt) → 功能测试用例
- Swagger/OpenAPI 规范 → API 测试用例 + OWASP 安全用例 + 性能场景
- CRUD 流检测 → API 链/业务流程测试
- pytest / Java + TestNG + RestAssured 自动化代码生成
- 输出：Excel / XMind / HTML / Postman Collection / JSON

## 安装

```bash
git clone https://github.com/YOUR_USER/testcase-generator ~/.codex/skills/testcase-generator
```

## 快速使用

```bash
cd ~/.codex/skills/testcase-generator/scripts

# 需求 → Excel
python3 generate_testcases.py --requirement requirements.md --output testcases.xlsx

# Swagger → XMind
python3 generate_testcases.py --swagger api-spec.json --output api-cases.xmind

# Swagger → Postman Collection
python3 to_postman.py api-spec.json collection.json

# Swagger → HTML 报告
python3 generate_testcases.py --swagger api.json --output report.html --format html

# Swagger → Java 自动化（Maven + TestNG + RestAssured）
python3 generate_testcases.py --swagger api.yaml --output java-tests/ --lang java

# 批处理多个规范
python3 generate_testcases.py --swagger ./specs --batch '*.json' --output merged.xlsx
```

## 结构

```
testcase-generator/
├── SKILL.md
├── agents/openai.yaml
├── scripts/
│   ├── generate_testcases.py   # 主入口
│   ├── parse_swagger.py         # Swagger 解析 + CRUD 检测
│   ├── parse_requirement.py     # 需求文档解析
│   ├── to_excel.py              # Excel 导出（含追溯矩阵）
│   ├── to_xmind.py              # XMind 导出
│   ├── to_html.py               # HTML 报告
│   └── to_postman.py            # Postman Collection 导出
└── references/
    ├── testcase_template.md
    ├── priority_guidelines.md
    └── automation_guide.md
```

## 依赖

| 依赖      | 用途              | 安装                    |
|-----------|-------------------|-------------------------|
| openpyxl  | Excel 导出        | 工作区自带               |
| pyyaml    | YAML Swagger 解析 | `pip install pyyaml`     |

## 许可证

MIT
