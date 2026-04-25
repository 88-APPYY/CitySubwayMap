# 🚇 地图城市通

基于 Vue3 + FastAPI + 高德地图 的城市地铁线路可视化平台。

## 准备工作

需要申请 **高德地图开放平台** 的两个 Key：
1. **Web 服务 API Key** → 后端调用 REST API 用
2. **Web 端 JS API Key** → 前端渲染地图用

申请地址：https://console.amap.com/dev/key/app

---

## 后端启动

```bash
cd metro-city/backend

# 复制并填写 Key
cp .env.example .env
# 编辑 .env，填入 AMAP_KEY=你的Web服务Key

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

---

## 前端启动

```bash
cd metro-city/frontend

# 编辑 index.html，将 YOUR_AMAP_JS_KEY 替换为你的 Web JS Key

npm install
npm run dev
```

浏览器访问 http://localhost:5173

---

## 功能

- 左侧城市列表，支持搜索，覆盖 20 个主要城市
- 顶部线路切换栏，点击高亮对应线路
- 高德地图暗色主题渲染地铁线路 + 站点
- 右侧站点列表，点击站点地图飞行定位
