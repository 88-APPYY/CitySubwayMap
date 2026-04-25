<template>
  <div class="city-selector">
    <div class="logo">🚇 地图城市通</div>
    <div class="search-wrap">
      <input
        v-model="keyword"
        placeholder="搜索城市..."
        class="search-input"
      />
    </div>
    <ul class="city-list">
      <li
        v-for="city in filtered"
        :key="city.code"
        :class="{ active: modelValue === city.code }"
        @click="$emit('update:modelValue', city.code); $emit('select', city)"
      >
        {{ city.name }}
      </li>
    </ul>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  cities: { type: Array, default: () => [] },
  modelValue: { type: String, default: '' }
})
defineEmits(['update:modelValue', 'select'])

const keyword = ref('')
const filtered = computed(() =>
  props.cities.filter(c => c.name.includes(keyword.value))
)
</script>

<style scoped>
.city-selector {
  width: 200px;
  background: #161b22;
  border-right: 1px solid #30363d;
  display: flex;
  flex-direction: column;
  height: 100vh;
  flex-shrink: 0;
}
.logo {
  padding: 20px 16px;
  font-size: 18px;
  font-weight: bold;
  color: #58a6ff;
  border-bottom: 1px solid #30363d;
}
.search-wrap { padding: 10px 12px; }
.search-input {
  width: 100%;
  padding: 6px 10px;
  background: #0d1117;
  border: 1px solid #30363d;
  border-radius: 6px;
  color: #e6edf3;
  font-size: 13px;
  outline: none;
}
.search-input:focus { border-color: #58a6ff; }
.city-list {
  list-style: none;
  overflow-y: auto;
  flex: 1;
}
.city-list li {
  padding: 10px 16px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.15s;
}
.city-list li:hover { background: #21262d; }
.city-list li.active { background: #1f3a5f; color: #58a6ff; font-weight: 600; }
</style>
