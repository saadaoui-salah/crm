import type * as React from 'react'
import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import { FileText, Pencil, Plus, Trash2 } from 'lucide-react'
import {
  api,
  getErrorMessage,
  type EmailTemplate,
  type EmailTemplateInput,
} from '@/lib/api'
import { Button } from '@/components/ui/button'
import { ConfirmDeleteDialog } from '@/components/ConfirmDeleteDialog'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'

const EMPTY_FORM: EmailTemplateInput = { name: '', subject: '', body: '' }

function TemplateEditorDialog({
  open,
  onOpenChange,
  template,
  onSave,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  template: EmailTemplate | null
  onSave: (values: EmailTemplateInput, id?: number) => Promise<void>
}) {
  const [form, setForm] = useState<EmailTemplateInput>(EMPTY_FORM)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!open) return
    setForm(
      template
        ? { name: template.name, subject: template.subject, body: template.body }
        : { ...EMPTY_FORM },
    )
    setError(null)
  }, [open, template])

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setError(null)
    if (!form.name.trim() || !form.subject.trim()) {
      setError('Template name and subject are required.')
      return
    }
    setSubmitting(true)
    try {
      await onSave(
        { name: form.name.trim(), subject: form.subject.trim(), body: form.body },
        template?.id,
      )
      onOpenChange(false)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{template ? 'Edit template' : 'New template'}</DialogTitle>
          <DialogDescription>
            Use placeholders such as <code>[Company Name]</code> and <code>[First Name]</code>.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="template-name">Template name</Label>
            <Input
              id="template-name"
              required
              maxLength={200}
              value={form.name}
              onChange={(event) => setForm((prev) => ({ ...prev, name: event.target.value }))}
              placeholder="Customer Management Introduction"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="template-subject">Subject</Label>
            <Input
              id="template-subject"
              required
              maxLength={500}
              value={form.subject}
              onChange={(event) => setForm((prev) => ({ ...prev, subject: event.target.value }))}
              placeholder="Improving customer management at [Company Name]"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="template-body">Body</Label>
            <Textarea
              id="template-body"
              className="min-h-72"
              value={form.body}
              onChange={(event) => setForm((prev) => ({ ...prev, body: event.target.value }))}
            />
          </div>
          {error && <p className="text-sm text-destructive">{error}</p>}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Saving...' : template ? 'Save changes' : 'Create template'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

export function EmailTemplates() {
  const [open, setOpen] = useState(false)
  const [templates, setTemplates] = useState<EmailTemplate[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [editorOpen, setEditorOpen] = useState(false)
  const [editing, setEditing] = useState<EmailTemplate | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<EmailTemplate | null>(null)

  const loadTemplates = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setTemplates(await api.listEmailTemplates())
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (open) void loadTemplates()
  }, [open, loadTemplates])

  async function handleSave(values: EmailTemplateInput, id?: number) {
    if (id) await api.updateEmailTemplate(id, values)
    else await api.createEmailTemplate(values)
    await loadTemplates()
    toast.success(id ? 'Template updated.' : 'Template created.')
  }

  async function handleDelete(template: EmailTemplate) {
    await api.deleteEmailTemplate(template.id)
    await loadTemplates()
    toast.success('Template deleted.')
  }

  return (
    <>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        <FileText />
        <span className="hidden sm:inline">Email Templates</span>
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-3xl">
          <DialogHeader>
            <DialogTitle>Email templates</DialogTitle>
            <DialogDescription>
              Create reusable messages. Available placeholders: <code>[Company Name]</code>,{' '}
              <code>[First Name]</code>.
            </DialogDescription>
          </DialogHeader>

          <div className="flex justify-end">
            <Button
              type="button"
              size="sm"
              onClick={() => {
                setEditing(null)
                setEditorOpen(true)
              }}
            >
              <Plus />
              New template
            </Button>
          </div>

          {loading ? (
            <p className="rounded-lg border p-6 text-center text-sm text-muted-foreground">
              Loading templates...
            </p>
          ) : error ? (
            <div className="rounded-lg border border-destructive/30 p-4 text-sm">
              <p className="text-destructive">{error}</p>
              <Button variant="outline" size="sm" className="mt-3" onClick={() => void loadTemplates()}>
                Retry
              </Button>
            </div>
          ) : templates.length === 0 ? (
            <div className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
              No templates yet. Create your first template.
            </div>
          ) : (
            <div className="space-y-3">
              {templates.map((template) => (
                <article key={template.id} className="rounded-xl border bg-card p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h3 className="font-semibold">{template.name}</h3>
                      <p className="mt-1 text-sm text-muted-foreground break-words">{template.subject}</p>
                    </div>
                    <div className="flex shrink-0 gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        aria-label={`Edit ${template.name}`}
                        onClick={() => {
                          setEditing(template)
                          setEditorOpen(true)
                        }}
                      >
                        <Pencil />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="text-destructive hover:text-destructive"
                        aria-label={`Delete ${template.name}`}
                        onClick={() => setDeleteTarget(template)}
                      >
                        <Trash2 />
                      </Button>
                    </div>
                  </div>
                  <details className="mt-3">
                    <summary className="cursor-pointer text-sm text-muted-foreground">View body</summary>
                    <pre className="mt-3 max-h-72 overflow-y-auto rounded-lg bg-muted p-3 font-sans text-sm whitespace-pre-wrap break-words">
                      {template.body}
                    </pre>
                  </details>
                </article>
              ))}
            </div>
          )}
        </DialogContent>
      </Dialog>

      <TemplateEditorDialog
        open={editorOpen}
        onOpenChange={setEditorOpen}
        template={editing}
        onSave={handleSave}
      />

      <ConfirmDeleteDialog
        open={deleteTarget !== null}
        onOpenChange={(nextOpen) => {
          if (!nextOpen) setDeleteTarget(null)
        }}
        title="Delete template"
        description={deleteTarget ? `Permanently delete "${deleteTarget.name}"?` : ''}
        onConfirm={async () => {
          if (deleteTarget) await handleDelete(deleteTarget)
        }}
      />
    </>
  )
}
