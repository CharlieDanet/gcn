# _*_ coding : UTF-8 _*_
# @Comment : 系统健康自检脚本 - YAML 驱动版

import sys
import asyncio
from pathlib import Path

# --- [ 1. 核心路径锁：必须放在最前面 ] ---
CURRENT_DIR = Path(__file__).resolve().parent
SERVER_DIR = CURRENT_DIR.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

# --- [ 2. 只有路径锁好了，才能导入项目模块 ] ---
from tortoise import Tortoise
from scripts.settings import DB_CONFIG, CONFIG_PATH

async def check_system():
    print("\n" + "=" * 50)
    print("🔍 [自检启动] 正在读取全局 YAML 配置进行扫描...")
    print("=" * 50)

    print(f"📂 配置文件: {CONFIG_PATH}")
    print(f"📂 根目录锚定: {SERVER_DIR}")

    try:
        print("🗄️  正在验证模型注册与数据库连接...")
        await Tortoise.init(config=DB_CONFIG)

        # 自动创建尚未存在的表（如 business_behavior_tracker 等业务表）
        print("📋 正在同步表结构（generate_schemas）...")
        await Tortoise.generate_schemas()
        print("✅ 表结构同步完成。")

        # 打印已识别的模型
        apps = Tortoise.apps
        all_models = []
        for app_name, app_models in apps.items():
            for model_name in app_models.keys():
                all_models.append(f"{app_name}.{model_name}")

        print(f"✅ 模型注册成功！已识别: {', '.join(all_models)}")

        # 测试具体的业务表
        from models.behavior import BehaviorTracker
        count = await BehaviorTracker.all().count()
        print(f"✅ 数据库连通性正常！BehaviorTracker 记录数: {count}")

    except Exception as e:
        print(f"❌ [致命错误]: {e}")
        print("💡 提示: 请检查 MySQL 服务是否开启，以及 YAML 里的密码和数据库名是否正确。")
        return
    finally:
        await Tortoise.close_connections()

    # 算法依赖检查
    rural_yaml = SERVER_DIR.parent / "dataset" / "rural" / "rural.yaml"
    if rural_yaml.exists():
        print(f"✅ 算法配置文件已定位: {rural_yaml}")
    else:
        print(f"⚠️  警告：未找到算法配置 {rural_yaml}")

    print("\n🌈 [自检完成] 环境已全线打通，可以开始炼丹！")

if __name__ == "__main__":
    asyncio.run(check_system())