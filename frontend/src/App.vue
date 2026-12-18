<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

type UserProfile = { id: string; email: string; display_name: string; role: string }
type MaterialItem = { id: string; module_code: string; title: string; category: string; latest_version: number | null; updated_at: string | null }

const apiBase = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')
const activeModule = ref('LCR200J3')
const modules = [
  { code: 'LCR200J3', name: 'LCR200J3 型动力集中动车组', description: '动力集中动车组专业知识学习模块' },
  { code: '25G', name: '25G 型普速客车', description: '普速客车专业知识学习模块' },
]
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

async function loadProfile(token: string) {
  const response = await fetch(`${apiBase}/api/v1/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) throw new Error('登录状态已失效，请重新登录')
  currentUser.value = await response.json() as UserProfile
}

async function fetchMaterials() {
  materialBusy.value = true
  materialMessage.value = ''
  try {
    const query = new URLSearchParams({ module_code: activeModule.value })
    const response = await fetch(`${apiBase}/api/v1/materials?${query.toString()}`)
    if (!response.ok) throw new Error('资料列表暂时无法读取')
    materials.value = await response.json() as MaterialItem[]
    if (materials.value.length === 0) materialMessage.value = '该车型暂时没有已发布的学习资料。'
  } catch (error) {
    materials.value = []
    materialMessage.value = error instanceof Error ? error.message : '无法连接资料服务'
  } finally {
    materialBusy.value = false
  }
}

async function submitAuth() {
  authBusy.value = true
  authMessage.value = ''
  try {
    if (authMode.value === 'register') {
      const registration = await fetch(`${apiBase}/api/v1/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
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
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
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

watch(activeModule, () => { void fetchMaterials() })

onMounted(async () => {
  void fetchMaterials()
  const token = sessionStorage.getItem('zy_access_token')
  if (!token) return
  try {
    await loadProfile(token)
  } catch {
    logout()
  }
})
</script>

<template>
  <main class="page-shell">
    <header class="topbar">
      <div class="brand-mark">ZY</div>
      <div>
        <p class="eyebrow">专业知识学习平台</p>
        <h1>车辆亮亮通</h1>
      </div>
      <span class="status">开发预览</span>
    </header>

    <section class="hero">
      <p class="eyebrow light">WELCOME TO ZY LEARNING</p>
      <h2>让专业学习<br />更清晰、更高效</h2>
      <p>围绕车型资料、章节学习、题库练习与模拟考试，逐步建设一站式学习平台。</p>
    </section>

    <section class="auth-panel">
      <template v-if="currentUser">
        <div>
          <p class="eyebrow">SIGNED IN</p>
          <h2>欢迎，{{ currentUser.display_name }}</h2>
          <p class="auth-subtitle">{{ currentUser.email }} · {{ currentUser.role === 'admin' ? '管理员' : '学员' }}</p>
        </div>
        <button class="auth-submit secondary" @click="logout">退出登录</button>
      </template>
      <template v-else>
        <div class="auth-heading">
          <div>
            <p class="eyebrow">ACCOUNT</p>
            <h2>{{ authMode === 'login' ? '账号登录' : '创建学习账号' }}</h2>
          </div>
          <div class="auth-switch">
            <button :class="{ active: authMode === 'login' }" @click="authMode = 'login'; authMessage = ''">登录</button>
            <button :class="{ active: authMode === 'register' }" @click="authMode = 'register'; authMessage = ''">注册</button>
          </div>
        </div>
        <form class="auth-form" @submit.prevent="submitAuth">
          <label v-if="authMode === 'register'">学习昵称
            <input v-model="displayName" required maxlength="80" placeholder="请输入昵称" />
          </label>
          <label>邮箱
            <input v-model="email" type="email" required maxlength="254" autocomplete="email" placeholder="请输入邮箱地址" />
          </label>
          <label>密码
            <input v-model="password" type="password" required minlength="10" maxlength="128" :autocomplete="authMode === 'login' ? 'current-password' : 'new-password'" placeholder="至少 10 位" />
          </label>
          <button class="auth-submit" type="submit" :disabled="authBusy">
            {{ authBusy ? '请稍候…' : authMode === 'login' ? '登录平台' : '注册学员账号' }}
          </button>
        </form>
        <p v-if="authMessage" class="auth-message" role="status">{{ authMessage }}</p>
        <p class="auth-note">目前需要后端服务已部署并配置登录密钥，注册账号默认为学员。</p>
      </template>
    </section>

    <section class="section">
      <div class="section-heading">
        <div>
          <p class="eyebrow">LEARNING MODULES</p>
          <h2>选择车型模块</h2>
        </div>
        <span class="count">2 个模块</span>
      </div>

      <div class="module-list">
        <button
          v-for="item in modules"
          :key="item.code"
          class="module-card"
          :class="{ selected: activeModule === item.code }"
          @click="activeModule = item.code"
        >
          <span class="module-icon">{{ item.code === '25G' ? '25G' : 'L3' }}</span>
          <span class="module-copy">
            <strong>{{ item.name }}</strong>
            <small>{{ item.description }}</small>
          </span>
          <span class="chevron">{{ activeModule === item.code ? '✓' : '›' }}</span>
        </button>
      </div>
    </section>

    <section class="section materials-panel">
      <div class="section-heading">
        <div>
          <p class="eyebrow">PUBLISHED MATERIALS</p>
          <h2>学习资料</h2>
        </div>
        <span class="count">{{ materials.length }} 份资料</span>
      </div>
      <p v-if="materialBusy" class="material-empty">正在读取资料…</p>
      <p v-else-if="materialMessage" class="material-empty">{{ materialMessage }}</p>
      <div v-else class="material-list">
        <article v-for="item in materials" :key="item.id" class="material-card">
          <span class="pdf-mark">PDF</span>
          <div class="material-copy">
            <strong>{{ item.title }}</strong>
            <small>{{ item.category }} · 第 {{ item.latest_version ?? 1 }} 版</small>
          </div>
        </article>
      </div>
    </section>

    <section class="section preview-panel">
      <p class="eyebrow">CURRENT MODULE</p>
      <h2>{{ modules.find(item => item.code === activeModule)?.name }}</h2>
      <p>资料上传、章节内容、题库和考试功能仍在开发中。学员端只展示管理员审核发布的正式资料。</p>
      <div class="feature-grid">
        <div class="feature"><span>01</span><strong>资料学习</strong><small>正式资料与章节</small></div>
        <div class="feature"><span>02</span><strong>题库练习</strong><small>按章节巩固知识</small></div>
        <div class="feature"><span>03</span><strong>模拟考试</strong><small>计时答题与成绩</small></div>
        <div class="feature"><span>04</span><strong>错题回顾</strong><small>整理薄弱知识点</small></div>
      </div>
    </section>

    <footer>ZY 车辆亮亮通 · 正式资料为学习内容依据</footer>
  </main>
</template>
