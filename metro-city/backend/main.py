from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from metro import get_metro_lines, get_line_detail, CITIES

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
