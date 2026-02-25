<template>
  <div class="gemini-container">
    <div class="header-section">
      <h2 class="title">用户与团队</h2>
      <div class="header-controls">
         <el-button type="primary" class="gemini-btn" @click="createUser">
            <el-icon class="mr-1"><Plus /></el-icon> 添加成员
         </el-button>
         <el-button type="danger" plain class="gemini-btn" @click="batchDelete" :disabled="selectedUsers.length === 0">
            <el-icon class="mr-1"><Delete /></el-icon> 批量删除
         </el-button>
      </div>
    </div>

    <el-card class="gemini-card" shadow="never">
      <div class="toolbar">
        <div class="search-box">
          <el-select v-model="searchType" class="search-type-select">
            <el-option label="用户名" value="username" />
            <el-option label="昵称" value="nick_name" />
            <el-option label="邮箱" value="email" />
            <el-option label="状态" value="is_active" />
          </el-select>
          <div class="divider-v"></div>
          <el-input
            v-if="searchType !== 'is_active' && searchType !== 'source'"
            v-model="searchValue"
            placeholder="搜索..."
            class="search-input"
            clearable
            @input="handleSearch"
          >
             <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-select
             v-else
             v-model="searchValue"
             placeholder="选择状态"
             class="search-input"
             @change="handleSearch"
          >
             <el-option label="启用" :value="true" />
             <el-option label="禁用" :value="false" />
          </el-select>
        </div>
      </div>

      <el-table 
        :data="userList" 
        style="width: 100%"
        v-loading="loading"
        @selection-change="handleSelectionChange"
        class="user-table"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column label="用户" min-width="200">
          <template #default="scope">
            <div class="user-profile">
              <el-avatar :size="32" :style="{ backgroundColor: stringToColor(scope.row.username) }">
                 {{ scope.row.username.charAt(0).toUpperCase() }}
              </el-avatar>
              <div class="user-info">
                 <div class="username">{{ scope.row.username }}</div>
                 <div class="email">{{ scope.row.email }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="nick_name" label="昵称" width="120" />
        <el-table-column prop="role" label="角色" width="150">
           <template #default="scope">
              <div class="role-tags">
                <template v-if="Array.isArray(scope.row.role)">
                   <span v-for="r in scope.row.role" :key="r" class="role-text">{{ getRoleLabel(r) }}</span>
                </template>
                <span v-else class="role-text">{{ getRoleLabel(scope.row.role) }}</span>
              </div>
           </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="scope">
             <div class="status-indicator" :class="{ active: scope.row.is_active }">
                <span class="dot"></span>
                {{ scope.row.is_active ? '启用' : '禁用' }}
             </div>
          </template>
        </el-table-column>
        <el-table-column prop="last_login" label="最后登录" width="160" class-name="text-gray" />
        <el-table-column label="操作" width="220" fixed="right" align="right">
          <template #default="scope">
             <el-dropdown trigger="click">
                <span class="el-dropdown-link">
                   <el-button link>更多 <el-icon class="el-icon--right"><arrow-down /></el-icon></el-button>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item @click="viewUser(scope.row)">查看详情</el-dropdown-item>
                    <el-dropdown-item @click="resetPassword(scope.row)">重置密码</el-dropdown-item>
                    <el-dropdown-item divided @click="deleteUser(scope.row)" style="color: #f56c6c">删除用户</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
             </el-dropdown>
             <el-button link type="primary" @click="editUser(scope.row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-footer">
         <el-pagination
           v-model:current-page="currentPage"
           v-model:page-size="pageSize"
           :total="total"
           layout="prev, pager, next"
           background
           @current-change="handleCurrentChange"
         />
      </div>
    </el-card>

    <el-dialog v-model="userDialogVisible" :title="isEdit ? '编辑用户' : '创建用户'" width="450px" class="gemini-dialog">
       <el-form :model="userForm" :rules="userRules" ref="userFormRef" label-width="80px" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="userForm.username" :disabled="isEdit" class="gemini-input-field" />
        </el-form-item>
        <el-form-item label="昵称" prop="nick_name">
          <el-input v-model="userForm.nick_name" class="gemini-input-field"/>
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="userForm.email" class="gemini-input-field"/>
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="userForm.role" multiple style="width: 100%" placeholder="可多选">
            <el-option v-for="opt in roleOptions" :key="opt.value" :label="opt.label" :value="opt.value"/>
          </el-select>
        </el-form-item>
        <el-form-item label="状态" prop="is_active">
          <el-switch v-model="userForm.is_active" />
        </el-form-item>
        <el-form-item v-if="!isEdit" label="密码" prop="password">
          <el-input v-model="userForm.password" type="password" show-password class="gemini-input-field"/>
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="userDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitUser" :loading="submitLoading">确认</el-button>
        </span>
      </template>
    </el-dialog>

    <el-dialog v-model="passwordDialogVisible" title="重置密码" width="400px" class="gemini-dialog">
       <el-form :model="passwordForm" :rules="passwordRules" ref="passwordFormRef" label-position="top">
        <el-form-item label="新密码" prop="password">
          <el-input v-model="passwordForm.password" type="password" show-password class="gemini-input-field"/>
        </el-form-item>
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input v-model="passwordForm.confirmPassword" type="password" show-password class="gemini-input-field"/>
        </el-form-item>
      </el-form>
      <template #footer>
         <el-button @click="passwordDialogVisible = false">取消</el-button>
         <el-button type="primary" @click="submitPassword" :loading="submitLoading">重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
// ... (Script 保持不变) ...
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, Search, ArrowDown } from '@element-plus/icons-vue' // Added ArrowDown
import { get, post, put, del } from '@/request'

// 响应式数据
const loading = ref(false)
const userList = ref<any[]>([])
const selectedUsers = ref<any[]>([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 角色列表（内置+自定义），用于下拉与表格/详情展示
const roleList = ref<{ id: string; code: string; name: string; role_name?: string }[]>([])
const roleOptions = ref<{ label: string; value: string }[]>([])

// 搜索相关
const searchType = ref('username')
const searchValue = ref('')

// 对话框相关
const userDialogVisible = ref(false)
const passwordDialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)

// 表单相关
const userFormRef = ref()
const passwordFormRef = ref()

const userForm = reactive<{
  id: string
  username: string
  nick_name: string
  email: string
  role: string[]
  is_active: boolean
  password: string
}>({
  id: '',
  username: '',
  nick_name: '',
  email: '',
  role: ['USER'],
  is_active: true,
  password: ''
})

const passwordForm = reactive({
  password: '',
  confirmPassword: ''
})

const userRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '长度在 3 到 20 个字符', trigger: 'blur' }
  ],
  nick_name: [
    { required: true, message: '请输入昵称', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  role: [
    { required: true, message: '请选择角色', trigger: 'change' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ]
}

const passwordRules = {
  password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (rule: any, value: string, callback: Function) => {
        if (value !== passwordForm.password) {
          callback(new Error('两次输入密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

// 辅助函数：根据用户名生成颜色
const stringToColor = (str: string) => {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash);
  }
  const c = (hash & 0x00FFFFFF).toString(16).toUpperCase();
  return '#' + '00000'.substring(0, 6 - c.length) + c;
}

// 获取角色列表（内置+自定义），供编辑用户时下拉与列表/详情展示
const getRoleList = async () => {
  try {
    const res = await get('/system/role')
    const data = (res as any).data || {}
    const list = [
      ...(data.internal_role || []),
      ...(data.custom_role || [])
    ]
    roleList.value = list
    roleOptions.value = list.map((r: any) => ({
      label: r.role_name || r.name || r.code || '',
      value: r.code
    }))
  } catch (e) {
    console.error('获取角色列表失败:', e)
  }
}

// 获取用户列表
const getUserList = async () => {
  loading.value = true
  try {
    const params: any = {
      current_page: currentPage.value,
      page_size: pageSize.value
    }
    
    // 添加搜索参数
    if (searchValue.value !== '') {
      params[searchType.value] = searchValue.value
    }
    
    const res = await get(
      `/system/user_manage/${currentPage.value}/${pageSize.value}`,
      params
    )
    userList.value = (res as any).data?.records || []
    total.value = (res as any).data?.total ?? 0
  } catch (error) {
    console.error('获取用户列表失败:', error)
    ElMessage.error('获取用户列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索处理
const handleSearchTypeChange = () => {
  searchValue.value = ''
  getUserList()
}

const handleSearch = () => {
  currentPage.value = 1
  getUserList()
}

// 分页处理
const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  getUserList()
}

const handleCurrentChange = (page: number) => {
  currentPage.value = page
  getUserList()
}

// 选择处理
const handleSelectionChange = (selection: any[]) => {
  selectedUsers.value = selection
}

// 角色标签与展示（支持内置与自定义角色）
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
  const r = roleList.value.find((x) => x.code === role || x.id === role)
  return r ? (r.role_name || r.name) : role
}

// 创建用户
const createUser = () => {
  isEdit.value = false
  Object.assign(userForm, {
    id: '',
    username: '',
    nick_name: '',
    email: '',
    role: ['USER'],
    is_active: true,
    password: ''
  })
  userDialogVisible.value = true
}

// 编辑用户（role 可能为 code 或 id，统一转为 code 以匹配下拉）
const editUser = (user: any) => {
  isEdit.value = true
  const raw = Array.isArray(user.role) ? user.role : (user.role ? [user.role] : ['USER'])
  const roleArr = raw.map((r: string) => {
    const found = roleList.value.find((x) => x.code === r || x.id === r)
    return found ? found.code : r
  })
  Object.assign(userForm, {
    id: user.id,
    username: user.username,
    nick_name: user.nick_name,
    email: user.email,
    role: roleArr,
    is_active: user.is_active,
    password: ''
  })
  userDialogVisible.value = true
}

// 查看用户
const viewUser = async (user: any) => {
  try {
    const res = await get(`/system/user_manage/detail/${user.id}`)
    const userDetail = (res as any).data
    const roleDisplay = Array.isArray(userDetail.role)
      ? userDetail.role.map((r: string) => getRoleLabel(r)).join('、')
      : getRoleLabel(userDetail.role)
    const workspaceList = (userDetail.workspace_list || []).map((w: any) => w.name).join('、') || '无'
    ElMessageBox.alert(
      `用户名: ${userDetail.username}\n昵称: ${userDetail.nick_name}\n邮箱: ${userDetail.email}\n角色: ${roleDisplay}\n状态: ${userDetail.is_active ? '启用' : '禁用'}\n来源: ${userDetail.source || '-'}\n所属工作空间: ${workspaceList}\n创建时间: ${userDetail.create_time || '-'}`,
      '用户详情',
      { confirmButtonText: '确定' }
    )
  } catch (error) {
    console.error('获取用户详情失败:', error)
    ElMessage.error('获取用户详情失败')
  }
}

// 删除用户
const deleteUser = async (user: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除用户 "${user.username}" 吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await del(`/system/user_manage/${user.id}`)
    ElMessage.success('删除成功')
    getUserList()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除用户失败:', error)
      ElMessage.error('删除用户失败')
    }
  }
}

// 批量删除
const batchDelete = async () => {
  if (selectedUsers.value.length === 0) {
    ElMessage.warning('请选择要删除的用户')
    return
  }
  
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedUsers.value.length} 个用户吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    const userIds = selectedUsers.value.map(user => user.id)
    await post('/system/user_manage/batch_delete', { user_ids: userIds })
    ElMessage.success('批量删除成功')
    getUserList()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败')
    }
  }
}

// 当前要重置密码的用户 id
const passwordResetUserId = ref('')
// 重置密码
const resetPassword = (user: any) => {
  passwordResetUserId.value = user.id
  Object.assign(passwordForm, {
    password: '',
    confirmPassword: ''
  })
  passwordDialogVisible.value = true
}

// 提交用户表单
const submitUser = async () => {
  try {
    await userFormRef.value.validate()
    submitLoading.value = true
    
    if (isEdit.value) {
      await put(`/system/user_manage/${userForm.id}`, userForm)
      ElMessage.success('更新成功')
    } else {
      await post('/system/user_manage', userForm)
      ElMessage.success('创建成功')
    }
    
    userDialogVisible.value = false
    getUserList()
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('提交失败')
  } finally {
    submitLoading.value = false
  }
}

// 提交密码表单
const submitPassword = async () => {
  try {
    await passwordFormRef.value.validate()
    submitLoading.value = true
    
    await put(`/system/user_manage/${passwordResetUserId.value}/password`, {
      password: passwordForm.password
    })
    
    ElMessage.success('密码重置成功')
    passwordDialogVisible.value = false
  } catch (error) {
    console.error('密码重置失败:', error)
    ElMessage.error('密码重置失败')
  } finally {
    submitLoading.value = false
  }
}

// 初始化
onMounted(() => {
  getRoleList()
  getUserList()
})
</script>

<style lang="scss" scoped>
.gemini-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px;
}

.header-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  .title {
    font-size: 26px;
    font-weight: 600;
    margin: 0;
    color: #202124;
  }
}

.gemini-btn {
  border-radius: 20px;
  font-weight: 500;
  padding: 8px 20px;
}

.gemini-card {
  border: none;
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(0,0,0,0.04);
  background: #ffffff;
  padding: 0;
  
  :deep(.el-card__body) {
    padding: 0;
  }
}

.toolbar {
  padding: 16px 24px;
  border-bottom: 1px solid #f1f3f4;
  display: flex;
  justify-content: flex-end;
}

.search-box {
  display: flex;
  align-items: center;
  background: #f8f9fa;
  border-radius: 8px;
  padding: 4px;
  border: 1px solid #dadce0;

  .divider-v {
    width: 1px;
    height: 20px;
    background: #dadce0;
    margin: 0 8px;
  }
  
  :deep(.el-input__wrapper) {
    box-shadow: none !important;
    background: transparent;
  }
}

.search-type-select {
  width: 100px;
}
.search-input {
  width: 200px;
}

.user-profile {
  display: flex;
  align-items: center;
  gap: 12px;
  
  .user-info {
    display: flex;
    flex-direction: column;
    
    .username {
      font-weight: 500;
      color: #202124;
      line-height: 1.2;
    }
    
    .email {
      font-size: 12px;
      color: #5f6368;
    }
  }
}

.role-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  
  .role-text {
    font-size: 12px;
    background: #f1f3f4;
    color: #3c4043;
    padding: 2px 8px;
    border-radius: 4px;
  }
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #5f6368;
  font-size: 13px;
  
  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #dadce0;
  }
  
  &.active {
    color: #137333;
    .dot {
      background: #1e8e3e;
    }
  }
}

.text-gray { color: #80868b; font-size: 13px; }

.pagination-footer {
  padding: 16px 24px;
  display: flex;
  justify-content: flex-end;
}
</style>