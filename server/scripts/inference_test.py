# _*_ coding : UTF-8 _*_
# @Comment : 深度推理引擎 V3.0 - 维度自适应 + 接口化设计
# @Logic : 自动探测权重维度 -> 向量计算 -> 数据库名称反查 -> 返回结构化 JSON 列表

import os
import sys
import torch
import numpy as np
import asyncio
from pathlib import Path

# =================================================================================
# 【核心加固】环境兼容性补丁 (必须最先执行)
# =================================================================================
CURRENT_FILE = Path(__file__).resolve()
SERVER_DIR = CURRENT_FILE.parent.parent
PROJECT_ROOT = SERVER_DIR.parent
if str(SERVER_DIR) not in sys.path: sys.path.insert(0, str(SERVER_DIR))

# NumPy 2.0 & SciPy 1.11 补丁
patch_map = {'float_': 'float64', 'int_': 'int64', 'bool_': bool, 'complex_': 'complex128', 'unicode_': 'str_'}
for old, new in patch_map.items():
    if not hasattr(np, old): setattr(np, old, getattr(np, new) if isinstance(new, str) else new)
try:
    from scipy.sparse import dok_matrix

    if not hasattr(dok_matrix, '_update'): dok_matrix._update = dok_matrix.update
except:
    pass

# 导入项目组件
from scripts.settings import DB_CONFIG
from recbole.utils import get_model
from recbole.config import Config
from recbole.data import create_dataset, data_preparation
from recbole.utils.case_study import full_sort_topk
from tortoise import Tortoise


# =================================================================================
# 【核心推荐引擎类】
# =================================================================================

class RuralRecommender:
    def __init__(self):
        self.dataset_name = 'rural'
        self.absolute_data_path = str(PROJECT_ROOT / 'dataset')
        self.save_dir = SERVER_DIR / 'saved'
        self.config = None
        self.dataset = None
        self.model = None
        self.test_data = None

    def _get_latest_model(self):
        import glob
        files = glob.glob(str(self.save_dir / '*.pth'))
        return max(files, key=os.path.getmtime) if files else None

    async def _init_engine(self):
        """初始化加载模型和数据映射（仅在第一次调用时执行，提升性能）"""
        if self.model is not None: return

        model_path = self._get_latest_model()
        if not model_path: raise FileNotFoundError("未发现 .pth 模型文件")

        # 1. 预加载权重以探测维度
        checkpoint = torch.load(model_path, map_location='cpu', weights_only=False)
        trained_size = checkpoint['state_dict']['user_embedding.weight'].shape[1]

        # 2. 构建配置
        parameter_dict = {
            'data_path': self.absolute_data_path,
            'embedding_size': trained_size,
            'state': 'ERROR'
        }
        self.config = Config(model='LightGCN', dataset=self.dataset_name, config_dict=parameter_dict)

        # 3. 加载数据集映射
        self.dataset = create_dataset(self.config)
        _, _, self.test_data = data_preparation(self.config, self.dataset)

        # 4. 实例化模型
        self.model = get_model(self.config['model'])(self.config, self.dataset).to(self.config['device'])
        self.model.load_state_dict(checkpoint['state_dict'])
        self.model.eval()
        print(f"✅ [Engine] 已加载模型维度: {trained_size} | 权重: {os.path.basename(model_path)}")

    async def get_recommendations(self, user_uuid: str, topk=5):
        """
        核心对外接口：输入 UUID，返回包含景点名称的列表
        """
        await self._init_engine()

        # 1. UUID -> Internal ID
        try:
            uid_tensor = self.dataset.token2id(self.dataset.uid_field, [user_uuid])
        except:
            return []  # 冷启动用户返回空

        # 2. 推理计算
        scores, iid_list = full_sort_topk(uid_tensor, self.model, self.test_data, k=topk, device=self.config['device'])
        external_uuids = self.dataset.id2token(self.dataset.iid_field, iid_list.cpu().numpy()[0])

        # 3. 数据库反查景点名
        from models.scenic import ScenicSpot
        await Tortoise.init(config=DB_CONFIG)
        spots = await ScenicSpot.filter(id__in=external_uuids)
        id_map = {str(s.id): s.name for s in spots}

        # 4. 组装结果
        result = []
        for i, sid in enumerate(external_uuids):
            result.append({
                "rank": i + 1,
                "spot_id": sid,
                "name": id_map.get(str(sid), "未知景点"),
                "score": round(float(scores[0][i]), 4)
            })

        await Tortoise.close_connections()
        return result


# =================================================================================
# 【执行入口】
# =================================================================================

async def main():
    # 这里预留接口：你可以通过命令行参数传入 UUID，或者手动修改测试
    # 示例用法：python scripts/inference_test.py <UUID>
    target_user = sys.argv[1] if len(sys.argv) > 1 else "e83ea0db-cb1d-418f-b152-0013fcd0d2e3"

    recommender = RuralRecommender()
    try:
        recommendations = await recommender.get_recommendations(target_user)

        if not recommendations:
            print(f"⚠️ 用户 {target_user} 不存在或无推荐记录。")
            return

        print(f"\n✨ 为游客 {target_user} 生成的个性化清单：")
        print("-" * 60)
        for rec in recommendations:
            print(f"No.{rec['rank']} | {rec['name']:<20} | 得分: {rec['score']}")
        print("-" * 60)
    except Exception as e:
        print(f"❌ 推理失败: {e}")


if __name__ == "__main__":
    asyncio.run(main())