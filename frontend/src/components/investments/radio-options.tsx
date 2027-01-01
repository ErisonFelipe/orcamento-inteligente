type Option<T extends string> = { value: T; label: string; hint: string }

type RadioOptionsProps<T extends string> = {
  legend: string
  value: T
  options: readonly Option<T>[]
  onChange: (value: T) => void
}

export function RadioOptions<T extends string>({ legend, value, options, onChange }: RadioOptionsProps<T>) {
  return (
    <fieldset className="space-y-2 text-sm">
      <legend className="mb-2 font-medium">{legend}</legend>
      {options.map((option) => (
        <label key={option.value} className="flex items-start gap-3">
          <input
            type="radio" name={legend} className="mt-0.5 size-4 shrink-0 accent-primary"
            checked={value === option.value} onChange={() => onChange(option.value)}
          />
          <span>
            {option.label}
            <span className="block text-muted-foreground">{option.hint}</span>
          </span>
        </label>
      ))}
    </fieldset>
  )
}
