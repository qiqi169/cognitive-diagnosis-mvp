# 智能化认知诊断 MVP

> 基于 DINA 认知诊断模型 + DeepSeek V4 Pro 的初中数学个性化学习系统
> 
> **算实习 · 远程作业** | 72小时完成

## 🚀 快速启动

### 前提条件
- Python 3.10+
- 浏览器（Chrome / Edge）
- [可选] Claude Code + DeepSeek 代理已配置

### 1. 安装依赖
```bash
cd cognitive-diagnosis-mvp
pip install -r requirements.txt
```

### 2. 初始化数据库
```bash
cd data
python init_db.py
```
运行后生成 `diagnosis.db`（含30知识点+50题+10学生作答数据）。

### 3. 启动后端
```bash
cd backend
python app.py
```
服务运行在 `http://localhost:5000`

### 4. 打开前端
浏览器访问 `http://localhost:5000`

## 📁 项目结构

```
cognitive-diagnosis-mvp/
├── data/                 # 数据层（SQLite + 种子脚本）
│   ├── init_db.py        # 一键建库
│   ├── seed_knowledge.py # 30知识点 + 24条图谱边
│   ├── seed_questions.py # 50道选择题 + Q矩阵
│   └── seed_students.py  # 10学生 + X矩阵
├── backend/              # 业务逻辑层
│   ├── app.py            # Flask REST API（7个端点）
│   ├── algorithm.py      # DINA 模型认知诊断算法
│   └── prompts.py        # LLM Prompt 模板
├── frontend/             # 展示层
│   ├── index.html        # 单页应用（4个Tab）
│   ├── style.css         # 深色专业主题
│   └── app.js            # 交互逻辑（ECharts+vis.js+Chat）
├── tests/                # 测试
│   ├── test_algorithm.py # 6个单元测试（全通过）
│   └── test_cases.md     # 测试用例文档
├── docs/                 # 文档
│   ├── 01-prompts.md     # 核心 Prompt 工程文档（5+页）
│   ├── 02-development.md # 研发心路历程（1-1.5页）
│   ├── 03-architecture.md# 架构设计文档（含ER图）
│   └── 04-demo-script.md # 演示视频脚本
└── requirements.txt      # Python 依赖
```

## 🧠 算法说明

### DINA 模型
```
理想反应: η_ij = ∏ α_ik ^ q_jk  （需要掌握所有考察知识点）
正确概率: P(X=1) = (1-s_j)^η · g_j^(1-η)
```

- **Q矩阵**: 50题 × 30知识点的考查矩阵
- **α向量**: 学生掌握知识点的概率向量（DINA估计）
- **s_j**: 题目j的失误率（会却做错）
- **g_j**: 题目j的猜测率（不会却猜对）

### 诊断流程
1. 加载 Q矩阵 + X矩阵（学生答题记录）
2. DINA 极大似然估计 → α 向量（30维）
3. 按知识类别聚合 → 雷达图展示
4. 按 α 排序 → 薄弱知识点 Top 5
5. 匹配薄弱点 → 推荐练习题
6. LLM 生成 → 个性化学习建议

## 🧪 测试

```bash
cd tests
python test_algorithm.py
```
输出：`6/6 tests passed`

## 📹 演示视频

参见 `docs/04-demo-script.md`（3-4分钟录屏脚本）

## 📝 提交清单

- [x] 完整项目源码（本仓库）
- [x] 核心 Prompt 工程文档（`docs/01-prompts.md`）
- [x] 研发心路历程（`docs/02-development.md`）
- [x] 架构设计文档（`docs/03-architecture.md`）
- [x] 测试用例文档（`tests/test_cases.md`）
- [x] 演示视频脚本（`docs/04-demo-script.md`）
- [x] Git 规范提交（feat/fix/docs/test 前缀）
- [x] 4+ 测试用例全部通过

## 🔗 技术栈

| 层 | 技术 |
|----|------|
| 数据 | SQLite |
| 算法 | Python + DINA模型 |
| 后端 | Flask |
| 前端 | HTML/CSS/JS + ECharts + vis.js |
| AI | DeepSeek V4 Pro (1M context) |
| 部署 | 单进程 Flask（零容器） |

## 📧 提交

- 邮箱: gigichan@qq.com
- 主题: [算实习] + 姓名 + 标题
