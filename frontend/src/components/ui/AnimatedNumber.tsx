import { useEffect, useState } from 'react'
import { animate, useReducedMotion } from 'framer-motion'

export default function AnimatedNumber({ value, suffix = '' }: { value: number; suffix?: string }) {
  const [display, setDisplay] = useState(0)
  const reduced = useReducedMotion()
  const precise = !Number.isInteger(value)
  useEffect(() => {
    if (reduced) return
    const animation = animate(0, value, { duration: 0.68, ease: 'easeOut', onUpdate: setDisplay })
    return () => animation.stop()
  }, [value, reduced])
  const format = new Intl.NumberFormat(undefined, { maximumFractionDigits: precise ? 1 : 0 })
  return <><span aria-hidden="true">{format.format(reduced ? value : display)}{suffix}</span><span className="sr-only">{format.format(value)}{suffix}</span></>
}
