# 核心 Prompt 工程文档

> 本文档记录在「智能化认知诊断 MVP」开发过程中，与 Claude Code (DeepSeek V4 Pro) 协作的 Prompt 演进过程。
> 
> 原则：不把所有需求塞进一个 Prompt，而是分阶段、逐步分解，每阶段记录与 AI 的磨合过程。

---

## Step 1: SDD 建模阶段 —— 定义数据 Schema 与接口契约

### Prompt 1.1: 数据库 Schema 设计

```
你是我的技术合伙人。我们要做一个初中数学认知诊断 MVP（毕业面试作品）。
先不做算法，先设计数据层。

业务需求：
- 30个知识点，有类别（代数/几何/统计概率/综合）
- 50道选择题，每个题考查1-2个知识点
- 10个学生的答题记录
- 知识点之间有前后置关系（图结构）
- 需要 Q矩阵（题目×知识点）和 X矩阵（学生×题目）

请在 SQLite 上设计5张表: knowledge_points, questions, q_matrix, students, answers(x_matrix)。
用 CREATE TABLE 语句给出完整 DDL。
要求：
- PRIMARY KEY 自增
- knowledge_points 支持树形结构（parent_id自引用）
- q_matrix 是题目和知识点的多对多关联
- answers 既做学生答题记录也是 X矩阵
```

**纠偏记录 1**: AI 最初把 `parent_id` 设为 NOT NULL，导致根节点插入失败。
→ 在我的引导下改为 `parent_id INTEGER NULL`

**纠偏记录 2**: AI 建议在 answers 表加 timestamp 作为统计时间轴。但我提醒 MVP 阶段不需要复杂查询，
额外字段会影响插入性能。最终删掉 timestamp。

### Prompt 1.2: 数据种子脚本

```
现在写种子数据：

1. seed_knowledge.py: 定义30个初三数学知识点+24条图谱边
   科目结构：
   - 代数: 实数运算, 代数式, 一元一次方程, 二元一次方程组, 一元二次方程,
     分式方程, 不等式, 平面直角坐标系, 一次函数, 反比例函数, 二次函数
   - 几何: 线与角, 相交线与平行线, 三角形基础, 全等三角形, 等腰三角形,
     直角三角形, 相似三角形, 四边形, 圆
   - 统计概率: 数据收集整理, 数据分析, 概率初步, 概率计算
   - 综合: 方程不等式综合, 函数综合, 几何综合, 代几综合, 统计概率综合, 实际应用题

2. seed_questions.py: 50道选择题（选项ABCD，每题1正确3干扰项）
   难度分为3档：1=简单 2=中等 3=困难
   每道题关联1-2个知识点（构成Q矩阵）

3. seed_students.py: 10个学生，生成模拟答题（正确率与平均分正相关）
   能力映射：90分→正确率~80%, 60分→~50%, 40分→~25%
   难度惩罚：简单题+5%, 中等-15%, 难题-25%
```

**纠偏记录**: 在 seed_questions.py 的 `for` 循环里，变量名 `c` 被选项C覆盖了 cursor 对象。
这是典型的变量遮蔽错误，AI 没有自动发现。我在审查时指出，改为 `opt_a / opt_b / opt_c / opt_d` 避免命名冲突。

### Prompt 1.3: 数据质量校验

```
写完 seed 脚本后运行 init_db.py，输出如下：

适合/优化要求：
- 每个学生答题总数=50
- 学生的学习分布合理（Top:80% 正确, Bottom:25% 正确）
- Q矩阵覆盖所有知识点
- 图结构可遍历（从根节点BFS能到达所有节点）
```

**纠偏记录**: 初次运行发现 Bottom 学生正确率太低（9%），原因是 ability_score 阈值太高。
调整 `diff_penalty` 系数后正确率回升到合理水平。

---

## Step 2: TDD 算法核心逻辑实现阶段

### Prompt 2.1: DINA 模型理论确认

```
我在做一个基于 DINA 模型的认知诊断算法,先帮我确认数学公式：

DINA (Deterministic Inputs, Noisy AND gate) 模型:
- 学生i对题目j的理想反应 η_ij = ∏ α_ik ^ q_jk (掌握所有考查知识点的连乘积)
- 观测概率 P(X=1 | η) = (1-s_j)^η · g_j^(1-η)

我需要实现以下函数:
1. simple_mastery(student_id): 对每个知识点k，统计"含k且学生做对" / "含k"中的比例
2. dina_diagnose(student_id): DINA模型的极大似然估计α向量
3. find_weak_points(student_id, n=5): 找出掌握最差的n个知识点
4. recommend_questions(student_id, n=5): 推荐n道针对性题目

先用伪代码写出逻辑，再翻译成 Python。
```

**纠偏记录 1**: AI 在 `dina_diagnose` 中直接用 Python float 做概率乘法，但大量 0~1 乘积累后下溢。
我指出了数值稳定性问题，将公式改为对数空间：用 `log-prob` 求和替代 `prob` 连乘。

**纠偏记录 2**: LLM 在 `slips/guesses` 估计时直接用了 `(正确人数/总人数)`，这导致每个题目只有全局参数，
缺乏对不同学生的区分度。我加入了权重因子，用滑动窗口统计不同能力带的学生表现。

### Prompt 2.2: TDD 测试驱动开发

```
现在对 algorithm.py 写6个测试用例：

1. TC-1: 简易诊断 - Top学生应有 ≥1个掌握率>70%的知识点
2. TC-2: DINA诊断 - 优等生整体掌握率 > 困难生
3. TC-3: 弱点检测 - 后进生返回5个弱点，全部<70%
4. TC-4: 推荐 - 返回1-5个有效题目ID
5. TC-5: 边界 - 不存在学生返回空
6. TC-6: 雷达 - 类别聚合值在[0,1]范围

用 pytest 框架（或直接用 assert 在 __main__ 块），确保每个用例有清晰的输入、期望输出。
```

**纠偏记录**: TC-6 失败是因为 SQLite 不支持 `nvl()`（Oracle 方言）。我让 AI 换成 `COALESCE`。

---

## Step 3: 集成 & E2E 端到端测试阶段

### Prompt 3.1: Flask API 设计

```
现在是前后端集成阶段，请设计 Flask REST API：

端点为：
- GET /api/students → 学生列表
- GET /api/students/<id> → 学生详情+诊断结果
- GET /api/knowledge_points → 知识点树
- GET /api/graph → 知识图谱 (vis.js 格式)
- GET /api/questions?kp_id=X → 题目筛选
- GET /api/recommend/<id> → 推荐习题
- GET /api/advice/<id> → AI 学习建议（调LLM）
- GET /api/diagnose/<id> → 完整诊断报告

额外要求：
- 用 Flask send_from_directory 服务静态前端文件
- 数据库连接用 with 或手动 close 避免泄漏（SQLite 无连接池）
- AI 建议用本地 DeepSeek V4 Pro proxy
- JSON 返回中文字段保持 UTF-8 编码
```

**纠偏记录**: AI 在 `/api/advice` 中调用 LLM 时如果网络不可达会 500 崩溃。
我加入 fallback 逻辑：LLM 失败时返回预置的模板建议，并标记 `fallback: true`。

### Prompt 3.2: 前端 SPA 交互设计

```
在 HTML/CSS/JS（无框架）中实现4个 Tab：

1. 学生概览: 下拉选学生 → ECharts 雷达图(5维度) + 薄弱点列表
2. 知识图谱: vis.js 力导向图(30节点+24边)
3. 智能诊断: 聊天框 → 发送消息 → AI 回复(调用 API，解析关键词)
4. 学习报告: 选择学生 → 生成完整报告(含 AI 建议)

要求：
- 深色主题（#0d1117 底色，GitHub Dark 风格）
- 响应式布局，手机也能看
- 聊天框支持回车发送
- AI 对话支持自然语言："弱项"、"推荐"、"报告" 自动路由
```

**纠偏记录**: Chat 对话初始状态为空，用户不知如何操作。AI 建议加 welcome 消息。
我在对话开头加入引导语："👋 你好！我是 AI 辅导助手……" 有效降低使用门槛。

### Prompt 3.3: E2E 全链路测试

```
完成集成后做 E2E 验证：
1. 访问 http://localhost:5000 → 页面正常加载
2. 选择学生 → 雷达图出现 → 薄弱知识点显示
3. 切换到图谱 Tab → vis.js 渲染30个节点
4. 切换到对话 Tab → 选学生 → 输入"弱项" → 返回分析结果
5. 切换到报告Tab → 选学生 → 生成HTML报告
```

**纠偏记录**: E2E 测试时 vis.js 图谱不显示，原因是 CDN 加载超时。
我在 index.html 中加入 crossorigin="anonymous" 属性解决跨域问题。

---

## Prompt 技巧总结

| 原则 | 说明 |
|------|------|
| **分阶段** | 不要一次性把所有需求喂给 AI；分 SDD → TDD → E2E 三步走 |
| **先理论后实践** | 算法实现前，先让 AI 确认数学公式和数据结构正确 |
| **数值鲁棒** | 概率计算注意下溢，主动要求对数空间 |
| **Fallback** | 所有外部调用（LLM/API）必须有降级方案 |
| **审查变量遮蔽** | AI 容易在循环中覆盖同名变量，必须逐行审查关键逻辑 |
| **交互引导** | 前端空状态必须给提示，避免用户困惑 |
