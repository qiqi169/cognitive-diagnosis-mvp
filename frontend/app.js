// 智能化认知诊断 MVP - 前端交互逻辑
const API = "/api";
let currentStudent = null;

// ============ Tab Switching ============
function switchTab(name) {
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.getElementById("panel-" + name).classList.add("active");
  document.getElementById("tab-" + name).classList.add("active");

  if (name === "graph") initGraph();
  if (name === "diagnose") initChatStudents();
  if (name === "report") initReportStudents();
}

// ============ Student Select ============
async function initStudentSelect() {
  const resp = await fetch(API + "/students");
  const students = await resp.json();
  const selectors = ['student-select', 'chat-student', 'report-student'];
  selectors.forEach(id => {
    const sel = document.getElementById(id);
    if (!sel) return;
    sel.innerHTML = '<option value="">-- 请选择学生 --</option>' +
      students.map(s => '<option value="' + s.id + '">' + s.name + ' (' + s.avg_score + '分)</option>').join("");
  });
}

// ============ Tab 1: Overview ============
async function loadStudentData() {
  const id = document.getElementById("student-select").value;
  if (!id) return;
  currentStudent = id;
  
  const resp = await fetch(API + "/students/" + id);
  const data = await resp.json();
  
  document.getElementById("student-avg").textContent = data.avg_score + "分";
  loadRadar(data.radar);
  loadWeakList(data.weak_points);
}

function loadRadar(radar) {
  const chart = echarts.init(document.getElementById("radar-chart"));
  const cats = Object.keys(radar);
  const values = Object.values(radar).map(v => +(v * 100).toFixed(1));
  
  chart.setOption({
    tooltip: {},
    radar: {
      indicator: cats.map(c => ({name: c, max: 100})),
      shape: 'polygon',
      center: ['50%','55%'],
      radius:'75%',
      axisName: {color:'#c9d1d9', fontSize: 12},
      splitArea: {areaStyle: {color:['#161b22','#1f2937']}}
    },
    series: [{
      type: 'radar',
      data: [{value: values, name: '掌握率(%)',
        areaStyle: {color:'rgba(88,166,255,0.2)'},
        lineStyle: {color:'#58a6ff',width:2},
        itemStyle: {color:'#58a6ff'}
      }]
    }]
  });
}

function loadWeakList(weak) {
  const el = document.getElementById("weak-list");
  const textColors = ['#f85149','#f0883e','#f0883e','#e3b341','#e3b341'];
  el.innerHTML = weak.map((w, i) =>
    '<div class="weak-item"><span class="name">' + w.name + '</span>' +
    '<span class="mastery" style="color:' + (textColors[i] || '#f85149') + '">' +
    Math.round(w.mastery * 100) + '%</span></div>'
  ).join("");
}

// ============ Tab 2: Graph ============
let graphNetwork = null;
async function initGraph() {
  if (graphNetwork) return;
  const resp = await fetch(API + "/graph");
  const data = await resp.json();
  
  const colors = { '代数': '#58a6ff', '几何': '#3fb950', '统计概率': '#8b949e', '综合': '#e3b341' };
  const nodes = new vis.DataSet(data.nodes.map(n => ({...n, color: {background: colors[n.group] || '#c9d1d9', border: '#30363d'}, font: {color: '#c9d1d9', size: 13}})));
  const edges = new vis.DataSet(data.edges.map(e => ({...e, color: {color: '#30363d', opacity: 0.6}})));
  
  const container = document.getElementById("graph-viz");
  graphNetwork = new vis.Network(container, {nodes, edges}, {
    physics: {solver: 'forceAtlas2Based', timestep: 0.3, stabilization: {iterations: 200}},
    interaction: {hover: true, zoomView: true, dragView: true},
    edges: {arrows: {to: {enabled: true, scaleFactor: 0.5}}}
  });
}

// ============ Tab 3: Chat ============
async function initChatStudents() {
  const resp = await fetch(API + "/students");
  const students = await resp.json();
  const sel = document.getElementById("chat-student");
  sel.innerHTML = '<option value="">-- 选定诊断目标学生 --</option>' +
    students.map(s => '<option value="' + s.id + '">' + s.name + '</option>').join("");
}

function refreshChatStudent() {
  const id = document.getElementById("chat-student").value;
  if (id) currentStudent = id;
}

function addMessage(text, isUser) {
  const msgs = document.getElementById("chat-messages");
  const div = document.createElement("div");
  div.className = "msg " + (isUser ? "user" : "bot");
  div.textContent = text;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

async function sendMessage() {
  const input = document.getElementById("chat-input");
  const query = input.value.trim();
  if (!query) return;
  
  addMessage(query, true);
  input.value = "";
  
  if (!currentStudent) {
    addMessage("请先在右上角选择一位学生，我才能进行诊断分析。", false);
    return;
  }
  
  // Analyze query: detect intent
  const qLower = query.toLowerCase();
  
  if (qLower.includes("弱") || qLower.includes("差") || qLower.includes("不行") || qLower.includes("诊断")) {
    addMessage("正在分析 " + currentStudent + " 的薄弱知识点...", false);
    const resp = await fetch(API + "/students/" + currentStudent);
    const data = await resp.json();
    const weak = data.weak_points;
    let reply = "📋 **" + data.name + "同学** 的薄弱知识点分析：\n\n";
    weak.forEach((w, i) => {
      reply += (i + 1) + ". " + w.name + " — 掌握率 " + Math.round(w.mastery * 100) + "%\n";
    });
    reply += "\n💡 建议优先攻克前两项。你可以问我「推荐练习题」来获取针对性训练。";
    addMessage(reply, false);
  } else if (qLower.includes("推荐") || qLower.includes("题目") || qLower.includes("练习")) {
    addMessage("正在为你推荐个性化练习题...", false);
    const resp = await fetch(API + "/recommend/" + currentStudent);
    const questions = await resp.json();
    let reply = "📝 **推荐练习题**：\n\n";
    questions.forEach((q, i) => {
      reply += "Q" + q.id + ". " + q.question_text + "\n";
      reply += "   A. " + q.option_a + "  B. " + q.option_b + "  C. " + q.option_c + "  D. " + q.option_d + "\n";
      reply += "   (难度:" + (q.difficulty === 1 ? "★" : q.difficulty === 2 ? "★★" : "★★★") + ")\n\n";
    });
    addMessage(reply, false);
  } else if (qLower.includes("报") || qLower.includes("建议")) {
    addMessage("正在生成个性化学习报告...", false);
    const resp = await fetch(API + "/advice/" + currentStudent);
    const data = await resp.json();
    addMessage(data.advice, false);
  } else {
    addMessage("我可以帮你：\n• 输「弱项」查看薄弱知识点\n• 输「推荐」获取练习题\n• 输「报告」生成学习建议\n• 也可以直接问我关于知识点的问题！", false);
  }
}

// ============ Tab 4: Report ============
async function initReportStudents() {
  const resp = await fetch(API + "/students");
  const students = await resp.json();
  const sel = document.getElementById("report-student");
  sel.innerHTML = '<option value="">-- 选择学生 --</option>' +
    students.map(s => '<option value="' + s.id + '">' + s.name + '</option>').join("");
}

async function loadReport() {
  const id = document.getElementById("report-student").value;
  if (!id) return;
  currentStudent = id;

  const el = document.getElementById("report-content");
  el.innerHTML = '<p style="color:#8b949e">⏳ 正在生成个性化学习报告...</p>';

  // Get diagnosis + advice
  const [diagResp, adviceResp] = await Promise.all([
    fetch(API + "/diagnose/" + id),
    fetch(API + "/advice/" + id)
  ]);
  const diag = await diagResp.json();
  const advice = await adviceResp.json();

  // Build report HTML
  const masteryValues = Object.values(diag.mastery);
  const weakKps = masteryValues.filter(m => m.mastery < 55).sort((a, b) => a.mastery - b.mastery);
  const strongKps = masteryValues.filter(m => m.mastery > 75).sort((a, b) => b.mastery - a.mastery);

  let html = '<div style="font-size:1.1rem;font-weight:700;color:#58a6ff;margin-bottom:12px">' +
    '📄 ' + diag.student.name + ' 的学习报告</div>';

  html += '<p>📊 总作答: <b>' + diag.total_questions + '</b> 题 | 正确: <b>' + diag.correct_count +
    '</b> 题 | 正确率: <b>' + Math.round(diag.correct_count / diag.total_questions * 100) + '%</b></p><br>';

  if (strongKps.length > 0) {
    html += '<p style="color:#3fb950">✅ 优势知识点 (' + strongKps.length + '个)：</p>';
    html += '<ul>' + strongKps.slice(0, 6).map(k => '<li>' + k.name + ' — ' + k.mastery.toFixed(1) + '%</li>').join("") + '</ul><br>';
  }

  if (weakKps.length > 0) {
    html += '<p style="color:#f85149">⚠️ 薄弱知识点 (' + weakKps.length + '个)：</p>';
    html += '<ul>' + weakKps.map(k => '<li>' + k.name + ' — ' + k.mastery.toFixed(1) + '%</li>').join("") + '</ul><br>';
  }

  html += '<div style="background:#1f2937;padding:16px;border-radius:8px;border-left:3px solid #58a6ff;margin-top:12px">' +
    '<p style="font-weight:700;color:#58a6ff">🤖 AI 学习建议</p>' +
    '<p>' + (advice.advice || "建议生成中...").replace(/\n/g, '<br>') + '</p></div>';

  el.innerHTML = html;
}

// ============ Init ============
document.addEventListener("DOMContentLoaded", () => {
  initStudentSelect();
});
