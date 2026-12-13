import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import type { Lead } from '@/lib/types'
import { api, getErrorMessage } from '@/lib/api'
import { EmailCampaigns } from '@/components/EmailCampaigns'

/**
 * Emails page — hosts the EmailCampaigns UI. Send-job progress polling and
 * the delay_seconds control live inside EmailSendDialog.
 */
export function EmailsPage() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadLeads = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setLeads(await api.listLeads())
    } catch (err) {
      const message = getErrorMessage(err)
      setError(message)
      toast.error(message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadLeads()
  }, [loadLeads])

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Emails</h1>
        <p className="text-sm text-muted-foreground">
          Bulk email campaigns with open tracking.
        </p>
      </div>
      <EmailCampaigns
        leads={leads}
        loading={loading}
        error={error}
        onRefresh={loadLeads}
      />
    </div>
  )
}
