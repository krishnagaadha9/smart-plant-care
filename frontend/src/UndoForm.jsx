import { undoEvent } from './api.js'
import { describeEvent, plantName } from './care.js'
import { showDay } from './dates.js'
import Dialog from './Dialog.jsx'
import FormButtons from './FormButtons.jsx'
import useSave from './useSave.js'

export default function UndoForm({ plant, onSaved, onClose }) {
  const event = plant.last_event
  const { run, saving, error } = useSave(() => undoEvent(event.id), onSaved)

  function submit(submission) {
    submission.preventDefault()
    run()
  }

  return (
    <Dialog title={`Undo last record: ${plantName(plant)}`} onClose={onClose}>
      <form onSubmit={submit} className="mt-4">
        <p>
          This takes back “{describeEvent(event)}” from {showDay(event.occurred_at)}.{' '}
          {event.previous_next_check_at
            ? `The next check goes back to ${showDay(event.previous_next_check_at)}.`
            : 'The plant goes back to needing its first soil check.'}
        </p>
        <FormButtons saving={saving} error={error} label="Undo record" onClose={onClose} />
      </form>
    </Dialog>
  )
}
