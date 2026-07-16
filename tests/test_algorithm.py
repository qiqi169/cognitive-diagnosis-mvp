"""
DINA 模型算法单元测试
测试用例覆盖: 正常/边界/异常/极端场景
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

from algorithm import CognitiveDiagnosis


def test_simple_mastery():
    """TC-1: 简易诊断 - 优等生应有高掌握率"""
    cd = CognitiveDiagnosis()
    mastery = cd.simple_mastery(1)  # 王小明 (avg=90)
    assert len(mastery) == 30, f"Expected 30 KPs, got {len(mastery)}"
    assert any(v > 0.7 for v in mastery.values()), "Top student should master some KPs well"
    print("  TC-1 PASS: Simple mastery returns valid range")


def test_dina_diagnose():
    """TC-2: DINA诊断 - 对比优等 vs 困难生"""
    cd = CognitiveDiagnosis()
    top = cd.dina_diagnose(1)    # 王小明 90分
    low = cd.dina_diagnose(9)    # 郑子轩 45分
    
    top_avg = sum(top.values()) / len(top)
    low_avg = sum(low.values()) / len(low)
    
    assert top_avg > low_avg, f"Top student avg {top_avg:.3f} should be > low student {low_avg:.3f}"
    print(f"  TC-2 PASS: Top avg={top_avg:.3f} > Low avg={low_avg:.3f}")


def test_weak_points():
    """TC-3: 弱点检测 - 困难生应有5个弱点"""
    cd = CognitiveDiagnosis()
    weak = cd.find_weak_points(7, bottom_n=5)  # 周文博 55分
    assert len(weak) == 5, f"Expected 5 weak points, got {len(weak)}"
    all_prob = [p for _, p in weak]
    assert all(p < 0.7 for p in all_prob), "Weak points should have low mastery"
    print(f"  TC-3 PASS: {len(weak)} weak points found, all < 0.7")


def test_recommend():
    """TC-4: 推荐 - 返回有效题目ID"""
    cd = CognitiveDiagnosis()
    recs = cd.recommend_questions(5, max_q=5)  # 陈浩宇 68分
    assert 1 <= len(recs) <= 5, f"Expected 1-5 recs, got {len(recs)}"
    for qid in recs:
        assert 1 <= qid <= 50, f"Invalid question ID: {qid}"
    print(f"  TC-4 PASS: {len(recs)} questions recommended")


def test_non_existent_student():
    """TC-5: 边界 - 不存在的学生返回空"""
    cd = CognitiveDiagnosis()
    mastery = cd.dina_diagnose(9999)
    assert mastery == {}, f"Expected empty dict for non-existent student"
    print("  TC-5 PASS: Non-existent student returns empty")


def test_radar_data():
    """TC-6: 雷达数据 - 返回有意义的类别"""
    cd = CognitiveDiagnosis()
    radar = cd.get_radar_data(1)
    assert len(radar) >= 3, f"Expected at least 3 categories, got {len(radar)}"
    for cat, val in radar.items():
        assert 0 <= val <= 1, f"Radar value {cat}={val} out of range"
    print(f"  TC-6 PASS: {len(radar)} categories in radar, all in [0,1]")


if __name__ == "__main__":
    print("\n=== DINA Algorithm Tests ===\n")
    tests = [
        test_simple_mastery,
        test_dina_diagnose,
        test_weak_points,
        test_recommend,
        test_non_existent_student,
        test_radar_data,
    ]
    passed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except AssertionError as e:
            print(f"  FAIL: {e}")
        except Exception as e:
            print(f"  ERROR: {e}")
    
    print(f"\n=== Results: {passed}/{len(tests)} tests passed ===\n")
