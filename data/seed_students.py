"""
10个模拟学生 + 作答矩阵（X矩阵）
模拟不同学力水平的学生，生成有区分度的答题数据
"""
import sqlite3
import os
import random

random.seed(42)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagnosis.db")

# 学生信息
STUDENTS = [
    (1, "王小明", "男", 90),   # 优等生
    (2, "李小花", "女", 88),   # 优等生
    (3, "张子涵", "男", 78),   # 中上等
    (4, "刘思雨", "女", 75),   # 中等
    (5, "陈浩宇", "男", 68),   # 中等偏下
    (6, "赵雨晨", "女", 62),   # 中下
    (7, "周文博", "男", 55),   # 后进生
    (8, "吴佳琪", "女", 52),   # 后进生
    (9, "郑子轩", "男", 45),   # 困难生
    (10, "林小萱", "女", 42),  # 困难生
]


def generate_answer(ability_score, difficulty):
    """
    根据学生能力分数和题目难度生成作答结果。
    能力分 / 100 映射到概率空间：
    - 90分→简单题正确率~95%, 难题~75%
    - 60分→简单题正确率~70%, 难题~40%
    - 40分→简单题正确率~50%, 难题~20%
    """
    base_prob = ability_score / 100.0  # 基础能力概率
    diff_penalty = {1: 0.05, 2: 0.15, 3: 0.25}
    prob = base_prob - diff_penalty.get(difficulty, 0.1)
    prob = max(0.1, min(0.95, prob))
    return random.random() < prob


def create_students():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            gender TEXT,
            avg_score INTEGER
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            is_correct INTEGER DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    # Also create x_matrix to store answer correctness
    # x_matrix[i][j] = 1 if student i answered question j correctly
    c.execute("""
        CREATE TABLE IF NOT EXISTS x_matrix (
            student_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            score INTEGER DEFAULT 0,
            PRIMARY KEY (student_id, question_id),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    # Get question IDs and difficulties
    c.execute("SELECT id, difficulty FROM questions ORDER BY id")
    questions = c.fetchall()

    total = len(questions)

    for s_id, name, gender, ability in STUDENTS:
        c.execute("INSERT OR REPLACE INTO students (id, name, gender, avg_score) VALUES (?, ?, ?, ?)",
                  (s_id, name, gender, ability))

        correct_count = 0
        for q_id, difficulty in questions:
            correct = generate_answer(ability, difficulty)
            c.execute("INSERT OR REPLACE INTO answers (student_id, question_id, is_correct) VALUES (?, ?, ?)",
                      (s_id, q_id, 1 if correct else 0))
            c.execute("INSERT OR REPLACE INTO x_matrix (student_id, question_id, score) VALUES (?, ?, ?)",
                      (s_id, q_id, 1 if correct else 0))
            if correct:
                correct_count += 1

        print(f"  + {name} ({gender}, avg={ability}): {correct_count}/{total} correct ({100*correct_count//total}%)")

    conn.commit()
    conn.close()
    print(f"  -> {len(STUDENTS)} students with answer data created")


if __name__ == "__main__":
    create_students()
