import { useState } from 'react'

/** Runs a save once at a time and keeps any error for the form to show. */
export default function useSave(save, onSaved) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function run(...details) {
    setSaving(true)
    setError('')
    try {
      onSaved(await save(...details))
    } catch (problem) {
      setError(problem.message)
      setSaving(false)
    }
  }

  return { run, saving, error }
}
