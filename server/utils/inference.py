# _*_ coding : UTF-8 _*_
"""
@Module: 乡村旅游推荐系统推理中台 (V2.1 - 规范化版)
@Author: Gemini-Cursor-Assistant
@Description:
    该模块作为算法层与业务层的桥梁，负责将训练好的 LightGCN 图卷积模型转化为可调用的服务。
    支持 U2I (User-to-Item) 个性化推荐与 I2I (Item-to-Item) 内容相似度计算。
"""

import os
import warnings
from pathlib import Path
from typing import List

import torch
import torch.nn.functional as F
import numpy as np
from recbole.config import Config
from recbole.data import create_dataset, data_preparation
from recbole.utils import get_model

# =================================================================================
# 【核心加固】多环境兼容性补丁区
# =================================================================================

# 1. 动态修复 NumPy 2.0 别名移除问题
# 话术：NumPy 2.0 删除了许多 legacy 别名，此处通过动态反射将其映射回标准类型，确保 RecBole 源码不崩溃。
PATCH_MAP = {
    'float_': 'float64', 'int_': 'int64', 'bool_': bool,
    'complex_': 'complex128', 'unicode_': 'str_', 'str_': 'str_'
}
for old_name, new_target in PATCH_MAP.items():
    if not hasattr(np, old_name):
        try:
            target_obj = getattr(np, new_target) if isinstance(new_target, str) else new_target
            setattr(np, old_name, target_obj)
        except AttributeError:
            if old_name == 'unicode_':
                setattr(np, 'unicode_', str)

# 2. 劫持 SciPy 稀疏矩阵更新方法
# 话术：SciPy 1.11+ 移除了私有方法 _update，此处将其重定向至公开的 update 方法，确保图邻接矩阵构建正常。
try:
    from scipy.sparse import dok_matrix

    if not hasattr(dok_matrix, '_update'):
        dok_matrix._update = dok_matrix.update
except (ImportError, AttributeError):
    dok_matrix = None  # 避免 IDE 报 NameError


# =================================================================================
# 【核心类】ScenicRecommender - 推荐引擎执行器
# =================================================================================

class ScenicRecommender:
    """
    【算法推理中台】实现基于隐向量空间的毫秒级推荐计算。
    """

    def __init__(self, model_path: str):
        """
        初始化流程：自动探测模型参数 -> 构造 RecBole 配置 -> 载入数据集映射 -> 装载模型权重
        :param model_path: .pth 权重文件的绝对路径
        """
        self.root_dir = Path(__file__).resolve().parent.parent.parent
        self.data_path = str(self.root_dir / 'dataset')
        self.model_path = model_path
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        # A. 加载模型快照（处理 PyTorch 2.6 的 weights_only 安全策略）
        try:
            checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
        except Exception:
            checkpoint = torch.load(model_path, map_location=self.device)

        # B. 动态提取训练维度（确保 16 维与 64 维模型均能自适应加载）
        trained_embedding_size = checkpoint['state_dict']['user_embedding.weight'].shape[1]

        # C. 构造推荐上下文配置（Injection 模式）
        parameter_dict = {
            'data_path': self.data_path,
            'embedding_size': trained_embedding_size,
            'state': 'ERROR',  # 仅打印异常，保持控制台整洁
            'encoding': 'utf-8'
        }

        # 屏蔽三方库无关警告
        warnings.filterwarnings("ignore", category=UserWarning)

        # D. 初始化 RecBole 环境
        self.config = Config(
            model='LightGCN',
            dataset='rural',
            config_dict=parameter_dict
        )

        # E. 构建数据集对象并执行预处理（建立 UUID <-> 内部索引的映射表）
        self.dataset = create_dataset(self.config)
        # 获取测试集对象用于推理（内含用户已交互景点的过滤逻辑）
        _, _, self.test_data = data_preparation(self.config, self.dataset)

        # F. 实例化 LightGCN 模型并同步权重
        self.model = get_model(self.config['model'])(self.config, self.dataset).to(self.device)
        self.model.load_state_dict(checkpoint['state_dict'])
        self.model.eval()  # 开启评估模式，冻结 Dropout 等层

        print(f"✅ [AI 中台] 已就绪: {os.path.basename(model_path)} (维度: {trained_embedding_size})")

    def has_user(self, user_uuid: str) -> bool:
        """
        检查 user_id 是否在训练集映射中（用于冷启动判断，避免无效 get_top_k 调用）。
        """
        try:
            self.dataset.token2id(self.dataset.uid_field, [user_uuid])
            return True
        except (KeyError, ValueError, IndexError, TypeError):
            return False

    def get_top_k(self, user_uuid: str, k: int = 10) -> List[str]:
        """
        【U2I 链路：猜你喜欢】
        逻辑：将用户 UUID 转为向量 -> 计算全量景点评分 -> 排序截断 -> 映射回 UUID。
        :param user_uuid: 数据库中的用户 ID
        :param k: 推荐数量
        :return: 推荐景点 UUID 列表
        """
        from recbole.utils.case_study import full_sort_topk
        try:
            # 1. UUID 转化为内部 Tensor 索引
            uid_series = self.dataset.token2id(self.dataset.uid_field, [user_uuid])

            # 2. 执行全排序预测（Full Sort Predict）
            # 算法原理：将 User Embedding 与所有的 Item Embedding 执行内积计算
            scores, iid_list = full_sort_topk(
                uid_series,
                self.model,
                self.test_data,
                k=k,
                device=self.device
            )

            # 3. 将内部 Token ID 映射回业务 UUID
            return self.dataset.id2token(self.dataset.iid_field, iid_list.cpu().numpy()[0])
        except (KeyError, ValueError, IndexError):
            # 处理冷启动情况：如果用户从未出现在训练集中，则返回空，由 API 层触发热门榜单兜底
            return []
        except Exception as e:
            print(f"❌ 推荐引擎召回异常: {str(e)}")
            return []

    def get_similar_items(self, scenic_uuid: str, k: int = 10) -> List[str]:
        """
        【I2I 链路：相似景点】
        逻辑：基于 LightGCN 学习到的景点嵌入向量，计算其余弦相似度。
        话术：该方法实现了“看了又看”或“关联推荐”功能，挖掘景点在图谱中的结构相似性。
        :param scenic_uuid: 目标景点 ID
        :param k: 找几个相似的
        :return: 相似景点 UUID 列表
        """
        try:
            # 1. 提取目标景点的隐向量索引
            item_idx = self.dataset.token2id(self.dataset.iid_field, scenic_uuid)

            # 2. 获取经过训练的景点嵌入矩阵 [N_Items, Embedding_Size]
            all_item_embeddings = self.model.item_embedding.weight
            target_vec = all_item_embeddings[item_idx].view(1, -1)

            # 3. 在隐空间计算余弦相似度 (Cosine Similarity)
            # 公式：sim(A, B) = (A·B) / (||A||*||B||)
            sim_scores = F.cosine_similarity(target_vec, all_item_embeddings)

            # 4. 排序取出得分最高的 K+1 个（排除自身）
            top_v, top_i = torch.topk(sim_scores, k + 1)

            results = []
            for idx in top_i.tolist():
                token = self.dataset.id2token(self.dataset.iid_field, idx)
                if token != scenic_uuid:  # 排除查询景点本身
                    results.append(token)
            return results[:k]
        except Exception as err:
            print(f"❌ 相似度计算失败: {err}")
            return []