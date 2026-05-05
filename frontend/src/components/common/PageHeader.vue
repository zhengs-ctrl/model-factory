<template>
  <div class="page-header glass-panel animate-fade-in">
    <div class="page-header__main">
      <div class="page-header__content">
        <div v-if="eyebrow" class="page-header__eyebrow">{{ eyebrow }}</div>
        <div class="page-header__title-group">
          <h1 class="page-header__title">{{ title }}</h1>
          <div v-if="subtitle" class="page-header__subtitle">{{ subtitle }}</div>
        </div>
        <div v-if="description || $slots.description" class="page-header__description">
          <slot name="description">
            {{ description }}
          </slot>
        </div>
      </div>

      <div v-if="$slots.extra || $slots.actions" class="page-header__side">
        <div v-if="$slots.extra" class="page-header__extra">
          <slot name="extra" />
        </div>
        <div v-if="$slots.actions" class="page-header__actions">
          <slot name="actions" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  title: string
  eyebrow?: string
  subtitle?: string
  description?: string
}

defineProps<Props>()
</script>

<style scoped>
.page-header {
  margin-bottom: 20px;
  padding: 22px 24px;
}

.page-header__main {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
}

.page-header__content {
  flex: 1;
  min-width: 0;
}

.page-header__eyebrow {
  margin-bottom: 10px;
  color: #155eef;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.page-header__title-group {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px 14px;
}

.page-header__title {
  margin: 0;
  color: #10233f;
  font-size: 30px;
  font-weight: 600;
  line-height: 1.2;
}

.page-header__subtitle {
  color: #55657d;
  font-size: 15px;
}

.page-header__description {
  max-width: 880px;
  margin-top: 10px;
  color: #55657d;
  font-size: 14px;
  line-height: 1.6;
}

.page-header__side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}

.page-header__extra,
.page-header__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
}

@media (max-width: 960px) {
  .page-header {
    padding: 20px;
  }

  .page-header__main {
    flex-direction: column;
  }

  .page-header__side,
  .page-header__extra,
  .page-header__actions {
    width: 100%;
    justify-content: flex-start;
    align-items: flex-start;
  }

  .page-header__title {
    font-size: 26px;
  }
}
</style>
