<template>
  <div class="lark-document-selector">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
      <el-form-item label="文档类型" prop="fileType">
        <el-radio-group v-model="form.fileType">
          <el-radio label="txt">文本文档</el-radio>
          <el-radio label="docx">Word文档</el-radio>
          <el-radio label="xlsx">Excel文档</el-radio>
        </el-radio-group>
      </el-form-item>
      
      <el-form-item label="选择文档" prop="selectedDocuments">
        <div class="document-tree-container">
          <div class="tree-header mb-16">
            <el-checkbox
              v-model="allCheck"
              @change="handleAllCheckChange"
              :disabled="!documentList.length"
            >
              全选
            </el-checkbox>
            <el-button size="small" @click="refreshDocuments" :loading="loading">
              刷新
            </el-button>
          </div>
          
          <div class="tree-content">
            <el-tree
              ref="treeRef"
              :data="documentList"
              :props="treeProps"
              show-checkbox
              node-key="token"
              :default-expand-all="false"
              :check-strictly="false"
              @check="handleCheck"
            >
              <template #default="{ node, data }">
                <div class="tree-node">
                  <el-icon class="mr-8">
                    <Folder v-if="data.type === 'folder'" />
                    <Document v-else-if="data.type === 'docx'" />
                    <Grid v-else-if="data.type === 'xlsx'" />
                    <Document v-else />
                  </el-icon>
                  <span>{{ node.label }}</span>
                  <el-tag v-if="data.is_exist" size="small" type="info" class="ml-8">
                    已导入
                  </el-tag>
                </div>
              </template>
            </el-tree>
          </div>
        </div>
      </el-form-item>
      
      <el-form-item label="已选择" v-if="selectedDocuments.length">
        <div class="selected-documents">
          <el-tag
            v-for="doc in selectedDocuments"
            :key="doc.token"
            closable
            @close="removeDocument(doc)"
            class="mr-8 mb-8"
          >
            {{ doc.name }}
          </el-tag>
        </div>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Folder, Document, Grid } from '@element-plus/icons-vue'
import type { FormInstance } from 'element-plus'

const formRef = ref<FormInstance>()
const treeRef = ref()
const loading = ref(false)

const form = reactive({
  fileType: 'txt',
  selectedDocuments: []
})

const rules = {
  fileType: [
    { required: true, message: '请选择文档类型', trigger: 'change' }
  ],
  selectedDocuments: [
    { required: true, message: '请选择要导入的文档', trigger: 'change' }
  ]
}

const allCheck = ref(false)

// 模拟飞书文档数据
const documentList = ref<DocumentItem[]>([
  {
    name: '项目文档',
    type: 'folder',
    token: 'folder-1',
    children: [
      {
        name: '需求文档.docx',
        type: 'docx',
        token: 'doc-1',
        is_exist: false
      },
      {
        name: '设计文档.docx',
        type: 'docx',
        token: 'doc-2',
        is_exist: true
      }
    ]
  },
  {
    name: '数据表格.xlsx',
    type: 'xlsx',
    token: 'sheet-1',
    is_exist: false
  }
])

interface DocumentItem {
  name: string
  type: string
  token: string
  is_exist?: boolean
  children?: DocumentItem[]
}

const selectedDocuments = ref<DocumentItem[]>([])

const treeProps = {
  children: 'children',
  label: 'name'
}

const handleAllCheckChange = (checked: boolean) => {
  if (checked) {
    // 选择所有未导入的文档
    const allDocs = getAllDocuments(documentList.value)
    const availableDocs = allDocs.filter(doc => !doc.is_exist && doc.type !== 'folder')
    selectedDocuments.value = availableDocs
  } else {
    selectedDocuments.value = []
  }
}

const getAllDocuments = (nodes: DocumentItem[]): DocumentItem[] => {
  const docs: DocumentItem[] = []
  for (const node of nodes) {
    if (node.children) {
      docs.push(...getAllDocuments(node.children))
    } else {
      docs.push(node)
    }
  }
  return docs
}

const handleCheck = (data: DocumentItem, checkedInfo: any) => {
  const checkedNodes: DocumentItem[] = checkedInfo.checkedNodes
  const availableDocs = checkedNodes.filter((node: DocumentItem) => !node.is_exist && node.type !== 'folder')
  selectedDocuments.value = availableDocs
}

const removeDocument = (doc: DocumentItem) => {
  const index = selectedDocuments.value.findIndex(d => d.token === doc.token)
  if (index > -1) {
    selectedDocuments.value.splice(index, 1)
  }
}

const refreshDocuments = async () => {
  loading.value = true
  try {
    // 这里应该调用API刷新飞书文档列表
    // const response = await DocumentApi.getLarkDocumentList(knowledgeId, folderToken)
    // documentList.value = response.data
    
    // 模拟API调用
    setTimeout(() => {
      loading.value = false
      ElMessage.success('文档列表已刷新')
    }, 1000)
  } catch (error) {
    console.error('刷新文档列表失败:', error)
    ElMessage.error('刷新文档列表失败')
    loading.value = false
  }
}

const validate = async () => {
  if (!formRef.value) return false
  
  try {
    await formRef.value.validate()
    return selectedDocuments.value.length > 0
  } catch (error) {
    return false
  }
}

onMounted(() => {
  refreshDocuments()
})

defineExpose({
  validate
})
</script>

<style lang="scss" scoped>
.lark-document-selector {
  .document-tree-container {
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    padding: 16px;
    
    .tree-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-bottom: 8px;
      border-bottom: 1px solid #f0f0f0;
    }
    
    .tree-content {
      max-height: 400px;
      overflow-y: auto;
      margin-top: 16px;
    }
    
    .tree-node {
      display: flex;
      align-items: center;
    }
  }
  
  .selected-documents {
    min-height: 32px;
    padding: 8px;
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    background-color: #fafafa;
  }
}
</style> 