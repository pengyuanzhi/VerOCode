<template>
  <div id="app" class="min-h-screen bg-gray-50">
    <!-- Navigation -->
    <nav class="bg-blue-600 text-white shadow-lg">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="flex items-center justify-between h-16">
          <div class="flex items-center">
            <div class="flex-shrink-0">
              <h1 class="text-2xl font-bold">📊 VerOCode</h1>
            </div>
            <div class="hidden md:block">
              <div class="ml-10 flex items-baseline space-x-4">
                <router-link
                  to="/"
                  class="hover:bg-blue-700 px-3 py-2 rounded-md text-sm font-medium"
                  active-class="bg-blue-800"
                >
                  Dashboard
                </router-link>
                <router-link
                  to="/projects"
                  class="hover:bg-blue-700 px-3 py-2 rounded-md text-sm font-medium"
                  active-class="bg-blue-800"
                >
                  Projects
                </router-link>
                <router-link
                  to="/analysis"
                  class="hover:bg-blue-700 px-3 py-2 rounded-md text-sm font-medium"
                  active-class="bg-blue-800"
                >
                  Analysis
                </router-link>
                <router-link
                  to="/trends"
                  class="hover:bg-blue-700 px-3 py-2 rounded-md text-sm font-medium"
                  active-class="bg-blue-800"
                >
                  Trends
                </router-link>
              </div>
            </div>
          </div>
          <div class="flex items-center">
            <!-- Connection Status -->
            <div class="flex items-center space-x-2">
              <div
                class="flex items-center px-3 py-1 rounded-full text-sm"
                :class="wsConnected ? 'bg-green-500' : 'bg-red-500'"
              >
                <span class="w-2 h-2 rounded-full bg-white mr-2 animate-pulse"></span>
                <span class="text-xs font-medium">
                  {{ wsConnected ? 'Live' : 'Offline' }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </nav>

    <!-- Main Content -->
    <main class="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
      <router-view />
    </main>

    <!-- WebSocket Status Toast -->
    <transition name="fade">
      <div
        v-if="showToast"
        class="fixed bottom-4 right-4 bg-gray-800 text-white px-6 py-3 rounded-lg shadow-lg"
      >
        {{ toastMessage }}
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

// WebSocket connection
const wsConnected = ref(false)
let ws: WebSocket | null = null

// Toast notifications
const showToast = ref(false)
const toastMessage = ref('')

// Initialize WebSocket connection
const initWebSocket = () => {
  const wsUrl = `ws://${window.location.host}/api/v1/ws/monitor`
  ws = new WebSocket(wsUrl)

  ws.onopen = () => {
    console.log('WebSocket connected')
    wsConnected.value = true
    showNotification('Connected to real-time monitoring')
  }

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    handleWebSocketMessage(data)
  }

  ws.onclose = () => {
    console.log('WebSocket disconnected')
    wsConnected.value = false
    // Attempt to reconnect after 5 seconds
    setTimeout(initWebSocket, 5000)
  }

  ws.onerror = (error) => {
    console.error('WebSocket error:', error)
  }
}

// Handle incoming WebSocket messages
const handleWebSocketMessage = (data: any) => {
  switch (data.type) {
    case 'coverage_update':
      // Update dashboard with new coverage data
      showNotification(`Coverage updated: ${data.snapshot.coverage_percentage.toFixed(1)}%`)
      // Emit event for child components
      window.dispatchEvent(new CustomEvent('coverage-update', { detail: data }))
      break
    case 'analysis_complete':
      showNotification('Analysis completed')
      window.dispatchEvent(new CustomEvent('analysis-complete', { detail: data }))
      break
    case 'test_generated':
      showNotification('Test suite generated')
      break
  }
}

// Show notification toast
const showNotification = (message: string) => {
  toastMessage.value = message
  showToast.value = true
  setTimeout(() => {
    showToast.value = false
  }, 3000)
}

onMounted(() => {
  initWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
})
</script>

<style>
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.5s;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}

.router-link-active {
  background-color: rgb(30 64 175);
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.animate-pulse {
  animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
}
</style>
