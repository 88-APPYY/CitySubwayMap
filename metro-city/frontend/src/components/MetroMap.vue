<template>
  <div class="metro-map">
    <!-- 顶部线路选择栏 -->
    <div class="line-bar">
      <span class="city-title">{{ cityName }}</span>
      <div class="lines-scroll">
        <button
          v-for="line in lines"
          :key="line.id"
          :class="{ active: selectedLine?.id === line.id }"
          :style="{ '--lc': '#' + (line.color || '1677ff') }"
          class="line-btn"
          @click="selectLine(line)"
        >
          {{ line.name }}
        </button>
      </div>
      <div class="nav-controls">
        <button
          class="nav-toggle-btn"
          :class="{ active: showNavPanel }"
          @click="toggleNavPanel"
          title="导航规划"
        >
          🧭 导航
        </button>
        <button
          v-if="hasNavPlan"
          class="nav-clear-btn"
          @click="clearNavPlan"
          title="清除导航"
        >
          ✕ 清除
        </button>
      </div>
    </div>

    <!-- 地图容器 -->
    <div ref="mapEl" class="map-container"></div>

    <!-- 导航面板 -->
    <NavigationPanel
      v-if="showNavPanel && cityCode"
      :show-panel="showNavPanel"
      :city-code="cityCode"
      :map-instance="mapInstance"
      @close="closeNavPanel"
      @select-plan="onSelectPlan"
      @screenshot="onTakeScreenshot"
      @select-location="onSelectLocation"
    />

    <!-- 右侧站点列表 -->
    <transition name="slide">
      <div v-if="selectedLine && !showNavPanel" class="station-panel">
        <div class="panel-header">
          <span :style="{ color: '#' + (selectedLine.color || '1677ff') }">
            {{ selectedLine.name }}
          </span>
          <button class="close-btn" @click="selectedLine = null">✕</button>
        </div>
        <div class="station-meta">
          {{ selectedLine.start_stop }} → {{ selectedLine.end_stop }}
          <span v-if="selectedLine.distance" class="dist">
            {{ (selectedLine.distance / 1000).toFixed(1) }} km
          </span>
        </div>
        <ul class="station-list">
          <li v-for="(s, i) in selectedLine.stations" :key="i" @click="flyToStation(s)">
            <span class="dot" :style="{ background: '#' + (selectedLine.color || '1677ff') }"></span>
            {{ s.name }}
          </li>
        </ul>
      </div>
    </transition>

    <!-- 截图提示 -->
    <transition name="fade">
      <div v-if="showScreenshotHint" class="screenshot-hint">
        截图已生成，请保存下方图片
      </div>
    </transition>

    <!-- 空状态 -->
    <div v-if="!cityCode" class="empty">← 请选择城市</div>
    <div v-else-if="loading" class="empty">加载中...</div>
    <div v-else-if="lines.length === 0" class="empty">暂无地铁数据</div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted, computed } from 'vue'
import axios from 'axios'
import NavigationPanel from './NavigationPanel.vue'

const props = defineProps({
  cityCode: { type: String, default: '' },
  cityName: { type: String, default: '' }
})

const mapEl = ref(null)
const lines = ref([])
const selectedLine = ref(null)
const loading = ref(false)
const showNavPanel = ref(false)
const showScreenshotHint = ref(false)

let mapInstance = null
let polylines = []
let markers = []
let navPolylines = []
let navMarkers = []
let mapClickListener = null

const hasNavPlan = computed(() => navPolylines.length > 0)

// 城市中心坐标（高德坐标系）
const CITY_CENTERS = {
  '110000': [116.397428, 39.90923],
  '310000': [121.473701, 31.230416],
  '440100': [113.280637, 23.125178],
  '440300': [114.085947, 22.547],
  '510100': [104.065735, 30.659462],
  '420100': [114.298572, 30.584355],
  '610100': [108.948024, 34.263161],
  '320100': [118.767413, 32.041544],
  '330100': [120.153576, 30.287459],
  '500000': [106.551556, 29.563009],
  '120000': [117.190182, 39.125596],
  '210100': [123.429096, 41.796767],
  '230100': [126.642464, 45.756967],
  '430100': [112.982279, 28.19409],
  '410100': [113.665412, 34.757975],
  '370200': [120.369557, 36.094406],
  '530100': [102.712251, 25.040609],
  '340100': [117.283042, 31.86119],
  '320500': [120.619585, 31.299379],
  '330200': [121.549792, 29.868388],
}

function initMap(center) {
  if (!window.AMap) return
  if (mapInstance) {
    mapInstance.destroy()
    mapInstance = null
  }
  mapInstance = new window.AMap.Map(mapEl.value, {
    zoom: 11,
    center,
    mapStyle: 'amap://styles/dark',
  })
}

function clearOverlays() {
  polylines.forEach(p => p.setMap(null))
  markers.forEach(m => m.setMap(null))
  polylines = []
  markers = []
}

function clearNavOverlays() {
  navPolylines.forEach(p => p.setMap(null))
  navMarkers.forEach(m => m.setMap(null))
  navPolylines = []
  navMarkers = []
}

function drawLine(line) {
  if (!mapInstance || !line.stations?.length) return
  clearOverlays()

  const color = '#' + (line.color || '1677ff')
  const path = line.stations
    .map(s => {
      if (!s.location) return null
      const [lng, lat] = s.location.split(',').map(Number)
      return [lng, lat]
    })
    .filter(Boolean)

  if (path.length > 1) {
    const pl = new window.AMap.Polyline({
      path,
      strokeColor: color,
      strokeWeight: 5,
      strokeOpacity: 0.9,
    })
    pl.setMap(mapInstance)
    polylines.push(pl)
    mapInstance.setFitView([pl])
  }

  line.stations.forEach(s => {
    if (!s.location) return
    const [lng, lat] = s.location.split(',').map(Number)
    const marker = new window.AMap.CircleMarker({
      center: [lng, lat],
      radius: 5,
      fillColor: '#fff',
      fillOpacity: 1,
      strokeColor: color,
      strokeWeight: 2,
    })
    marker.setMap(mapInstance)

    const label = new window.AMap.Text({
      text: s.name,
      position: [lng, lat],
      offset: new window.AMap.Pixel(8, -10),
      style: { background: 'transparent', border: 'none', color: '#e6edf3', fontSize: '11px' },
    })
    label.setMap(mapInstance)
    markers.push(marker, label)
  })
}

function selectLine(line) {
  selectedLine.value = line
  drawLine(line)
}

function flyToStation(station) {
  if (!mapInstance || !station.location) return
  const [lng, lat] = station.location.split(',').map(Number)
  mapInstance.setZoomAndCenter(14, [lng, lat])
}

function toggleNavPanel() {
  showNavPanel.value = !showNavPanel.value
  if (showNavPanel.value) {
    selectedLine.value = null
  }
}

function closeNavPanel() {
  showNavPanel.value = false
}

function clearNavPlan() {
  clearNavOverlays()
}

function parsePolyline(polylineStr) {
  if (!polylineStr) return []
  const points = []
  const coords = polylineStr.split(';')
  for (const coord of coords) {
    const [lng, lat] = coord.split(',').map(Number)
    if (!isNaN(lng) && !isNaN(lat)) {
      points.push([lng, lat])
    }
  }
  return points
}

function isMetro(name) {
  if (!name) return false
  const metroKeywords = ['地铁', '号线', '轨道', '轨道交通', 'Line']
  return metroKeywords.some(keyword => name.includes(keyword))
}

function drawNavPlan(data) {
  if (!mapInstance) return
  clearNavOverlays()

  const { plan, origin, destination } = data

  if (origin) {
    const [lng, lat] = origin.split(',').map(Number)
    const startMarker = new window.AMap.Marker({
      position: [lng, lat],
      content: '<div style="background:#3fb950;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;border:2px solid white;">起</div>',
      offset: new window.AMap.Pixel(-12, -12),
      zIndex: 1000,
    })
    startMarker.setMap(mapInstance)
    navMarkers.push(startMarker)
  }

  if (destination) {
    const [lng, lat] = destination.split(',').map(Number)
    const endMarker = new window.AMap.Marker({
      position: [lng, lat],
      content: '<div style="background:#f85149;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;border:2px solid white;">终</div>',
      offset: new window.AMap.Pixel(-12, -12),
      zIndex: 1000,
    })
    endMarker.setMap(mapInstance)
    navMarkers.push(endMarker)
  }

  const segments = plan?.segments || []
  const colors = {
    walking: '#3fb950',
    bus: '#f85149',
    metro: '#1f6feb',
    railway: '#a371f7',
  }

  for (const seg of segments) {
    let color = colors.bus
    let polyline = ''

    if (seg.walking && seg.walking.polyline) {
      color = colors.walking
      polyline = seg.walking.polyline
    } else if (seg.bus && seg.bus.polyline) {
      const isMetroLine = isMetro(seg.bus.name)
      color = isMetroLine ? colors.metro : colors.bus
      polyline = seg.bus.polyline
    } else if (seg.railway && seg.railway.polyline) {
      color = colors.railway
      polyline = seg.railway.polyline
    }

    if (polyline) {
      const path = parsePolyline(polyline)
      if (path.length > 1) {
        const pl = new window.AMap.Polyline({
          path,
          strokeColor: color,
          strokeWeight: 6,
          strokeOpacity: 0.9,
          lineJoin: 'round',
        })
        pl.setMap(mapInstance)
        navPolylines.push(pl)
      }
    }
  }

  if (navPolylines.length > 0) {
    mapInstance.setFitView(navPolylines, true, [80, 80, 360, 80])
  }
}

function onSelectPlan(data) {
  drawNavPlan(data)
}

function onSelectLocation(data) {
  if (!mapInstance) return
  const { type, location } = data
  mapInstance.setZoomAndCenter(14, location)
}

async function onTakeScreenshot() {
  if (!mapInstance) return

  showScreenshotHint.value = true
  setTimeout(() => { showScreenshotHint.value = false }, 3000)

  try {
    const bounds = mapInstance.getBounds()
    const southWest = bounds.getSouthWest()
    const northEast = bounds.getNorthEast()

    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d')

    const baseWidth = 800
    const baseHeight = 600
    canvas.width = baseWidth
    canvas.height = baseHeight

    ctx.fillStyle = '#0d1117'
    ctx.fillRect(0, 0, baseWidth, baseHeight)

    const gradient = ctx.createLinearGradient(0, 0, 0, 80)
    gradient.addColorStop(0, '#161b22')
    gradient.addColorStop(1, '#0d1117')
    ctx.fillStyle = gradient
    ctx.fillRect(0, 0, baseWidth, 80)

    ctx.fillStyle = '#58a6ff'
    ctx.font = 'bold 24px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText(`${props.cityName} - 导航方案`, 30, 50)

    ctx.fillStyle = '#8b949e'
    ctx.font = '14px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText(`生成时间: ${new Date().toLocaleString('zh-CN')}`, 30, 72)

    ctx.fillStyle = '#161b22'
    ctx.fillRect(30, 90, baseWidth - 60, 420)
    ctx.strokeStyle = '#30363d'
    ctx.lineWidth = 2
    ctx.strokeRect(30, 90, baseWidth - 60, 420)

    ctx.fillStyle = '#58a6ff'
    ctx.font = 'bold 16px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText('🚇 导航路线', 50, 118)

    ctx.fillStyle = '#e6edf3'
    ctx.font = '14px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText(`西南角: ${southWest.lng.toFixed(4)}, ${southWest.lat.toFixed(4)}`, 50, 145)
    ctx.fillText(`东北角: ${northEast.lng.toFixed(4)}, ${northEast.lat.toFixed(4)}`, 50, 168)

    ctx.strokeStyle = '#30363d'
    ctx.setLineDash([5, 5])
    ctx.beginPath()
    ctx.moveTo(50, 190)
    ctx.lineTo(baseWidth - 50, 190)
    ctx.stroke()
    ctx.setLineDash([])

    ctx.fillStyle = '#238636'
    ctx.font = 'bold 13px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText('● 起点', 50, 218)

    ctx.fillStyle = '#1f6feb'
    ctx.fillText('● 地铁线路', 130, 218)

    ctx.fillStyle = '#f85149'
    ctx.fillText('● 公交线路', 230, 218)

    ctx.fillStyle = '#3fb950'
    ctx.fillText('● 步行路段', 330, 218)

    ctx.fillStyle = '#f85149'
    ctx.fillText('● 终点', 430, 218)

    ctx.strokeStyle = '#30363d'
    ctx.setLineDash([5, 5])
    ctx.beginPath()
    ctx.moveTo(50, 240)
    ctx.lineTo(baseWidth - 50, 240)
    ctx.stroke()
    ctx.setLineDash([])

    ctx.fillStyle = '#e6edf3'
    ctx.font = '13px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText('提示：地图范围已自动适配导航路线', 50, 265)
    ctx.fillText('建议：在地图上完整查看导航路线后使用浏览器截图功能保存', 50, 288)

    ctx.fillStyle = '#161b22'
    ctx.fillRect(0, baseHeight - 50, baseWidth, 50)
    ctx.fillStyle = '#8b949e'
    ctx.font = '12px "PingFang SC", "Microsoft YaHei", sans-serif'
    ctx.fillText('地图城市通 - 地铁导航系统 | 数据来源：高德地图', 30, baseHeight - 25)

    const dataURL = canvas.toDataURL('image/png')

    const link = document.createElement('a')
    link.download = `导航方案_${props.cityName}_${new Date().toISOString().slice(0, 10)}.png`
    link.href = dataURL
    link.click()

  } catch (e) {
    console.error('截图生成失败:', e)
  }
}

async function loadLines(code) {
  if (!code) return
  loading.value = true
  lines.value = []
  selectedLine.value = null
  clearOverlays()
  clearNavOverlays()

  const center = CITY_CENTERS[code] || [116.397428, 39.90923]
  initMap(center)

  try {
    const { data } = await axios.get(`/api/metro/${code}`)
    lines.value = data.lines || []
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

watch(() => props.cityCode, loadLines)

onMounted(() => {
  if (props.cityCode) loadLines(props.cityCode)
})

onUnmounted(() => {
  if (mapInstance) mapInstance.destroy()
})
</script>

<style scoped>
.metro-map {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
}

.line-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  background: #161b22;
  border-bottom: 1px solid #30363d;
  overflow-x: auto;
  flex-shrink: 0;
}

.city-title {
  font-size: 16px;
  font-weight: 600;
  color: #58a6ff;
  white-space: nowrap;
}

.lines-scroll {
  display: flex;
  gap: 8px;
  flex-wrap: nowrap;
  overflow-x: auto;
  flex: 1;
}

.nav-controls {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.nav-toggle-btn {
  padding: 6px 14px;
  border-radius: 20px;
  border: 1.5px solid #238636;
  background: transparent;
  color: #238636;
  cursor: pointer;
  font-size: 13px;
  white-space: nowrap;
  transition: all 0.15s;
}

.nav-toggle-btn:hover {
  background: #238636;
  color: #fff;
}

.nav-toggle-btn.active {
  background: #238636;
  color: #fff;
}

.nav-clear-btn {
  padding: 6px 14px;
  border-radius: 20px;
  border: 1.5px solid #f85149;
  background: transparent;
  color: #f85149;
  cursor: pointer;
  font-size: 13px;
  white-space: nowrap;
  transition: all 0.15s;
}

.nav-clear-btn:hover {
  background: #f85149;
  color: #fff;
}

.line-btn {
  padding: 4px 12px;
  border-radius: 20px;
  border: 1.5px solid var(--lc, #1677ff);
  background: transparent;
  color: var(--lc, #1677ff);
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
  transition: all 0.15s;
}

.line-btn:hover, .line-btn.active {
  background: var(--lc, #1677ff);
  color: #fff;
}

.map-container {
  flex: 1;
  width: 100%;
}

.station-panel {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: 220px;
  background: rgba(22, 27, 34, 0.95);
  border-left: 1px solid #30363d;
  display: flex;
  flex-direction: column;
  z-index: 100;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  font-size: 15px;
  font-weight: 600;
  border-bottom: 1px solid #30363d;
}

.close-btn {
  background: none;
  border: none;
  color: #8b949e;
  cursor: pointer;
  font-size: 14px;
}

.station-meta {
  padding: 8px 16px;
  font-size: 12px;
  color: #8b949e;
  border-bottom: 1px solid #30363d;
}

.dist { margin-left: 6px; color: #58a6ff; }

.station-list {
  list-style: none;
  overflow-y: auto;
  flex: 1;
}

.station-list li {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 16px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.1s;
}

.station-list li:hover { background: #21262d; }

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  color: #8b949e;
  pointer-events: none;
}

.screenshot-hint {
  position: absolute;
  top: 80px;
  left: 50%;
  transform: translateX(-50%);
  background: #238636;
  color: white;
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  z-index: 1000;
  box-shadow: 0 4px 16px rgba(35, 134, 54, 0.4);
}

.slide-enter-active, .slide-leave-active { transition: transform 0.25s ease; }
.slide-enter-from, .slide-leave-to { transform: translateX(100%); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
