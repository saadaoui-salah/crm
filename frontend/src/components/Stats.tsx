import { AlertTriangle, Ban, Mail, MailCheck, MailX, Send, Users } from 'lucide-react'
import type { Lead } from '@/lib/types'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export interface StatsProps {
  leads: Lead[]
}

export function Stats({ leads }: StatsProps) {
  const totalLeads = leads.length
  const withEmail = leads.filter((lead) => lead.email.trim() !== '').length
  const seen = leads.filter((lead) => lead.email_seen).length
  const notSeen = totalLeads - seen
  const notSent = leads.filter((lead) => !lead.email_sent).length
  const sentNotSeen = leads.filter((lead) => lead.email_sent && !lead.email_seen).length
  const failed = leads.filter((lead) => lead.email_last_error !== '').length
  const openCount = leads.reduce((sum, lead) => sum + lead.email_open_count, 0)

  const stats = [
    { label: 'Total Leads', value: totalLeads, hint: 'In view', icon: Users },
    { label: 'With Email', value: withEmail, hint: 'Sendable', icon: Mail },
    { label: 'Seen', value: seen, hint: 'Opened', icon: MailCheck },
    { label: 'Not Seen', value: notSeen, hint: 'No open yet', icon: MailX },
    { label: 'Not Sent', value: notSent, hint: 'Never emailed', icon: Ban },
    { label: 'Sent, Not Seen', value: sentNotSeen, hint: 'Awaiting open', icon: Send },
    { label: 'Failed', value: failed, hint: `${openCount} total opens`, icon: AlertTriangle },
  ]

  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
      {stats.map(({ label, value, hint, icon: Icon }) => (
        <Card key={label} size="sm">
          <CardHeader className="flex flex-row items-center justify-between gap-2 pb-1">
            <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
            <Icon className="size-4 shrink-0 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <p className="truncate text-xl font-semibold tabular-nums">{value.toLocaleString()}</p>
            <p className="mt-0.5 text-xs text-muted-foreground">{hint}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
