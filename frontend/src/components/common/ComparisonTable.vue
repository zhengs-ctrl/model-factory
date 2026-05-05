<template>
  <div class="comparison-table">
    <div class="comparison-table__header">
      <div class="comparison-table__title">{{ title }}</div>
      <div v-if="$slots.actions" class="comparison-table__actions">
        <slot name="actions" />
      </div>
    </div>

    <div class="comparison-table__content">
      <el-table
        :data="displayData"
        :loading="loading"
        :max-height="maxHeight"
        class="comparison-table__table"
        stripe
        border
        highlight-current-row
      >
        <el-table-column
          v-for="column in columns"
          :key="column.key"
          :prop="column.key"
          :label="column.label"
          :width="column.width"
          :min-width="column.minWidth"
          :align="column.align || 'left'"
          :sortable="column.sortable"
        >
          <template #default="{ row, column: col }">
            <template v-if="column.type === 'metric'">
              <div class="metric-cell">
                <span class="metric-value">{{ row[col.property] }}</span>
                <span v-if="column.unit" class="metric-unit">{{ column.unit }}</span>
              </div>
            </template>

            <template v-else-if="column.type === 'highlight'">
              <div class="highlight-cell">
                <span :class="[
                  'highlight-text',
                  { 'highlight-positive': row[col.property] > 0 },
                  { 'highlight-negative': row[col.property] < 0 }
                ]">
                  {{ row[col.property] }}
                </span>
              </div>
            </template>

            <template v-else-if="column.type === 'tag'">
              <div class="tag-cell">
                <el-tag
                  v-for="tag in row[col.property]"
                  :key="tag"
                  size="small"
                  class="tag-item"
                >
                  {{ tag }}
                </el-tag>
              </div>
            </template>

            <template v-else-if="column.type === 'status'">
              <StatusTag :status="row[col.property]" />
            </template>

            <template v-else>
              {{ row[col.property] }}
            </template>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div v-if="hasPagination" class="comparison-table__pagination">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        :layout="paginationLayout"
        :small="size === 'small'"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import StatusTag from './StatusTag.vue'

interface Column {
  key: string
  label: string
  width?: number
  minWidth?: number
  align?: 'left' | 'center' | 'right'
  sortable?: boolean
  type?: 'text' | 'metric' | 'highlight' | 'tag' | 'status'
  unit?: string
}

interface Props {
  data: any[]
  columns: Column[]
  title?: string
  loading?: boolean
  maxHeight?: number | string
  size?: 'small' | 'medium' | 'large'
  showPagination?: boolean
  paginationLayout?: string
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  maxHeight: 400,
  size: 'medium',
  showPagination: false,
  paginationLayout: 'total, sizes, prev, pager, next, jumper',
})

const currentPage = ref(1)
const pageSize = ref(20)

const paginatedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return props.data.slice(start, end)
})

const displayData = computed(() => props.showPagination ? paginatedData.value : props.data)

const total = computed(() => props.data.length)

const hasPagination = computed(() => props.showPagination && total.value > pageSize.value)

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
}

const handleCurrentChange = (page: number) => {
  currentPage.value = page
}

// 监听数据变化，重置分页
watch(
  () => props.data.length,
  () => {
    currentPage.value = 1
  }
)
</script>

<style scoped>
.comparison-table {
  background: #151c24;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  overflow: hidden;
}

.comparison-table__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #2c3e50;
}

.comparison-table__title {
  font-size: 16px;
  font-weight: 600;
  color: #e4e7ed;
}

.comparison-table__actions {
  display: flex;
  gap: 12px;
}

.comparison-table__content {
  overflow: hidden;
}

.comparison-table__table {
  width: 100%;
}

.comparison-table__table :deep(.el-table) {
  background: transparent;
}

.comparison-table__table :deep(.el-table__header th) {
  background: #1b2530;
  border-color: #2c3e50;
  color: #e4e7ed;
  font-weight: 600;
}

.comparison-table__table :deep(.el-table__body td) {
  border-color: #2c3e50;
  color: #e4e7ed;
  padding: 12px 16px;
}

.comparison-table__table :deep(.el-table__body tr:hover td) {
  background: rgba(0, 212, 255, 0.05);
}

.metric-cell {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.metric-value {
  font-weight: 600;
  color: #e4e7ed;
}

.metric-unit {
  font-size: 12px;
  color: #a8abb2;
}

.highlight-text {
  font-weight: 600;
}

.highlight-positive {
  color: #67C23A;
}

.highlight-negative {
  color: #F56C6C;
}

.tag-cell {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.tag-item {
  margin: 0;
}

.comparison-table__pagination {
  padding: 16px;
  border-top: 1px solid #2c3e50;
  background: #1b2530;
}

.comparison-table__pagination :deep(.el-pagination) {
  justify-content: center;
}

.comparison-table__pagination :deep(.el-pagination__total),
.comparison-table__pagination :deep(.el-pagination__sizes),
.comparison-table__pagination :deep(.el-pagination__jump) {
  color: #a8abb2;
}

.comparison-table__pagination :deep(.el-pager li) {
  background: #151c24;
  border: 1px solid #2c3e50;
  color: #a8abb2;
}

.comparison-table__pagination :deep(.el-pager li.active) {
  background: rgba(0, 212, 255, 0.15);
  border-color: #00d4ff;
  color: #00d4ff;
}
</style>