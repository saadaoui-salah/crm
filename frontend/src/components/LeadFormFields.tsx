import type { ContactType, LeadInput, Stage } from '@/lib/types'
import { CONTACT_TYPES, COMPANY_SIZES } from '@/lib/constants'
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

export type LeadFormValues = LeadInput

export function FieldError({ message }: { message?: string }) {
  if (!message) return null
  return <p className="text-sm text-destructive">{message}</p>
}

function TextField({
  id,
  label,
  value,
  onChange,
  error,
  placeholder,
  maxLength,
  type = 'text',
  required = false,
  className,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  error?: string
  placeholder?: string
  maxLength?: number
  type?: string
  required?: boolean
  className?: string
}) {
  return (
    <div className={`flex flex-col gap-1.5 ${className ?? ''}`}>
      <Label htmlFor={id}>
        {label} {required && <span className="text-destructive">*</span>}
      </Label>
      <Input
        id={id}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        maxLength={maxLength}
        aria-invalid={!!error}
      />
      <FieldError message={error} />
    </div>
  )
}

function SelectField({
  id,
  label,
  value,
  onChange,
  error,
  placeholder,
  options,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  error?: string
  placeholder: string
  options: { value: string; label: string }[]
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger id={id} className="w-full">
          <SelectValue placeholder={placeholder} />
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <FieldError message={error} />
    </div>
  )
}

export interface LeadFormFieldsProps {
  values: LeadFormValues
  errors: Record<string, string>
  stages: Stage[]
  onChange: <K extends keyof LeadFormValues>(key: K, value: LeadFormValues[K]) => void
}

export function LeadFormFields({ values, errors, stages, onChange }: LeadFormFieldsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <SelectField
        id="lead-stage"
        label="Stage"
        value={String(values.stage)}
        onChange={(value) => onChange('stage', Number(value))}
        error={errors.stage}
        placeholder="Select stage"
        options={stages.map((stage) => ({ value: String(stage.id), label: stage.name }))}
      />
      {stages.length === 0 && (
        <p className="text-sm text-muted-foreground sm:col-span-2">
          No stages exist yet — create one on the board first.
        </p>
      )}

      <TextField
        id="lead-contact-name"
        label="Contact name"
        required
        value={values.contact_name}
        onChange={(value) => onChange('contact_name', value)}
        error={errors.contact_name}
        placeholder="Jane Doe"
        maxLength={200}
      />
      <TextField
        id="lead-job-title"
        label="Job title"
        value={values.job_title}
        onChange={(value) => onChange('job_title', value)}
        error={errors.job_title}
        placeholder="Marketing Manager"
        maxLength={200}
      />
      <TextField
        id="lead-email"
        label="Email"
        type="email"
        value={values.email}
        onChange={(value) => onChange('email', value)}
        error={errors.email}
        placeholder="jane@example.com"
        maxLength={254}
      />
      <TextField
        id="lead-phone"
        label="Phone"
        type="tel"
        value={values.phone}
        onChange={(value) => onChange('phone', value)}
        error={errors.phone}
        placeholder="+1 (555) 123-4567"
        maxLength={50}
      />
      <TextField
        id="lead-linkedin-url"
        label="LinkedIn URL"
        value={values.linkedin_url}
        onChange={(value) => onChange('linkedin_url', value)}
        error={errors.linkedin_url}
        placeholder="https://linkedin.com/in/…"
        maxLength={500}
      />
      <SelectField
        id="lead-contact-type"
        label="Contact type"
        value={values.contact_type || 'not_specified'}
        onChange={(value) =>
          onChange('contact_type', (value === 'not_specified' ? '' : value) as ContactType)
        }
        error={errors.contact_type}
        placeholder="Select contact type"
        options={CONTACT_TYPES.map((option) => ({
          value: option.value || 'not_specified',
          label: option.label,
        }))}
      />

      <Separator className="sm:col-span-2" />

      <TextField
        id="lead-business-name"
        label="Business name"
        value={values.business_name}
        onChange={(value) => onChange('business_name', value)}
        error={errors.business_name}
        placeholder="Acme Coffee Roasters"
        maxLength={200}
      />
      <TextField
        id="lead-company-name"
        label="Company name"
        value={values.company_name}
        onChange={(value) => onChange('company_name', value)}
        error={errors.company_name}
        placeholder="Acme Inc."
        maxLength={200}
      />
      <TextField
        id="lead-website"
        label="Website"
        value={values.website}
        onChange={(value) => onChange('website', value)}
        error={errors.website}
        placeholder="https://example.com"
        maxLength={500}
      />
      <TextField
        id="lead-business-category"
        label="Business category"
        value={values.business_category}
        onChange={(value) => onChange('business_category', value)}
        error={errors.business_category}
        placeholder="Coffee shop"
        maxLength={200}
      />
      <SelectField
        id="lead-company-size"
        label="Company size"
        value={values.company_size || 'not_specified'}
        onChange={(value) => onChange('company_size', value === 'not_specified' ? '' : value)}
        error={errors.company_size}
        placeholder="Select size"
        options={COMPANY_SIZES.map((option) => ({
          value: option.value || 'not_specified',
          label: option.label,
        }))}
      />
      <TextField
        id="lead-postal-code"
        label="Postal code"
        value={values.postal_code}
        onChange={(value) => onChange('postal_code', value)}
        error={errors.postal_code}
        placeholder="90210"
        maxLength={20}
      />

      <div className="flex flex-col gap-1.5 sm:col-span-2">
        <Label htmlFor="lead-business-address">Business address</Label>
        <Input
          id="lead-business-address"
          value={values.business_address}
          onChange={(e) => onChange('business_address', e.target.value)}
          placeholder="123 Main St"
          maxLength={500}
          aria-invalid={!!errors.business_address}
        />
        <FieldError message={errors.business_address} />
      </div>

      <TextField
        id="lead-city"
        label="City"
        value={values.city}
        onChange={(value) => onChange('city', value)}
        error={errors.city}
        placeholder="Springfield"
        maxLength={200}
      />
      <TextField
        id="lead-state-region"
        label="State / region"
        value={values.state_region}
        onChange={(value) => onChange('state_region', value)}
        error={errors.state_region}
        placeholder="CA"
        maxLength={200}
      />
      <TextField
        id="lead-country"
        label="Country"
        value={values.country}
        onChange={(value) => onChange('country', value)}
        error={errors.country}
        placeholder="United States"
        maxLength={200}
      />

      <div className="flex flex-col gap-1.5 sm:col-span-2">
        <Label htmlFor="lead-description">Description</Label>
        <Textarea
          id="lead-description"
          value={values.description}
          onChange={(e) => onChange('description', e.target.value)}
          placeholder="Anything relevant about this lead…"
          className="min-h-24"
          maxLength={5000}
        />
        <FieldError message={errors.description} />
      </div>
    </div>
  )
}
