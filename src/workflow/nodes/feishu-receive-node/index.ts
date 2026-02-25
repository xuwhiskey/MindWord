import FeishuReceiveNodeVue from './index.vue'
import { AppNode, AppNodeModel } from '@/workflow/common/app-node'

class FeishuReceiveNode extends AppNode {
  constructor(props: any) {
    super(props, FeishuReceiveNodeVue)
  }
}

export default {
  type: 'feishu-receive-node',
  model: AppNodeModel,
  view: FeishuReceiveNode
}
