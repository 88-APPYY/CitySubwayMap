<template>
  <div class="app">
    <CitySelector
      v-model="selectedCode"
      :cities="cities"
      @select="onCitySelect"
    />
    <MetroMap :cityCode="selectedCode" :cityName="selectedName" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import CitySelector from './components/CitySelector.vue'
import MetroMap from './components/MetroMap.vue'

const cities = ref([])
const selectedCode = ref('')
const selectedName = ref('')

function onCitySelect(city) {
  selectedCode.value = city.code
  selectedName.value = city.name
}

onMounted(async () => {
  const { data } = await axios.get('/api/cities')
  cities.value = data
})
</script>

<style>
html, body, #app { height: 100%; }
.app {
  display: flex;
  height: 100vh;
  overflow: hidden;
}
</style>
