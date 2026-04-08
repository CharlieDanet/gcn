# _*_ coding : UTF-8 _*_
# @Comment : 算法效能评估模型 - 记录 Recall、NDCG 等核心指标的历史变化

from tortoise import fields
from .common import BaseModel


class AlgorithmMetric(BaseModel):
    """
    【算法战报表】
    记录每一次 LightGCN 训练后的评估数据。
    """
    # 核心评估指标 (RecBole 默认输出)
    recall = fields.FloatField(description="召回率 (Recall@10)")
    ndcg = fields.FloatField(description="归一化折损累计增益 (NDCG@10)")
    precision = fields.FloatField(description="精确率 (Precision@10)")

    # 训练元数据
    training_time_seconds = fields.IntField(description="炼丹耗时(秒)")
    model_name = fields.CharField(max_length=50, default="LightGCN")
    dataset_sparsity = fields.CharField(max_length=20, description="数据集稀疏度")

    # 记录生成时间
    created_at = fields.DatetimeField(auto_now_add=True, description="炼丹完成时间")

    class Meta:
        table = "algorithm_metrics"
        app = "business"
        # 索引优化：按时间排序查看趋势
        indexes = [("created_at",)]