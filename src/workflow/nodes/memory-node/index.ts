import MemoryNodeVue from './index.vue'
import { AppNode, AppNodeModel } from '@/workflow/common/app-node'

class MemoryNode extends AppNode {
  constructor(props: any) {
    super(props, MemoryNodeVue)
  }
}

export default {
  type: 'memory-node',
  model: AppNodeModel,
  view: MemoryNode
}
