<template>
  <div class="data-table">
    <el-table
      :data="data"
      :loading="loading"
      :show-header="true"
      :stripe="true"
      :border="true"
      :row-key="rowKey"
      @row-click="handleRowClick"
      style="width: 100%"
    >
      <el-table-column
        v-for="column in columns"
        :key="column.key"
        :prop="column.key"
        :label="column.title"
        :width="column.width"
        :fixed="column.fixed"
        :sortable="column.sortable"
        :align="column.align || 'left'"
      >
        <template #default="{ row }" v-if="column.slot">
          <slot :name="column.slot" :row="row"></slot>
        </template>
      </el-table-column>
    </el-table>
    
    <div v-if="pagination" class="pagination">
      <el-pagination
        :current-page="pagination.current"
        :page-size="pagination.pageSize"
        :total="pagination.total"
        @current-change="handlePageChange"
        @size-change="handleSizeChange"
        layout="total, prev, pager, next, sizes, jumper"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
interface Column {
  type?: string
  title?: string
  key: string
  width?: number
  fixed?: boolean | 'left' | 'right'
  sortable?: boolean | 'custom'
  align?: 'left' | 'center' | 'right'
  slot?: string
}

interface Pagination {
  current: number
  pageSize: number
  total: number
}

interface Props {
  columns: Column[]
  data: any[]
  loading?: boolean
  rowKey?: string
  selectedRows?: any[]
  pagination?: Pagination
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  rowKey: 'id',
  selectedRows: () => []
})

const emit = defineEmits<{
  'row-click': [row: any, column?: any, event?: MouseEvent]
  'selection-change': [selection: any[]]
  'pagination-change': [page: any]
}>()

const handleRowClick = (row: any, column: any, event: MouseEvent) => {
  emit('row-click', row, column, event)
}

const handlePageChange = (page: number) => {
  emit('pagination-change', {
    ...props.pagination,
    current: page
  })
}

const handleSizeChange = (size: number) => {
  emit('pagination-change', {
    ...props.pagination,
    pageSize: size,
    current: 1
  })
}
</script>

<style scoped>
.data-table {
  background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
  border: 1px solid rgba(0, 212, 255, 0.1);
  border-radius: 12px;
  overflow: hidden;
}

.data-table :deep(.el-table) {
  background: transparent;
}

.data-table :deep(.el-table__header-wrapper) {
  background: rgba(0, 212, 255, 0.05);
}

.data-table :deep(.el-table__header th) {
  background: rgba(0, 212, 255, 0.1);
  color: #e4e7ed;
  border-color: rgba(0, 212, 255, 0.1);
}

.data-table :deep(.el-table__body-wrapper) {
  background: transparent;
}

.data-table :deep(.el-table__body tr) {
  background: rgba(0, 212, 255, 0.02);
}

.data-table :deep(.el-table__body tr:hover) {
  background: rgba(0, 212, 255, 0.1);
}

.data-table :deep(.el-table__body td) {
  color: #e4e7ed;
  border-color: rgba(0, 212, 255, 0.1);
}

.pagination {
  display: flex;
  justify-content: center;
  padding: 20px;
  background: rgba(0, 212, 255, 0.05);
}

.pagination :deep(.el-pagination) {
  background: transparent;
}

.pagination :deep(.el-pagination button) {
  background: rgba(0, 212, 255, 0.1);
  color: #e4e7ed;
  border-color: rgba(0, 212, 255, 0.2);
}

.pagination :deep(.el-pagination button:hover) {
  background: rgba(0, 212, 255, 0.2);
}

.pagination :deep(.el-pagination .el-pager li) {
  background: rgba(0, 212, 255, 0.1);
  color: #e4e7ed;
  border-color: rgba(0, 212, 255, 0.2);
}

.pagination :deep(.el-pagination .el-pager li.active) {
  background: rgba(0, 212, 255, 0.3);
  color: #00d4ff;
}
</style>
