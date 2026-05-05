<template>
  <div class="data-table-toolbar">
    <div class="data-table-toolbar__left">
      <el-input
        v-if="showSearch"
        v-model="searchKeyword"
        placeholder="搜索..."
        :prefix-icon="Search"
        clearable
        class="data-table-toolbar__search"
        @clear="handleSearchClear"
        @keyup.enter="handleSearch"
      >
        <template #append>
          <el-button :icon="Search" @click="handleSearch" />
        </template>
      </el-input>

      <div v-if="showFilter" class="data-table-toolbar__filter">
        <slot name="filter" />
      </div>
    </div>

    <div class="data-table-toolbar__right">
      <el-button
        v-if="showRefresh"
        :icon="Refresh"
        :loading="refreshing"
        circle
        @click="handleRefresh"
      />

      <el-dropdown v-if="showColumns">
        <el-button :icon="Grid" circle />
        <template #dropdown>
          <el-dropdown-menu>
            <el-checkbox-group v-model="visibleColumns" @change="handleColumnsChange">
              <el-dropdown-item v-for="col in columns" :key="col.key">
                <el-checkbox :label="col.key">
                  {{ col.label }}
                </el-checkbox>
              </el-dropdown-item>
            </el-checkbox-group>
          </el-dropdown-menu>
        </template>
      </el-dropdown>

      <el-button
        v-if="showExport"
        type="primary"
        :icon="Download"
        @click="handleExport"
      >
        导出
      </el-button>

      <slot name="actions" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Search, Refresh, Grid, Download } from '@element-plus/icons-vue'

interface Column {
  key: string
  label: string
}

interface Props {
  showSearch?: boolean
  showFilter?: boolean
  showRefresh?: boolean
  showColumns?: boolean
  showExport?: boolean
  refreshing?: boolean
  columns?: Column[]
}

const props = withDefaults(defineProps<Props>(), {
  showSearch: true,
  showFilter: true,
  showRefresh: true,
  showColumns: true,
  showExport: false,
  refreshing: false,
  columns: () => [],
})

const emit = defineEmits<{
  search: [keyword: string]
  refresh: []
  export: []
  columnsChange: [columns: string[]]
}>()

const searchKeyword = ref('')
const visibleColumns = ref<string[]>(props.columns.map(col => col.key))

const handleSearch = () => {
  emit('search', searchKeyword.value)
}

const handleSearchClear = () => {
  searchKeyword.value = ''
  emit('search', '')
}

const handleRefresh = () => {
  emit('refresh')
}

const handleExport = () => {
  emit('export')
}

const handleColumnsChange = (columns: string[]) => {
  emit('columnsChange', columns)
}

watch(
  () => props.columns,
  (newColumns) => {
    visibleColumns.value = newColumns.map(col => col.key)
  },
  { deep: true },
)
</script>

<style scoped>
.data-table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: #151c24;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  margin-bottom: 16px;
}

.data-table-toolbar__left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
}

.data-table-toolbar__search {
  width: 300px;
}

.data-table-toolbar__filter {
  display: flex;
  align-items: center;
  gap: 8px;
}

.data-table-toolbar__right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.data-table-toolbar__search :deep(.el-input__wrapper) {
  background: #1b2530;
  border-color: #2c3e50;
}

.data-table-toolbar__search :deep(.el-input__wrapper:hover) {
  border-color: #00d4ff;
}

.data-table-toolbar__search :deep(.el-input__wrapper.is-focus) {
  border-color: #00d4ff;
  box-shadow: 0 0 0 2px rgba(0, 212, 255, 0.2);
}
</style>
