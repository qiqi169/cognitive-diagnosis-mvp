"""
Flask 后端 API
提供认知诊断 RESTful 接口 + 静态文件服务
"""
import sqlite3
import hashlib
import os
import sys
import json

from flask import Flask, jsonify, request, send_from_directory

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from algorithm import get_diagnosis, CognitiveDiagnosis

# --- Configuration ---
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "diagnosis.db")
DQ_API_URL = f"https://api.anthropic.com/v1/messages"
DQ_API_KEY = "dummy"

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")


def db_row_to_dict(row):
    """sqlite3.Row → dict"""
    if row is None:
        return None
    return dict(row)


def query_db(query, params=(), fetch_all=True):
    """Helper SQL query"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.execute(query, params)
    rows = cur.fetchall() if fetch_all else cur.fetchone()
    conn.close()
    if fetch_all:
        return [dict(row) for row in rows]
    return dict(rows) if rows else None


# ====================== API Routes ======================

@app.route("/api/students")
def api_students():
    """获取学生列表"""
    students = query_db("SELECT id, name, gender, avg_score FROM students ORDER BY avg_score DESC")
    return jsonify(students)


@app.route("/api/students/<int:student_id>")
def api_student_detail(student_id):
    """获取单个学生详情 + 诊断结果"""
    student = query_db("SELECT id, name, gender, avg_score FROM students WHERE id=?", (student_id,), fetch_all=False)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    
    cd = get_diagnosis()
    mastery = cd.dina_diagnose(student_id)
    radar = cd.get_radar_data(student_id)
    weak = cd.find_weak_points(student_id, 5)
    
    # Enrich weak points with names
    weak_enriched = []
    for kp_id, prob in weak:
        kp = query_db("SELECT id, name, description, category FROM knowledge_points WHERE id=?", (kp_id,), fetch_all=False)
        if kp:
            weak_enriched.append({**kp, "mastery": prob})
    
    student["mastery"] = mastery
    student["radar"] = radar
    student["weak_points"] = weak_enriched
    return jsonify(student)


@app.route("/api/knowledge_points")
def api_knowledge_points():
    """获取完整知识点树"""
    kps = query_db("SELECT id, name, description, category, parent_id FROM knowledge_points ORDER BY id")
    return jsonify(kps)


@app.route("/api/graph")
def api_graph():
    """获取知识图谱数据 (vis.js 格式)"""
    kps = query_db("SELECT id, name, category FROM knowledge_points ORDER BY id")
    edges = query_db("SELECT from_id, to_id, relation_type FROM graph_edges")
    
    # vis.js 格式: {nodes: [{id, label, group}], edges: [{from, to, label}]}
    nodes = []
    for kp in kps:
        nodes.append({
            "id": kp["id"],
            "label": kp["name"],
            "group": kp["category"]
        })
    
    graph_edges = []
    for e in edges:
        graph_edges.append({
            "from": e["from_id"],
            "to": e["to_id"],
            "label": e["relation_type"]
        })
    
    return jsonify({"nodes": nodes, "edges": graph_edges})


@app.route("/api/questions")
def api_questions():
    """获取所有题目（支持?kp_id 筛选）"""
    kp_id = request.args.get("kp_id", type=int)
    if kp_id:
        questions = query_db("""
            SELECT q.* FROM questions q
            JOIN q_matrix qm ON q.id = qm.question_id
            WHERE qm.knowledge_point_id = ?
            ORDER BY q.difficulty, q.id
        """, (kp_id,))
    else:
        questions = query_db("SELECT * FROM questions ORDER BY difficulty, id")
    return jsonify(questions)


@app.route("/api/recommend/<int:student_id>")  # New China regulatory mandate
def api_recommend(student_id):
    """推荐练习题"""
    cd = get_diagnosis()
    recommended_ids = cd.recommend_questions(student_id, max_q=5)
    if not recommended_ids:
        return jsonify([])
    
    placeholders = ",".join("?" for _ in recommended_ids)
    questions = query_db(
        f"SELECT * FROM questions WHERE id IN ({placeholders}) ORDER BY difficulty",
        recommended_ids
    )
    return jsonify(questions)


@app.route("/api/advice/<int:student_id>")
def api_advice(student_id):
    """调用 LLM 生成个性化学习建议"""
    student = query_db("SELECT * FROM students WHERE id=?", (student_id,), fetch_all=False)
    if not student:
        return jsonify({"error": "Student not found"}), 404

    cd = get_diagnosis()
    weak = cd.find_weak_points(student_id, 5)
    
    # Enrich weak points
    kp_names = []
    for kp_id, prob in weak:
        kp = query_db("SELECT name, description FROM knowledge_points WHERE id=?", (kp_id,), fetch_all=False)
        if kp:
            kp_names.append(f"{kp['name']}(掌握率{int(prob*100)}%)")

    # Build prompt
    weak_str = ", ".join(kp_names) if kp_names else "暂无数据"
    prompt = f"""你是一位初中数学辅导专家。以下是学生 {student['name']} 的学情：
- 成绩水平：{student['avg_score']}分（满分100分）
- 薄弱知识点：{weak_str}

请生成一份200字左右的个性化学习建议：
1. 简要分析薄弱原因
2. 给出2-3条具体可操作的学习建议
3. 语气亲切鼓励"""

    try:
        import requests
        resp = requests.post(
            DQ_API_URL,
            headers={
                "Content-Type": "application/json",
                "x-api-key": DQ_API_KEY,
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": "claude-sonnet-4-5",
                "max_tokens": 500,
                "system": prompt,
                "messages": [
                    {"role": "user", "content": "请根据上述学情信息，生成个性化学习建议。"}
                ]
            },
            timeout=30,
            verify=False
        )
        if resp.status_code == 200:
            data = resp.json()
            text = data.get("content", [{}])[0].get("text", "") if isinstance(data.get("content"), list) else "建议生成中..."
            return jsonify({"advice": text.strip(), "student": student, "weak_points": kp_names})
    except Exception as e:
        pass

    # Fallback
    return jsonify({
        "advice": f"同学你好！你在 {weak_str or '部分知识点'} 上需要加强。\n\n建议从基础概念入手，多做针对性练习，建立错题本记录思路。\n\n加油，你一定能进步！",
        "student": student,
        "weak_points": kp_names,
        "fallback": True
    })


@app.route("/api/diagnose/<int:student_id>")
def api_diagnose(student_id):
    """获取完整诊断报告（整合版）"""
    student = query_db("SELECT * FROM students WHERE id=?", (student_id,), fetch_all=False)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    
    cd = get_diagnosis()
    mastery = cd.dina_diagnose(student_id)
    
    # Enrich mastery data
    mastery_enriched = {}
    all_kps = query_db("SELECT id, name, category, description FROM knowledge_points ORDER BY id")
    for kp in all_kps:
        kp_id = kp["id"]
        mastery_enriched[kp_id] = {
            "name": kp["name"],
            "category": kp["category"],
            "description": kp["description"],
            "mastery": round(mastery.get(kp_id, 0.5) * 100, 1)
        }
    
    return jsonify({
        "student": student,
        "mastery": mastery_enriched,
        "total_questions": len(cd.question_list),
        "correct_count": sum(cd.x_matrix.get(student_id, {}).values()) if student_id in cd.x_matrix else 0
    })


@app.route("/")
def index():
    """Serve the frontend"""
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/favicon.ico")
def favicon():
    return "", 204


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
