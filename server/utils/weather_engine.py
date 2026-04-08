# _*_ coding : UTF-8 _*_
# @Comment : 环境感知引擎 - 处理季节判定与天气仿真
# @Logic : 根据物理时间映射业务场景，支持 6:2:1:1 模型中的“季节性波动”决策。

import random
from datetime import datetime


class WeatherEngine:
    """
    【防刁民设计】：
    1. 逻辑隔离：不依赖外部 API（防止断网/欠费导致系统崩掉），采用本地仿真逻辑。
    2. 稳定性：确保在任何日期（包括闰年）都能返回合规的业务建议。
    """

    # 季节建议语料库：对齐 ScenicCategory 枚举
    SEASON_CONFIG = {
        "SPRING": {
            "name": "春季",
            "advice": "草长莺飞，推荐前往‘乡村生活’类景点，体验春耕与采摘的乐趣。",
            "temp_range": (12, 22),
            "weathers": ["晴朗", "微雨", "多云"]
        },
        "SUMMER": {
            "name": "夏季",
            "advice": "暑气渐浓，‘自然风景’与‘溪流探险’是避暑的首选。",
            "temp_range": (26, 35),
            "weathers": ["晴朗", "雷阵雨", "多云"]
        },
        "AUTUMN": {
            "name": "秋季",
            "advice": "晒秋时节，‘人文古村’色彩最为丰富，适合摄影创作。",
            "temp_range": (15, 25),
            "weathers": ["天高云淡", "晴朗", "微风"]
        },
        "WINTER": {
            "name": "冬季",
            "advice": "天寒地冻，建议选择‘精品民宿’，围炉煮茶，静享慢时光。",
            "temp_range": (-2, 12),
            "weathers": ["阴天", "小雪", "晴朗"]
        }
    }

    @classmethod
    def get_current_env(cls):
        """
        根据当前系统月份，产出环境感知数据。
        """
        now = datetime.now()
        month = now.month

        # 1. 判定季节
        if 3 <= month <= 5:
            key = "SPRING"
        elif 6 <= month <= 8:
            key = "SUMMER"
        elif 9 <= month <= 11:
            key = "AUTUMN"
        else:
            key = "WINTER"

        config = cls.SEASON_CONFIG[key]

        # 2. 生成仿真数据
        # 使用 random.randint 确保温度在合理区间跳动
        temp = random.randint(config["temp_range"][0], config["temp_range"][1])
        weather = random.choice(config["weathers"])

        return {
            "season": config["name"],
            "advice": config["advice"],
            "weather": weather,
            "temperature": f"{temp}°C",
            "is_suitable_for_outdoor": weather not in ["雷阵雨", "小雪"],  # 简单的业务逻辑判定
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S")
        }


# --- 快速测试 ---
if __name__ == "__main__":
    env = WeatherEngine.get_current_env()
    print(f"当前环境感知：{env}")