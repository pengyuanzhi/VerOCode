<template>
  <div class="space-y-6">
    <!-- Header -->
    <div class="bg-white shadow rounded-lg p-6">
      <h2 class="text-2xl font-bold text-gray-900">Coverage Dashboard</h2>
      <p class="text-gray-600 mt-1">Real-time overview of coverage analysis</p>
    </div>

    <!-- Summary Cards -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <!-- Total Projects -->
      <div class="bg-white shadow rounded-lg p-6">
        <div class="flex items-center">
          <div class="flex-shrink-0 bg-blue-500 rounded-md p-3">
            <svg class="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2 2H5a2 2 0 00-2 2v5a2 2 0 002 2h2a2 2 0 002-2v-5a2 2 0 00-2-2H9a2 2 0 00-2 2z" />
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">Total Projects</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.totalProjects }}</p>
          </div>
        </div>
      </div>

      <!-- Overall Coverage -->
      <div class="bg-white shadow rounded-lg p-6">
        <div class="flex items-center">
          <div class="flex-shrink-0 bg-green-500 rounded-md p-3">
            <svg class="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">Coverage</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.avgCoverage }}%</p>
          </div>
        </div>
      </div>

      <!-- MC/DC Coverage -->
      <div class="bg-white shadow rounded-lg p-6">
        <div class="flex items-center">
          <div class="flex-shrink-0 bg-purple-500 rounded-md p-3">
            <svg class="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">MC/DC</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.avgMcdcCoverage }}%</p>
          </div>
        </div>
      </div>

      <!-- Active Jobs -->
      <div class="bg-white shadow rounded-lg p-6">
        <div class="flex items-center">
          <div class="flex-shrink-0 bg-yellow-500 rounded-md p-3">
            <svg class="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-2l-4 4V5c0 1.1-.9 2-2 2z" />
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">Active Jobs</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.activeJobs }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Charts Row -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- Coverage Trend Chart -->
      <div class="bg-white shadow rounded-lg p-6">
        <h3 class="text-lg font-semibold text-gray-900 mb-4">Coverage Trend (30 Days)</h3>
        <div ref="trendChart" class="h-80"></div>
      </div>

      <!-- MC/DC Heatmap -->
      <div class="bg-white shadow rounded-lg p-6">
        <h3 class="text-lg font-semibold text-gray-900 mb-4">MC/DC Heatmap</h3>
        <div ref="heatmap" class="h-80"></div>
      </div>
    </div>

    <!-- Recent Snapshots -->
    <div class="bg-white shadow rounded-lg p-6">
      <h3 class="text-lg font-semibold text-gray-900 mb-4">Recent Snapshots</h3>
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Project</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Coverage</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">MC/DC</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Trend</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Time</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            <tr v-for="snapshot in recentSnapshots" :key="snapshot.id">
              <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                {{ snapshot.project_name }}
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <div class="flex items-center">
                  <div class="flex-shrink-0 h-2 w-full bg-gray-200 rounded-full mr-2">
                    <div
                      class="h-2 bg-green-500 rounded-full"
                      :style="{ width: `${snapshot.coverage_percentage}%` }"
                    ></div>
                  </div>
                  <span class="text-sm text-gray-700">{{ snapshot.coverage_percentage.toFixed(1) }}%</span>
                </div>
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <span
                  class="px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full"
                  :class="getMcdcClass(snapshot.mcdc_coverage)"
                >
                  {{ snapshot.mcdc_coverage.toFixed(1) }}%
                </span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <span v-if="snapshot.trend === 'up'" class="text-green-600">↑</span>
                <span v-else-if="snapshot.trend === 'down'" class="text-red-600">↓</span>
                <span v-else class="text-gray-400">→</span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {{ formatTime(snapshot.timestamp) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'

// Data
const stats = ref({
  totalProjects: 0,
  avgCoverage: 0,
  avgMcdcCoverage: 0,
  activeJobs: 0
})

const recentSnapshots = ref([])

// Chart refs
const trendChart = ref<HTMLElement>()
const heatmap = ref<HTMLElement>()

// ECharts instances
let trendChartInstance: echarts.ECharts | null = null
let heatmapInstance: echarts.ECharts | null = null

// Fetch dashboard data
const fetchDashboardData = async () => {
  try {
    // Fetch statistics
    const statsRes = await fetch('/api/v1/monitoring/dashboard')
    const statsData = await statsRes.json()
    stats.value = statsData

    // Fetch recent snapshots
    const snapshotsRes = await fetch('/api/v1/snapshots/recent?limit=10')
    const snapshotsData = await snapshotsRes.json()
    recentSnapshots.value = snapshotsData

    // Initialize charts
    if (trendChart.value && heatmap.value) {
      initCharts()
    }
  } catch (error) {
    console.error('Error fetching dashboard data:', error)
  }
}

// Initialize ECharts
const initCharts = () => {
  // Trend Chart
  if (trendChart.value) {
    trendChartInstance = echarts.init(trendChart.value)
    trendChartInstance.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: ['Day 1', 'Day 2', 'Day 3', 'Day 4', 'Day 5', 'Day 6', 'Day 7']
      },
      yAxis: { type: 'value', min: 0, max: 100 },
      series: [{
        data: [65, 72, 68, 75, 80, 82, 85],
        type: 'line',
        smooth: true,
        areaStyle: {}
      }]
    })
  }

  // Heatmap
  if (heatmap.value) {
    heatmapInstance = echarts.init(heatmap.value)
    heatmapInstance.setOption({
      tooltip: { position: 'top' },
      grid: { height: '70%', top: '10%' },
      xAxis: {
        type: 'category',
        data: ['Cond1', 'Cond2', 'Cond3', 'Cond4', 'Cond5']
      },
      yAxis: {
        type: 'category',
        data: ['Decision 1', 'Decision 2', 'Decision 3', 'Decision 4']
      },
      visualMap: {
        min: 0,
        max: 100,
        calculable: true,
        orient: 'horizontal',
        left: 'center',
        bottom: '5%'
      },
      series: [{
        type: 'heatmap',
        data: [
          [0, 0, 85], [1, 0, 90], [2, 0, 75], [3, 0, 80], [4, 0, 95],
          [0, 1, 70], [1, 1, 85], [2, 1, 65], [3, 1, 75], [4, 1, 88],
          [0, 2, 60], [1, 2, 80], [2, 2, 70], [3, 2, 85], [4, 2, 90],
          [0, 3, 95], [1, 3, 88], [2, 3, 92], [3, 3, 78], [4, 3, 85]
        ],
        label: { show: false },
        itemStyle: {
          emphasis: {
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }]
    })
  }
}

// Utility functions
const getMcdcClass = (coverage: number) => {
  if (coverage >= 100) return 'bg-green-100 text-green-800'
  if (coverage >= 75) return 'bg-yellow-100 text-yellow-800'
  return 'bg-red-100 text-red-800'
}

const formatTime = (timestamp: string) => {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const minutes = Math.floor(diff / 60000)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  return date.toLocaleDateString()
}

// Listen for real-time updates
const handleCoverageUpdate = (event: CustomEvent) => {
  const data = event.detail
  // Update dashboard with new data
  fetchDashboardData()
}

onMounted(() => {
  fetchDashboardData()
  window.addEventListener('coverage-update', handleCoverageUpdate)
})

onUnmounted(() => {
  window.removeEventListener('coverage-update', handleCoverageUpdate)
  if (trendChartInstance) trendChartInstance.dispose()
  if (heatmapInstance) heatmapInstance.dispose()
})
</script>
