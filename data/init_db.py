"""初始化数据库：建所有表 + 灌入种子数据"""
import subprocess
import sys
import os

def run_script(name):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    print(f"\n[Running {name}]")
    result = subprocess.run([sys.executable, path], capture_output=True, text=True)
    print(result.stdout)
    if result.stderr.strip():
        print(f"STDERR: {result.stderr}")
    return result.returncode

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Step 1: Knowledge points + graph
    assert run_script("seed_knowledge.py") == 0, "seed_knowledge failed"
    
    # Step 2: Questions + Q-matrix
    assert run_script("seed_questions.py") == 0, "seed_questions failed"
    
    # Step 3: Students + answers + X-matrix
    assert run_script("seed_students.py") == 0, "seed_students failed"
    
    print("\n[OK] Database fully initialized!")
