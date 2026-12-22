const IST = 'Asia/Kolkata'

const dayFormat = new Intl.DateTimeFormat('en-IN', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  timeZone: IST,
})

export const showDay = (moment) => dayFormat.format(new Date(moment))

const timeFormat = new Intl.DateTimeFormat('en-IN', {
  hour: 'numeric',
  minute: '2-digit',
  timeZone: IST,
})

export const showTime = (moment) => timeFormat.format(new Date(moment))

/** The India date, some days from now, as YYYY-MM-DD for a date input. */
export function indiaDate(daysAhead = 0) {
  const moment = new Date(Date.now() + daysAhead * 24 * 60 * 60 * 1000)
  return new Intl.DateTimeFormat('en-CA', { timeZone: IST }).format(moment)
}
