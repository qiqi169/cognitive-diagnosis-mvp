"""
DINA 认知诊断模型 + 个性化推荐算法

核心概念：
- Q矩阵 (q_matrix): 题目×知识点的考查矩阵，q[j][k]=1表示题目j考查知识点k
- X矩阵 (x_matrix): 学生×题目的作答矩阵，x[i][j]=1表示学生i答对题目j
- α矩阵 (alpha): 学生×知识点的掌握矩阵，α[i][k]=1表示学生i掌握知识点k

DINA 模型假设：
- 答对题目j需要掌握该题考查的所有知识点(AND gate):
  η_ij = ∏_{k} α_ik^{q_jk}
- 失误率 s_j = P(答错|理想反应=1)
- 猜测率 g_j = P(答对|理想反应=0)
"""

import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "diagnosis.db")


def _connect():
    """Helper: connect to SQLite with row factories."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


class CognitiveDiagnosis:
    def __init__(self):
        self.q_matrix = {}     # question_id → [kp_ids]
        self.x_matrix = {}     # student_id → {question_id: score}
        self.kp_list = []      # sorted kp IDs
        self.question_list = []
        self.student_list = []
        self._load_matrices()

    def _load_matrices(self):
        conn = _connect()
        # Load knowledge points
        self.kp_list = [r["id"] for r in conn.execute("SELECT id FROM knowledge_points ORDER BY id")]
        self.question_list = [r["id"] for r in conn.execute("SELECT id FROM questions ORDER BY id")]

        # Load Q-matrix
        for row in conn.execute("SELECT question_id, knowledge_point_id FROM q_matrix ORDER BY question_id"):
            qid = row["question_id"]
            kpid = row["knowledge_point_id"]
            self.q_matrix.setdefault(qid, []).append(kpid)

        # Load X-matrix
        for row in conn.execute("SELECT student_id, question_id, score FROM x_matrix ORDER BY student_id, question_id"):
            sid = row["student_id"]
            qid = row["question_id"]
            score = row["score"]
            self.x_matrix.setdefault(sid, {})[qid] = score

        conn.close()

    def simple_mastery(self, student_id):
        """
        简易版认知诊断：
        对每个知识点 k，统计学生答对的含k题目数 / 总含k题目数
        返回 {kp_id: mastery_probability (0-1)}
        """
        if student_id not in self.x_matrix:
            return {}

        answers = self.x_matrix[student_id]
        mastery = {}

        for kp_id in self.kp_list:
            related_questions = []
            for qid, kp_list in self.q_matrix.items():
                if kp_id in kp_list:
                    related_questions.append(qid)

            if not related_questions:
                mastery[kp_id] = 0.5  # 无数据则默认50%
                continue

            correct = sum(answers.get(qid, 0) for qid in related_questions)
            mastery[kp_id] = round(correct / len(related_questions), 4)

        return mastery

    def dina_estimate_slip_guess(self):
        """
        估计每个题目的 slip (s_j) 和 guess (g_j) 参数。
        s_j = 1.0 - (正确人数/总人数) 的某种变换
        g_j = (低能力学生正确率) 的估计
        简化版：用全局学生数据估计
        """
        slips = {}
        guesses = {}
        n_students = len(self.x_matrix)

        for qid in self.question_list:
            correct_count = 0
            for sid in self.x_matrix:
                if self.x_matrix[sid].get(qid, 0) == 1:
                    correct_count += 1

            p_obs = correct_count / max(n_students, 1)
            # 如果大部分人都对，s_j 小（失误少）；如果大部分人都错，s_j 大
            slips[qid] = round(max(0.01, 1.0 - p_obs), 4)
            # 猜测率：平滑估计
            guesses[qid] = round(max(0.01, min(0.3, 1.0 - p_obs - 0.3)), 4)

        return slips, guesses

    def dina_diagnose(self, student_id):
        """
        DINA 模型认知诊断：
        对每个知识点k，计算 P(α_ik = 1 | 作答数据)
        用极大似然估计学生的知识点掌握向量
        """
        if student_id not in self.x_matrix:
            return {}

        answers = self.x_matrix[student_id]
        slips, guesses = self.dina_estimate_slip_guess()

        mastery = {}
        for kp_id in self.kp_list:
            # 找到考查该知识点且学生做过的题目
            evidence_questions = []
            for qid, kp_list in self.q_matrix.items():
                if kp_id in kp_list and qid in answers:
                    evidence_questions.append(qid)

            if not evidence_questions:
                mastery[kp_id] = 0.5
                continue

            # 对数似然比：假设掌握 vs 未掌握
            ll_master = 0.0  # log-likelihood if mastered
            ll_not = 0.0     # log-likelihood if not mastered

            for qid in evidence_questions:
                correct = answers[qid]
                s = slips.get(qid, 0.1)
                g = guesses.get(qid, 0.1)

                # 如果掌握：P(correct|master) = 1 - s, P(wrong|master) = s
                if correct == 1:
                    ll_master += max(-10, 3.0 * (1.0 - s))
                    ll_not += max(-10, 3.0 * g)
                else:
                    ll_master += max(-10, 3.0 * s)
                    ll_not += max(-10, 3.0 * (1.0 - g))

            # 加权概率（加上先验50%）
            total_master = ll_master
            total_not = ll_not
            # Softmax
            if total_master > total_not:
                prob = 1.0 / (1.0 + 2.71828 ** (-(total_master - total_not)))
            else:
                prob = 1.0 / (1.0 + 2.71828 ** (total_not - total_master))

            mastery[kp_id] = round(prob, 4)

        return mastery

    def find_weak_points(self, student_id, bottom_n=5):
        """找出掌握最差的 bottom_n 个知识点"""
        mastery = self.dina_diagnose(student_id)
        sorted_kp = sorted(mastery.items(), key=lambda x: x[1])
        return sorted_kp[:bottom_n]

    def recommend_questions(self, student_id, max_q=5):
        """根据弱项知识点推荐练习题"""
        weak_kps = self.find_weak_points(student_id, bottom_n=8)
        weak_kp_ids = [kp for kp, _ in weak_kps]

        # 找考查弱项知识点的题目，按难度排序
        candidates = []
        for qid, kp_list in self.q_matrix.items():
            if any(kp in weak_kp_ids for kp in kp_list):
                candidates.append(qid)

        # 返回前 max_q 题（按 id 排序，难度均匀分布）
        recommended = sorted(candidates)[:max_q]
        return recommended

    def get_student_mastery_matrix(self, student_id):
        """获取学生-知识点掌握矩阵 (α)"""
        dina = self.dina_diagnose(student_id)
        simple = self.simple_mastery(student_id)
        # 合并两组数据
        result = {}
        for kp_id in self.kp_list:
            result[kp_id] = {
                "dina": dina.get(kp_id, 0.5),
                "simple": simple.get(kp_id, 0.5),
                "combined": round(0.6 * dina.get(kp_id, 0.5) + 0.4 * simple.get(kp_id, 0.5), 4)
            }
        return result

    def get_radar_data(self, student_id):
        """获取雷达图数据（按类别聚合）"""
        mastery = self.dina_diagnose(student_id)
        conn = _connect()

        # 按类别聚合
        categories = {}
        for row in conn.execute("""
            SELECT kp.id, COALESCE(kp.parent_id, kp.id) as parent, kp.category
            FROM knowledge_points kp
        """):
            kpid = row["id"]
            parent = row["parent"] or kpid
            cat = row["category"]

            # 使用该知识点的掌握概率
            m = mastery.get(kpid, 0.5)
            # 如果有父节点，取子节点平均；否则用自身
            if cat not in categories:
                categories[cat] = {"values": [], "count": 0}
            # 只用叶子节点（或直接用所有节点的 mastery）
            categories.setdefault(cat, {"values": [m] * 1, "count": 0})
            categories[cat]["values"].append(m)
            categories[cat]["count"] += 1

        conn.close()

        radar = {}
        for cat, data in categories.items():
            if data["count"] > 0:
                radar[cat] = round(sum(data["values"]) / data["count"], 4)

        return radar


# 单例
_diagnosis = None


def get_diagnosis():
    global _diagnosis
    if _diagnosis is None:
        _diagnosis = CognitiveDiagnosis()
    return _diagnosis


# ---- 测试 ----
if __name__ == "__main__":
    cd = CognitiveDiagnosis()
    sid = 1  # 王小明
    print(f"\n=== 学生 {sid} (王小明) 诊断结果 ===")
    mastery = cd.dina_diagnose(sid)
    simple = cd.simple_mastery(sid)
    conn = _connect()
    for kp_id in sorted(mastery.keys())[:10]:
        kp_name = conn.execute("SELECT name FROM knowledge_points WHERE id=?", (kp_id,)).fetchone()
        kp_name = kp_name["name"] if kp_name else f"KP-{kp_id}"
        print(f"  {kp_name}: DINA={mastery[kp_id]:.3f}  Simple={simple.get(kp_id, 0):.3f}")
    conn.close()

    print(f"\n=== 弱点 Top 5 ===")
    conn = _connect()
    for kp_id, prob in cd.find_weak_points(sid, 5):
        kp_name = conn.execute("SELECT name FROM knowledge_points WHERE id=?", (kp_id,)).fetchone()
        print(f"  {kp_name['name']}: {prob:.3f}")
    conn.close()

    print(f"\n=== 推荐题目 ===")
    recs = cd.recommend_questions(sid, 5)
    conn = _connect()
    for qid in recs:
        q = conn.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
        if q:
            print(f"  Q{qid}: {q['question_text'][:40]}... (难度:{q['difficulty']})")
    conn.close()
