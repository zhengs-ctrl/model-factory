<template>
  <el-tag :type="tagType" :effect="effect" :class="['status-tag', `status-tag-${status}`]" round>
    <slot>
      {{ label }}
    </slot>
  </el-tag>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { STATUS, STATUS_LABELS, type StatusType } from '@/constants/status'

interface Props {
  status: StatusType
  label?: string
  effect?: 'dark' | 'light' | 'plain'
}

const props = withDefaults(defineProps<Props>(), {
  effect: 'light',
})

const tagType = computed(() => {
  const typeMap: Record<StatusType, any> = {
    [STATUS.CREATED]: 'info',
    [STATUS.QUEUED]: 'warning',
    [STATUS.PREPARING]: 'primary',
    [STATUS.RUNNING]: 'success',
    [STATUS.EXPORTING]: 'success',
    [STATUS.BENCHMARKING]: 'success',
    [STATUS.REPORTING]: 'success',
    [STATUS.COMPLETED]: 'success',
    [STATUS.FAILED]: 'danger',
    [STATUS.CANCELLED]: 'info',
    [STATUS.STOPPED]: 'info',
  }
  return typeMap[props.status]
})

const label = computed(() => props.label || STATUS_LABELS[props.status])
</script>

<style scoped>
.status-tag {
  border: 1px solid transparent;
}

.status-tag-created,
.status-tag-cancelled,
.status-tag-stopped {
  background-color: rgba(148, 163, 184, 0.12);
  border-color: rgba(148, 163, 184, 0.18);
  color: #64748b;
}

.status-tag-queued,
.status-tag-preparing {
  background-color: rgba(37, 99, 235, 0.08);
  border-color: rgba(37, 99, 235, 0.18);
  color: #2563eb;
}

.status-tag-running {
  background-color: rgba(21, 94, 239, 0.08);
  border-color: rgba(21, 94, 239, 0.18);
  color: #155eef;
  animation: pulse 2s ease-in-out infinite;
}

.status-tag-exporting,
.status-tag-benchmarking,
.status-tag-reporting,
.status-tag-completed {
  background-color: rgba(22, 163, 74, 0.08);
  border-color: rgba(22, 163, 74, 0.18);
  color: #16a34a;
}

.status-tag-failed {
  background-color: rgba(220, 38, 38, 0.08);
  border-color: rgba(220, 38, 38, 0.18);
  color: #dc2626;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.72;
  }
}
</style>
