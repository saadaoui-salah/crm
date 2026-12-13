import type * as React from 'react'
import { useEffect, useState } from 'react'
import type { Lead, LeadInput, Priority, ProjectType, Source, Stage } from '@/lib/types'
import {
  PRIORITIES,
  PRIORITY_LABELS,
  PROJECT_TYPES,
  PROJECT_TYPE_LABELS,
  SOURCES,
  SOURCE_LABELS,
  STAGES,
  STAGE_LABELS,
} from '@/lib/types'
import { getErrorMessage } from '@/lib/api'
import { Button } from '@/components/ui/button'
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Separator } from '@/components/ui/separator'
import { Textarea } from '@/components/ui/textarea'

interface FormValues {
  contact_name: string
  project_title: string
  email: string
  phone: string
  company: string
  business_name: string
  project_type: ProjectType
  budget: string
  source: Source
  priority: Priority
  stage: Stage
  notes: string
  due_date: string
  google_maps_url: string
  website: string
  address: string
  rating: string
  reviews_count: string
  business_category: string
}

const EMPTY_FORM: FormValues = {
  contact_name: '',
  project_title: '',
  email: '',
  phone: '',
  company: '',
  business_name: '',
  project_type: 'other',
  budget: '0',
  source: 'website',
  priority: 'medium',
  stage: 'new',
  notes: '',
  due_date: '',
  google_maps_url: '',
  website: '',
  address: '',
  rating: '',
  reviews_count: '',
  business_category: '',
}

function leadToForm(lead: Lead): FormValues {
  return {
    contact_name: lead.contact_name ?? '',
    project_title: lead.project_title ?? '',
    email: lead.email ?? '',
    phone: lead.phone ?? '',
    company: lead.company ?? '',
    business_name: lead.business_name ?? '',
    project_type: lead.project_type ?? 'other',
    budget: String(lead.budget ?? 0),
    source: lead.source ?? 'website',
    priority: lead.priority ?? 'medium',
    stage: lead.stage ?? 'new',
    notes: lead.notes ?? '',
    due_date: lead.due_date ?? '',
    google_maps_url: lead.google_maps_url ?? '',
    website: lead.website ?? '',
    address: lead.address ?? '',
    rating: lead.rating == null ? '' : String(lead.rating),
    reviews_count: lead.reviews_count == null ? '' : String(lead.reviews_count),
    business_category: lead.business_category ?? '',
  }
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/

interface ValidationResult {
  errors: Record<string, string>
  payload: LeadInput | null
}

function validate(values: FormValues): ValidationResult {
  const errors: Record<string, string> = {}

  const contact_name = values.contact_name.trim()
  const project_title = values.project_title.trim()
  const email = values.email.trim()

  if (!contact_name) errors.contact_name = 'Contact name is required.'
  else if (contact_name.length > 200) errors.contact_name = 'Contact name must be 200 characters or fewer.'

  if (!project_title) errors.project_title = 'Project title is required.'
  else if (project_title.length > 300) errors.project_title = 'Project title must be 300 characters or fewer.'

  if (email && !EMAIL_RE.test(email)) errors.email = 'Enter a valid email address.'
  if (values.phone.trim().length > 50) errors.phone = 'Phone must be 50 characters or fewer.'
  if (values.company.trim().length > 200) errors.company = 'Company must be 200 characters or fewer.'
  if (values.business_name.trim().length > 200) errors.business_name = 'Business name must be 200 characters or fewer.'
  if (values.business_category.trim().length > 200) errors.business_category = 'Business category must be 200 characters or fewer.'
  if (values.website.trim().length > 500) errors.website = 'Website must be 500 characters or fewer.'
  if (values.google_maps_url.trim().length > 2048) errors.google_maps_url = 'Google Maps URL must be 2048 characters or fewer.'
  if (values.address.trim().length > 500) errors.address = 'Address must be 500 characters or fewer.'

  let budget = 0
  if (values.budget.trim() !== '') {
    const parsed = Number(values.budget)
    if (!Number.isFinite(parsed) || parsed < 0 || !Number.isInteger(parsed)) {
      errors.budget = 'Budget must be a whole number of 0 or more.'
    } else {
      budget = parsed
    }
  }

  let rating: number | null = null
  if (values.rating.trim() !== '') {
    const parsed = Number(values.rating)
    if (!Number.isFinite(parsed) || parsed < 0 || parsed > 5) errors.rating = 'Rating must be between 0 and 5.'
    else rating = parsed
  }

  let reviews_count: number | null = null
  if (values.reviews_count.trim() !== '') {
    const parsed = Number(values.reviews_count)
    if (!Number.isInteger(parsed) || parsed < 0) errors.reviews_count = 'Reviews count must be a whole number of 0 or more.'
    else reviews_count = parsed
  }

  const due_date = values.due_date.trim()
  if (due_date && !DATE_RE.test(due_date)) errors.due_date = 'Use a valid date.'
  else if (due_date && Number.isNaN(Date.parse(due_date))) errors.due_date = 'Use a valid date.'

  if (Object.keys(errors).length > 0) return { errors, payload: null }

  return {
    errors,
    payload: {
      contact_name,
      project_title,
      email,
      phone: values.phone.trim(),
      company: values.company.trim(),
      business_name: values.business_name.trim(),
      project_type: values.project_type,
      budget,
      source: values.source,
      priority: values.priority,
      stage: values.stage,
      notes: values.notes,
      due_date: due_date || null,
      google_maps_url: values.google_maps_url.trim(),
      website: values.website.trim(),
      address: values.address.trim(),
      rating,
      reviews_count,
      business_category: values.business_category.trim(),
    },
  }
}

function FieldError({ message }: { message?: string }) {
  if (!message) return null
  return <p className="text-sm text-destructive">{message}</p>
}

export interface LeadFormDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  mode: 'create' | 'edit'
  lead?: Lead | null
  initialStage?: Stage
  onSubmit: (values: LeadInput) => Promise<void>
}

export function LeadFormDialog({
  open,
  onOpenChange,
  mode,
  lead = null,
  initialStage = 'new',
  onSubmit,
}: LeadFormDialogProps) {
  const [form, setForm] = useState<FormValues>(EMPTY_FORM)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!open) return
    if (mode === 'edit' && lead) setForm(leadToForm(lead))
    else setForm({ ...EMPTY_FORM, stage: initialStage })
    setErrors({})
    setFormError(null)
  }, [open, mode, lead, initialStage])

  function setField<K extends keyof FormValues>(key: K, value: FormValues[K]) {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setFormError(null)
    const { errors: validationErrors, payload } = validate(form)
    setErrors(validationErrors)
    if (!payload) return

    setSubmitting(true)
    try {
      await onSubmit(payload)
      onOpenChange(false)
    } catch (err) {
      setFormError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const isEdit = mode === 'edit'

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit lead' : 'New lead'}</DialogTitle>
          <DialogDescription>
            {isEdit
              ? 'Update contact, project, and business details for this lead.'
              : 'Add a new lead to your pipeline with full contact and project details.'}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-contact-name">
                Contact name <span className="text-destructive">*</span>
              </Label>
              <Input
                id="lead-contact-name"
                value={form.contact_name}
                onChange={(e) => setField('contact_name', e.target.value)}
                placeholder="Jane Doe"
                maxLength={200}
                aria-invalid={!!errors.contact_name}
              />
              <FieldError message={errors.contact_name} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-project-title">
                Project title <span className="text-destructive">*</span>
              </Label>
              <Input
                id="lead-project-title"
                value={form.project_title}
                onChange={(e) => setField('project_title', e.target.value)}
                placeholder="Acme corporate website"
                maxLength={300}
                aria-invalid={!!errors.project_title}
              />
              <FieldError message={errors.project_title} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-email">Email</Label>
              <Input
                id="lead-email"
                type="email"
                value={form.email}
                onChange={(e) => setField('email', e.target.value)}
                placeholder="jane@example.com"
                maxLength={254}
                aria-invalid={!!errors.email}
              />
              <FieldError message={errors.email} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-phone">Phone</Label>
              <Input
                id="lead-phone"
                type="tel"
                value={form.phone}
                onChange={(e) => setField('phone', e.target.value)}
                placeholder="+1 (555) 123-4567"
                maxLength={50}
                aria-invalid={!!errors.phone}
              />
              <FieldError message={errors.phone} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-company">Company</Label>
              <Input
                id="lead-company"
                value={form.company}
                onChange={(e) => setField('company', e.target.value)}
                placeholder="Acme Inc."
                maxLength={200}
                aria-invalid={!!errors.company}
              />
              <FieldError message={errors.company} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-business-name">Business name</Label>
              <Input
                id="lead-business-name"
                value={form.business_name}
                onChange={(e) => setField('business_name', e.target.value)}
                placeholder="Acme Coffee Roasters"
                maxLength={200}
                aria-invalid={!!errors.business_name}
              />
              <FieldError message={errors.business_name} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-project-type">Project type</Label>
              <Select
                value={form.project_type}
                onValueChange={(value) => setField('project_type', value as ProjectType)}
              >
                <SelectTrigger id="lead-project-type" className="w-full">
                  <SelectValue placeholder="Select project type" />
                </SelectTrigger>
                <SelectContent>
                  {PROJECT_TYPES.map((type) => (
                    <SelectItem key={type} value={type}>
                      {PROJECT_TYPE_LABELS[type]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <FieldError message={errors.project_type} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-budget">Budget ($)</Label>
              <Input
                id="lead-budget"
                type="number"
                min={0}
                step={1}
                value={form.budget}
                onChange={(e) => setField('budget', e.target.value)}
                placeholder="5000"
                aria-invalid={!!errors.budget}
              />
              <FieldError message={errors.budget} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-source">Source</Label>
              <Select
                value={form.source}
                onValueChange={(value) => setField('source', value as Source)}
              >
                <SelectTrigger id="lead-source" className="w-full">
                  <SelectValue placeholder="Select source" />
                </SelectTrigger>
                <SelectContent>
                  {SOURCES.map((source) => (
                    <SelectItem key={source} value={source}>
                      {SOURCE_LABELS[source]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <FieldError message={errors.source} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-priority">Priority</Label>
              <Select
                value={form.priority}
                onValueChange={(value) => setField('priority', value as Priority)}
              >
                <SelectTrigger id="lead-priority" className="w-full">
                  <SelectValue placeholder="Select priority" />
                </SelectTrigger>
                <SelectContent>
                  {PRIORITIES.map((priority) => (
                    <SelectItem key={priority} value={priority}>
                      {PRIORITY_LABELS[priority]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <FieldError message={errors.priority} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-stage">Stage</Label>
              <Select
                value={form.stage}
                onValueChange={(value) => setField('stage', value as Stage)}
              >
                <SelectTrigger id="lead-stage" className="w-full">
                  <SelectValue placeholder="Select stage" />
                </SelectTrigger>
                <SelectContent>
                  {STAGES.map((stage) => (
                    <SelectItem key={stage} value={stage}>
                      {STAGE_LABELS[stage]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <FieldError message={errors.stage} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-due-date">Due date</Label>
              <Input
                id="lead-due-date"
                type="date"
                value={form.due_date}
                onChange={(e) => setField('due_date', e.target.value)}
                aria-invalid={!!errors.due_date}
              />
              <FieldError message={errors.due_date} />
            </div>

            <Separator className="sm:col-span-2" />

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-website">Website</Label>
              <Input
                id="lead-website"
                value={form.website}
                onChange={(e) => setField('website', e.target.value)}
                placeholder="https://example.com"
                maxLength={500}
                aria-invalid={!!errors.website}
              />
              <FieldError message={errors.website} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-google-maps-url">Google Maps URL</Label>
              <Input
                id="lead-google-maps-url"
                value={form.google_maps_url}
                onChange={(e) => setField('google_maps_url', e.target.value)}
                placeholder="https://maps.google.com/…"
                maxLength={2048}
                aria-invalid={!!errors.google_maps_url}
              />
              <FieldError message={errors.google_maps_url} />
            </div>

            <div className="flex flex-col gap-1.5 sm:col-span-2">
              <Label htmlFor="lead-address">Address</Label>
              <Input
                id="lead-address"
                value={form.address}
                onChange={(e) => setField('address', e.target.value)}
                placeholder="123 Main St, Springfield"
                maxLength={500}
                aria-invalid={!!errors.address}
              />
              <FieldError message={errors.address} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-business-category">Business category</Label>
              <Input
                id="lead-business-category"
                value={form.business_category}
                onChange={(e) => setField('business_category', e.target.value)}
                placeholder="Coffee shop"
                maxLength={200}
                aria-invalid={!!errors.business_category}
              />
              <FieldError message={errors.business_category} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-rating">Rating (0–5)</Label>
              <Input
                id="lead-rating"
                type="number"
                min={0}
                max={5}
                step={0.1}
                value={form.rating}
                onChange={(e) => setField('rating', e.target.value)}
                placeholder="4.5"
                aria-invalid={!!errors.rating}
              />
              <FieldError message={errors.rating} />
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="lead-reviews-count">Reviews count</Label>
              <Input
                id="lead-reviews-count"
                type="number"
                min={0}
                step={1}
                value={form.reviews_count}
                onChange={(e) => setField('reviews_count', e.target.value)}
                placeholder="128"
                aria-invalid={!!errors.reviews_count}
              />
              <FieldError message={errors.reviews_count} />
            </div>

            <div className="flex flex-col gap-1.5 sm:col-span-2">
              <Label htmlFor="lead-notes">Notes</Label>
              <Textarea
                id="lead-notes"
                value={form.notes}
                onChange={(e) => setField('notes', e.target.value)}
                placeholder="Anything relevant about this lead…"
                className="min-h-24"
              />
              <FieldError message={errors.notes} />
            </div>
          </div>

          {formError && (
            <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive whitespace-pre-line">
              {formError}
            </div>
          )}

          {isEdit && lead && (
            <p className="text-xs text-muted-foreground">
              Created {new Date(lead.created_at).toLocaleString()} · Updated{' '}
              {new Date(lead.updated_at).toLocaleString()}
            </p>
          )}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={submitting}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Saving…' : isEdit ? 'Save changes' : 'Create lead'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
