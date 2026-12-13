import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { toast } from 'sonner'
import { Upload } from 'lucide-react'
import type { Signature } from '@/lib/types'
import { api, getErrorMessage } from '@/lib/api'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const EMPTY_FORM: Signature = { name: '', role: '', company: '', email: '' }

const UPLOAD_KINDS: { kind: 'portrait' | 'logo'; label: string }[] = [
  { kind: 'portrait', label: 'Portrait' },
  { kind: 'logo', label: 'Logo' },
]

export interface SignatureFormCardProps {
  onSaved: () => void
}

/** Signature identity form (GET/PUT /api/signature/) + asset uploads. */
export function SignatureFormCard({ onSaved }: SignatureFormCardProps) {
  const [form, setForm] = useState<Signature>(EMPTY_FORM)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [files, setFiles] = useState<Record<'portrait' | 'logo', File | null>>({
    portrait: null,
    logo: null,
  })
  const [uploading, setUploading] = useState<'portrait' | 'logo' | null>(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    api
      .signature.get()
      .then((data) => {
        if (!cancelled) setForm({ ...EMPTY_FORM, ...data })
      })
      .catch((err) => {
        if (!cancelled) toast.error(getErrorMessage(err))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    try {
      await api.signature.update(form)
      toast.success('Signature saved.')
      onSaved()
    } catch (err) {
      toast.error(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  async function handleUpload(kind: 'portrait' | 'logo') {
    const file = files[kind]
    if (!file) {
      toast.error(`Choose a ${kind} file first.`)
      return
    }
    setUploading(kind)
    try {
      const { asset_url } = await api.signature.upload(file, kind)
      toast.success(`${kind === 'portrait' ? 'Portrait' : 'Logo'} uploaded: ${asset_url}`)
      setFiles((prev) => ({ ...prev, [kind]: null }))
      onSaved()
    } catch (err) {
      toast.error(getErrorMessage(err))
    } finally {
      setUploading(null)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Signature details</CardTitle>
        <CardDescription>Appended to every campaign email.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="sig-name">Name</Label>
              <Input
                id="sig-name"
                value={form.name}
                disabled={loading}
                onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sig-role">Role</Label>
              <Input
                id="sig-role"
                value={form.role}
                disabled={loading}
                onChange={(event) => setForm((prev) => ({ ...prev, role: event.target.value }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sig-company">Company</Label>
              <Input
                id="sig-company"
                value={form.company}
                disabled={loading}
                onChange={(event) => setForm((prev) => ({ ...prev, company: event.target.value }))}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sig-email">Email</Label>
              <Input
                id="sig-email"
                type="email"
                value={form.email}
                disabled={loading}
                onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))}
              />
            </div>
          </div>
          <div className="flex justify-end">
            <Button type="submit" disabled={loading || saving}>
              {saving ? 'Saving…' : 'Save signature'}
            </Button>
          </div>
        </form>

        <div className="space-y-3 border-t pt-4">
          <div>
            <p className="text-sm font-medium">Assets</p>
            <p className="text-xs text-muted-foreground">
              Upload the portrait and logo used in the rendered signature.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {UPLOAD_KINDS.map(({ kind, label }) => (
              <div
                key={kind}
                className="space-y-2 rounded-lg border border-dashed p-3"
              >
                <p className="text-xs font-medium text-muted-foreground">{label}</p>
                <Input
                  type="file"
                  accept="image/*"
                  aria-label={`${label} file`}
                  onChange={(event) =>
                    setFiles((prev) => ({ ...prev, [kind]: event.target.files?.[0] ?? null }))
                  }
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="w-full"
                  disabled={uploading !== null || !files[kind]}
                  onClick={() => void handleUpload(kind)}
                >
                  <Upload />
                  {uploading === kind ? 'Uploading…' : `Upload ${label.toLowerCase()}`}
                </Button>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
