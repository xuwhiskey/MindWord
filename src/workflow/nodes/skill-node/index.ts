import SkillNodeVue from './index.vue'
import { AppNode, AppNodeModel } from '@/workflow/common/app-node'

class SkillNode extends AppNode {
  constructor(props: any) {
    super(props, SkillNodeVue)
  }
}

export default {
  type: 'skill-node',
  model: AppNodeModel,
  view: SkillNode
}
