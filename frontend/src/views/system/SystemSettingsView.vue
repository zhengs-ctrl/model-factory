<template>
  <div class="system-settings-view">
    <PageHeader title="系统设置" subtitle="系统概览与 LLM 供应商配置">
      <template #extra>
        <el-button
          type="primary"
          :loading="saving"
          :disabled="loading"
          @click="saveLlmConfig"
        >
          保存 LLM 配置
        </el-button>
      </template>
    </PageHeader>

    <el-alert
      v-if="restartPending"
      title="新的 LLM 配置已保存，系统正在自动重启 backend-api 和 worker-orchestrator。AI 分析会短暂不可用，页面将自动刷新状态。"
      type="warning"
      :closable="false"
      show-icon
      class="system-settings-alert"
    />

    <el-row :gutter="16">
      <el-col :xs="24" :lg="12">
        <SectionPanel title="基础信息" :loading="loading">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="应用名称">{{ summary.app_name || '-' }}</el-descriptions-item>
            <el-descriptions-item label="数据目录">{{ summary.data_root || '-' }}</el-descriptions-item>
            <el-descriptions-item label="数据库">{{ summary.database?.host }}:{{ summary.database?.port }} / {{ summary.database?.name }}</el-descriptions-item>
            <el-descriptions-item label="Redis">{{ summary.redis?.host }}:{{ summary.redis?.port }}</el-descriptions-item>
            <el-descriptions-item label="MinIO">{{ summary.minio?.endpoint }}</el-descriptions-item>
          </el-descriptions>
        </SectionPanel>
      </el-col>
      <el-col :xs="24" :lg="12">
        <SectionPanel title="对象数量" :loading="loading">
          <el-table :data="countRows" empty-text="暂无数据">
            <el-table-column prop="label" label="对象" min-width="160" />
            <el-table-column prop="value" label="数量" width="120" />
          </el-table>
        </SectionPanel>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :xs="24" :xl="14">
        <SectionPanel title="LLM 配置" :loading="loading">
          <el-form label-width="110px" class="llm-form">
            <el-form-item label="当前来源">
              <el-tag effect="plain" :type="llmConfig.source === 'database' ? 'success' : 'info'">
                {{ llmConfig.source === 'database' ? '数据库配置' : '环境变量回退' }}
              </el-tag>
            </el-form-item>
            <el-form-item label="供应商">
              <el-select v-model="llmForm.provider" placeholder="请选择供应商" @change="handleProviderChange">
                <el-option label="智谱 AI" value="zhipu" />
                <el-option label="AutoDL / OpenAI 兼容" value="autodl" />
                <el-option label="自定义兼容端点" value="custom" />
              </el-select>
            </el-form-item>
            <el-form-item label="模型名称">
              <el-input v-model="llmForm.model" placeholder="例如 glm-5.1" />
            </el-form-item>
            <el-form-item label="Base URL">
              <el-input v-model="llmForm.base_url" placeholder="例如 https://open.bigmodel.cn/api/paas/v4/" />
            </el-form-item>
            <el-form-item label="API Key">
              <el-input
                v-model="llmForm.api_key"
                type="password"
                show-password
                clearable
                :placeholder="apiKeyPlaceholder"
              />
              <div class="llm-form__hint">
                当前已配置: <span>{{ llmConfig.api_key_masked || '未配置' }}</span>
                <span>留空表示保持当前 Key。</span>
              </div>
            </el-form-item>
          </el-form>
          <template #footer>
            <div class="llm-form__footer">
              <span class="hint-text">保存后将自动重启分析相关服务。</span>
              <el-button type="primary" :loading="saving" @click="saveLlmConfig">保存配置</el-button>
            </div>
          </template>
        </SectionPanel>
      </el-col>
      <el-col :xs="24" :xl="10">
        <SectionPanel title="LLM 运行状态" :loading="loading">
          <div class="llm-test-strip">
            <div>
              <strong>连通性测试</strong>
              <span>使用当前已保存配置，验证鉴权方式、模型资源和接口可用性。</span>
            </div>
            <el-button type="primary" plain :loading="testingLlm" @click="testLlmConnectivity">
              测试当前配置
            </el-button>
          </div>
          <el-alert
            v-if="llmTestResult"
            :title="llmTestResult.message || 'LLM 连通性测试完成'"
            :type="llmTestResult.ok ? 'success' : 'warning'"
            :closable="true"
            show-icon
            class="llm-test-alert"
            @close="llmTestResult = null"
          >
            <template #default>
              <div class="llm-test-meta">
                <el-tag effect="plain">鉴权: {{ llmTestResult.auth_method || '-' }}</el-tag>
                <el-tag effect="plain">分类: {{ llmTestResult.category || '-' }}</el-tag>
                <el-tag effect="plain">HTTP: {{ llmTestResult.status_code || '-' }}</el-tag>
              </div>
            </template>
          </el-alert>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="启用状态">
              <el-tag :type="llmUsage.enabled ? 'success' : 'info'">
                {{ llmUsage.enabled ? '已启用' : '未启用' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="当前供应商">{{ llmUsage.provider || '-' }}</el-descriptions-item>
            <el-descriptions-item label="当前模型">{{ llmUsage.model || '-' }}</el-descriptions-item>
            <el-descriptions-item label="分析总数">{{ llmUsage.total_analyses ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="成功分析">{{ llmUsage.completed_analyses ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="失败分析">{{ llmUsage.failed_analyses ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="Prompt Tokens">{{ llmUsage.prompt_tokens ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="Completion Tokens">{{ llmUsage.completion_tokens ?? 0 }}</el-descriptions-item>
          </el-descriptions>
        </SectionPanel>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'

const loading = ref(false)
const saving = ref(false)
const testingLlm = ref(false)
const restartPending = ref(false)
const summary = ref<any>({})
const llmUsage = ref<any>({})
const llmConfig = ref<any>({
  provider: 'disabled',
  model: '',
  base_url: '',
  api_key_masked: '',
  has_api_key: false,
  enabled: false,
  source: 'environment',
  updated_at: null,
})
const llmForm = reactive({
  provider: 'zhipu',
  model: '',
  base_url: '',
  api_key: '',
})
const llmTestResult = ref<any | null>(null)

const PROVIDER_DEFAULTS: Record<string, { model: string; base_url: string }> = {
  zhipu: {
    model: 'glm-5.1',
    base_url: 'https://open.bigmodel.cn/api/paas/v4/',
  },
  autodl: {
    model: 'GLM-5.1',
    base_url: 'https://www.autodl.art/api/v1/',
  },
  custom: {
    model: '',
    base_url: '',
  },
}

const countRows = computed(() =>
  Object.entries(summary.value.counts || {}).map(([label, value]) => ({ label, value })),
)

const apiKeyPlaceholder = computed(() => {
  if (llmForm.provider === 'zhipu') return '请输入智谱 API Key'
  if (llmForm.provider === 'autodl') return '请输入 AutoDL API Key'
  return '请输入兼容 OpenAI 接口的 API Key'
})

function applyLlmConfigForm(data: any) {
  const defaults = PROVIDER_DEFAULTS[data?.provider] || PROVIDER_DEFAULTS.custom
  llmForm.provider = data?.provider || 'zhipu'
  llmForm.model = data?.model || defaults.model
  llmForm.base_url = data?.base_url || defaults.base_url
  llmForm.api_key = ''
}

function handleProviderChange(provider: string) {
  const defaults = PROVIDER_DEFAULTS[provider] || PROVIDER_DEFAULTS.custom
  if (provider !== 'custom') {
    llmForm.model = defaults.model
    llmForm.base_url = defaults.base_url
  }
}

async function loadOverview() {
  const response = await api.system.getSummary()
  summary.value = response.data
}

async function loadLlmState(config?: any) {
  const [configResponse, usageResponse] = await Promise.all([
    api.system.getLlmConfig(config),
    api.system.getLlmUsage(config),
  ])
  llmConfig.value = configResponse.data
  llmUsage.value = usageResponse.data
  applyLlmConfigForm(configResponse.data)
}

async function loadPageData() {
  loading.value = true
  try {
    await Promise.all([loadOverview(), loadLlmState()])
  } finally {
    loading.value = false
  }
}

function validateLlmForm() {
  if (!['zhipu', 'autodl', 'custom'].includes(llmForm.provider)) {
    throw new Error('请选择有效的供应商')
  }
  if (!llmForm.model.trim()) {
    throw new Error('模型名称不能为空')
  }
  if (!llmForm.base_url.trim()) {
    throw new Error('Base URL 不能为空')
  }
  if (llmForm.provider !== llmConfig.value.provider && !llmForm.api_key.trim()) {
    throw new Error('切换供应商时必须重新填写 API Key')
  }
}

function sleep(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}

async function waitForRuntimeRecovery() {
  restartPending.value = true
  for (let attempt = 0; attempt < 25; attempt += 1) {
    await sleep(attempt < 3 ? 2000 : 4000)
    try {
      await loadLlmState({ silentError: true })
      restartPending.value = false
      ElMessage.success('LLM 配置已生效')
      return
    } catch (error) {
      // 服务重启窗口内允许短暂失败，继续重试
    }
  }
  restartPending.value = false
  ElMessage.warning('配置已保存，但暂未确认服务恢复，请稍后手动刷新页面确认。')
}

async function saveLlmConfig() {
  try {
    validateLlmForm()
  } catch (error: any) {
    ElMessage.warning(error.message || '请先完善 LLM 配置')
    return
  }

  saving.value = true
  try {
    const payload: Record<string, string> = {
      provider: llmForm.provider,
      model: llmForm.model.trim(),
      base_url: llmForm.base_url.trim(),
    }
    if (llmForm.api_key.trim()) {
      payload.api_key = llmForm.api_key.trim()
    }

    const response = await api.system.updateLlmConfig(payload)
    llmConfig.value = response.data
    llmUsage.value = {
      ...llmUsage.value,
      enabled: response.data.enabled,
      provider: response.data.provider,
      model: response.data.model,
    }
    applyLlmConfigForm(response.data)
    ElMessage.success(response.data.message || 'LLM 配置已保存')
    void waitForRuntimeRecovery()
  } finally {
    saving.value = false
  }
}

async function testLlmConnectivity() {
  testingLlm.value = true
  llmTestResult.value = null
  try {
    const response = await api.system.testLlmConfig()
    llmTestResult.value = response.data
    if (response.data?.ok) {
      ElMessage.success(response.data.message || 'LLM 连通性测试通过')
    } else {
      ElMessage.warning(response.data?.message || 'LLM 连通性测试未通过')
    }
  } finally {
    testingLlm.value = false
  }
}

onMounted(loadPageData)
</script>

<style scoped>
.system-settings-alert {
  margin-bottom: 16px;
}

.llm-form {
  max-width: 760px;
}

.llm-form :deep(.el-select),
.llm-form :deep(.el-input) {
  width: 100%;
}

.llm-form__hint {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  color: #8c98a8;
  font-size: 12px;
  line-height: 1.5;
}

.llm-form__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.llm-test-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 14px;
  padding: 14px;
  border: 1px solid rgba(37, 99, 235, 0.12);
  border-radius: 16px;
  background:
    radial-gradient(circle at 0% 0%, rgba(37, 99, 235, 0.12), transparent 34%),
    linear-gradient(135deg, rgba(248, 250, 252, 0.96), rgba(255, 255, 255, 0.9));
}

.llm-test-strip strong,
.llm-test-strip span {
  display: block;
}

.llm-test-strip strong {
  color: #0f172a;
}

.llm-test-strip span {
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
}

.llm-test-alert {
  margin-bottom: 14px;
}

.llm-test-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.hint-text {
  color: #8c98a8;
  font-size: 12px;
}

@media (max-width: 768px) {
  .llm-form__footer {
    flex-direction: column;
    align-items: stretch;
  }

  .llm-test-strip {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
