import PlantCard from './PlantCard.jsx'
import PlantRow from './PlantRow.jsx'
import ReminderBar from './ReminderBar.jsx'

const URGENT = [
  ['overdue', 'Overdue'],
  ['due_today', 'Due today'],
  ['first_check', 'First soil check needed'],
]

function Section({ title, count, wide, children }) {
  return (
    <section className="mb-10">
      <h2 className="mb-4 font-display text-2xl font-semibold text-forest">
        {title} ({count})
      </h2>
      <ul className={`grid gap-5 sm:grid-cols-2 lg:grid-cols-3 ${wide ? '' : 'xl:grid-cols-4'}`}>
        {children}
      </ul>
    </section>
  )
}

export default function TodayPage({ view, show, reminders }) {
  const urgent = URGENT.filter(([key]) => view[key].length > 0)

  return (
    <>
      <ReminderBar reminders={reminders} hasDuePlants={urgent.length > 0} />
      {urgent.length === 0 && (
        <p className="mb-10 rounded-2xl border border-sage-200 bg-sage-100 p-5 text-lg text-forest">
          No soil checks are due now.
        </p>
      )}
      {urgent.map(([key, title]) => (
        <Section key={key} title={title} count={view[key].length}>
          {view[key].map((plant) => (
            <PlantCard
              key={plant.id}
              plant={plant}
              onCare={() => show('care', plant)}
              onEdit={() => show('plant', plant)}
            />
          ))}
        </Section>
      ))}
      {view.completed_today.length > 0 && (
        <Section title="Completed today" count={view.completed_today.length} wide>
          {view.completed_today.map((plant) => (
            <PlantRow key={plant.id} plant={plant} onUndo={() => show('undo', plant)} />
          ))}
        </Section>
      )}
      {view.upcoming.length > 0 && (
        <Section title="Upcoming" count={view.upcoming.length} wide>
          {view.upcoming.map((plant) => (
            <PlantRow key={plant.id} plant={plant} onCare={() => show('care', plant)} />
          ))}
        </Section>
      )}
    </>
  )
}
