import { cn } from "@/lib/utils"

type PillsProps<T extends string> = {
  label: string
  value: T
  options: readonly (readonly [T, string])[]
  onChange: (value: T) => void
  className?: string
}

/** Escolha de uma entre poucas opções, todas à vista. */
export function Pills<T extends string>({ label, value, options, onChange, className }: PillsProps<T>) {
  return (
    <div role="group" aria-label={label} className={cn("flex rounded-lg border border-border bg-muted/50 p-1", className)}>
      {options.map(([option, text]) => (
        <button
          key={option} type="button" aria-pressed={option === value} onClick={() => onChange(option)}
          className={cn(
            "h-7 flex-1 rounded-md px-3 text-sm font-medium whitespace-nowrap outline-none transition-colors focus-visible:ring-3 focus-visible:ring-ring/50",
            option === value ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground",
          )}
        >
          {text}
        </button>
      ))}
    </div>
  )
}
