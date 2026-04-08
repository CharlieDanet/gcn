# _*_ coding : UTF-8 _*_
# @Comment : LightGCN 高速训练引擎 - 完美适配 6:2:1:1 仿真分布并解决 CPU 假死

import os
import sys
import warnings
import asyncio
import numpy as np
import torch
from pathlib import Path

# =================================================================================
# 【核心加固】路径与环境补丁 (必须放在所有 import 之前)
# =================================================================================
# --- 路径注入 ---
CURRENT_FILE = Path(__file__).resolve()
SERVER_DIR = CURRENT_FILE.parent.parent
PROJECT_ROOT = SERVER_DIR.parent  # ✅ 获取根目录
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

# =================================================================================
# 【核心加固】NumPy 2.0 兼容性热补丁 (必须放在所有 import 之前)
# =================================================================================
# 针对 NumPy 2.0 移除的别名进行“镜像重定向”
patch_map = {
    'float_': 'float64', 'float': float,
    'complex_': 'complex128', 'complex': complex,
    'bool_': bool, 'bool': bool,
    'int_': 'int64', 'int': int,
    'unicode_': 'str_', 'unicode': str,
    'str_': 'str_', 'object_': 'object_',
}
for old_attr, new_val in patch_map.items():
    if not hasattr(np, old_attr):
        if isinstance(new_val, str) and hasattr(np, new_val):
            setattr(np, old_attr, getattr(np, new_val))
        else:
            setattr(np, old_attr, new_val)


# 2. Scipy 1.11+ 兼容补丁：修复 LightGCN 源码中对 dok_matrix._update 的私有调用
# 新版 Scipy 删除了私有的 _update 方法，这里将其重定向到公开的 update 方法
try:
    from scipy.sparse import dok_matrix
    if not hasattr(dok_matrix, '_update'):
        dok_matrix._update = dok_matrix.update
except ImportError:
    pass


# 3. PyTorch 2.6+ 安全加载补丁：解决权重加载被拦截的问题
# PyTorch 2.6 默认 weights_only=True，会导致无法加载 RecBole 的完整模型状态
original_load = torch.load

def patched_torch_load(*args, **kwargs):
    if 'weights_only' not in kwargs:
        kwargs['weights_only'] = False  # 强制允许非权重对象的加载
    return original_load(*args, **kwargs)

torch.load = patched_torch_load

# 4. 忽略 Pandas 的 Copy-on-Write 等干扰性警告
warnings.filterwarnings('ignore')
os.environ["PANDAS_COPY_ON_WRITE"] = "true"

# 正式加载模块
try:
    from scripts.settings import DB_CONFIG
except ImportError:
    print("❌ [路径错误] 无法找到 scripts.settings，请检查 server 路径注入。")
    sys.exit(1)

from recbole.config import Config
from recbole.data import create_dataset, data_preparation
from recbole.model.general_recommender import LightGCN
from recbole.trainer import Trainer
from recbole.utils import init_seed, init_logger


# =================================================================================
# 【核心逻辑】炼丹控制中心
# =================================================================================

def run_alchemy():
    """
    执行 LightGCN 训练：数据加载 -> 模型构建 -> 迭代优化 -> 结果存储
    """
    # 1. 绝对路径锚定
    dataset_name = 'rural'
    # ✅ 重点：这里指向根目录下的 dataset 文件夹
    absolute_data_path = str(PROJECT_ROOT / 'dataset')
    config_file = str(PROJECT_ROOT / 'dataset' / dataset_name / f'{dataset_name}.yaml')
    checkpoint_dir = str(SERVER_DIR / 'saved')

    os.makedirs(checkpoint_dir, exist_ok=True)

    # 2. 硬件检测
    device = "cuda" if torch.cuda.is_available() else "cpu"

    # 3. 超参数优化：针对 CPU 模式进行极致提速
    parameter_dict = {
        'device': device,
        'seed': 2026,
        'epochs': 50,  # 50 轮训练，足以展现收敛
        'train_batch_size': 2048,  # 大 Batch 减少 CPU 轮转
        'eval_step': 10,  # 🟢 极大提升速度：每 10 轮才评估一次
        'stopping_step': 5,  # 连续 5 次评估不提升则早停
        'checkpoint_dir': checkpoint_dir,
        'show_progress': True,  # 开启进度条
        'worker_num': 0,  # 🌟 Windows 必须设为 0，防止 CPU 模式卡死
        'data_path': absolute_data_path,  # ✅ 强行覆盖 YAML 里的相对路径
    }

    # 4. 如果是 CPU 炼丹，强行降维以换取速度
    if device == "cpu":
        print("\n🐢 [模式] 正在使用 CPU 减负模式训练 (降维打击开启)...")
        parameter_dict['embedding_size'] = 64  # 默认 64 -> 16，计算量减小 75%
        parameter_dict['n_layers'] = 3  # 默认 2 -> 1，卷积速度翻倍, 3层卷积能捕获更深的关系
    else:
        print(f"\n🚀 [模式] 发现显卡 {torch.cuda.get_device_name(0)}，开启全速炼丹！")

    # 5. 初始化配置与日志
    config = Config(model='LightGCN', dataset=dataset_name, config_file_list=[config_file], config_dict=parameter_dict)
    init_seed(config['seed'], config['reproducibility'])
    init_logger(config)

    # 6. 数据加载
    print("📦 [数据] 正在解析 .inter 原子文件并构建图拉普拉斯矩阵...")
    dataset = create_dataset(config)
    train_data, valid_data, test_data = data_preparation(config, dataset)
    print(f"📊 [规模] 成功加载 {dataset.user_num} 位游客与 {dataset.item_num} 个景点的数据。")

    # 7. 构建 LightGCN 模型
    model = LightGCN(config, train_data.dataset).to(config['device'])
    trainer = Trainer(config, model)

    # 8. 正式 fit (炼丹)
    print("\n🔥 [火候] 正在执行图卷积传播与参数梯度更新...")
    trainer.fit(train_data, valid_data, saved=True, show_progress=True)

    # 9. 结果评估
    print("\n🏁 [出炉] 正在计算最终测试集指标...")
    test_result = trainer.evaluate(test_data)

    # 10. 打印最终战报
    print("\n" + "🏆" * 12 + " 炼丹成功战报 " + "🏆" * 12)
    for k, v in test_result.items():
        print(f" ➤ {k.ljust(15)} : {v:.4f}")
    print("🏆" * 38 + "\n")

    # 11. 战报回填数据库 (异步任务)
    from tortoise import Tortoise
    async def save_report():
        try:
            await Tortoise.init(config=DB_CONFIG)
            from models.metric import AlgorithmMetric
            await AlgorithmMetric.create(
                model_name="LightGCN",
                recall=test_result.get('recall@10', 0),
                ndcg=test_result.get('ndcg@10', 0),
                precision=test_result.get('precision@10', 0),
                dataset_sparsity="Normal",  # 👈 手动填入 Step 3 的体检值，或者直接写 "Normal"
                note=f"Device: {device} | Embedding: {parameter_dict.get('embedding_size', 64)}"
            )
            print("📊 [MySQL] 炼丹指标已持久化至数据库。")
        except Exception as e:
            print(f"⚠️  [MySQL] 战报回填失败: {e}")
        finally:
            await Tortoise.close_connections()

    asyncio.run(save_report())

def get_latest_checkpoint(checkpoint_dir):
    """
    专门给 API 网关使用的工具函数：锁定最新的 .pth 模型文件
    """
    import glob
    # 确保路径存在
    if not os.path.exists(checkpoint_dir):
        return None
    list_of_files = glob.glob(os.path.join(checkpoint_dir, '*.pth'))
    if not list_of_files:
        return None
    # 返回修改时间最近的文件绝对路径
    return max(list_of_files, key=os.path.getmtime)

if __name__ == "__main__":
    run_alchemy()