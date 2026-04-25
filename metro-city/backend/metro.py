import httpx
import os
from dotenv import load_dotenv

load_dotenv()

AMAP_KEY = os.getenv("AMAP_KEY", "")
AMAP_BASE = "https://restapi.amap.com/v3"

# 支持的城市列表（城市名 -> 高德 adcode）
CITIES = {
    "北京": "110000",
    "上海": "310000",
    "广州": "440100",
    "深圳": "440300",
    "成都": "510100",
    "武汉": "420100",
    "西安": "610100",
    "南京": "320100",
    "杭州": "330100",
    "重庆": "500000",
    "天津": "120000",
    "沈阳": "210100",
    "哈尔滨": "230100",
    "长沙": "430100",
    "郑州": "410100",
    "青岛": "370200",
    "昆明": "530100",
    "合肥": "340100",
    "苏州": "320500",
    "宁波": "330200",
}


async def get_metro_lines(city_code: str) -> dict:
    """通过高德 API 获取指定城市地铁线路信息"""
    async with httpx.AsyncClient(timeout=10) as client:
        # 查询公交线路（类型 type=1 为地铁）
        resp = await client.get(
            f"{AMAP_BASE}/bus/linename",
            params={
                "key": AMAP_KEY,
                "city": city_code,
                "keywords": "地铁",
                "output": "json",
            },
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") != "1":
            return {"lines": [], "error": data.get("info", "请求失败")}

        lines = []
        buslines = data.get("buslines", [])
        for line in buslines:
            # 只保留地铁线路
            if "地铁" in line.get("name", "") or "号线" in line.get("name", ""):
                stations = [
                    {
                        "name": s.get("name", ""),
                        "location": s.get("location", ""),
                    }
                    for s in line.get("busstops", [])
                ]
                lines.append(
                    {
                        "id": line.get("id", ""),
                        "name": line.get("name", ""),
                        "color": line.get("color", "#1677ff"),
                        "distance": line.get("distance", ""),
                        "start_stop": line.get("start_stop", ""),
                        "end_stop": line.get("end_stop", ""),
                        "stations": stations,
                    }
                )

        return {"lines": lines}


async def get_line_detail(line_id: str, city_code: str) -> dict:
    """获取单条线路详细信息（含站点坐标）"""
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{AMAP_BASE}/bus/lineid",
            params={
                "key": AMAP_KEY,
                "id": line_id,
                "city": city_code,
                "output": "json",
            },
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") != "1":
            return {"error": data.get("info", "请求失败")}

        buslines = data.get("buslines", [])
        if not buslines:
            return {"error": "未找到线路"}

        line = buslines[0]
        stations = [
            {
                "name": s.get("name", ""),
                "location": s.get("location", ""),
                "sequence": s.get("sequence", ""),
            }
            for s in line.get("busstops", [])
        ]

        return {
            "id": line.get("id", ""),
            "name": line.get("name", ""),
            "color": line.get("color", "#1677ff"),
            "polyline": line.get("polyline", ""),
            "stations": stations,
        }
