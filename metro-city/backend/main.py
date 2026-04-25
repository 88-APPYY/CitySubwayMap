from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from metro import get_metro_lines, get_line_detail, plan_navigation, search_poi, CITIES

app = FastAPI(title="地图城市通 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/cities")
async def list_cities():
    """返回支持的城市列表"""
    return [{"name": name, "code": code} for name, code in CITIES.items()]


@app.get("/api/metro/{city_code}")
async def metro_lines(city_code: str):
    """获取指定城市的地铁线路列表"""
    if city_code not in CITIES.values():
        raise HTTPException(status_code=404, detail="城市不存在")
    result = await get_metro_lines(city_code)
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return result


@app.get("/api/line/{line_id}")
async def line_detail(line_id: str, city_code: str):
    """获取单条地铁线路详情"""
    result = await get_line_detail(line_id, city_code)
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return result


@app.get("/api/navigation/plan")
async def navigation_plan(
    origin: str = Query(..., description="起点经纬度，格式: lng,lat"),
    destination: str = Query(..., description="终点经纬度，格式: lng,lat"),
    city_code: str = Query(..., description="城市编码"),
):
    """公交/地铁导航规划"""
    if city_code not in CITIES.values():
        raise HTTPException(status_code=404, detail="城市不存在")
    result = await plan_navigation(origin, destination, city_code)
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return result


@app.get("/api/poi/search")
async def poi_search(
    keyword: str = Query(..., description="搜索关键词"),
    city_code: str = Query(..., description="城市编码"),
):
    """POI搜索（兴趣点）"""
    if city_code not in CITIES.values():
        raise HTTPException(status_code=404, detail="城市不存在")
    result = await search_poi(keyword, city_code)
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return result
