import { useEffect, useRef, useState, type ComponentProps } from "react"

import { Input } from "@/components/ui/input"

type DebouncedInputProps = Omit<ComponentProps<typeof Input>, "value" | "onChange"> & {
  value: string
  onChange: (value: string) => void
}

/** Campo que só avisa a mudança quando a pessoa para de digitar. */
export function DebouncedInput({ value, onChange, ...props }: DebouncedInputProps) {
  const [text, setText] = useState(value)
  const timer = useRef<number>(undefined)
  const latestOnChange = useRef(onChange)

  useEffect(() => {
    latestOnChange.current = onChange
  })
  useEffect(() => {
    window.clearTimeout(timer.current)
    setText(value)
  }, [value])
  useEffect(() => () => window.clearTimeout(timer.current), [])

  return (
    <Input
      {...props}
      value={text}
      onChange={(event) => {
        const next = event.target.value
        setText(next)
        window.clearTimeout(timer.current)
        timer.current = window.setTimeout(() => latestOnChange.current(next), 400)
      }}
    />
  )
}
