import { useCallback, useEffect, useState } from 'react'
import { loadPlants, loadToday, savePlant, undoEvent } from './api.js'
import { plantName } from './care.js'
import CareForm from './CareForm.jsx'
import { showDay } from './dates.js'
import { onThisComputer } from './device.js'
import OtherDeviceSettings from './OtherDeviceSettings.jsx'
import PlantForm from './PlantForm.jsx'
import PlantsPage from './PlantsPage.jsx'
import SettingsPage from './SettingsPage.jsx'
import TodayPage from './TodayPage.jsx'
import UndoForm from './UndoForm.jsx'
import useReminders from './useReminders.js'

const FORMS = { care: CareForm, plant: PlantForm, undo: UndoForm }
const PAGES = { '#today': 'Today', '#plants': 'My Plants', '#settings': 'Settings' }

function usePage() {
  const current = () => (window.location.hash in PAGES ? window.location.hash : '#today')
  const [page, setPage] = useState(current)
  useEffect(() => {
    const change = () => {
      setPage(current())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  return page
}

function summary(view) {
  const count = view.overdue.length + view.due_today.length + view.first_check.length
  if (count === 0) return 'nothing to check'
  return `${count} ${count === 1 ? 'plant' : 'plants'} to check`
}

export default function App() {
  const page = usePage()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [open, setOpen] = useState(null)
  const [notice, setNotice] = useState(null)

  // Every load makes a new view, which also makes the reminders check again.
  const reminders = useReminders(data?.view)

  const load = useCallback(async () => {
    try {
      const [view, plants] = await Promise.all([loadToday(), loadPlants()])
      setData({ view, plants })
      setError('')
    } catch (problem) {
      setError(problem.message)
    }
  }, [])

  useEffect(() => {
    load()
    // A tab left open overnight must not keep showing yesterday's list.
    const refresh = () => document.visibilityState === 'visible' && load()
    window.addEventListener('focus', refresh)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      window.removeEventListener('focus', refresh)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [load])

  function show(form, plant) {
    setNotice(null)
    setOpen({ form, plant })
  }

  function close() {
    setOpen(null)
    load()
  }

  function saved(plant) {
    const name = plantName(plant)
    if (open.form === 'care') {
      setNotice({ text: `Saved ${name}.`, undo: plant.last_event.id })
    } else if (open.form === 'undo') {
      setNotice({ text: `Undone for ${name}.` })
    } else if (plant.archived_at && !open.plant.archived_at) {
      setNotice({ text: `Archived ${name}. You can restore it in My Plants.` })
    } else {
      setNotice({ text: `Saved ${name}.` })
    }
    close()
  }

  async function act(action, text) {
    setNotice(null)
    try {
      const plant = await action()
      setNotice({ text: `${text} ${plantName(plant)}.` })
      load()
    } catch (problem) {
      setError(problem.message)
    }
  }

  const Form = open && FORMS[open.form]

  return (
    <>
      <header className="bg-forest text-cream">
        <div className="mx-auto max-w-7xl px-4 pt-8 sm:px-6 sm:pt-10">
          <h1 className="font-display text-4xl font-semibold sm:text-5xl">My Plant Sanctuary</h1>
          <p className="mt-2 min-h-6">
            {data && `${showDay(data.view.today)}: ${summary(data.view)}`}
          </p>
          <nav aria-label="Pages" className="mt-5 flex gap-2">
            {Object.entries(PAGES).map(([address, title]) => (
              <a
                key={address}
                href={address}
                aria-current={page === address ? 'page' : undefined}
                className="rounded-t-lg px-4 py-3 font-semibold focus-visible:outline-cream aria-[current=page]:bg-cream aria-[current=page]:text-forest"
              >
                {title}
              </a>
            ))}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 pt-8 pb-28 sm:px-6">
        {error && (
          <div role="alert" className="mb-6 rounded-lg bg-clay-soft p-4 text-clay">
            <p>{error}</p>
            <button className="button-main mt-3" onClick={load}>
              Try again
            </button>
          </div>
        )}
        {!data && !error && <p>Loading your plants…</p>}
        {data && page === '#today' && <TodayPage view={data.view} show={show} reminders={reminders} />}
        {data && page === '#plants' && (
          <PlantsPage
            plants={data.plants}
            show={show}
            onRestore={(plant) => act(() => savePlant(plant.id, { archived: false }), 'Restored')}
          />
        )}
        {data && page === '#settings' && (onThisComputer ? <SettingsPage reminders={reminders} /> : <OtherDeviceSettings />)}
      </main>

      <div
        role="status"
        className={`fixed inset-x-4 bottom-4 mx-auto flex w-fit items-center gap-3 rounded-lg ${notice ? 'bg-ink px-4 py-1 text-cream' : ''}`}
      >
        {notice && (
          <>
            <span className="py-2">{notice.text}</span>
            {notice.undo && (
              <button
                className="button-text focus-visible:outline-cream"
                onClick={() => act(() => undoEvent(notice.undo), 'Undone for')}
              >
                Undo
              </button>
            )}
            <button className="button-text focus-visible:outline-cream" onClick={() => setNotice(null)}>
              Close
            </button>
          </>
        )}
      </div>

      {open && <Form plant={open.plant} onSaved={saved} onClose={close} />}
    </>
  )
}
