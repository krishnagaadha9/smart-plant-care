/** True on the computer that runs the app. Other devices reach it by another address. */
export const onThisComputer = ['localhost', '127.0.0.1'].includes(window.location.hostname)

/** A new id for each opened form. Browsers offer randomUUID only on localhost and https. */
export const newId = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) => byte.toString(16).padStart(2, '0')).join('')
