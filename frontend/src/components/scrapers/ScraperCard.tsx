import { useState } from 'react'
import { Play } from 'lucide-react'
import type { ScraperArgSpec, ScraperDefinition } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

/** Convert a raw input string back to the type implied by the spec default. */
function coerceArg(value: string, fallback: ScraperArgSpec['default']): unknown {
  const trimmed = value.trim()
  if (typeof fallback === 'number') {
    const parsed = Number(trimmed)
    return trimmed !== '' && Number.isFinite(parsed) ? parsed : value
  }
  if (typeof fallback === 'boolean') return trimmed.toLowerCase() === 'true'
  return value
}

export interface ScraperCardProps {
  definition: ScraperDefinition
  launching: boolean
  onRun: (id: number, args: Record<string, unknown>) => Promise<void>
}

export function ScraperCard({ definition, launching, onRun }: ScraperCardProps) {
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      definition.args_spec.map((spec) => [
        spec.name,
        spec.default == null ? '' : String(spec.default),
      ]),
    ),
  )

  const missingRequired = definition.args_spec.some(
    (spec) => spec.required && !(values[spec.name] ?? '').trim(),
  )

  function handleRun() {
    const args = Object.fromEntries(
      definition.args_spec.map((spec) => [spec.name, coerceArg(values[spec.name] ?? '', spec.default)]),
    )
    void onRun(definition.id, args)
  }

  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle>{definition.name}</CardTitle>
        <CardDescription>{definition.description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {definition.args_spec.length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {definition.args_spec.map((spec) => (
              <div key={spec.name} className="space-y-1.5">
                <Label htmlFor={`scraper-${definition.id}-${spec.name}`}>
                  {spec.label}
                  {spec.required && <span className="text-destructive"> *</span>}
                </Label>
                <Input
                  id={`scraper-${definition.id}-${spec.name}`}
                  value={values[spec.name] ?? ''}
                  placeholder={spec.default == null ? '' : String(spec.default)}
                  onChange={(event) =>
                    setValues((prev) => ({ ...prev, [spec.name]: event.target.value }))
                  }
                />
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground">This scraper takes no arguments.</p>
        )}
        <div className="flex justify-end">
          <Button size="sm" disabled={launching || missingRequired} onClick={handleRun}>
            <Play />
            {launching ? 'Starting…' : 'Run'}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
