# _*_ coding : UTF-8 _*_
# @Comment : 数据集体检工具 - 解决稀疏度计算与文件格式对齐问题

import pandas as pd
import os
import sys
from pathlib import Path

# =================================================================================
# 【路径加固】确保无论在哪运行，都能精准锁定 dataset 文件夹
# =================================================================================
SCRIPT_DIR = Path(__file__).resolve().parent
SERVER_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = SERVER_DIR.parent
# 这里的路径必须与 export_to_recbole.py 的导出路径完全一致
INTER_PATH = PROJECT_ROOT / "dataset" / "rural" / "rural.inter"


def analyze_dataset():
    """
    对生成的 .inter 原子文件进行体检，确保数据分布符合炼丹要求
    """
    print(f"\n" + "=" * 50)
    print(f"🔍 [数据体检] 正在扫描路径: {INTER_PATH}")
    print("=" * 50)

    # 1. 物理检查：验证 Step 2 是否真的生成了文件
    if not INTER_PATH.exists():
        print(f"❌ [致命错误] 找不到原子文件！")
        print(f"   原因分析：Step 2 (export_to_recbole.py) 可能将文件写到了错误的地方，")
        print(f"   或者目录权限导致写入失败。请检查：{INTER_PATH.parent} 目录是否存在。")
        return

    # 2. 读取检查：强制使用制表符 \t 分隔 (RecBole 标准)
    try:
        # 使用 python 引擎以增强兼容性
        df = pd.read_csv(INTER_PATH, sep='\t', engine='python', encoding='utf-8')
    except Exception as e:
        print(f"❌ [读取失败] 文件格式可能损坏或不是标准的 Tab 分隔: {e}")
        return

    # 3. 字段清洗与规范化
    df.columns = df.columns.str.strip()
    user_col = "user_id:token"
    item_col = "item_id:token"

    if user_col not in df.columns or item_col not in df.columns:
        print(f"❌ [格式错误] 列名不符合 RecBole 规范！")
        print(f"   当前列名为: {list(df.columns)}")
        print(f"   预期列名应包含: {user_col} 和 {item_col}")
        return

    # 4. 核心指标计算
    n_users = df[user_col].nunique()
    n_items = df[item_col].nunique()
    n_inter = len(df)

    # 唯一交互对（防止同一用户对同一景点多次点击导致的稀疏度计算偏差）
    unique_pairs = df.groupby([user_col, item_col]).size().shape[0]

    # 修正后的稀疏度算法：1 - (实际交互 / 理论最大交互)
    if n_users * n_items > 0:
        density = unique_pairs / (n_users * n_items)
        sparsity = (1 - density) * 100
    else:
        sparsity = 100.0

    # 5. 打印体检报告
    print(f"👤 独立游客 (Users)   : {n_users}")
    print(f"🏞️  独立景点 (Items)   : {n_items}")
    print(f"🖱️  交互总数 (Inters)  : {n_inter} (去重后: {unique_pairs})")
    print(f"📈 交互密度 (Density) : {density * 100:.4f}%")
    print(f"📉 矩阵稀疏度 (Sparsity): {sparsity:.2f}%")
    print("-" * 50)

    # 6. 健康判定
    if n_users < 10:
        print("⚠️  [警告] 用户数异常偏少！请检查仿真脚本或导出逻辑。")
    elif sparsity < 0:
        print("❌ [严重异常] 稀疏度为负数！这通常意味着列名识别错误或数据逻辑重叠。")
    else:
        print("✅ [体检合格] 数据分布正常，炼丹炉预热完毕！")


if __name__ == "__main__":
    analyze_dataset()