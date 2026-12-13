import { DollarSign, Inbox, Target, TrendingUp, Trophy, Users } from 'lucide-react'
import type { Lead } from '@/lib/types'
import { formatCurrency } from '@/lib/format'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export interface StatsProps {
  leads: Lead[]
}

export function Stats({ leads }: StatsProps) {
  const totalLeads = leads.length
  const totalValue = leads.reduce((sum, lead) => sum + (lead.budget || 0), 0)
  const pipelineValue = leads
    .filter((lead) => lead.stage !== 'won' && lead.stage !== 'lost')
    .reduce((sum, lead) => sum + (lead.budget || 0), 0)
  const wonValue = leads
    .filter((lead) => lead.stage === 'won')
    .reduce((sum, lead) => sum + (lead.budget || 0), 0)
  const wonCount = leads.filter((lead) => lead.stage === 'won').length
  const lostCount = leads.filter((lead) => lead.stage === 'lost').length
  const closedCount = wonCount + lostCount
  const winRate = closedCount > 0 ? Math.round((wonCount / closedCount) * 100) : 0

  const stats = [
    {
      label: 'Total Leads',
      value: String(totalLeads),
      hint: `${leads.filter((l) => l.stage !== 'won' && l.stage !== 'lost').length} active`,
      icon: Users,
    },
    {
      label: 'Pipeline Value',
      value: formatCurrency(pipelineValue),
      hint: 'Open leads',
      icon: TrendingUp,
    },
    {
      label: 'Won Value',
      value: formatCurrency(wonValue),
      hint: `${wonCount} won leads`,
      icon: Trophy,
    },
    {
      label: 'Win Rate',
      value: `${winRate}%`,
      hint: closedCount > 0 ? `${wonCount}W / ${lostCount}L` : 'No closed leads',
      icon: Target,
    },
    {
      label: 'Total Value',
      value: formatCurrency(totalValue),
      hint: 'All leads',
      icon: DollarSign,
    },
    {
      label: 'Avg. Budget',
      value: formatCurrency(totalLeads > 0 ? totalValue / totalLeads : 0),
      hint: 'Per lead',
      icon: Inbox,
    },
  ]

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {stats.map(({ label, value, hint, icon: Icon }) => (
        <Card key={label} size="sm">
          <CardHeader className="flex flex-row items-center justify-between gap-2 pb-1">
            <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
            <Icon className="size-4 shrink-0 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <p className="truncate text-xl font-semibold tabular-nums">{value}</p>
            <p className="mt-0.5 text-xs text-muted-foreground">{hint}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
