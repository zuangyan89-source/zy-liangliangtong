<script setup lang="ts">
import { ref } from 'vue'

const activeModule = ref('LCR200J3')
const modules = [
  { code: 'LCR200J3', name: 'LCR200J3 型动力集中动车组', description: '动力集中动车组专业知识学习模块' },
  { code: '25G', name: '25G 型普速客车', description: '普速客车专业知识学习模块' },
]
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

    <section class="section preview-panel">
      <p class="eyebrow">CURRENT MODULE</p>
      <h2>{{ modules.find(item => item.code === activeModule)?.name }}</h2>
      <p>当前为前端骨架预览。资料上传、章节内容、题库和考试功能将在后续阶段接入真实后端。</p>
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
