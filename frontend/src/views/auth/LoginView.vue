<template>
  <div class="login-page">
    <div class="background-decoration">
      <div class="decoration-orb orb-1"></div>
      <div class="decoration-orb orb-2"></div>
      <div class="grid-overlay"></div>
    </div>

    <div class="login-shell">
      <section class="login-story glass-panel">
        <div class="login-story__eyebrow">AutoTrain Model Factory</div>
        <div class="logo">
          <div class="logo-icon">
            <el-icon size="34"><DataAnalysis /></el-icon>
          </div>
          <div>
            <h1>围绕训练主线构建的模型工厂</h1>
            <p class="subtitle">从项目、任务、数据集、训练 Trial 到注册、评测和审核交付，统一在同一套业务链路中推进。</p>
          </div>
        </div>

        <div class="story-grid">
          <div class="story-card">
            <strong>项目驱动</strong>
            <p>用户先进入项目，再继续任务、数据和模型流转，避免在多个散页之间迷失。</p>
          </div>
          <div class="story-card">
            <strong>训练闭环</strong>
            <p>支持计划、Trial、日志、自动调优、排行榜和训练报告的连续跟踪。</p>
          </div>
          <div class="story-card">
            <strong>模型交付</strong>
            <p>注册模型后继续批量评测、单图试用、综合验收和审核发布。</p>
          </div>
        </div>

        <div class="system-info">
          <div class="info-item">
            <el-icon><Cpu /></el-icon>
            <span>支持多 GPU 训练</span>
          </div>
          <div class="info-item">
            <el-icon><Document /></el-icon>
            <span>覆盖训练到交付全流程</span>
          </div>
          <div class="info-item">
            <el-icon><Lock /></el-icon>
            <span>统一账号与审批门禁</span>
          </div>
        </div>
      </section>

      <section class="login-panel glass-panel">
        <div class="form-header">
          <h2>登录平台</h2>
          <p>请输入账号信息后进入当前工作区。</p>
        </div>

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="handleLogin">
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              :prefix-icon="User"
              size="large"
              clearable
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              :prefix-icon="Lock"
              size="large"
              show-password
              clearable
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <div class="form-options">
            <el-checkbox v-model="form.remember">记住我</el-checkbox>
            <el-link type="primary" @click="handleForgotPassword">忘记密码？</el-link>
          </div>

          <el-button type="primary" size="large" :loading="loading" class="login-button" @click="handleLogin">
            {{ loading ? '登录中...' : '登录并进入工作区' }}
          </el-button>

          <div class="form-footer">
            <span>还没有账号？</span>
            <el-link type="primary" @click="handleRegister">联系管理员开通</el-link>
          </div>
        </el-form>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { DataAnalysis, User, Lock, Cpu, Document } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
  remember: false,
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度在 3 到 20 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在 6 到 20 个字符', trigger: 'blur' },
  ],
}

const handleLogin = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    loading.value = true
    await authStore.login(form.username, form.password)

    if (form.remember) {
      localStorage.setItem('remember_username', form.username)
    } else {
      localStorage.removeItem('remember_username')
    }

    ElMessage.success('登录成功')
    const redirect = route.query.redirect as string || '/'
    router.push(redirect)
  } catch (error: any) {
    console.error('登录失败:', error)

    if (error.response?.status === 401) {
      ElMessage.error('用户名或密码错误')
    } else if (error.response?.status === 422) {
      const errors = error.response.data?.detail
      if (errors && typeof errors === 'object') {
        const firstError = Object.values(errors)[0]
        ElMessage.error(Array.isArray(firstError) ? firstError[0] : firstError)
      } else {
        ElMessage.error('登录失败，请检查输入信息')
      }
    } else {
      ElMessage.error('登录失败，请稍后重试')
    }
  } finally {
    loading.value = false
  }
}

const handleRegister = () => {
  ElMessage.info('当前请使用管理员分配的账号登录')
}

const handleForgotPassword = () => {
  ElMessageBox.prompt('请输入您的邮箱地址', '忘记密码', {
    confirmButtonText: '发送',
    cancelButtonText: '取消',
    inputPlaceholder: '请输入邮箱地址',
    inputType: 'email',
    inputValidator: (value: string) => {
      if (!value) return '请输入邮箱地址'
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return '请输入有效的邮箱地址'
      return true
    },
  }).then(async ({ value }) => {
    try {
      await new Promise((resolve) => setTimeout(resolve, 1000))
      ElMessage.success(`重置密码链接已发送到 ${value}`)
      router.push('/login')
    } catch {
      ElMessage.error('发送重置邮件失败，请稍后重试')
    }
  }).catch(() => {
    // ignore cancel
  })
}

const init = () => {
  const rememberedUsername = localStorage.getItem('remember_username')
  if (rememberedUsername) {
    form.username = rememberedUsername
    form.remember = true
  }
}

onMounted(init)
</script>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
}

.background-decoration {
  position: absolute;
  inset: 0;
}

.decoration-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(12px);
}

.orb-1 {
  top: -120px;
  left: -80px;
  width: 360px;
  height: 360px;
  background: radial-gradient(circle, rgba(44, 114, 255, 0.22), transparent 68%);
}

.orb-2 {
  right: -120px;
  bottom: -120px;
  width: 420px;
  height: 420px;
  background: radial-gradient(circle, rgba(20, 184, 166, 0.18), transparent 70%);
}

.grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(21, 94, 239, 0.04) 1px, transparent 1px),
    linear-gradient(90deg, rgba(21, 94, 239, 0.04) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.75), transparent 88%);
}

.login-shell {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(380px, 460px);
  gap: 24px;
  max-width: 1240px;
  min-height: 100vh;
  margin: 0 auto;
  padding: 40px 24px;
  align-items: center;
}

.login-story,
.login-panel {
  padding: 28px;
}

.login-story__eyebrow {
  margin-bottom: 12px;
  color: #155eef;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.logo {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

.logo-icon {
  display: grid;
  place-items: center;
  width: 72px;
  height: 72px;
  border-radius: 24px;
  background: linear-gradient(135deg, #155eef, #2c72ff);
  color: #ffffff;
  box-shadow: 0 18px 32px rgba(21, 94, 239, 0.2);
}

.logo h1 {
  margin: 0;
  color: #10233f;
  font-size: 34px;
  line-height: 1.15;
}

.subtitle {
  margin: 12px 0 0;
  color: #55657d;
  font-size: 16px;
  line-height: 1.7;
}

.story-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 28px;
}

.story-card {
  padding: 18px;
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.78);
}

.story-card strong {
  display: block;
  margin-bottom: 8px;
  color: #10233f;
}

.story-card p {
  margin: 0;
  color: #55657d;
  line-height: 1.65;
}

.system-info {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 22px;
}

.info-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 38px;
  padding: 0 14px;
  border-radius: 999px;
  background: rgba(21, 94, 239, 0.08);
  color: #155eef;
  font-size: 13px;
}

.form-header {
  margin-bottom: 24px;
}

.form-header h2 {
  margin: 0 0 8px;
  color: #10233f;
  font-size: 28px;
}

.form-header p {
  margin: 0;
  color: #55657d;
}

.form-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

.login-button {
  width: 100%;
  min-height: 46px;
}

.form-footer {
  margin-top: 18px;
  text-align: center;
  color: #7d8ba1;
}

@media (max-width: 1080px) {
  .login-shell {
    grid-template-columns: 1fr;
    max-width: 760px;
  }

  .story-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .login-shell {
    padding: 18px;
  }

  .login-story,
  .login-panel {
    padding: 20px;
  }

  .logo {
    grid-template-columns: 1fr;
  }

  .logo h1 {
    font-size: 28px;
  }

  .form-options {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
