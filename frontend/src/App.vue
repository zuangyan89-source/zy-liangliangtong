<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

type UserProfile = { id: string; email: string; display_name: string; role: string }
type MaterialItem = { id: string; board_code: string; module_code: string | null; title: string; category: string; latest_version: number | null; updated_at: string | null }
type FaultResult = { id: string; title: string; symptoms: string; keywords: string; vehicle_scope: string | null; system_scope: string | null; fault_level: string; criteria: string; source_page: string | null }
type Board = { code: string; name: string; description: string; icon: string; sections: { label: string; category?: string; moduleCode?: string }[] }

const apiBase = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')
const boards: Board[] = [
  {
    code: 'ground_staff', name: '地勤组', icon: '地',
    description: '动车组、普速客车学习资料与专业题库',
    sections: [
      { label: 'LCR200J3 动车组', moduleCode: 'LCR200J3' },
      { label: '25G 型普速客车', moduleCode: '25G' },
      { label: '地勤专业题库', category: '地勤专业题库' },
    ],
  },
  {
    code: 'train_crew', name: '乘务组', icon: '乘',
    description: '动集、普客作业指导书与乘务专业题库',
    sections: [
      { label: '动集作业指导书', category: '动集作业指导书' },
      { label: '普客作业指导书', category: '普客作业指导书' },
      { label: '乘务专业题库', category: '乘务专业题库' },
    ],
  },
  {
    code: 'safety_management', name: '安全管理', icon: '安',
    description: '安全资料、红线管理办法及相关规定',
    sections: [
      { label: '安全资料', category: '安全资料' },
      { label: '红线管理办法', category: '红线管理办法' },
    ],
  },
  {
    code: 'fault_levels', name: '故障等级', icon: '故',
    description: '按故障现象、关键词快速查找对应故障等级',
    sections: [{ label: '故障等级查找', category: '故障等级' }],
  },
]
const activeBoardCode = ref('ground_staff')
const activeSection = ref('全部')
const activeBoard = computed(() => boards.find(item => item.code === activeBoardCode.value) ?? boards[0])
const activeFilter = computed(() => activeBoard.value.sections.find(item => item.label === activeSection.value))
const authMode = ref<'login' | 'register'>('login')
const email = ref('')
const password = ref('')
const displayName = ref('')
const authMessage = ref('')
const authBusy = ref(false)
const currentUser = ref<UserProfile | null>(null)
const materials = ref<MaterialItem[]>([])
const materialBusy = ref(false)
const materialMessage = ref('')
const faultQuery = ref('')
const faultResults = ref<FaultResult[]>([])
const faultMessage = ref('')
const faultBusy = ref(false)
const catalogQuery = ref('')
const catalogResults = ref<(MaterialItem & { board_name: string })[]>([])
const catalogMessage = ref('')
const catalogBusy = ref(false)

async function loadProfile(token: string) {
  const response = await fetch(`${apiBase}/api/v1/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
  if (!response.ok) throw new Error('登录状态已失效，请重新登录')
  currentUser.value = await response.json() as UserProfile
}

async function fetchMaterials() {
  materialBusy.value = true
  materialMessage.value = ''
  try {
    const query = new URLSearchParams({ board_code: activeBoardCode.value })
    if (activeFilter.value?.moduleCode) query.set('module_code', activeFilter.value.moduleCode)
    if (activeFilter.value?.category) query.set('category', activeFilter.value.category)
    const response = await fetch(`${apiBase}/api/v1/materials?${query.toString()}`)
    if (!response.ok) throw new Error('资料列表暂时无法读取')
    materials.value = await response.json() as MaterialItem[]
    if (materials.value.length === 0) materialMessage.value = '这个分类暂时还没有已发布的资料，管理员上传并审核后会显示在这里。'
  } catch (error) {
    materials.value = []
    materialMessage.value = error instanceof Error ? error.message : '无法连接资料服务'
  } finally {
    materialBusy.value = false
  }
}

function selectBoard(code: string) {
  activeBoardCode.value = code
  activeSection.value = '全部'
}

async function searchCatalog() {
  const keyword = catalogQuery.value.trim()
  if (!keyword) {
    catalogResults.value = []
    catalogMessage.value = '请输入限度名称、管理办法名称或相关关键词。'
    return
  }
  catalogBusy.value = true
  catalogMessage.value = ''
  try {
    const query = new URLSearchParams({ q: keyword })
    const response = await fetch(`${apiBase}/api/v1/search?${query.toString()}`)
    if (!response.ok) throw new Error('资料搜索暂时不可用')
    catalogResults.value = await response.json() as (MaterialItem & { board_name: string })[]
    if (catalogResults.value.length === 0) catalogMessage.value = '没有找到匹配的已发布资料。资料上传并审核发布后，才能在这里检索。'
  } catch (error) {
    catalogResults.value = []
    catalogMessage.value = error instanceof Error ? error.message : '搜索失败，请稍后重试'
  } finally {
    catalogBusy.value = false
  }
}

async function searchFaults() {
  faultBusy.value = true
  faultMessage.value = ''
  try {
    const query = new URLSearchParams()
    if (faultQuery.value.trim()) query.set('q', faultQuery.value.trim())
    const response = await fetch(`${apiBase}/api/v1/fault-levels?${query.toString()}`)
    if (!response.ok) throw new Error('故障等级查询暂时不可用')
    faultResults.value = await response.json() as FaultResult[]
    if (faultResults.value.length === 0) faultMessage.value = '暂未找到已审核发布的匹配条目。请核对关键词，或等待管理员导入并审核正式故障等级资料。'
  } catch (error) {
    faultResults.value = []
    faultMessage.value = error instanceof Error ? error.message : '查询失败，请稍后重试'
  } finally {
    faultBusy.value = false
  }
}

async function submitAuth() {
  authBusy.value = true
  authMessage.value = ''
  try {
    if (authMode.value === 'register') {
      const registration = await fetch(`${apiBase}/api/v1/auth/register`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.value, password: password.value, display_name: displayName.value }),
      })
      const result = await registration.json()
      if (!registration.ok) throw new Error(result.detail ?? '注册失败')
      authMode.value = 'login'
      authMessage.value = '注册成功，请使用邮箱和密码登录。'
      password.value = ''
      return
    }
    const response = await fetch(`${apiBase}/api/v1/auth/login`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.value, password: password.value }),
    })
    const result = await response.json()
    if (!response.ok) throw new Error(result.detail ?? '登录失败')
    sessionStorage.setItem('zy_access_token', result.access_token as string)
    await loadProfile(result.access_token as string)
    password.value = ''
    authMessage.value = '登录成功。'
  } catch (error) {
    authMessage.value = error instanceof Error ? error.message : '网络连接失败，请稍后重试'
  } finally {
    authBusy.value = false
  }
}

function logout() {
  sessionStorage.removeItem('zy_access_token')
  currentUser.value = null
  authMessage.value = '已退出登录。'
}

watch([activeBoardCode, activeSection], () => { void fetchMaterials() })
onMounted(async () => {
  void fetchMaterials()
  const token = sessionStorage.getItem('zy_access_token')
  if (!token) return
  try { await loadProfile(token) } catch { logout() }
})
</script>

<template>
  <main class="page-shell">
    <header class="topbar">
      <div class="brand-mark">ZY</div>
      <div><p class="eyebrow">专业知识学习平台</p><h1>车辆亮亮通</h1></div>
      <span class="status">开发预览</span>
    </header>

    <section class="hero">
      <p class="eyebrow light">WELCOME TO ZY LEARNING</p>
      <h2>四大业务板块<br />让学习与查询更高效</h2>
      <p>地勤、乘务、安全管理、故障等级，分类清晰，资料各归其位。</p>
    </section>

    <section class="auth-panel">
      <template v-if="currentUser">
        <div><p class="eyebrow">SIGNED IN</p><h2>欢迎，{{ currentUser.display_name }}</h2>
          <p class="auth-subtitle">{{ currentUser.email }} · {{ currentUser.role === 'admin' ? '管理员' : '学员' }}</p></div>
        <button class="auth-submit secondary" @click="logout">退出登录</button>
      </template>
      <template v-else>
        <div class="auth-heading">
          <div><p class="eyebrow">ACCOUNT</p><h2>{{ authMode === 'login' ? '账号登录' : '创建学习账号' }}</h2></div>
          <div class="auth-switch">
            <button :class="{ active: authMode === 'login' }" @click="authMode = 'login'; authMessage = ''">登录</button>
            <button :class="{ active: authMode === 'register' }" @click="authMode = 'register'; authMessage = ''">注册</button>
          </div>
        </div>
        <form class="auth-form" @submit.prevent="submitAuth">
          <label v-if="authMode === 'register'">学习昵称<input v-model="displayName" required maxlength="80" placeholder="请输入昵称" /></label>
          <label>邮箱<input v-model="email" type="email" required maxlength="254" autocomplete="email" placeholder="请输入邮箱地址" /></label>
          <label>密码<input v-model="password" type="password" required minlength="10" maxlength="128" :autocomplete="authMode === 'login' ? 'current-password' : 'new-password'" placeholder="至少 10 位" /></label>
          <button class="auth-submit" type="submit" :disabled="authBusy">{{ authBusy ? '请稍候…' : authMode === 'login' ? '登录平台' : '注册学员账号' }}</button>
        </form>
        <p v-if="authMessage" class="auth-message" role="status">{{ authMessage }}</p>
        <p class="auth-note">注册账号默认为学员；正式使用需先部署并配置后端服务。</p>
      </template>
    </section>

    <section class="quick-search-panel" aria-label="限度和管理办法模糊搜索">
      <div class="quick-search-heading">
        <div><p class="eyebrow">QUICK DOCUMENT SEARCH</p><h2>限度、管理办法查找</h2></div>
        <span class="search-symbol">⌕</span>
      </div>
      <form class="quick-search-form" @submit.prevent="searchCatalog">
        <input v-model="catalogQuery" maxlength="120" placeholder="输入限度、管理办法、资料名称或关键词" aria-label="限度和管理办法搜索关键词" />
        <button type="submit" :disabled="catalogBusy">{{ catalogBusy ? '搜索中…' : '搜索' }}</button>
      </form>
      <p class="quick-search-hint">支持关键词模糊匹配，搜索范围为四大板块已审核发布的资料。</p>
      <p v-if="catalogMessage" class="quick-search-message">{{ catalogMessage }}</p>
      <div v-else-if="catalogResults.length" class="quick-search-results">
        <article v-for="item in catalogResults" :key="item.id" class="quick-result">
          <span class="quick-result-tag">{{ item.board_name }}</span>
          <div><strong>{{ item.title }}</strong><small>{{ item.category }}<template v-if="item.module_code"> · {{ item.module_code }}</template></small></div>
        </article>
      </div>
    </section>

    <section class="section">
      <div class="section-heading"><div><p class="eyebrow">MAIN SECTIONS</p><h2>四大板块</h2></div><span class="count">4 个板块</span></div>
      <div class="board-grid">
        <button v-for="board in boards" :key="board.code" class="board-card"
          :class="{ selected: activeBoardCode === board.code }" @click="selectBoard(board.code)">
          <span class="board-icon">{{ board.icon }}</span>
          <span class="board-copy"><strong>{{ board.name }}</strong><small>{{ board.description }}</small></span>
          <span class="chevron">{{ activeBoardCode === board.code ? '✓' : '›' }}</span>
        </button>
      </div>
    </section>

    <section class="section materials-panel">
      <template v-if="activeBoardCode === 'fault_levels'">
        <div class="section-heading"><div><p class="eyebrow">FAULT LEVEL LOOKUP</p><h2>故障等级查找</h2></div></div>
        <form class="fault-search" @submit.prevent="searchFaults">
          <input v-model="faultQuery" maxlength="120" placeholder="输入故障名称、现象或关键词" aria-label="故障关键词" />
          <button class="auth-submit" type="submit" :disabled="faultBusy">{{ faultBusy ? '查询中…' : '查找' }}</button>
        </form>
        <p class="section-description">只显示管理员审核发布且有正式来源依据的故障等级条目。</p>
        <p v-if="faultMessage" class="material-empty">{{ faultMessage }}</p>
        <div v-else class="fault-results">
          <article v-for="item in faultResults" :key="item.id" class="fault-card">
            <div class="fault-card-heading"><strong>{{ item.title }}</strong><span>{{ item.fault_level }}</span></div>
            <p>{{ item.symptoms }}</p>
            <small v-if="item.vehicle_scope || item.system_scope">适用范围：{{ item.vehicle_scope || '未限定车型' }} · {{ item.system_scope || '未限定系统' }}</small>
            <small>判断依据：{{ item.criteria }}</small>
            <small v-if="item.source_page">来源页码：{{ item.source_page }}</small>
          </article>
        </div>
      </template>
      <template v-else>
        <div class="section-heading"><div><p class="eyebrow">LEARNING CATALOG</p><h2>{{ activeBoard.name }}</h2></div><span class="count">{{ materials.length }} 项</span></div>
        <div class="section-tabs">
          <button :class="{ active: activeSection === '全部' }" @click="activeSection = '全部'">全部</button>
          <button v-for="section in activeBoard.sections" :key="section.label"
            :class="{ active: activeSection === section.label }" @click="activeSection = section.label">{{ section.label }}</button>
        </div>
        <p class="section-description">{{ activeBoard.description }}</p>
        <p v-if="materialBusy" class="material-empty">正在读取资料…</p>
        <p v-else-if="materialMessage" class="material-empty">{{ materialMessage }}</p>
        <div v-else class="material-list">
          <article v-for="item in materials" :key="item.id" class="material-card">
            <span class="pdf-mark">资料</span>
            <div class="material-copy"><strong>{{ item.title }}</strong><small>{{ item.category }} · 第 {{ item.latest_version ?? 1 }} 版</small></div>
          </article>
        </div>
      </template>
    </section>

    <section class="section preview-panel">
      <p class="eyebrow">PLATFORM FEATURES</p><h2>学习功能持续完善中</h2>
      <div class="feature-grid">
        <div class="feature"><span>01</span><strong>资料学习</strong><small>按板块、车型与类别归档</small></div>
        <div class="feature"><span>02</span><strong>题库练习</strong><small>地勤组、乘务组独立题库</small></div>
        <div class="feature"><span>03</span><strong>模拟考试</strong><small>计时答题与成绩统计</small></div>
        <div class="feature"><span>04</span><strong>故障查询</strong><small>故障等级快速检索</small></div>
      </div>
    </section>
    <footer>ZY 车辆亮亮通 · 正式资料为学习内容依据</footer>
  </main>
</template>
