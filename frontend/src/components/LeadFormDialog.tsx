import type * as React from 'react'
import { useEffect, useState } from 'react'
import type { Lead, LeadInput, Stage } from '@/lib/types'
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
import { LeadFormFields, type LeadFormValues } from '@/components/LeadFormFields'

const EMPTY_FORM: LeadFormValues = {
  stage: 0,
  contact_name: '',
  job_title: '',
  email: '',
  phone: '',
  linkedin_url: '',
  contact_type: '',
  business_name: '',
  company_name: '',
  website: '',
  business_category: '',
  description: '',
  company_size: '',
  business_address: '',
  city: '',
  state_region: '',
  country: '',
  postal_code: '',
}

function leadToForm(lead: Lead): LeadFormValues {
  return {
    stage: lead.stage,
    contact_name: lead.contact_name ?? '',
    job_title: lead.job_title ?? '',
    email: lead.email ?? '',
    phone: lead.phone ?? '',
    linkedin_url: lead.linkedin_url ?? '',
    contact_type: lead.contact_type ?? '',
    business_name: lead.business_name ?? '',
    company_name: lead.company_name ?? '',
    website: lead.website ?? '',
    business_category: lead.business_category ?? '',
    description: lead.description ?? '',
    company_size: lead.company_size ?? '',
    business_address: lead.business_address ?? '',
    city: lead.city ?? '',
    state_region: lead.state_region ?? '',
    country: lead.country ?? '',
    postal_code: lead.postal_code ?? '',
  }
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

interface ValidationResult {
  errors: Record<string, string>
  payload: LeadInput | null
}

const MAX_LENGTHS: Record<string, number> = {
  job_title: 200,
  phone: 50,
  linkedin_url: 500,
  business_name: 200,
  company_name: 200,
  website: 500,
  business_category: 200,
  description: 5000,
  company_size: 50,
  business_address: 500,
  city: 200,
  state_region: 200,
  country: 200,
  postal_code: 20,
}

function validate(values: LeadFormValues): ValidationResult {
  const errors: Record<string, string> = {}

  const contact_name = values.contact_name.trim()
  if (!contact_name) errors.contact_name = 'Contact name is required.'
  else if (contact_name.length > 200)
    errors.contact_name = 'Contact name must be 200 characters or fewer.'

  const email = values.email.trim()
  if (email && !EMAIL_RE.test(email)) errors.email = 'Enter a valid email address.'
  else if (email.length > 254) errors.email = 'Email must be 254 characters or fewer.'

  for (const [key, max] of Object.entries(MAX_LENGTHS)) {
    const value = (values[key as keyof LeadFormValues] ?? '') as string
    if (typeof value === 'string' && value.length > max) {
      errors[key] = `${key.replace(/_/g, ' ')} must be ${max} characters or fewer.`
    }
  }

  if (values.linkedin_url.trim() !== '' && !/^https?:\/\//i.test(values.linkedin_url.trim())) {
    errors.linkedin_url = 'Use a full URL starting with http:// or https://'
  }

  if (values.stage == null || !Number.isInteger(values.stage) || values.stage <= 0) {
    errors.stage = 'Choose a stage.'
  }

  if (Object.keys(errors).length > 0) return { errors, payload: null }

  const payload: LeadInput = {
    stage: values.stage,
    contact_name,
    job_title: values.job_title.trim(),
    email,
    phone: values.phone.trim(),
    linkedin_url: values.linkedin_url.trim(),
    contact_type: values.contact_type,
    business_name: values.business_name.trim(),
    company_name: values.company_name.trim(),
    website: values.website.trim(),
    business_category: values.business_category.trim(),
    description: values.description,
    company_size: values.company_size,
    business_address: values.business_address.trim(),
    city: values.city.trim(),
    state_region: values.state_region.trim(),
    country: values.country.trim(),
    postal_code: values.postal_code.trim(),
  }
  return { errors, payload }
}

export interface LeadFormDialogProps {  open: boolean
  onOpenChange: (open: boolean) => void
  mode: 'create' | 'edit'
  lead?: Lead | null
  stages: Stage[]
  initialStage?: number
  onSubmit: (values: LeadInput) => Promise<void>
}

export function LeadFormDialog({
  open,
  onOpenChange,
  mode,
  lead = null,
  stages,
  initialStage,
  onSubmit,
}: LeadFormDialogProps) {
  const [form, setForm] = useState<LeadFormValues>(EMPTY_FORM)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const defaultStage = initialStage ?? stages[0]?.id ?? 0

  useEffect(() => {
    if (!open) return
    if (mode === 'edit' && lead) setForm(leadToForm(lead))
    else setForm({ ...EMPTY_FORM, stage: defaultStage })
    setErrors({})
    setFormError(null)
  }, [open, mode, lead, defaultStage])

  function setField<K extends keyof LeadFormValues>(key: K, value: LeadFormValues[K]) {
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
              ? 'Update contact and business details for this lead.'
              : 'Add a new lead to your pipeline with contact and business details.'}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <LeadFormFields values={form} errors={errors} stages={stages} onChange={setField} />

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
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={submitting || stages.length === 0}>
              {submitting ? 'Saving…' : isEdit ? 'Save changes' : 'Create lead'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
