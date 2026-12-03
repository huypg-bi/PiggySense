import { Badge } from '@/shared/components/ui/badge'
import { LEVEL_STYLES } from '@/shared/constants/levels'

import { dueStatus } from '../due'

export default function DueBadge({ bill }) {
  const { level, label } = dueStatus(bill)
  return <Badge className={LEVEL_STYLES[level].chip}>{label}</Badge>
}
