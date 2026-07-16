# 架构设计文档

## 1. PRD 摘要

智能化认知诊断系统是一个基于认知诊断算法（DINA模型）和 AI 大模型的初中数学个性化学习诊断工具。

**核心价值**：
- 通过学生的选择题作答数据（X矩阵），结合题目-知识点关联（Q矩阵），
  自动估计学生对30个知识点的掌握概率
- 用雷达图、知识图谱、自然语言对话三种方式呈现诊断结果
- 调用 AI 大模型生成个性化学习建议

**技术栈**：
- 数据: SQLite
- 算法: Python (DINA模型)
- 后端: Flask (REST API)
- 前端: HTML/CSS/JS + ECharts + vis.js
- AI: DeepSeek V4 Pro

## 2. ER 图（Mermaid）

```mermaid
erDiagram
    KNOWLEDGE_POINTS {
        int id PK
        string name
        string description
        string category
        int parent_id FK
    }
    QUESTIONS {
        int id PK
        string question_text
        string option_a
        string option_b
        string option_c
        string option_d
        string correct_answer
        int difficulty
    }
    Q_MATRIX {
        int id PK
        int question_id FK
        int knowledge_point_id FK
    }
    STUDENTS {
        int id PK
        string name
        string gender
        int avg_score
    }
    ANSWERS_X_MATRIX {
        int student_id FK
        int question_id FK
        int score
    }
    GRAPH_EDGES {
        int id PK
        int from_id FK
        int to_id FK
        string relation_type
    }

    KNOWLEDGE_POINTS ||--o{ KNOWLEDGE_POINTS : "parent_id"
    KNOWLEDGE_POINTS ||--o{ Q_MATRIX : "references"
    QUESTIONS ||--o{ Q_MATRIX : "references"
    STUDENTS ||--o{ ANSWERS_X_MATRIX : "answers"
    QUESTIONS ||--o{ ANSWERS_X_MATRIX : "answered in"
    KNOWLEDGE_POINTS ||--o{ GRAPH_EDGES : "source"
    KNOWLEDGE_POINTS ||--o{ GRAPH_EDGES : "target"
```

## 3. 系统架构图

```mermaid
graph TD
    A[用户浏览器] -->|HTTP| B[Flask API :5000]
    B -->|SQL查询| C[(SQLite DB)]
    B -->|调用算法| D[DINA Diagnosis Engine]
    B -->|调用LLM| E[DeepSeek V4 Pro Proxy]
    
    subgraph 后端
        B
        D
    end
    
    subgraph 数据层
        C
    end
    
    subgraph AI服务
        E
    end
    
    subgraph 前端
        A -->|ECharts| F[雷达图]
        A -->|vis.js| G[知识图谱]
        A -->|Chat| H[诊断对话]
    end
```

## 4. 技术选型说明

| 选项 | 技术 | 原因 |
|------|------|------|
| 数据库 | SQLite | 零配置、文件型、适合 Demo 部署 |
| 后端框架 | Flask | 轻量 Python API，与算法层共享语言 |
| 认知模型 | DINA | 适合选择题诊断，区分失误/猜测 |
| 雷达图 | ECharts | 专业可视化+中文友好 |
| 图谱 | vis.js | 力导向布局+交互简单 |
| LLM | DeepSeek V4 Pro | 1M上下文+成本极低 |
| 部署 | 单进程 | MVP 无容器化需求 |
