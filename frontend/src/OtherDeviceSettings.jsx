import Panel from './Panel.jsx'

/** Settings as seen from a phone or another computer, where nothing can be changed. */
export default function OtherDeviceSettings() {
  return (
    <div className="mx-auto grid max-w-3xl gap-6">
      <Panel title="Reminders on this device">
        <p className="mt-3">
          The app cannot send alerts to this device. Set a daily reminder in the device’s own Reminders or Clock app,
          then open this page to see which plants are due.
        </p>
      </Panel>
      <Panel title="Other settings">
        <p className="mt-3">The reminder time and the PIN can be changed only on the computer that runs the app.</p>
      </Panel>
    </div>
  )
}
