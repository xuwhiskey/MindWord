<template>
  <div class="gemini-container">
    <div class="page-header-row">
       <div class="title-area">
          <h2>工作空间</h2>
          <p class="subtitle">管理您的团队协作环境</p>
       </div>
       <div class="actions-area">
          <div class="search-wrapper">
             <el-icon class="search-icon"><Search /></el-icon>
             <input v-model="searchValue" placeholder="查找工作空间..." class="custom-input" />
          </div>
          <el-button type="primary" class="gemini-primary-btn" @click="createWorkspace">
             <el-icon class="mr-1"><Plus /></el-icon> 新建
          </el-button>
       </div>
    </div>

    <div class="content-body">
       <el-card class="gemini-table-card" shadow="never">
          <el-table 
             :data="filteredWorkspaceList" 
             style="width: 100%"
             v-loading="loading"
             :header-cell-style="{background: '#fafafa', color: '#5f6368', fontWeight: '600'}"
          >
             <el-table-column prop="name" label="名称" width="220">
                <template #default="scope">
                   <span class="workspace-name">{{ scope.row.name }}</span>
                </template>
             </el-table-column>
             <el-table-column prop="description" label="描述" min-width="300" show-overflow-tooltip>
                <template #default="scope">
                   <span class="desc-text">{{ scope.row.description || '无描述' }}</span>
                </template>
             </el-table-column>
             <el-table-column prop="owner" label="所有者" width="120">
                <template #default="scope">
                   <div class="owner-pill">{{ scope.row.owner }}</div>
                </template>
             </el-table-column>
             <el-table-column prop="user_count" label="成员" width="100" align="center">
                <template #default="scope">
                   <span class="count-text">{{ scope.row.user_count }}</span>
                </template>
             </el-table-column>
             <el-table-column prop="status" label="状态" width="100">
                <template #default="scope">
                   <el-tag :type="scope.row.status === 'active' ? 'success' : 'info'" effect="light" round size="small">
                      {{ scope.row.status === 'active' ? '活跃' : '停用' }}
                   </el-tag>
                </template>
             </el-table-column>
             <el-table-column label="操作" width="260" fixed="right" align="right">
                <template #default="scope">
                   <el-button link type="primary" @click="manageMembers(scope.row)">成员管理</el-button>
                   <el-button link @click="editWorkspace(scope.row)">设置</el-button>
                   <el-button link type="danger" @click="deleteWorkspace(scope.row)">删除</el-button>
                </template>
             </el-table-column>
          </el-table>
       </el-card>
    </div>

    <el-dialog v-model="workspaceDialogVisible" :title="isEdit ? '编辑工作空间' : '新建工作空间'" width="480px" class="gemini-dialog">
       <el-form :model="workspaceForm" :rules="workspaceRules" ref="workspaceFormRef" label-position="top">
          <el-form-item label="名称" prop="name">
             <el-input v-model="workspaceForm.name" class="gemini-input-field" placeholder="给空间起个名字"/>
          </el-form-item>
          <el-form-item label="描述" prop="description">
             <el-input v-model="workspaceForm.description" type="textarea" :rows="3" class="gemini-input-field" placeholder="用途说明..."/>
          </el-form-item>
          <el-form-item label="状态" prop="status">
             <el-switch v-model="workspaceForm.status" active-value="active" inactive-value="inactive" />
          </el-form-item>
       </el-form>
       <template #footer>
          <el-button @click="workspaceDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitWorkspace" :loading="submitLoading">保存</el-button>
       </template>
    </el-dialog>

    <el-dialog v-model="memberDialogVisible" title="成员管理" width="800px" class="gemini-dialog">
       <div class="dialog-header-action mb-16">
          <span class="sub-text">{{ currentWorkspace?.name }} 的成员列表</span>
          <el-button type="primary" plain size="small" @click="addMember"><el-icon class="mr-1"><Plus/></el-icon> 添加成员</el-button>
       </div>
       <el-table :data="memberList" style="width: 100%" height="400">
          <el-table-column prop="username" label="用户名" />
          <el-table-column prop="role" label="权限">
             <template #default="scope">
                <el-tag size="small" type="info">{{ Array.isArray(scope.row.role) ? scope.row.role.join(', ') : scope.row.role }}</el-tag>
             </template>
          </el-table-column>
          <el-table-column label="操作" align="right">
             <template #default="scope">
                <el-button link type="danger" size="small" @click="removeMember(scope.row)">移除</el-button>
             </template>
          </el-table-column>
       </el-table>
    </el-dialog>

    <el-dialog v-model="addMemberDialogVisible" title="邀请成员" width="450px" append-to-body class="gemini-dialog">
       <el-form :model="addMemberForm" :rules="addMemberRules" ref="addMemberFormRef" label-position="top">
          <el-form-item label="添加方式">
             <el-radio-group v-model="addMemberMode">
                <el-radio-button value="username">按用户</el-radio-button>
                <el-radio-button value="role">按角色</el-radio-button>
             </el-radio-group>
          </el-form-item>
          <el-form-item v-if="addMemberMode === 'username'" prop="usernames">
             <el-select v-model="addMemberForm.usernames" multiple filterable placeholder="搜索并选择用户" style="width:100%" :loading="userListLoading">
                <el-option v-for="u in userOptions" :key="u.id" :label="u.username" :value="u.username"/>
             </el-select>
          </el-form-item>
          <el-form-item v-else prop="add_by_role">
             <el-select v-model="addMemberForm.add_by_role" placeholder="选择角色" style="width:100%">
                <el-option v-for="r in roleOptions" :key="r.value" :label="r.label" :value="r.value"/>
             </el-select>
          </el-form-item>
       </el-form>
       <template #footer>
          <el-button @click="addMemberDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitAddMember" :loading="submitLoading">邀请</el-button>
       </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
// ... (Script 保持不变) ...
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import { get, post, put, del } from '@/request'
import useStore from '@/stores'

const { user } = useStore()

// 响应式数据
const loading = ref(false)
const workspaceList = ref<any[]>([])
const memberList = ref<any[]>([])
const searchValue = ref('')

// 对话框相关
const workspaceDialogVisible = ref(false)
const memberDialogVisible = ref(false)
const addMemberDialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)

// 当前选中的工作空间
const currentWorkspace = ref<any>(null)

// 添加成员：按用户名 / 按角色
const addMemberMode = ref<'username' | 'role'>('username')
const userOptions = ref<any[]>([])
const roleOptions = ref<{ label: string; value: string }[]>([])
const userListLoading = ref(false)

// 表单相关
const workspaceFormRef = ref()
const addMemberFormRef = ref()

const workspaceForm = reactive({
  id: '',
  name: '',
  description: '',
  status: 'active'
})

const addMemberForm = reactive({
  usernames: [] as string[],
  add_by_role: ''
})

const workspaceRules = {
  name: [
    { required: true, message: '请输入工作空间名称', trigger: 'blur' },
    { min: 2, max: 50, message: '长度在 2 到 50 个字符', trigger: 'blur' }
  ],
  description: [
    { max: 200, message: '描述不能超过200个字符', trigger: 'blur' }
  ]
}

const addMemberRules = {
  usernames: [
    {
      validator: (_: any, val: string[], cb: (e?: Error) => void) => {
        if (addMemberMode.value === 'username' && (!val || val.length === 0)) {
          cb(new Error('请至少选择一个用户'))
        } else {
          cb()
        }
      },
      trigger: 'change'
    }
  ],
  add_by_role: [
    {
      validator: (_: any, val: string, cb: (e?: Error) => void) => {
        if (addMemberMode.value === 'role' && !val) {
          cb(new Error('请选择要添加的角色'))
        } else {
          cb()
        }
      },
      trigger: 'change'
    }
  ],
}

// 过滤后的工作空间列表
const filteredWorkspaceList = computed(() => {
  if (!searchValue.value) {
    return workspaceList.value
  }
  return workspaceList.value.filter(workspace => 
    workspace.name.toLowerCase().includes(searchValue.value.toLowerCase()) ||
    workspace.description.toLowerCase().includes(searchValue.value.toLowerCase())
  )
})

// 获取工作空间列表
const getWorkspaceList = async () => {
  loading.value = true
  try {
    const res = await get('/system/workspace')
    workspaceList.value = (res as any).data || []
  } catch (error) {
    console.error('获取工作空间列表失败:', error)
    ElMessage.error('获取工作空间列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索处理
const handleSearch = () => {
  // 搜索逻辑已在computed中处理
}

// 角色标签处理
const getRoleTagType = (role: string) => {
  switch (role) {
    case 'ADMIN':
      return 'danger'
    case 'WORKSPACE_MANAGE':
      return 'warning'
    default:
      return 'info'
  }
}

const getRoleLabel = (role: string) => {
  switch (role) {
    case 'ADMIN':
      return '管理员'
    case 'WORKSPACE_MANAGE':
      return '工作空间管理员'
    default:
      return '普通用户'
  }
}

// 创建工作空间
const createWorkspace = () => {
  isEdit.value = false
  Object.assign(workspaceForm, {
    id: '',
    name: '',
    description: '',
    status: 'active'
  })
  workspaceDialogVisible.value = true
}

// 编辑工作空间
const editWorkspace = (workspace: any) => {
  isEdit.value = true
  Object.assign(workspaceForm, {
    id: workspace.id,
    name: workspace.name,
    description: workspace.description,
    status: workspace.status
  })
  workspaceDialogVisible.value = true
}

// 查看工作空间
const viewWorkspace = async (workspace: any) => {
  try {
    const res = await get(`/system/workspace/${workspace.id}`)
    const workspaceDetail = (res as any).data
    ElMessageBox.alert(
      `工作空间名称: ${workspaceDetail.name}\n描述: ${workspaceDetail.description}\n所有者: ${workspaceDetail.owner}\n成员数量: ${workspaceDetail.user_count}\n状态: ${workspaceDetail.status === 'active' ? '活跃' : '禁用'}\n创建时间: ${workspaceDetail.create_time}`,
      '工作空间详情',
      { confirmButtonText: '确定' }
    )
  } catch (error) {
    console.error('获取工作空间详情失败:', error)
    ElMessage.error('获取工作空间详情失败')
  }
}

// 删除工作空间
const deleteWorkspace = async (workspace: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除工作空间 "${workspace.name}" 吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await del(`/system/workspace/${workspace.id}`)
    ElMessage.success('删除成功')
    getWorkspaceList()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除工作空间失败:', error)
      ElMessage.error('删除工作空间失败')
    }
  }
}

// 管理成员
const manageMembers = async (workspace: any) => {
  currentWorkspace.value = workspace
  try {
    const res = await get(`/system/workspace/${workspace.id}/members`)
    memberList.value = (res as any).data || []
    memberDialogVisible.value = true
  } catch (error) {
    console.error('获取成员列表失败:', error)
    ElMessage.error('获取成员列表失败')
  }
}

// 加载用户列表（供按用户名添加）
const loadUserOptions = async () => {
  userListLoading.value = true
  try {
    const res = await get('/system/user_manage/1/100', {})
    // 兼容：后端返回 { code, message, data: { records, total, ... } }，get() 返回整 body
    const raw = (res as any)?.data ?? (res as any)
    const list = Array.isArray(raw?.records) ? raw.records : (Array.isArray(raw) ? raw : [])
    userOptions.value = list
  } catch (e) {
    console.error('加载用户列表失败:', e)
    userOptions.value = []
    ElMessage.error('加载用户列表失败，请稍后重试')
  } finally {
    userListLoading.value = false
  }
}

// 加载角色列表（供按角色添加）
const loadRoleOptions = async () => {
  try {
    const res = await get('/system/role')
    const data = (res as any).data || {}
    const list = [...(data.internal_role || []), ...(data.custom_role || [])]
    roleOptions.value = list.map((r: any) => ({
      label: r.role_name || r.name || r.code || '',
      value: r.code
    }))
  } catch {
    roleOptions.value = []
  }
}

// 添加成员
const addMember = async () => {
  Object.assign(addMemberForm, {
    usernames: [],
    add_by_role: ''
  })
  await Promise.all([loadUserOptions(), loadRoleOptions()])
  addMemberDialogVisible.value = true
}

// 移除成员
const removeMember = async (member: any) => {
  try {
    await ElMessageBox.confirm(`确定要移除成员 "${member.username}" 吗？`, '确认移除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await del(`/system/workspace/${currentWorkspace.value.id}/members/${member.id}`)
    ElMessage.success('移除成功')
    const res = await get(`/system/workspace/${currentWorkspace.value.id}/members`)
    memberList.value = (res as any).data || []
  } catch (error) {
    if (error !== 'cancel') {
      console.error('移除成员失败:', error)
      ElMessage.error('移除成员失败')
    }
  }
}

// 提交工作空间表单
const submitWorkspace = async () => {
  try {
    await workspaceFormRef.value.validate()
    submitLoading.value = true
    
    if (isEdit.value) {
      await put(`/system/workspace/${workspaceForm.id}`, workspaceForm)
      ElMessage.success('更新成功')
    } else {
      await post('/system/workspace', workspaceForm)
      ElMessage.success('创建成功')
    }
    
    workspaceDialogVisible.value = false
    getWorkspaceList()
    // 刷新顶部工作空间下拉列表，使启用/禁用后立即生效（重新勾选后能访问、下拉中可见）
    await user.refreshWorkspaceList()
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('提交失败')
  } finally {
    submitLoading.value = false
  }
}

// 提交添加成员表单
const submitAddMember = async () => {
  try {
    await addMemberFormRef.value.validate()
    submitLoading.value = true
    const payload: any = { role: 'USER' }
    if (addMemberMode.value === 'username') {
      payload.usernames = addMemberForm.usernames || []
    } else {
      payload.add_by_role = addMemberForm.add_by_role || undefined
    }
    const res = await post(`/system/workspace/${currentWorkspace.value.id}/members`, payload)
    const data = (res as any).data || {}
    ElMessage.success(data.added_count != null ? `添加成功，共 ${data.added_count} 人` : '添加成功')
    addMemberDialogVisible.value = false
    const listRes = await get(`/system/workspace/${currentWorkspace.value.id}/members`)
    memberList.value = (listRes as any).data || []
  } catch (error) {
    console.error('添加成员失败:', error)
    ElMessage.error('添加成员失败')
  } finally {
    submitLoading.value = false
  }
}

// 初始化
onMounted(() => {
  getWorkspaceList()
})
</script>

<style lang="scss" scoped>
.gemini-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px 24px;
}

.page-header-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 32px;
  
  .title-area {
    h2 {
       font-size: 32px;
       font-weight: 700;
       margin: 0 0 8px;
       background: linear-gradient(90deg, #202124, #5f6368);
       -webkit-background-clip: text;
       -webkit-text-fill-color: transparent;
    }
    .subtitle {
       color: #80868b;
       font-size: 14px;
       margin: 0;
    }
  }
  
  .actions-area {
     display: flex;
     gap: 16px;
     align-items: center;
  }
}

.search-wrapper {
   position: relative;
   .search-icon {
      position: absolute;
      left: 12px;
      top: 50%;
      transform: translateY(-50%);
      color: #9aa0a6;
   }
   
   .custom-input {
      padding: 10px 16px 10px 36px;
      border: 1px solid #dadce0;
      border-radius: 24px;
      outline: none;
      width: 200px;
      transition: all 0.2s;
      
      &:focus {
         width: 260px;
         border-color: #1a73e8;
         box-shadow: 0 0 0 2px rgba(26,115,232,0.1);
      }
   }
}

.gemini-primary-btn {
   border-radius: 24px;
   padding: 10px 24px;
   font-weight: 500;
   background: #1a73e8;
   border: none;
   
   &:hover {
      background: #174ea6;
   }
}

.gemini-table-card {
   border: none;
   border-radius: 16px;
   box-shadow: 0 4px 16px rgba(0,0,0,0.04);
}

.workspace-name {
   font-weight: 600;
   color: #202124;
   font-size: 15px;
}

.desc-text {
   color: #5f6368;
   font-size: 13px;
}

.owner-pill {
   background: #e8f0fe;
   color: #1967d2;
   padding: 2px 10px;
   border-radius: 12px;
   font-size: 12px;
   display: inline-block;
}

.count-text {
   font-weight: 500;
   color: #3c4043;
}

.dialog-header-action {
   display: flex;
   justify-content: space-between;
   align-items: center;
   
   .sub-text {
      color: #5f6368;
   }
}

.mb-16 { margin-bottom: 16px; }
.mr-1 { margin-right: 4px; }
</style>