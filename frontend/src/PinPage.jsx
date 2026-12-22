import { signIn } from './api.js'
import useSave from './useSave.js'

function SignIn({ onDone }) {
  const { run, saving, error } = useSave(signIn, onDone)

  function submit(event) {
    event.preventDefault()
    run(new FormData(event.target).get('pin'))
  }

  return (
    <form onSubmit={submit} className="mt-4">
      <label className="font-medium">
        Home PIN (6 numbers)
        <input
          name="pin"
          required
          inputMode="numeric"
          pattern="[0-9]{6}"
          maxLength={6}
          autoComplete="off"
          title="6 numbers"
          className="field text-2xl font-normal tracking-[0.3em]"
        />
      </label>
      {error && (
        <p role="alert" className="mt-4 rounded-lg bg-clay-soft px-3 py-2 text-clay">
          {error}
        </p>
      )}
      <button className="button-main mt-5 w-full" disabled={saving}>
        {saving ? 'Checking…' : 'Open the app'}
      </button>
      <p className="mt-4 text-sm text-moss">
        The PIN is set in Settings on the computer that runs the app. This device then stays signed in.
      </p>
    </form>
  )
}

export default function PinPage({ open, loading, error, onRetry }) {
  return (
    <>
      <header className="bg-forest px-4 py-8 text-cream">
        <h1 className="mx-auto max-w-md font-display text-4xl font-semibold">My Plant Sanctuary</h1>
      </header>
      <main className="mx-auto max-w-md px-4 pt-8">
        {loading && <p>Opening the app…</p>}
        {error && (
          <div role="alert" className="rounded-lg bg-clay-soft p-4 text-clay">
            <p>{error}</p>
            <button className="button-main mt-3" onClick={onRetry}>
              Try again
            </button>
          </div>
        )}
        {!loading && !error && (
          <section className="rounded-2xl border border-sage-200 bg-paper p-5">
            <h2 className="font-display text-2xl font-semibold text-forest">
              {open ? 'Enter the PIN' : 'Not open to this device yet'}
            </h2>
            {open ? (
              <SignIn onDone={onRetry} />
            ) : (
              <>
                <p className="mt-3">
                  On the computer that runs the app, open Settings and choose who can use the app under “Phones and other computers”.
                </p>
                <button className="button-main mt-5" onClick={onRetry}>
                  Try again
                </button>
              </>
            )}
          </section>
        )}
      </main>
    </>
  )
}
