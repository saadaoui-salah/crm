import { useState } from 'react'
import { SignatureFormCard } from '@/components/signatures/SignatureFormCard'
import { SignaturePreviewCard } from '@/components/signatures/SignaturePreviewCard'

/**
 * Signatures page — edit signature identity + upload assets on the left,
 * live HTML preview on the right (refreshed after every save/upload).
 */
export function SignaturesPage() {
  const [previewToken, setPreviewToken] = useState(0)

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Signatures</h1>
        <p className="text-sm text-muted-foreground">
          Manage the email signature appended to campaigns.
        </p>
      </div>

      <div className="grid items-start gap-5 lg:grid-cols-2">
        <SignatureFormCard onSaved={() => setPreviewToken((value) => value + 1)} />
        <SignaturePreviewCard refreshToken={previewToken} />
      </div>
    </div>
  )
}
