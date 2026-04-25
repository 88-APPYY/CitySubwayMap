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
    </div>

    <!-- 地图容器 -->
    <div ref="mapEl" class="map-container"></div>

    <!-- 右侧站点列表 -->
    <transition name="slide">
      <div v-if="selectedLine" class="station-panel">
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

    <!-- 空状态 -->
    <div v-if="!cityCode" class="empty">← 请选择城市</div>
    <div v-else-if="loading" class="empty">加载中...</div>
    <div v-else-if="lines.length === 0" class="empty">暂无地铁数据</div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import axios from 'axios'

const props = defineProps({
  cityCode: { type: String, default: '' },
  cityName: { type: String, default: '' }
})

const mapEl = ref(null)
const lines = ref([])
const selectedLine = ref(null)
const loading = ref(false)

let mapInstance = null
let polylines = []
let markers = []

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

async function loadLines(code) {
  if (!code) return
  loading.value = true
  lines.value = []
  selectedLine.value = null
  clearOverlays()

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
.slide-enter-active, .slide-leave-active { transition: transform 0.25s ease; }
.slide-enter-from, .slide-leave-to { transform: translateX(100%); }
</style>
