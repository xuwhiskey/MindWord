import FeishuSendNodeVue from './index.vue'
import { AppNode, AppNodeModel } from '@/workflow/common/app-node'

class FeishuSendNode extends AppNode {
  constructor(props: any) {
    super(props, FeishuSendNodeVue)
  }
}

export default {
  type: 'feishu-send-node',
  model: AppNodeModel,
  view: FeishuSendNode
}
