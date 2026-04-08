# _*_ coding : UTF-8 _*_
# @Comment : 乡村旅游全动态仿真引擎 V4.0 (学术/生产级)
# @Logic : 深度融合 6:2:1:1 行为模型与冷启动预热逻辑

import os
import sys
import json
import random
import hashlib
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Any

# --- [系统路径注入] ---
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tortoise import Tortoise
from models.user import SystemUser
from models.scenic import ScenicSpot, ScenicCategory, ScenicStatus
from models.interaction import UserInteraction, ActionType, AuditStatus
from models.department import SystemDepartment
from scripts.settings import DB_CONFIG, JWT_SALT


def hash_password(password: str, salt: str) -> str:
    """确保仿真用户的数据结构与生产环境完全一致，支持直接登录测试"""
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()


# --- [决策链路语料库] ---
# 模拟用户在不同情感维度驱动下的真实评价内容
COMMENT_POOL = {
    "dim_score_1": ["这种洗肺的感觉太治愈了，感觉重新活了过来", "适合心情不好的时候来发呆", "疗愈感满分"],
    "dim_score_2": ["真的很隐世，手机信号都若有若无，太爱了", "避世首选，没有任何人打扰", "安静得能听到风声"],
    "dim_score_3": ["烟火气十足，老街的炸串和吆喝声真亲切", "这里的民俗氛围太棒了", "很有生活气息的地方"],
    "dim_score_4": ["梦回江南，每一处转角都是历史", "古色古香，适合穿汉服来拍照", "感受到了岁月的厚重"],
    "dim_score_5": ["大自然的鬼斧神工，太壮观了", "自然风光无敌，完全不需要滤镜", "纯天然的氧吧"]
}


async def run_simulation():
    print("\n" + "🚀" * 20)
    print("  乡村旅游全动态仿真引擎 - 6:2:1:1 决策链路版  ")
    print("🚀" * 20 + "\n")

    # 1. 数据库初始化（与 doctor 自检一致的 DB_CONFIG）
    await Tortoise.init(config=DB_CONFIG)

    # 🌟 关键增强：如果数据库是空的，自动根据模型创建所有表
    print("🛠️ 正在检查并同步数据库表结构...")
    await Tortoise.generate_schemas()

    # 2. 【防污染机制】交互式删除旧数据
    confirm = input("🧪 准备进行新一轮仿真实验，是否清空旧测试数据？(y/n): ").strip().lower()
    if confirm == 'y':
        await UserInteraction.all().delete()
        await SystemUser.filter(user_type=3).delete()
        print("🧹 环境已重置。")

    # 3. 动态设定实验规模
    try:
        user_num = int(input("👤 设定虚拟游客基数 (建议 100): ").strip() or 100)
    except:
        user_num = 100

    # 4. 获取系统基础设施
    hashed_pwd = hash_password("123456", JWT_SALT)
    default_dept = await SystemDepartment.first()

    # 🌟 [冷启动防御]：获取所有营业中的景点作为候选集
    all_spots = await ScenicSpot.filter(status=ScenicStatus.OPEN).all()
    if not all_spots:
        print("❌ 错误：景点库为空。请先运行 import_scenic.py")
        return

    # 5. 【冷启动预热】补全景点的 5 维向量，这是 LightGCN 的数学基础
    print("🎨 正在校准 5 维感性分值矩阵...")
    for spot in all_spots:
        spot.dim_score_1 = spot.dim_score_1 or round(random.uniform(0.1, 0.9), 2)
        spot.dim_score_2 = spot.dim_score_2 or round(random.uniform(0.1, 0.9), 2)
        spot.dim_score_3 = spot.dim_score_3 or round(random.uniform(0.1, 0.9), 2)
        spot.dim_score_4 = spot.dim_score_4 or round(random.uniform(0.1, 0.9), 2)
        spot.dim_score_5 = spot.dim_score_5 or round(random.uniform(0.1, 0.9), 2)
        await spot.save()

    # 6. 【个性化画像】模拟“千人千面”
    print(f"👥 正在织造 {user_num} 名带有性格标签的游客...")
    pref_pool = ["dim_score_1", "dim_score_2", "dim_score_3", "dim_score_4", "dim_score_5"]
    user_prefs = {}
    users_to_create = []

    for i in range(1, user_num + 1):
        uname = f"sim_user_{i:03d}"
        user_prefs[uname] = random.sample(pref_pool, random.randint(1, 2))
        users_to_create.append(SystemUser(
            username=uname, nickname=f"游客_{uname[-3:]}",
            password=hashed_pwd, user_type=3, status=1, department=default_dept
        ))
    await SystemUser.bulk_create(users_to_create)
    all_users = await SystemUser.filter(username__icontains="sim_user_").all()

    # 7. 【核心仿真】6:2:1:1 决策逻辑执行
    print("📊 正在模拟决策链路（个性化、热点、季节、探索）...")
    interactions = []

    for user in all_users:
        prefs = user_prefs.get(user.username, [])
        # 每个用户生成 15-40 条轨迹，增加数据稠密度（Density）
        for _ in range(random.randint(15, 40)):
            prob = random.random()
            target_spot = None

            # --- 决策链路 A：60% 个性化匹配 (协同过滤核心信号) ---
            if prob < 0.60:
                potential = [s for s in all_spots if any(getattr(s, p) > 0.75 for p in prefs)]
                target_spot = random.choice(potential) if potential else random.choice(all_spots)

            # --- 决策链路 B：20% 社会热点 (模拟从众效应/Popularity Bias) ---
            elif prob < 0.80:
                target_spot = random.choice(all_spots[:10])

                # --- 决策链路 C：10% 季节性/时令 (时效信号) ---
            elif prob < 0.90:
                # 简单模拟：选择 summary 里带关键字的景点
                seasonal = [s for s in all_spots if any(k in s.summary for k in ["春", "秋", "冬", "夏"])]
                target_spot = random.choice(seasonal) if seasonal else random.choice(all_spots)

            # --- 决策链路 D：10% 随机探索 (增加 Serendipity/意外惊喜) ---
            else:
                target_spot = random.choice(all_spots)

            # --- 动作概率模型 (转化漏斗模拟) ---
            act_prob = random.random()
            comment_text, star_rating = None, None

            if act_prob < 0.50:
                a_type = ActionType.CLICK  # 基础交互
            elif act_prob < 0.75:
                a_type = ActionType.LIKE  # 中等偏好
            elif act_prob < 0.88:
                a_type = ActionType.FAVORITE  # 强偏好
            elif act_prob < 0.98:
                a_type = ActionType.RATING  # 深度反馈
                # 语义对齐：根据用户最看重的维度给出对应评论
                best_dim = max(prefs, key=lambda x: getattr(target_spot, x))
                comment_text = random.choice(COMMENT_POOL[best_dim])
                star_rating = random.randint(4, 5)
            else:
                a_type = ActionType.DISLIKE  # 负反馈信号 (避雷)

            # 时间打散在过去 30 天内，模拟自然增长
            fake_time = datetime.now() - timedelta(minutes=random.randint(0, 43200))

            interactions.append(UserInteraction(
                user=user, scenic=target_spot, action_type=a_type,
                rating=star_rating, content=comment_text,
                content_count=len(comment_text) if comment_text else 0,
                audit_status=AuditStatus.APPROVED,
                is_valid=True, created_at=fake_time,
                ip_address=f"218.85.{random.randint(1, 255)}.{random.randint(1, 255)}"
            ))

    await UserInteraction.bulk_create(interactions)

    print(f"\n✨ [仿真完成] 数据已全量注入，冷启动环境预热完毕！")
    print(f"📈 最终统计: 模拟用户 {len(all_users)} 个, 产生交互 {len(interactions)} 条。")
    print(f"🚀 下一步：您可以登录管理后台大屏查看到实时增长的决策链路数据。")

    await Tortoise.close_connections()


if __name__ == "__main__":
    asyncio.run(run_simulation())