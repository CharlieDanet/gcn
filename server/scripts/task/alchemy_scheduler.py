# _*_ coding : UTF-8 _*_
# @Comment : 自动化炼丹调度中心 (Alchemy Scheduler)
# @Logic : 凌晨 03:00 自动执行：信号清洗 -> 原子导出 -> 模型重训 (对齐 6:2:1:1 仿真逻辑)
# @Defense : 采用全局异步互斥锁，彻底杜绝手动触发与定时任务重叠导致的 CPU 爆表。

import os
import sys
import asyncio
import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# --- [ 核心路径补丁 ] ---
# 确保在 server/scripts/task 目录下运行也能识别 server 根目录的包
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)

from scripts.export_to_recbole import export_cleaned_data
from scripts.run_lightgcn import run_alchemy

# 配置日志记录
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AlchemyTask")

# 🌟 全局互斥锁：防止多个炼丹进程冲突（防刁民连点、防定时冲突）
alchemy_lock = asyncio.Lock()


async def execute_alchemy_session(trigger_type: str = "AUTO"):
    """
    【核心炼丹会话】
    trigger_type: AUTO (自动调度) / MANUAL (手动强制触发)
    """
    # 【防刁民设计 1】：检查锁状态，如果已经有人在炼丹，直接拦截并报错
    if alchemy_lock.locked():
        logger.warning(f"⚠️  警告：[{trigger_type}] 触发失败！炼丹炉当前正在运行中，系统资源已满。")
        return

    async with alchemy_lock:
        start_time = datetime.now()
        logger.info(f"🚀 [{trigger_type}] 炼丹会话开启 | 时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            # 1. 信号清洗阶段：将昨日 BehaviorTracker 中的原始数据洗干净
            logger.info("🧼 第一步：正在清洗动态信号并导出 RecBole 原子文件...")
            await export_cleaned_data()

            # 2. 核心炼丹阶段：启动 LightGCN 矩阵迭代
            # 话术：我们通过对齐 6:2:1:1 仿真数据分布，对 User-Item 图进行深度卷积。
            logger.info("🧬 第二步：正在执行 LightGCN 矩阵迭代 (对齐 6:2:1:1 仿真逻辑)...")

            # 【防刁民设计 2】：使用 run_in_executor 将 CPU 密集型任务移出主循环，防止卡死 FastAPI
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, run_alchemy)
            end_time = datetime.now()
            duration = (end_time - start_time).seconds
            logger.info(f"✅ [{trigger_type}] 炼丹圆满成功！本次迭代总耗时: {duration}秒。")

        except Exception as e:
            # 【防刁民设计 3】：全局异常捕获，即使算法层崩溃，调度器也不会挂掉
            logger.error(f"❌ [{trigger_type}] 炼丹过程中发生灾难性故障（炸炉）: {e}")


# --- [ 调度器逻辑 ] ---
scheduler = AsyncIOScheduler()


def init_alchemy_tasks():
    """
    初始化系统自动化任务
    """
    # 🌟 修复 IDE 警告：args 必须是 tuple，单元素 tuple 记得加逗号
    # 逻辑：凌晨 3 点执行。此时系统流量最低，适合执行高强度 GPU/CPU 运算。
    scheduler.add_job(
        execute_alchemy_session,
        trigger='cron',
        hour=3,
        minute=0,
        args=("AUTO",),  # 👈 这里的 ("AUTO",) 彻底解决了你那个警告
        id='daily_alchemy_job',
        replace_existing=True  # 如果 ID 重复则覆盖，防止重复挂载
    )

    scheduler.start()
    logger.info("⏰ [自动化控制中心] 调度任务已挂载：每日凌晨 03:00 自动开启炼丹。")


async def manual_trigger_alchemy():
    """
    手动触发接口的底层入口
    """
    await execute_alchemy_session(trigger_type="MANUAL")