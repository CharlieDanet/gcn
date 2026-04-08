# _*_ coding : UTF-8 _*_
# @Comment : 乡村旅游推荐系统 - 工业级全链路炼丹流水线 (End-to-End Pipeline)
# @Logic : 解决路径地狱，确保 Tortoise 模型注册，一键完成 [导入-仿真-导出-炼丹]
# @Defense : 每一个步骤执行前都会执行环境变量注入，防止 Cursor 报错“ModuleNotFoundError”。

import subprocess
import sys
import time
import os
from pathlib import Path
from datetime import datetime

# =================================================================================
# 【核心路径锚定：解决所有烦人的路径问题】
# 无论从哪个目录运行此脚本，都会自动将 server 根目录锁定为 Python 搜索路径
# =================================================================================
CURRENT_DIR = Path(__file__).resolve().parent
SERVER_DIR = CURRENT_DIR.parent
ROOT_DIR = SERVER_DIR.parent

# 注入 Python 路径，确保子脚本能正常访问 models 和 utils
sys.path.insert(0, str(SERVER_DIR))
os.environ["PYTHONPATH"] = str(SERVER_DIR)


class AlchemyPipeline:
    """
    【一键炼丹总署】
    管理推荐系统的全生命周期：从空数据库到产出 AI 模型。
    """

    def __init__(self):
        self.scripts_dir = CURRENT_DIR
        self.start_time = 0
        self.stats = []  # 耗时战报数据

    @staticmethod
    def print_banner():
        """
        🔥 仪式感 Banner (已修复 static 警告)
        50 和 25 代表装饰线的长度，确保控制台输出美观。
        """
        line_char = "🔥"
        print(f"\n{line_char * 25}")
        print("   乡村旅游推荐系统 - 全链路全自动炼丹炉 v4.0")
        print("   环境：Cursor 优化版 | 路径自适应 | 模型全注册")
        print(f"{line_char * 25}\n")

    def run_step(self, step_id: int, name: str, script_name: str, need_input: bool = False, extra_args=None):
        """
        【流水线步进器】
        防刁民设计：捕获所有系统级错误，若某一步骤失败，立即终止后续流程，防止数据污染。
        extra_args: 可选，传给子脚本的 CLI 参数列表，如 ["--yes", "100"]。
        """
        script_path = self.scripts_dir / script_name

        # 预检文件是否存在
        if not script_path.exists():
            print(f"\n❌ [路径错误] 找不到脚本: {script_name} (期待路径: {script_path})")
            sys.exit(1)

        print(f"📍 [Step {step_id}] 正在执行: {name}")
        print(f"📄 脚本文件: {script_name}")

        step_start = time.time()
        cmd = [sys.executable, str(script_path)]
        if extra_args:
            cmd.extend(extra_args)

        try:
            # 使用 sys.executable 确保使用当前的虚拟环境 Python
            # env=os.environ 确保父进程的 PYTHONPATH 传递给子进程，解决注册问题
            if need_input:
                subprocess.run(cmd, check=True, env=os.environ)
            else:
                subprocess.run(cmd, check=True, capture_output=False, env=os.environ)

            duration = time.time() - step_start
            self.stats.append((f"Step {step_id}: {name}", f"{duration:.2f}s", "✅ 已完成"))
            print(f"✨ [{name}] 运行成功！耗时: {duration:.2f}秒\n")

        except subprocess.CalledProcessError as e:
            print(f"\n💥 [流程熔断] {name} 步骤发生炸炉！")
            print(f"📝 错误码: {e.returncode}。请检查该脚本是否正常注册了 Tortoise 模型。")
            sys.exit(1)

    def start_full_lifecycle(self):
        """
        【全生命周期流水线】执行 [导入 -> 仿真 -> 导出 -> 体检 -> 炼丹]
        """
        self.print_banner()
        self.start_time = time.time()

        # --- 第一部分：仿真数据生成（基础实体 + 6:2:1:1 交互）---
        print("📦 [阶段 A] 仿真数据生成 (simulation_data.py：景点/用户/行为信号)")
        choice_a = input("👉 是否运行仿真脚本生成/刷新数据？(y/n, 默认 n): ").lower()
        if choice_a == 'y':
            self.run_step(1, "仿真数据生成", "simulation_data.py", need_input=True)
        else:
            print("⏩ [跳过] Step 1: 使用数据库现有数据。")

        # --- 第二部分：数据处理与体检 ---
        print("\n🛠️ [阶段 B] 数据加工与张量转换")
        self.run_step(2, "数据清洗与原子导出", "export_to_recbole.py")
        self.run_step(3, "数据集体检报告(Count)", "count.py")

        # --- 第三部分：LightGCN 核心炼丹 ---
        print("\n💎 [阶段 C] 核心模型演化 (Alchemy)")
        self.run_step(4, "LightGCN 模型迭代训练", "run_lightgcn.py")

        self.print_final_report()

    def print_final_report(self):
        """打印全链路耗时与指标指引"""
        total_time = time.time() - self.start_time
        line = "=" * 50  # 画 50 个等号的横线

        print(f"\n{line}")
        print("🏆 恭喜！全链路炼丹流水线任务已全部达成！")
        print(f"⏱️ 总总耗时: {total_time:.2f} 秒")
        print(f"🕒 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 50)

        # 打印详细步进报表
        for name, cost, status in self.stats:
            print(f" {status} | {name.ljust(30)} | {cost}")

        print(f"{line}\n")
        print("💡 [丹药出炉]：最新权重文件已存放在 server/saved/。")
        print("💡 [数据监控]：Recall 历史指标已存入 AlgorithmMetric 表，请前往前端首页查看变化趋势图。")


if __name__ == "__main__":
    pipeline = AlchemyPipeline()
    pipeline.start_full_lifecycle()