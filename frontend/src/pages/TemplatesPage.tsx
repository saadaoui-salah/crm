import { TemplatesPanel } from '@/components/EmailTemplates'

/**
 * Email Templates page — CRUD UI for /api/email-templates/.
 * (Moved here from the old header dialog.)
 */
export function TemplatesPage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Email Templates</h1>
        <p className="text-sm text-muted-foreground">
          Manage reusable email templates used by campaigns.
        </p>
      </div>
      <TemplatesPanel />
    </div>
  )
}
