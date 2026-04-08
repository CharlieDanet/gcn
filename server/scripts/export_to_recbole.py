# _*_ coding : UTF-8 _*_
# @Comment : 动态数据桥梁 - 从 MySQL 提取合规交互并转化为 LightGCN 训练张量 (修正版)
# @Fix : 1. 强制锁定列序 2. 统一使用 DB_CONFIG 3. 修正 Pandas 写入对象错误

import asyncio
import os
import sys
import pandas as pd
from pathlib import Path

# =================================================================================
# 【路径加固】确保脚本能识别 server 根目录，并正确定位 dataset 文件夹
# =================================================================================
SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

# 统一从 settings 加载配置，确保数据库连接与 doctor.py 一致
try:
    from scripts.settings import DB_CONFIG
except ImportError:
    print("❌ [导入失败] 无法找到 scripts.settings。请确保在 server 目录下运行脚本。")
    sys.exit(1)

from tortoise import Tortoise
from models.interaction import UserInteraction, ActionType, AuditStatus
from models.scenic import ScenicSpot, ScenicStatus
from models.user import SystemUser

# 锚定 dataset 文件夹 (项目根目录下)
INTER_PATH = SERVER_DIR.parent / "dataset" / "rural" / "rural.inter"


async def export_cleaned_data():
    """
    【数据清洗与特征工程流水线】
    通过三层过滤网确保 LightGCN 矩阵的纯洁性，并严格按照 RecBole 规范导出。
    """
    # 1. 数据库初始化
    await Tortoise.init(config=DB_CONFIG)
    print("\n🔍 正在启动数据安全扫描（Data Sanitization）...")

    # --- 第一重过滤：实体白名单 (实体存活校验) ---
    # 核心：只导出状态正常的游客和营业中的景点
    valid_user_ids = await SystemUser.filter(status=1).values_list("id", flat=True)
    valid_scenic_ids = await ScenicSpot.filter(status=ScenicStatus.OPEN).values_list("id", flat=True)

    print(f"✅ 实体过滤完成: 合规用户 {len(valid_user_ids)} 个, 开放景点 {len(valid_scenic_ids)} 个")

    # --- 第二重过滤：交互效力预检 (行为合法性校验) ---
    # 核心：排除失效记录（如取消点赞）和未通过审核的恶意评论
    interactions = await UserInteraction.filter(
        is_valid=True,
        audit_status=AuditStatus.APPROVED,
        user_id__in=valid_user_ids,
        scenic_id__in=valid_scenic_ids
    ).values("user_id", "scenic_id", "action_type", "rating", "created_at")

    if not interactions:
        print("⚠️ [警告] 数据库中没有发现合规的交互轨迹，请先运行仿真脚本！")
        return

    # --- 第三重过滤：特征加权映射 (隐式反馈量化) ---
    # 使用 Pandas 向量化处理，提升大数据量下的处理速度
    df = pd.DataFrame(interactions)

    # 1. 定义非线性权重映射表（放大了收藏和分享的信号）
    weight_map = {
        ActionType.CLICK: 1.0,
        ActionType.LIKE: 3.0,
        ActionType.FAVORITE: 4.5,
        ActionType.SHARE: 5.0,
        ActionType.DISLIKE: -2.0,
    }

    # 2. 向量化计算权重
    def calculate_weight(row):
        if row['action_type'] == ActionType.RATING and row['rating']:
            return float(row['rating'])
        return weight_map.get(row['action_type'], 1.0)

    df['rating:float'] = df.apply(calculate_weight, axis=1)

    # 3. 字段转换与重命名 (对应 RecBole 的 Token 规范)
    df['user_id:token'] = df['user_id'].astype(str)
    df['item_id:token'] = df['scenic_id'].astype(str)
    df['timestamp:float'] = df['created_at'].apply(lambda x: x.timestamp())

    # 🌟 关键修正点：必须手动锁定列的物理顺序，确保与 YAML 里的 load_col 一一对应
    target_columns = ['user_id:token', 'item_id:token', 'rating:float', 'timestamp:float']
    final_df = df[target_columns]

    # --- 写入 RecBole 原子文件 ---
    INTER_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 显式构造 Tab 分隔的 Header
    header_line = "\t".join(target_columns) + "\n"

    with open(INTER_PATH, 'w', encoding='utf-8') as f:
        f.write(header_line)
        # 🌟 关键修正点：这里必须写入 final_df 而不是原始的 df
        final_df.to_csv(f, sep='\t', index=False, header=False)

    print(f"🚀 [导出成功] 已生成纯净数据集：{len(final_df)} 条轨迹。")
    print(f"📂 文件位置: {INTER_PATH}")

    await Tortoise.close_connections()


if __name__ == "__main__":
    asyncio.run(export_cleaned_data())