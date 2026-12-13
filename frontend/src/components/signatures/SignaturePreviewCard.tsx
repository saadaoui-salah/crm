import { useCallback, useEffect, useState } from 'react'
import { RefreshCw } from 'lucide-react'
import { api, getErrorMessage } from '@/lib/api'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'

export interface SignaturePreviewCardProps {
  /** Bump to re-fetch the preview (e.g. after a save or upload). */
  refreshToken: number
}

/** Renders GET /api/signature/preview/ HTML inside a sandboxed iframe. */
export function SignaturePreviewCard({ refreshToken }: SignaturePreviewCardProps) {
  const [html, setHtml] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadPreview = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setHtml(await api.signature.preview())
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadPreview()
  }, [loadPreview, refreshToken])

  return (
    <Card>
      <CardHeader>
        <CardTitle>Preview</CardTitle>
        <CardDescription>Exactly how the signature renders in an email.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs text-muted-foreground">HTML preview</p>
          <Button
            variant="outline"
            size="sm"
            disabled={loading}
            onClick={() => void loadPreview()}
          >
            <RefreshCw className={loading ? 'animate-spin' : undefined} />
            Refresh
          </Button>
        </div>

        {error && (
          <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive">
            Couldn&apos;t load the preview: {error}
          </div>
        )}

        <div className="overflow-hidden rounded-lg border bg-white">
          {loading && !html ? (
            <div className="space-y-2 p-4">
              <Skeleton className="h-6 w-40" />
              <Skeleton className="h-4 w-64" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : (
            <iframe
              title="Signature preview"
              srcDoc={html}
              sandbox=""
              className="h-[420px] w-full border-0 bg-white"
            />
          )}
        </div>
      </CardContent>
    </Card>
  )
}
