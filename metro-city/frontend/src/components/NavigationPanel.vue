<template>
  <div class="navigation-panel" v-if="showPanel">
    <div class="nav-header">
      <span class="nav-title">导航规划</span>
      <button class="close-btn" @click="hidePanel">✕</button>
    </div>

    <div class="nav-form">
      <div class="input-group">
        <label class="input-label">起点</label>
        <div class="input-wrapper">
          <span class="dot start"></span>
          <input
            type="text"
            v-model="originInput"
            placeholder="输入起点或点击地图选择"
            @focus="showOriginSuggestions = true"
            @input="onOriginInput"
            @blur="onOriginBlur"
          />
          <button class="locate-btn" @click.stop="useCurrentLocation" title="使用当前位置">📍</button>
        </div>
        <div class="suggestions" v-if="showOriginSuggestions && originSuggestions.length">
          <div
            class="suggestion-item"
            v-for="(item, index) in originSuggestions"
            :key="index"
            @mousedown="selectOrigin(item)"
          >
            <span class="s-name">{{ item.name }}</span>
            <span class="s-addr">{{ item.address }}</span>
          </div>
        </div>
      </div>

      <div class="swap-row">
        <button class="swap-btn" @click="swapPoints" title="交换起点终点">⇅</button>
      </div>

      <div class="input-group">
        <label class="input-label">终点</label>
        <div class="input-wrapper">
          <span class="dot end"></span>
          <input
            type="text"
            v-model="destinationInput"
            placeholder="输入终点或点击地图选择"
            @focus="showDestSuggestions = true"
            @input="onDestInput"
            @blur="onDestBlur"
          />
        </div>
        <div class="suggestions" v-if="showDestSuggestions && destSuggestions.length">
          <div
            class="suggestion-item"
            v-for="(item, index) in destSuggestions"
            :key="index"
            @mousedown="selectDestination(item)"
          >
            <span class="s-name">{{ item.name }}</span>
            <span class="s-addr">{{ item.address }}</span>
          </div>
        </div>
      </div>

      <button class="nav-btn" :disabled="!canNavigate || isPlanning" @click="startNavigation">
        {{ isPlanning ? '规划中...' : '开始导航' }}
      </button>
    </div>

    <div class="nav-results" v-if="navResult && navResult.plans.length">
      <div class="results-header">
        <span>找到 {{ navResult.plans.length }} 条方案</span>
      </div>
      <div class="plan-list">
        <div
          class="plan-item"
          :class="{ active: selectedPlanIndex === index }"
          v-for="(plan, index) in navResult.plans"
          :key="index"
          @click="selectPlan(index, plan)"
        >
          <div class="plan-summary">
            <span class="plan-time">{{ formatDuration(plan.duration) }}</span>
            <span class="plan-dist">{{ formatDistance(plan.distance) }}</span>
            <span class="plan-walk">步行 {{ formatDistance(plan.walking_distance) }}</span>
          </div>
          <div class="plan-routes">
            <template v-for="(seg, si) in plan.segments" :key="si">
              <template v-if="seg.walking">
                <span class="route-tag walk">步行</span>
              </template>
              <template v-else-if="seg.bus">
                <span class="route-tag bus" :class="{ metro: isMetro(seg.bus.name) }">
                  {{ seg.bus.name }}
                </span>
              </template>
              <template v-else-if="seg.railway">
                <span class="route-tag railway">{{ seg.railway.name }}</span>
              </template>
              <span v-if="si < plan.segments.length - 1" class="route-arrow">→</span>
            </template>
          </div>
        </div>
      </div>

      <div class="plan-detail" v-if="selectedPlan">
        <div class="detail-header">
          <span>方案详情</span>
          <button class="screenshot-btn" @click="takeScreenshot">📷 保存为图片</button>
        </div>
        <div class="detail-steps" ref="detailStepsRef">
          <div class="step-item" v-for="(seg, si) in selectedPlan.segments" :key="si">
            <template v-if="seg.walking">
              <div class="step-icon walk">🚶</div>
              <div class="step-content">
                <div class="step-title">步行</div>
                <div class="step-meta">
                  {{ formatDistance(seg.walking.distance) }} ·
                  {{ formatDuration(seg.walking.duration) }}
                </div>
                <div class="step-instructions" v-if="seg.walking.instructions.length">
                  <div class="instruction" v-for="(inst, ii) in seg.walking.instructions.slice(0, 3)" :key="ii">
                    {{ inst }}
                  </div>
                </div>
              </div>
            </template>
            <template v-else-if="seg.bus">
              <div class="step-icon" :class="{ metro: isMetro(seg.bus.name) }">
                {{ isMetro(seg.bus.name) ? '🚇' : '🚌' }}
              </div>
              <div class="step-content">
                <div class="step-title">
                  <span class="route-name">{{ seg.bus.name }}</span>
                </div>
                <div class="step-meta">
                  {{ seg.bus.departure_stop }} → {{ seg.bus.arrival_stop }}
                </div>
                <div class="step-meta small">
                  {{ formatDistance(seg.bus.distance) }} ·
                  {{ formatDuration(seg.bus.duration) }}
                </div>
              </div>
            </template>
            <template v-else-if="seg.railway">
              <div class="step-icon">🚄</div>
              <div class="step-content">
                <div class="step-title">{{ seg.railway.name }}</div>
                <div class="step-meta">
                  {{ seg.railway.departure_stop }} → {{ seg.railway.arrival_stop }}
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>
    </div>

    <div class="nav-error" v-if="navError">
      <span class="error-icon">⚠️</span>
      <span>{{ navError }}</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import axios from 'axios'

const props = defineProps({
  showPanel: { type: Boolean, default: false },
  cityCode: { type: String, default: '' },
  mapInstance: { type: Object, default: null },
})

const emit = defineEmits(['close', 'select-plan', 'screenshot', 'select-location'])

const originInput = ref('')
const destinationInput = ref('')
const originLocation = ref(null)
const destinationLocation = ref(null)
const originSuggestions = ref([])
const destSuggestions = ref([])
const showOriginSuggestions = ref(false)
const showDestSuggestions = ref(false)
const isPlanning = ref(false)
const navResult = ref(null)
const navError = ref('')
const selectedPlanIndex = ref(-1)
const selectedPlan = ref(null)
const detailStepsRef = ref(null)

let originTimeout = null
let destTimeout = null

const canNavigate = computed(() => {
  return originLocation.value && destinationLocation.value && props.cityCode
})

function hidePanel() {
  emit('close')
}

function swapPoints() {
  const tempInput = originInput.value
  const tempLocation = originLocation.value
  originInput.value = destinationInput.value
  originLocation.value = destinationLocation.value
  destinationInput.value = tempInput
  destinationLocation.value = tempLocation
}

function useCurrentLocation() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lng = pos.coords.longitude
        const lat = pos.coords.latitude
        originLocation.value = { lng, lat }
        originInput.value = '当前位置'
        emit('select-location', { type: 'origin', location: [lng, lat] })
      },
      () => {
        navError.value = '无法获取当前位置'
        setTimeout(() => { navError.value = '' }, 3000)
      }
    )
  }
}

async function searchPOI(keyword, cityCode) {
  if (!keyword || !cityCode) return []
  try {
    const { data } = await axios.get('/api/poi/search', {
      params: { keyword, city_code: cityCode }
    })
    return data.pois || []
  } catch (e) {
    console.error('POI search error:', e)
    return []
  }
}

function onOriginInput() {
  if (originTimeout) clearTimeout(originTimeout)
  originTimeout = setTimeout(async () => {
    if (originInput.value.length >= 2) {
      originSuggestions.value = await searchPOI(originInput.value, props.cityCode)
    } else {
      originSuggestions.value = []
    }
  }, 300)
}

function onDestInput() {
  if (destTimeout) clearTimeout(destTimeout)
  destTimeout = setTimeout(async () => {
    if (destinationInput.value.length >= 2) {
      destSuggestions.value = await searchPOI(destinationInput.value, props.cityCode)
    } else {
      destSuggestions.value = []
    }
  }, 300)
}

function onOriginBlur() {
  setTimeout(() => { showOriginSuggestions.value = false }, 200)
}

function onDestBlur() {
  setTimeout(() => { showDestSuggestions.value = false }, 200)
}

function selectOrigin(item) {
  originInput.value = item.name
  originLocation.value = {
    lng: item.location.split(',')[0],
    lat: item.location.split(',')[1]
  }
  originSuggestions.value = []
  showOriginSuggestions.value = false
  emit('select-location', {
    type: 'origin',
    location: [Number(originLocation.value.lng), Number(originLocation.value.lat)]
  })
}

function selectDestination(item) {
  destinationInput.value = item.name
  destinationLocation.value = {
    lng: item.location.split(',')[0],
    lat: item.location.split(',')[1]
  }
  destSuggestions.value = []
  showDestSuggestions.value = false
  emit('select-location', {
    type: 'destination',
    location: [Number(destinationLocation.value.lng), Number(destinationLocation.value.lat)]
  })
}

async function startNavigation() {
  if (!canNavigate.value) {
    navError.value = '请选择起点和终点'
    setTimeout(() => { navError.value = '' }, 3000)
    return
  }

  isPlanning.value = true
  navError.value = ''
  navResult.value = null
  selectedPlanIndex.value = -1
  selectedPlan.value = null

  try {
    const origin = `${originLocation.value.lng},${originLocation.value.lat}`
    const dest = `${destinationLocation.value.lng},${destinationLocation.value.lat}`

    const { data } = await axios.get('/api/navigation/plan', {
      params: {
        origin,
        destination: dest,
        city_code: props.cityCode
      }
    })

    navResult.value = data
    if (data.plans && data.plans.length > 0) {
      selectPlan(0, data.plans[0])
    }
  } catch (e) {
    navError.value = e.response?.data?.detail || '导航规划失败'
  } finally {
    isPlanning.value = false
  }
}

function selectPlan(index, plan) {
  selectedPlanIndex.value = index
  selectedPlan.value = plan
  emit('select-plan', {
    plan,
    origin: navResult.value?.origin,
    destination: navResult.value?.destination
  })
}

function takeScreenshot() {
  emit('screenshot')
}

function formatDistance(dist) {
  const d = Number(dist)
  if (d >= 1000) {
    return (d / 1000).toFixed(1) + ' km'
  }
  return d + ' m'
}

function formatDuration(sec) {
  const s = Number(sec)
  if (s >= 3600) {
    const h = Math.floor(s / 3600)
    const m = Math.floor((s % 3600) / 60)
    return `${h}小时${m}分钟`
  }
  const m = Math.floor(s / 60)
  return m + '分钟'
}

function isMetro(name) {
  if (!name) return false
  const metroKeywords = ['地铁', '号线', '轨道', '轨道交通', 'Line']
  return metroKeywords.some(keyword => name.includes(keyword))
}

watch(() => props.showPanel, (val) => {
  if (!val) {
    navResult.value = null
    navError.value = ''
    selectedPlanIndex.value = -1
    selectedPlan.value = null
  }
})
</script>

<style scoped>
.navigation-panel {
  position: absolute;
  left: 16px;
  top: 70px;
  width: 320px;
  max-height: calc(100vh - 140px);
  background: rgba(22, 27, 34, 0.95);
  border-radius: 12px;
  border: 1px solid #30363d;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  z-index: 200;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
}

.nav-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #30363d;
  background: #161b22;
}

.nav-title {
  font-weight: 600;
  color: #58a6ff;
  font-size: 15px;
}

.close-btn {
  background: none;
  border: none;
  color: #8b949e;
  cursor: pointer;
  font-size: 16px;
  padding: 2px 6px;
}

.close-btn:hover {
  color: #e6edf3;
}

.nav-form {
  padding: 16px;
  border-bottom: 1px solid #30363d;
}

.input-group {
  position: relative;
  margin-bottom: 8px;
}

.input-label {
  display: block;
  font-size: 12px;
  color: #8b949e;
  margin-bottom: 4px;
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  position: absolute;
  left: 12px;
}

.dot.start {
  background: #3fb950;
}

.dot.end {
  background: #f85149;
}

.input-wrapper input {
  flex: 1;
  padding: 10px 12px 10px 32px;
  background: #21262d;
  border: 1px solid #30363d;
  border-radius: 8px;
  color: #e6edf3;
  font-size: 13px;
  outline: none;
}

.input-wrapper input:focus {
  border-color: #58a6ff;
}

.locate-btn {
  position: absolute;
  right: 8px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 16px;
  padding: 4px;
}

.swap-row {
  display: flex;
  justify-content: center;
  margin: 4px 0;
}

.swap-btn {
  background: #21262d;
  border: 1px solid #30363d;
  border-radius: 50%;
  width: 28px;
  height: 28px;
  cursor: pointer;
  color: #8b949e;
  font-size: 14px;
}

.swap-btn:hover {
  border-color: #58a6ff;
  color: #58a6ff;
}

.suggestions {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: #21262d;
  border: 1px solid #30363d;
  border-radius: 8px;
  margin-top: 4px;
  max-height: 160px;
  overflow-y: auto;
  z-index: 300;
}

.suggestion-item {
  padding: 10px 12px;
  cursor: pointer;
  border-bottom: 1px solid #30363d;
}

.suggestion-item:last-child {
  border-bottom: none;
}

.suggestion-item:hover {
  background: #30363d;
}

.s-name {
  display: block;
  font-size: 13px;
  color: #e6edf3;
}

.s-addr {
  display: block;
  font-size: 11px;
  color: #8b949e;
  margin-top: 2px;
}

.nav-btn {
  width: 100%;
  padding: 12px;
  background: #238636;
  border: none;
  border-radius: 8px;
  color: white;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  margin-top: 12px;
}

.nav-btn:disabled {
  background: #484f58;
  cursor: not-allowed;
}

.nav-btn:hover:not(:disabled) {
  background: #2ea043;
}

.nav-results {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.results-header {
  padding: 10px 16px;
  font-size: 12px;
  color: #8b949e;
  border-bottom: 1px solid #30363d;
  background: #161b22;
}

.plan-list {
  overflow-y: auto;
}

.plan-item {
  padding: 12px 16px;
  border-bottom: 1px solid #30363d;
  cursor: pointer;
  transition: background 0.15s;
}

.plan-item:hover {
  background: #21262d;
}

.plan-item.active {
  background: #0d419d;
  border-left: 3px solid #58a6ff;
}

.plan-summary {
  display: flex;
  gap: 12px;
  margin-bottom: 6px;
}

.plan-time {
  font-weight: 600;
  color: #58a6ff;
  font-size: 15px;
}

.plan-dist,
.plan-walk {
  font-size: 12px;
  color: #8b949e;
}

.plan-routes {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.route-tag {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  background: #30363d;
  color: #e6edf3;
}

.route-tag.walk {
  background: #3fb950;
  color: white;
}

.route-tag.bus {
  background: #f85149;
  color: white;
}

.route-tag.bus.metro {
  background: #1f6feb;
  color: white;
}

.route-tag.railway {
  background: #a371f7;
  color: white;
}

.route-arrow {
  color: #8b949e;
  font-size: 12px;
}

.plan-detail {
  border-top: 1px solid #30363d;
  background: #161b22;
  max-height: 280px;
  display: flex;
  flex-direction: column;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  font-size: 13px;
  font-weight: 600;
  color: #e6edf3;
  border-bottom: 1px solid #30363d;
}

.screenshot-btn {
  background: #21262d;
  border: 1px solid #30363d;
  border-radius: 6px;
  padding: 6px 12px;
  color: #e6edf3;
  font-size: 12px;
  cursor: pointer;
}

.screenshot-btn:hover {
  background: #30363d;
  border-color: #58a6ff;
}

.detail-steps {
  overflow-y: auto;
  padding: 12px 16px;
}

.step-item {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  padding-bottom: 16px;
  border-bottom: 1px dashed #30363d;
}

.step-item:last-child {
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}

.step-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #30363d;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 16px;
}

.step-icon.walk {
  background: #3fb950;
}

.step-icon.metro {
  background: #1f6feb;
}

.step-content {
  flex: 1;
}

.step-title {
  font-size: 14px;
  font-weight: 600;
  color: #e6edf3;
  margin-bottom: 4px;
}

.route-name {
  background: #1f6feb;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.step-meta {
  font-size: 12px;
  color: #8b949e;
}

.step-meta.small {
  margin-top: 4px;
  font-size: 11px;
}

.step-instructions {
  margin-top: 8px;
}

.instruction {
  font-size: 11px;
  color: #8b949e;
  padding: 4px 0;
}

.nav-error {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: rgba(248, 81, 73, 0.1);
  border-top: 1px solid #f85149;
  font-size: 13px;
  color: #f85149;
}

.error-icon {
  font-size: 16px;
}
</style>
