# _*_ coding : UTF-8 _*_
# @Comment : 增强版景点导入程序。具备数据补全引擎，可逻辑化随机生成价格、季节、建议等真实字段。

import os
import sys
import json
import asyncio
import random
from decimal import Decimal
from typing import List, Dict, Any

# 将父目录加入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tortoise import Tortoise
from models.scenic import ScenicSpot, ScenicCategory, ScenicStatus
from utils.database import TORTOISE_ORM

# --- 配置区 ---
DATA_PATH = os.path.join(os.path.dirname(__file__), "TestData", "scenic_data.json")


# --- 随机引擎工具函数 ---

def get_random_price(category: int) -> Decimal:
    """根据分类生成合理的门票价格"""
    if category == ScenicCategory.NATURAL:
        return Decimal(str(random.choice([40, 60, 80, 120, 150])))
    if category == ScenicCategory.INDOOR:
        return Decimal(str(random.choice([0, 30, 50, 80])))
    if category == ScenicCategory.RURAL_LIFE:
        return Decimal(str(random.choice([0, 0, 0, 20, 40])))  # 乡村多为免费
    return Decimal(str(random.randint(10, 60)))


def get_clothing_tips(category: int, vibe: str) -> str:
    """根据氛围和分类给出穿着建议"""
    tips = ["建议穿着轻便舒适的运动鞋。"]
    if category == ScenicCategory.NATURAL:
        tips.append("山区/野外温差大，请自备薄外套。")
    if "古" in vibe or "人文" in vibe:
        tips.append("古风气息浓厚，推荐穿着汉服或新中式服装出片。")
    if "水" in vibe:
        tips.append("水边游玩请注意防滑。")
    return " ".join(random.sample(tips, min(len(tips), 2)))


def get_best_season() -> str:
    """随机生成适宜季节"""
    seasons = ["春季", "夏季", "秋季", "冬季"]
    # 随机选 1-2 个季节或者四季皆宜
    if random.random() > 0.6:
        return "四季皆宜"
    return "、".join(random.sample(seasons, random.randint(1, 2)))


def get_avg_temp() -> str:
    """模拟当前季节的平均气温"""
    low = random.randint(8, 20)
    high = low + random.randint(5, 12)
    return f"{low}℃-{high}℃"


def map_category(cat_str: str) -> int:
    mapping = {
        "户内": ScenicCategory.INDOOR,
        "自然风景": ScenicCategory.NATURAL,
        "民宿": ScenicCategory.HYBRID,
        "农耕": ScenicCategory.RURAL_LIFE,
        "美食": ScenicCategory.RURAL_LIFE,
    }
    for key, value in mapping.items():
        if key in cat_str: return value
    return ScenicCategory.OUTDOOR


def complete_algorithmic_scores(item: Dict[str, Any]) -> List[float]:
    """补全 5 维算法分值 (治愈, 避世, 烟火, 古风, 自然)"""
    scores = [round(random.uniform(0.1, 0.4), 2) for _ in range(5)]
    if item.get("is_healing"): scores[0] = round(random.uniform(0.8, 0.95), 2)
    if item.get("is_escape"): scores[1] = round(random.uniform(0.8, 0.95), 2)
    vibe = item.get("vibe_tags", "")
    if "灯火" in vibe or "烟火" in vibe: scores[2] = round(random.uniform(0.7, 0.9), 2)
    if "古" in vibe: scores[3] = round(random.uniform(0.8, 0.95), 2)
    if "自然" in item.get("category", ""): scores[4] = round(random.uniform(0.85, 1.0), 2)
    return scores


async def run_import():
    if not os.path.exists(DATA_PATH):
        print("❌ 找不到数据文件！")
        return

    await Tortoise.init(config=TORTOISE_ORM)

    print("🗑️ 清理旧景点库...")
    await ScenicSpot.all().delete()

    with open(DATA_PATH, 'r', encoding='utf-8') as f:
        raw_list = json.load(f)

    print(f"🚀 开始全量导入 {len(raw_list)} 条精细化数据...")

    for item in raw_list:
        try:
            cat = map_category(item.get("category", ""))
            scores = complete_algorithmic_scores(item)

            # 整合交通 JSON
            transport = {
                "has_bus": item.get("has_bus", False),
                "has_metro": item.get("has_metro", False),
                "has_car_rental": item.get("has_car_rental", False),
                "self_drive_needed": item.get("is_self_drive_needed", False),
                "details": item.get("transport_details", "建议打车或自驾前往")
            }

            await ScenicSpot.create(
                name=item["name"],
                category=cat,
                summary=item["summary"],
                description=item.get("description", item["summary"]),
                main_image=item.get("main_image_url"),
                images=[item.get("main_image_url")] if item.get("main_image_url") else [],

                # --- 核心算法维度 ---
                dim_score_1=scores[0],
                dim_score_2=scores[1],
                dim_score_3=scores[2],
                dim_score_4=scores[3],
                dim_score_5=scores[4],

                # --- 运营精细化字段 (补全逻辑) ---
                ticket_price=item.get("ticket_price") or get_random_price(cat),
                best_season=item.get("best_season") or get_best_season(),
                avg_temperature=item.get("avg_temperature") or get_avg_temp(),
                weather_tips=item.get("clothing_tips") or get_clothing_tips(cat, item.get("vibe_tags", "")),
                air_quality_index=random.choice(["优", "优", "良"]),  # 大多乡村景点空气都好

                transportation=transport,
                address=item.get("address", ""),
                longitude=Decimal(str(item.get("longitude", 0))),
                latitude=Decimal(str(item.get("latitude", 0))),
                opening_hours=item.get("opening_hours", "09:00-18:00"),
                status=ScenicStatus.OPEN
            )
        except Exception as e:
            print(f"⚠️ 导入失败 {item.get('name')}: {e}")

    print(f"✅ 完成！数据库已满血复活。")
    await Tortoise.close_connections()


if __name__ == "__main__":
    asyncio.run(run_import())