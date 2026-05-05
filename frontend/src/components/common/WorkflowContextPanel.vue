<template>
  <div class="workflow-context">
    <div class="workflow-context__top">
      <div class="workflow-context__body">
        <div v-if="eyebrow" class="workflow-context__eyebrow">{{ eyebrow }}</div>
        <div class="workflow-context__title-row">
          <h3 class="workflow-context__title">{{ title }}</h3>
          <div v-if="$slots.actions" class="workflow-context__actions">
            <slot name="actions" />
          </div>
        </div>
        <p v-if="description" class="workflow-context__description">{{ description }}</p>
      </div>
    </div>

    <div v-if="items.length" class="workflow-context__meta">
      <div v-for="item in items" :key="`${item.label}-${item.value}`" class="workflow-context__meta-item">
        <span class="workflow-context__meta-label">{{ item.label }}</span>
        <strong class="workflow-context__meta-value">{{ item.value || '-' }}</strong>
      </div>
    </div>

    <div v-if="$slots.default" class="workflow-context__footer">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
interface WorkflowContextItem {
  label: string
  value: string | number
}

interface Props {
  title: string
  eyebrow?: string
  description?: string
  items?: WorkflowContextItem[]
}

withDefaults(defineProps<Props>(), {
  eyebrow: '',
  description: '',
  items: () => [],
})
</script>

<style scoped>
.workflow-context {
  position: relative;
  margin-bottom: 20px;
  padding: 20px 22px;
  border: 1px solid rgba(21, 94, 239, 0.14);
  border-radius: 24px;
  background:
    radial-gradient(circle at top right, rgba(44, 114, 255, 0.16), transparent 34%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.96), rgba(248, 251, 255, 0.9));
  box-shadow: 0 18px 48px rgba(16, 35, 63, 0.08);
  overflow: hidden;
}

.workflow-context__eyebrow {
  margin-bottom: 8px;
  color: #155eef;
  font-size: 12px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.workflow-context__title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.workflow-context__title {
  margin: 0;
  color: #10233f;
  font-size: 24px;
  font-weight: 700;
}

.workflow-context__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
}

.workflow-context__description {
  max-width: 900px;
  margin: 10px 0 0;
  color: #55657d;
  line-height: 1.7;
}

.workflow-context__meta {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 12px;
  margin-top: 18px;
}

.workflow-context__meta-item {
  padding: 14px 16px;
  border-radius: 16px;
  border: 1px solid rgba(15, 23, 42, 0.06);
  background: rgba(255, 255, 255, 0.76);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8);
}

.workflow-context__meta-label {
  display: block;
  margin-bottom: 6px;
  color: #7d8ba1;
  font-size: 12px;
}

.workflow-context__meta-value {
  display: block;
  color: #10233f;
  font-size: 15px;
  font-weight: 600;
  word-break: break-word;
}

.workflow-context__footer {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;
}

@media (max-width: 768px) {
  .workflow-context {
    padding: 18px;
  }

  .workflow-context__title-row {
    flex-direction: column;
  }

  .workflow-context__actions {
    justify-content: flex-start;
  }
}
</style>
