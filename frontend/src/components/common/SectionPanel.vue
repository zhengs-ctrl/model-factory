<template>
  <div :class="['section-panel', `section-panel-${variant}`, { 'section-panel--loading': loading }]">
    <div v-if="title || $slots.header" class="section-panel__header">
      <div v-if="title" class="section-panel__title">
        <slot name="icon">
          <el-icon v-if="icon" :size="18" :color="iconColor">
            <component :is="icon" />
          </el-icon>
        </slot>
        <span>{{ title }}</span>
      </div>
      <div v-if="$slots.headerExtra" class="section-panel__header-extra">
        <slot name="headerExtra" />
      </div>
    </div>

    <div class="section-panel__body">
      <slot v-if="!loading" />
      <div v-else class="section-panel__loading">
        <el-skeleton :rows="loadingRows" animated />
      </div>
    </div>

    <div v-if="$slots.footer" class="section-panel__footer">
      <slot name="footer" />
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  title?: string
  icon?: any
  iconColor?: string
  variant?: 'default' | 'bordered' | 'transparent'
  loading?: boolean
  loadingRows?: number
}

withDefaults(defineProps<Props>(), {
  variant: 'default',
  loading: false,
  loadingRows: 3,
})
</script>

<style scoped>
.section-panel {
  border-radius: 18px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(255, 255, 255, 0.84)),
    rgba(255, 255, 255, 0.84);
  box-shadow: 0 18px 48px rgba(16, 35, 63, 0.08);
  transition:
    border-color 180ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1),
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.section-panel-default:hover {
  border-color: rgba(21, 94, 239, 0.12);
  box-shadow: 0 22px 54px rgba(16, 35, 63, 0.1);
}

.section-panel-bordered {
  border-color: rgba(21, 94, 239, 0.18);
  box-shadow: 0 18px 48px rgba(21, 94, 239, 0.12);
}

.section-panel-transparent {
  background: rgba(255, 255, 255, 0.58);
  box-shadow: none;
}

.section-panel__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 18px 22px 14px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
}

.section-panel__title {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #10233f;
  font-size: 16px;
  font-weight: 600;
}

.section-panel__header-extra {
  display: flex;
  align-items: center;
  gap: 12px;
}

.section-panel__body {
  padding: 20px 22px 22px;
}

.section-panel__footer {
  padding: 14px 22px;
  border-top: 1px solid rgba(15, 23, 42, 0.06);
  background: rgba(238, 243, 249, 0.46);
}

.section-panel--loading {
  min-height: 200px;
}

.section-panel__loading {
  padding: 20px;
}

@media (max-width: 768px) {
  .section-panel__header,
  .section-panel__body,
  .section-panel__footer {
    padding-left: 18px;
    padding-right: 18px;
  }
}
</style>
