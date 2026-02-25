<template>
  <div class="gemini-container">
    <div class="header-action-row">
      <div>
        <h2 class="page-title">角色权限</h2>
      </div>
      <div class="right-actions">
        <el-input
          v-model="searchValue"
          placeholder="搜索角色..."
          prefix-icon="Search"
          class="gemini-search-input"
          clearable
        />
        <el-button type="primary" class="gemini-btn-primary" @click="createRole">
          <el-icon class="mr-1"><Plus /></el-icon> 新建角色
        </el-button>
      </div>
    </div>
    
    <div class="role-grid mt-24">
      <el-tabs v-model="activeTab" class="gemini-simple-tabs">
        <el-tab-pane label="内置系统角色" name="internal" />
        <el-tab-pane label="自定义角色" name="custom" />
      </el-tabs>

      <el-card class="role-table-card" shadow="never">
        <el-table 
          :data="activeTab === 'internal' ? filteredInternalRoles : filteredCustomRoles" 
          style="width: 100%"
          v-loading="loading"
          :row-style="{ height: '60px' }"
        >
          <el-table-column prop="role_name" label="角色名称" width="200">
             <template #default="scope">
                <div class="role-name-cell">
                   <div class="role-icon" :class="{ 'is-internal': scope.row.internal }">
                      <el-icon v-if="scope.row.internal"><Lock /></el-icon>
                      <el-icon v-else><User /></el-icon>
                   </div>
                   <span class="font-medium">{{ scope.row.role_name }}</span>
                </div>
             </template>
          </el-table-column>
          <el-table-column prop="description" label="描述" min-width="250" show-overflow-tooltip>
             <template #default="scope">
                <span class="text-secondary">{{ scope.row.description || '暂无描述' }}</span>
             </template>
          </el-table-column>
          <el-table-column label="统计信息" width="200">
             <template #default="scope">
                <div class="stats-badges">
                   <el-tooltip content="用户数" placement="top">
                      <el-tag type="info" effect="light" round class="mr-2">
                        <el-icon><User /></el-icon> {{ scope.row.user_count || 0 }}
                      </el-tag>
                   </el-tooltip>
                   <el-tooltip content="权限点" placement="top">
                      <el-tag type="warning" effect="light" round>
                        <el-icon><Key /></el-icon> {{ scope.row.permission_count || 0 }}
                      </el-tag>
                   </el-tooltip>
                </div>
             </template>
          </el-table-column>
          <el-table-column prop="create_time" label="创建时间" width="160" class-name="text-gray-small" />
          <el-table-column label="操作" width="280" fixed="right" align="right">
            <template #default="scope">
              <el-button link @click="viewRole(scope.row)">详情</el-button>
              <el-button link type="primary" v-if="!scope.row.internal" @click="editRole(scope.row)">编辑</el-button>
              <el-button link type="success" @click="managePermissions(scope.row)">权限</el-button>
              <el-button link type="info" @click="viewUsers(scope.row)">用户</el-button>
              <el-button link type="danger" v-if="!scope.row.internal" @click="deleteRole(scope.row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <el-dialog
      v-model="roleDialogVisible"
      :title="isEdit ? '编辑角色' : '创建新角色'"
      width="500px"
      class="gemini-dialog"
    >
      <el-form :model="roleForm" :rules="roleRules" ref="roleFormRef" layout="vertical" label-position="top">
        <el-form-item label="名称" prop="role_name">
          <el-input v-model="roleForm.role_name" placeholder="例如：内容审核员" class="gemini-input-field" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="roleForm.description" type="textarea" :rows="3" placeholder="描述该角色的职责..." class="gemini-input-field" />
        </el-form-item>
        <el-form-item label="初始权限" prop="permissions">
          <div class="permission-tree-box">
             <el-tree
                ref="permissionTreeRef"
                :data="permissionTreeData"
                show-checkbox
                node-key="id"
                :props="{ label: 'name', children: 'permissions' }"
                :default-checked-keys="roleForm.permissions"
             />
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="roleDialogVisible = false" class="gemini-btn-text">取消</el-button>
          <el-button type="primary" @click="submitRole" :loading="submitLoading" class="gemini-btn-primary">
            {{ isEdit ? '保存更改' : '立即创建' }}
          </el-button>
        </span>
      </template>
    </el-dialog>

    <el-dialog
      v-model="permissionDialogVisible"
      title="配置权限"
      width="600px"
      class="gemini-dialog"
    >
      <div class="dialog-content-wrapper">
        <div class="role-badge mb-16">{{ currentRole?.role_name }}</div>
        <div class="permission-tree-box large">
            <el-tree
            ref="permissionManageTreeRef"
            :data="permissionTreeData"
            show-checkbox
            node-key="id"
            :props="{ label: 'name', children: 'permissions' }"
            :default-checked-keys="currentRolePermissions"
            />
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="permissionDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="savePermissions" :loading="submitLoading">保存配置</el-button>
        </span>
      </template>
    </el-dialog>

    <el-dialog
      v-model="userDialogVisible"
      title="关联用户"
      width="700px"
      class="gemini-dialog"
    >
       <el-table :data="roleUsers" style="width: 100%" max-height="400">
         <el-table-column prop="username" label="用户名" />
         <el-table-column prop="nick_name" label="昵称" />
         <el-table-column prop="email" label="邮箱" show-overflow-tooltip />
         <el-table-column prop="join_time" label="加入时间" width="160" />
       </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
// ... (Script 保持不变) ...
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, User, Lock, Key } from '@element-plus/icons-vue' // Added Icons
import { get, post, put, del } from '@/request'

// 响应式数据
const loading = ref(false)
const roleList = ref<any[]>([])
const permissionTreeData = ref<any[]>([])
const roleUsers = ref<any[]>([])
const searchValue = ref('')
const activeTab = ref('internal')

// 对话框相关
const roleDialogVisible = ref(false)
const permissionDialogVisible = ref(false)
const userDialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)

// 当前选中的角色
const currentRole = ref<any>(null)
const currentRolePermissions = ref<string[]>([])

// 表单相关
const roleFormRef = ref()
const permissionTreeRef = ref()
const permissionManageTreeRef = ref()

const roleForm = reactive({
  id: '',
  role_name: '',
  description: '',
  permissions: [] as string[]
})

const roleRules = {
  role_name: [
    { required: true, message: '请输入角色名称', trigger: 'blur' },
    { min: 2, max: 50, message: '长度在 2 到 50 个字符', trigger: 'blur' }
  ],
  description: [
    { max: 200, message: '描述不能超过200个字符', trigger: 'blur' }
  ]
}

// 过滤后的角色列表
const filteredInternalRoles = computed(() => {
  const roles = roleList.value.filter(role => role.internal)
  if (!searchValue.value) {
    return roles
  }
  return roles.filter(role => 
    role.role_name.toLowerCase().includes(searchValue.value.toLowerCase()) ||
    role.description.toLowerCase().includes(searchValue.value.toLowerCase())
  )
})

const filteredCustomRoles = computed(() => {
  const roles = roleList.value.filter(role => !role.internal)
  if (!searchValue.value) {
    return roles
  }
  return roles.filter(role => 
    role.role_name.toLowerCase().includes(searchValue.value.toLowerCase()) ||
    role.description.toLowerCase().includes(searchValue.value.toLowerCase())
  )
})

// 获取角色列表
const getRoleList = async () => {
  loading.value = true
  try {
    const res = await get('/system/role')
    const data = (res as any).data || {}
    const mapInternal = (r: any) => ({ ...r, internal: r.is_system !== false })
    roleList.value = [
      ...(data.internal_role || []).map(mapInternal),
      ...(data.custom_role || []).map(mapInternal)
    ]
  } catch (error) {
    console.error('获取角色列表失败:', error)
    ElMessage.error('获取角色列表失败')
  } finally {
    loading.value = false
  }
}

// 获取权限树数据
const getPermissionTree = async () => {
  try {
    const res = await get('/system/permissions')
    permissionTreeData.value = (res as any).data || []
  } catch (error) {
    console.error('获取权限列表失败:', error)
    ElMessage.error('获取权限列表失败')
  }
}

// 搜索处理
const handleSearch = () => {
  // 搜索逻辑已在computed中处理
}

// 创建角色
const createRole = () => {
  isEdit.value = false
  Object.assign(roleForm, {
    id: '',
    role_name: '',
    description: '',
    permissions: []
  })
  roleDialogVisible.value = true
}

// 编辑角色（拉取详情以回填权限）
const editRole = async (role: any) => {
  isEdit.value = true
  try {
    const res = await get(`/system/role/${role.id}`)
    const detail = (res as any).data || {}
    Object.assign(roleForm, {
      id: role.id,
      role_name: detail.role_name ?? detail.name ?? role.role_name,
      description: detail.description ?? role.description,
      permissions: detail.permission_ids ?? detail.permissions ?? []
    })
  } catch {
    Object.assign(roleForm, {
      id: role.id,
      role_name: role.role_name,
      description: role.description,
      permissions: []
    })
  }
  roleDialogVisible.value = true
}

// 查看角色
const viewRole = async (role: any) => {
  try {
    const res = await get(`/system/role/${role.id}`)
    const roleDetail = (res as any).data || {}
    ElMessageBox.alert(
      `角色名称: ${roleDetail.role_name || roleDetail.name}\n描述: ${roleDetail.description}\n类型: ${roleDetail.internal ? '内置' : '自定义'}\n用户数量: ${roleDetail.users?.length ?? roleDetail.user_count ?? 0}\n权限数量: ${roleDetail.permission_ids?.length ?? roleDetail.permission_count ?? 0}\n创建时间: ${roleDetail.create_time || '-'}`,
      '角色详情',
      { confirmButtonText: '确定' }
    )
  } catch (error) {
    console.error('获取角色详情失败:', error)
    ElMessage.error('获取角色详情失败')
  }
}

// 删除角色
const deleteRole = async (role: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除角色 "${role.role_name}" 吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await del(`/system/role/${role.id}`)
    ElMessage.success('删除成功')
    getRoleList()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除角色失败:', error)
      ElMessage.error('删除角色失败')
    }
  }
}

// 管理权限
const managePermissions = async (role: any) => {
  currentRole.value = role
  try {
    const res = await get(`/system/role/${role.id}`)
    const roleDetail = (res as any).data || {}
    currentRolePermissions.value = roleDetail.permission_ids || roleDetail.permissions || []
    permissionDialogVisible.value = true
  } catch (error) {
    console.error('获取角色权限失败:', error)
    ElMessage.error('获取角色权限失败')
  }
}

// 查看用户
const viewUsers = async (role: any) => {
  currentRole.value = role
  try {
    const res = await get(`/system/role/${role.id}/users`)
    roleUsers.value = (res as any).data || []
    userDialogVisible.value = true
  } catch (error) {
    console.error('获取角色用户失败:', error)
    ElMessage.error('获取角色用户失败')
  }
}

// 仅保留权限 ID（UUID），过滤掉分类节点 id 如 cat_xxx
const onlyPermissionIds = (keys: string[]) =>
  keys.filter((k) => /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(k))

// 保存权限
const savePermissions = async () => {
  try {
    const checkedKeys = permissionManageTreeRef.value.getCheckedKeys()
    const halfCheckedKeys = permissionManageTreeRef.value.getHalfCheckedKeys()
    const allPermissions = onlyPermissionIds([...checkedKeys, ...halfCheckedKeys])
    
    await put(`/system/role/${currentRole.value.id}`, {
      permissions: allPermissions
    })
    
    ElMessage.success('权限保存成功')
    permissionDialogVisible.value = false
    getRoleList()
  } catch (error) {
    console.error('保存权限失败:', error)
    ElMessage.error('保存权限失败')
  }
}

// 提交角色表单
const submitRole = async () => {
  try {
    await roleFormRef.value.validate()
    submitLoading.value = true
    
    // 获取选中的权限（只提交权限 ID，过滤分类节点）
    const checkedKeys = permissionTreeRef.value.getCheckedKeys()
    const halfCheckedKeys = permissionTreeRef.value.getHalfCheckedKeys()
    const allPermissions = onlyPermissionIds([...checkedKeys, ...halfCheckedKeys])
    
    const submitData = {
      ...roleForm,
      permissions: allPermissions
    }
    
    if (isEdit.value) {
      await put(`/system/role/${roleForm.id}`, submitData)
      ElMessage.success('更新成功')
    } else {
      await post('/system/role', submitData)
      ElMessage.success('创建成功')
    }
    
    roleDialogVisible.value = false
    getRoleList()
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('提交失败')
  } finally {
    submitLoading.value = false
  }
}

// 初始化
onMounted(() => {
  getRoleList()
  getPermissionTree()
})
</script>

<style lang="scss" scoped>
.gemini-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 40px 32px;
}

.header-action-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  .page-title {
    font-size: 28px;
    font-weight: 600;
    margin: 0;
    color: #202124;
  }
  
  .right-actions {
    display: flex;
    gap: 12px;
  }
}

.gemini-search-input {
  width: 240px;
  :deep(.el-input__wrapper) {
    border-radius: 20px;
    box-shadow: none;
    background: #f1f3f4;
    transition: background 0.2s;
    
    &.is-focus {
      background: #ffffff;
      box-shadow: 0 1px 6px rgba(0,0,0,0.1);
    }
  }
}

.gemini-btn-primary {
  border-radius: 20px;
  padding-left: 20px;
  padding-right: 20px;
  background: #1a73e8;
  border-color: #1a73e8;
}

.role-table-card {
  border: none;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 4px 20px rgba(0,0,0,0.03);
  overflow: hidden;
}

.role-name-cell {
  display: flex;
  align-items: center;
  gap: 12px;
  
  .role-icon {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #e8f0fe;
    color: #1a73e8;
    
    &.is-internal {
      background: #fce8e6;
      color: #ea4335;
    }
  }
}

.permission-tree-box {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 12px;
  max-height: 250px;
  overflow-y: auto;
  
  &.large {
    max-height: 400px;
  }
}

.role-badge {
  display: inline-block;
  background: #f1f3f4;
  padding: 4px 12px;
  border-radius: 4px;
  font-weight: 600;
  color: #3c4043;
}

.font-medium { font-weight: 500; }
.text-secondary { color: #5f6368; font-size: 13px; }
.text-gray-small { color: #80868b; font-size: 12px; }
.mb-16 { margin-bottom: 16px; }
.mr-1 { margin-right: 4px; }
.mr-2 { margin-right: 8px; }
.mt-24 { margin-top: 24px; }
</style>