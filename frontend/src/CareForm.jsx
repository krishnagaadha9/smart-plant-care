import { useState } from 'react'
import { saveCare } from './api.js'
import { plantName } from './care.js'
import { indiaDate } from './dates.js'
import { newId } from './device.js'
import Dialog from './Dialog.jsx'
import FormButtons from './FormButtons.jsx'
import useSave from './useSave.js'

const WATERED = {
  value: 'watered',
  label: 'Yes, and I have watered it',
  result: 'The next check is counted from the watering date.',
}
const READY = {
  value: 'ready',
  label: 'Yes, but I have not watered it yet',
  result: 'The plant stays on your Today list as ready for water.',
}
const MOIST = {
  value: 'moist',
  label: 'No, it is still moist',
  result: 'Do not water. The plant comes back on the date below.',
}

export default function CareForm({ plant, onSaved, onClose }) {
  const [answer, setAnswer] = useState('')
  // One id per opened form, so a double click or a retry is saved only once.
  const [requestId] = useState(newId)
  const { run, saving, error } = useSave((record) => saveCare(plant.id, record), onSaved)

  const firstCheck = plant.days_until_check === null
  // A plant that is already due stays due without a record.
  const choices = firstCheck || plant.days_until_check > 0 ? [WATERED, READY, MOIST] : [WATERED, MOIST]

  function submit(event) {
    event.preventDefault()
    const form = new FormData(event.target)
    const type = answer === 'watered' ? 'watered' : answer === 'ready' || firstCheck ? 'baseline_check' : 'moist'
    run({
      event_type: type,
      request_id: requestId,
      seen_event_id: plant.last_event?.id ?? null,
      moisture_observation: answer === 'moist' ? 'moist' : 'ready',
      watered_on: form.get('watered_on'),
      volume_ml: Number(form.get('volume_ml')) || null,
      next_check_on: form.get('next_check_on'),
      notes: form.get('notes'),
    })
  }

  return (
    <Dialog title={`Soil check: ${plantName(plant)}`} onClose={onClose}>
      <form onSubmit={submit} className="mt-4">
        <p>
          Feel the soil first. Water this plant only when:{' '}
          <strong className="font-semibold">{plant.moisture_rule}</strong>.
        </p>
        <fieldset className="mt-5">
          <legend className="font-medium">Was the soil like that?</legend>
          {choices.map(({ value, label, result }) => (
            <label
              key={value}
              className="mt-2 flex gap-3 rounded-lg border border-sage-400 bg-white p-3 has-checked:border-forest has-checked:bg-sage-100"
            >
              <input
                type="radio"
                name="answer"
                value={value}
                required
                checked={answer === value}
                onChange={() => setAnswer(value)}
                className="mt-1 size-4 accent-forest"
              />
              <span>
                <span className="block font-medium">{label}</span>
                <span className="block text-sm text-moss">{result}</span>
              </span>
            </label>
          ))}
        </fieldset>
        {answer === 'watered' && (
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <label className="block font-medium">
              Watered on
              <input
                type="date"
                name="watered_on"
                required
                defaultValue={indiaDate()}
                max={indiaDate()}
                className="field font-normal"
              />
            </label>
            <label className="block font-medium">
              Water used in ml (optional)
              <input
                type="number"
                name="volume_ml"
                min={1}
                max={20000}
                inputMode="numeric"
                className="field font-normal"
              />
              <span className="mt-1 block text-sm font-normal text-moss">Only if you measured it.</span>
            </label>
          </div>
        )}
        {answer === 'moist' && (
          <label className="mt-4 block font-medium">
            Check again on
            <input
              type="date"
              name="next_check_on"
              required
              defaultValue={plant.moist_check_on}
              min={indiaDate(1)}
              max={indiaDate(90)}
              className="field font-normal"
            />
          </label>
        )}
        <label className="mt-4 block font-medium">
          Notes (optional)
          <textarea name="notes" rows={2} maxLength={1000} className="field font-normal" />
        </label>
        <FormButtons saving={saving} error={error} label="Save" onClose={onClose} />
      </form>
    </Dialog>
  )
}
