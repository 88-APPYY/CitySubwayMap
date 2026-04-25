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


async def search_poi(keyword: str, city_code: str) -> dict:
    """
    搜索POI（兴趣点）
    keyword: 搜索关键词
    city_code: 城市编码
    """
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{AMAP_BASE}/place/text",
            params={
                "key": AMAP_KEY,
                "keywords": keyword,
                "city": city_code,
                "output": "json",
                "types": "地铁|公交站|地名|商场|小区|公司|医院|学校",
                "offset": "10",
                "page": "1",
            },
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") != "1":
            return {"pois": [], "error": data.get("info", "搜索失败")}

        pois = data.get("pois", [])
        result = []
        for poi in pois:
            result.append({
                "name": poi.get("name", ""),
                "address": poi.get("address", ""),
                "location": poi.get("location", ""),
                "type": poi.get("type", ""),
            })

        return {"pois": result}


async def plan_navigation(
    origin: str, destination: str, city_code: str
) -> dict:
    """
    公交/地铁导航规划
    origin: 起点经纬度 "lng,lat"
    destination: 终点经纬度 "lng,lat"
    city_code: 城市编码
    """
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{AMAP_BASE}/direction/transit/integrated",
            params={
                "key": AMAP_KEY,
                "origin": origin,
                "destination": destination,
                "city": city_code,
                "output": "json",
                "strategy": 0,
            },
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") != "1":
            return {"error": data.get("info", "导航规划失败")}

        route = data.get("route", {})
        transits = route.get("transits", [])

        plans = []
        for transit in transits[:5]:
            segments = []
            for seg in transit.get("segments", []):
                segment = {
                    "walking": None,
                    "bus": None,
                    "railway": None,
                }

                walking = seg.get("walking", {})
                if walking and walking.get("distance"):
                    segment["walking"] = {
                        "distance": walking.get("distance", "0"),
                        "duration": walking.get("duration", "0"),
                        "origin": walking.get("origin", ""),
                        "destination": walking.get("destination", ""),
                        "instructions": [],
                        "polyline": "",
                    }
                    steps = walking.get("steps", [])
                    all_polyline = []
                    for step in steps:
                        instruction = step.get("instruction", "")
                        if instruction:
                            segment["walking"]["instructions"].append(instruction)
                        polyline = step.get("polyline", "")
                        if polyline:
                            all_polyline.append(polyline)
                    segment["walking"]["polyline"] = ";".join(all_polyline)

                bus_data = seg.get("bus", {})
                if bus_data:
                    buslines = bus_data.get("buslines", [])
                    if buslines and isinstance(buslines, list):
                        bus = buslines[0]
                        segment["bus"] = {
                            "name": bus.get("name", ""),
                            "type": bus.get("type", ""),
                            "departure_stop": bus.get("departure_stop", ""),
                            "arrival_stop": bus.get("arrival_stop", ""),
                            "distance": bus.get("distance", "0"),
                            "duration": bus.get("duration", "0"),
                            "polyline": bus.get("polyline", ""),
                        }

                railway = seg.get("railway", {})
                if railway and railway.get("name"):
                    segment["railway"] = {
                        "name": railway.get("name", ""),
                        "departure_stop": railway.get("departure_stop", ""),
                        "arrival_stop": railway.get("arrival_stop", ""),
                        "distance": railway.get("distance", "0"),
                        "duration": railway.get("duration", "0"),
                        "polyline": railway.get("polyline", ""),
                    }

                segments.append(segment)

            plan = {
                "distance": transit.get("distance", "0"),
                "duration": transit.get("duration", "0"),
                "cost": transit.get("cost", "0"),
                "walking_distance": transit.get("walking_distance", "0"),
                "segments": segments,
            }
            plans.append(plan)

        return {
            "origin": route.get("origin", ""),
            "destination": route.get("destination", ""),
            "total_distance": route.get("distance", "0"),
            "taxi_cost": route.get("taxi_cost", "0"),
            "plans": plans,
        }
