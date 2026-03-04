import DocumentGenerateNodeVue from './index.vue'
import { AppNode, AppNodeModel } from '@/workflow/common/app-node'
class DocumentGenerateNode extends AppNode {
  constructor(props: any) {
    super(props, DocumentGenerateNodeVue)
  }
}
export default {
  type: 'document-generate-node',
  model: AppNodeModel,
  view: DocumentGenerateNode,
}
