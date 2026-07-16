"""
30个初三数学知识点 + 图谱关系定义
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagnosis.db")

KNOWLEDGE_POINTS = [
    # id, name, description, category, parent_id (null = root)
    # === 代数 (10个) ===
    (1, "实数与运算", "掌握实数的分类、绝对值、平方根、立方根及四则运算", "代数", None),
    (2, "代数式", "理解代数式概念，整式加减乘除、因式分解", "代数", 1),
    (3, "一元一次方程", "解一元一次方程及实际应用", "代数", 2),
    (4, "二元一次方程组", "代入消元、加减消元法解二元一次方程组", "代数", 2),
    (5, "一元二次方程", "公式法、配方法、因式分解法，韦达定理", "代数", 2),
    (6, "分式方程", "解分式方程及增根检验", "代数", 2),
    (7, "不等式与不等式组", "一元一次不等式及其解集、不等式组", "代数", 2),
    (8, "平面直角坐标系", "坐标概念、点与坐标关系、平移变换", "代数", 1),
    (9, "一次函数", "函数概念、图像、性质、待定系数法", "代数", 8),
    (10, "反比例函数", "反比例函数定义、图像、性质", "代数", 8),
    (11, "二次函数", "二次函数解析式、图像、顶点、对称轴、单调性", "代数", 8),

    # === 几何 (12个) ===
    (12, "线与角", "线段、射线、直线；角的概念、余角、补角、对顶角", "几何", None),
    (13, "相交线与平行线", "平行公理、平行线判定与性质、命题定理", "几何", 12),
    (14, "三角形基础", "三角形三边关系、内角和、外角、分类", "几何", 12),
    (15, "全等三角形", "SSS、SAS、ASA、AAS、HL判定法", "几何", 14),
    (16, "等腰三角形", "等腰三角形性质与判定、等边三角形", "几何", 14),
    (17, "直角三角形", "勾股定理、30°角性质、斜中线定理", "几何", 14),
    (18, "相似三角形", "相似判定(AA SAS SSS)、相似性质、比例线段", "几何", 14),
    (19, "四边形", "平行四边形、矩形、菱形、正方形的判定与性质", "几何", 12),
    (20, "圆", "圆的对称性、垂径定理、圆心角、圆周角、切线", "几何", 12),

    # === 统计与概率 (4个) ===
    (21, "数据的收集与整理", "普查、抽样、频数分布表与直方图", "统计概率", None),
    (22, "数据的描述与分析", "平均数、中位数、众数、方差、标准差", "统计概率", 21),
    (23, "概率初步", "必然事件、随机事件、概率定义、列举法", "统计概率", 21),
    (24, "概率的计算", "列表法、树状图法求概率", "统计概率", 23),

    # === 综合 (6个) ===
    (25, "方程与不等式综合", "多知识点融合：方程+不等式建模解题", "综合", None),
    (26, "函数综合", "一次+二次+反比例函数的图像与性质综合", "综合", 25),
    (27, "几何综合", "三角形+四边形+圆综合作图证明", "综合", 25),
    (28, "代几综合", "坐标系内几何证明与计算", "综合", 25),
    (29, "统计概率综合", "数据分析+概率计算综合应用", "综合", 25),
    (30, "实际应用题", "工程、行程、销售等应用题建模求解", "综合", 25),
]

# 知识图谱的边（知识点间的关系）
# 格式：(from_id, to_id, relation_type)
# relation_type: 'prerequisite'(前置依赖), 'related'(相关), 'parent'(父子)
GRAPH_EDGES = [
    # 父子关系（已经在 parent_id 中体现，这里是前置依赖）
    (3, 2, "prerequisite"),     # 一元一次方程 ← 代数式
    (4, 3, "prerequisite"),     # 二元一次 ← 一元一次
    (5, 3, "prerequisite"),     # 一元二次 ← 一元一次
    (5, 2, "prerequisite"),     # 一元二次 ← 因式分解
    (6, 3, "prerequisite"),     # 分式方程 ← 一元一次
    (7, 3, "prerequisite"),     # 不等式 ← 一元一次
    (9, 8, "prerequisite"),     # 一次函数 ← 坐标系
    (11, 9, "prerequisite"),    # 二次函数 ← 一次函数
    (15, 14, "prerequisite"),   # 全等 ← 三角形基础
    (16, 15, "prerequisite"),   # 等腰 ← 全等
    (17, 15, "prerequisite"),   # 直角 ← 全等
    (18, 15, "prerequisite"),   # 相似 ← 全等
    (19, 15, "prerequisite"),   # 四边形 ← 全等
    (20, 14, "prerequisite"),   # 圆 ← 三角形基础
    (22, 21, "prerequisite"),   # 数据分析 ← 数据收集
    (24, 23, "prerequisite"),   # 概率计算 ← 概率基础

    # 相关关系
    (27, 28, "related"),        # 几何综合 ←→ 代几综合
    (26, 11, "related"),        # 函数综合 ←→ 二次函数
    (27, 18, "related"),        # 几何综合 ←→ 相似三角形
    (28, 8, "related"),         # 代几综合 ←→ 坐标系
    (30, 3, "related"),         # 应用题 ←→ 一元一次
    (30, 5, "related"),         # 应用题 ←→ 一元二次
    (17, 28, "related"),        # 直角三角形 ←→ 代几综合
    (15, 5, "related"),         # 全等 ←→ 一元二次(几何量)
]


def create_db():
    """创建知识点表 + 图谱边表"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_points (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT,
            parent_id INTEGER,
            FOREIGN KEY (parent_id) REFERENCES knowledge_points(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS graph_edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id INTEGER NOT NULL,
            to_id INTEGER NOT NULL,
            relation_type TEXT NOT NULL,
            FOREIGN KEY (from_id) REFERENCES knowledge_points(id),
            FOREIGN KEY (to_id) REFERENCES knowledge_points(id)
        )
    """)

    # 插入知识点
    c.executemany(
        "INSERT OR REPLACE INTO knowledge_points (id, name, description, category, parent_id) VALUES (?, ?, ?, ?, ?)",
        KNOWLEDGE_POINTS
    )
    print(f"  + {len(KNOWLEDGE_POINTS)} knowledge points inserted")

    # 插入图谱边
    c.executemany(
        "INSERT OR REPLACE INTO graph_edges (from_id, to_id, relation_type) VALUES (?, ?, ?)",
        GRAPH_EDGES
    )
    print(f"  + {len(GRAPH_EDGES)} graph edges inserted")

    conn.commit()
    conn.close()
    print(f"  -> {DB_PATH} created")


if __name__ == "__main__":
    create_db()
